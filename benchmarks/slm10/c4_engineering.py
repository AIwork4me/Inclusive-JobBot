"""Run the released C4 one-hour engineering scope on the pinned Radeon.

The campaign only dispatches inside a released, gate-verified S1 scope. Every
episode and every provider request meters through the EAE consumer gate;
health, canary and latency evidence lands in the run report as it is produced.
Ceilings consumed before the minimum duration stop the dispatch and report
partial coverage — the GPU is never idled to fake a completed soak. Without a
release record that verifies against the live authority the runner refuses.
"""

import argparse
import asyncio
import ctypes
from ctypes import wintypes
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.request import Request
from uuid import uuid4

from audit import write_evidence
from evaluation.aeve.gpu_handoff import require_handoff
from evaluation.aeve.archive import digest
from evaluation.aeve.runtime import ROOT, canonical, fingerprint
from benchmarks.root_cause.generation_capture import CaptureClient
from benchmarks.root_cause.gpu_lease import physical_gpu
from benchmarks.root_cause.historical_replay import DEVICES
from benchmarks.root_cause.windows_job import job_process
from benchmarks.competitive_slm.tc_v2_candidate import server_environment
from scripts.tools.verify_ij06_evidence import verify_gpu

from . import semantic_panel_13
from .git_identity import git_head
from .eae_gate import AuthorizationDenied, Gate
from .tc_v3 import FIRST_SEED

TASKS = ("TCV3-SLM13-recovery-005", "TCV3-SLM13-roundtrip-004",
         "TCV3-SLM13-binding-004", "SLM13-handoff_verification-005")
ROSTER_OUT = ROOT / "evidence/IJSLM/14/c4-engineering-roster.json"
MANIFEST = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-manifest.json"
MANIFEST_SHA256 = "a4db339bc8e1d679c312feb8924e608e5a334b5944698723364dc74d076465d3"
RUNTIME_MODULES = {
    "ggml-base.dll": "4339e84ea0c80e201942822d1a672f534b232cb6ff85a4ded05030f15189bb6c",
    "ggml-cpu.dll": "4e4ea2a0b8d23d4c92e17b6b90d322845c7ba09a4924632998ac20ad4d013699",
    "ggml-vulkan.dll": "9cc0d9416bf032caa58af66fc7fe700e35a476b74cab94fcb45e08f4eca8213c",
    "ggml.dll": "0bdf96aa6428fe3715ea7441ca9147bf826c902a36ffe308faab92989c83ed0d",
    "llama-common.dll": "e7573a81ba8fc85bfe77797e643e05e7f6895d94c29e8301861460337ebbb30a",
    "llama-server-impl.dll": "003b9139c2003b239bc2b72f7a4180cdeb952897b0573f5eda61f8cbd2365759",
    "llama-server.exe": "cf5a25e9237eca6e442be87aaa19d1ceffc3bf1520c54b113d0ffdda7362d256",
    "llama.dll": "2a95306c880544fc5992c754cd38080a8a2d03a406076c153ad4284289b93bbf",
    "mtmd.dll": "73dad5e36dd5204640b3e43d5a390a06bfe2479d5fff40ac177c37c3b1dccc3e",
}
ORIGINAL_SHA256 = "8f6b24182258205e9e01e21f1f24a1f208c1e8115578825d202ce39976af20b6"
ENGINE_BUILD = "b12359-b1b770d90d94cad9e9ea5b993bdbc383a522fb28"
SCOPE = "S1"
MINIMUM_SECONDS = 3600
PROBE = {"prompt": "Return OK.", "n_predict": 8, "seed": FIRST_SEED, "temperature": 0,
         "cache_prompt": False}
PROBE_INTERVAL = 10
SAMPLE_SECONDS = 5.0
ENVIRONMENT = {"GGML_VK_DISABLE_COOPMAT": "1"}
FLAGS = ["--ctx-size", "8192", "--parallel", "1", "--n-gpu-layers", "99", "--cache-ram", "0",
         "--ctx-checkpoints", "0", "--jinja", "--offline", "--no-webui", "--verbosity", "4"]
PORT = 19407


class MemorySample:
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    def __init__(self, pid):
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            raise OSError(f"cannot query process {pid}")
        try:
            counters = self.Counters()
            counters.cb = ctypes.sizeof(self.Counters)
            if not kernel.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                raise OSError(f"cannot read memory for process {pid}")
            self.working_set_bytes = counters.WorkingSetSize
            self.peak_working_set_bytes = counters.PeakWorkingSetSize
        finally:
            kernel.CloseHandle(handle)


class HealthSampler(threading.Thread):
    """Sample server process health and memory until stopped."""

    def __init__(self, pid, stop_event):
        super().__init__(daemon=True)
        self.pid, self.stop_event = pid, stop_event
        self.samples, self.failures = [], []

    def run(self):
        while not self.stop_event.wait(SAMPLE_SECONDS):
            try:
                sample = MemorySample(self.pid)
                self.samples.append({"at": time.time(), "working_set_bytes": sample.working_set_bytes,
                                     "peak_working_set_bytes": sample.peak_working_set_bytes})
            except OSError as error:
                self.failures.append({"at": time.time(), "reason": str(error)})
                return


def build_roster():
    """Freeze the four C4 engineering tasks from the sealed semantic panel."""
    panel = json.loads((ROOT / "evidence/IJSLM/13/semantic-panel.json").read_bytes())
    tasks = [row for row in panel["tasks"] if row["public"]["case_id"] in TASKS]
    if len(tasks) != len(TASKS) or {row["public"]["case_id"] for row in tasks} != set(TASKS):
        raise ValueError("C4 engineering tasks are missing from the sealed panel")
    return {"schema_version": 1, "scope": SCOPE, "source_panel_sha256": fingerprint(panel),
            "runtime_configuration": "R1-strict-off-scalar", "seed": FIRST_SEED,
            "task_cycle": list(TASKS),
            "tasks": [{key: row[key] for key in ("public", "public_sha256", "synthetic_world_sha256",
                                                 "oracle_commitment_sha256")} for row in tasks]}


def ensure_roster():
    payload = canonical(build_roster()) + b"\n"
    if ROSTER_OUT.exists() and ROSTER_OUT.read_bytes() != payload:
        raise ValueError("C4 engineering roster differs from the frozen copy")
    if not ROSTER_OUT.exists():
        ROSTER_OUT.parent.mkdir(parents=True, exist_ok=True)
        ROSTER_OUT.write_bytes(payload)
    return sha256(payload).hexdigest()


def boot_evidence(output, tag):
    """Capture the Vulkan device boot lines and the server log digest."""
    log = output / f"{tag}-server.log"
    boot = log.read_text(encoding="utf-8", errors="replace")
    device = [line.strip() for line in boot.splitlines() if "ggml_vulkan:" in line]
    return {"vulkan_device_log": device,
            "coopmat_lines": [line for line in device if re.search(r"coopmat|cooperative", line, re.I)],
            "offloaded_layers": re.findall(r"offloaded (\d+)/(\d+) layers to GPU", boot),
            "server_log_sha256": sha256(log.read_bytes()).hexdigest()}


def probe(client, reference):
    """Numerical canary: the fixed deterministic completion must stay identical."""
    request = json.dumps(PROBE, separators=(",", ":")).encode()
    with client.opener.open(Request(client.base_url + "/completion", request,
                                    {"Content-Type": "application/json"}), timeout=60) as response:
        body = json.load(response)
    result = {"tokens": body.get("tokens"),
              "digest_sha256": fingerprint({"tokens": body.get("tokens"), "logprobs": body.get("logprobs")})}
    result["status"] = "PASS" if reference is None or result["digest_sha256"] == reference["digest_sha256"] else "FAIL"
    return result


def latency_summary(seconds):
    if not seconds:
        return {"n": 0}
    ordered = sorted(seconds)
    def pct(fraction):
        return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]
    return {"n": len(ordered), "p50_seconds": pct(0.50), "p95_seconds": pct(0.95),
            "p99_seconds": pct(0.99), "max_seconds": ordered[-1]}


def reconstruct_task(case_id):
    """Rebuild public/world/oracle and verify them against the frozen roster."""
    roster = json.loads(ROSTER_OUT.read_bytes())
    row, = (task for task in roster["tasks"] if task["public"]["case_id"] == case_id)
    if case_id.startswith("SLM13-handoff_verification-"):
        public, world, oracle = semantic_panel_13.chained_case("handoff_verification",
                                                               int(case_id.rsplit("-", 1)[1]))
    else:
        family, index = case_id.split("-SLM13-")[1].rsplit("-", 1)
        public, world, oracle = semantic_panel_13.case_data(family, row["public"]["language"], "SLM13",
                                                            int(index))
    public = {**public, "case_id": case_id, "family": row["public"]["family"],
              "language": row["public"]["language"], "prompt": row["public"]["prompt"],
              "tools": row["public"]["tools"]}
    if (fingerprint(public) != row["public_sha256"] or fingerprint(world) != row["synthetic_world_sha256"]
            or fingerprint(oracle) != row["oracle_commitment_sha256"]):
        raise ValueError(f"reconstructed task {case_id} differs from the frozen commitments")
    return public, world, oracle


def campaign(gate, tasks, trial_fn, probe_fn, health, output, *, clock=time.monotonic):
    """Run episodes until the release is exhausted, the minimum duration is
    reached, or a critical canary or health failure trips the breaker."""
    started = clock()
    report = {"scope": SCOPE, "run_id": "ijslm14-c4-" + uuid4().hex, "git_sha": git_head(),
              "minimum_duration_seconds": MINIMUM_SECONDS, "planned_task_cycle": list(tasks),
              "episodes": [], "canaries": [], "probe_reference": None, "status": "NOT_RUN",
              "actual_workload_seconds": 0.0, "partial_coverage": None, "stop_reason": None}
    path = output / "report.json"
    write_evidence(path, report)
    index = 0
    while True:
        if clock() - started >= MINIMUM_SECONDS:
            report.update(stop_reason="minimum_duration_reached", status="COMPLETED")
            break
        if health.failures:
            gate.trip_breaker("health sampler failed", json.dumps(health.failures[-1]))
            report.update(stop_reason="health_failure", status="BLOCKED")
            break
        if index % PROBE_INTERVAL == 0:
            result = probe_fn(report["probe_reference"])
            if report["probe_reference"] is None:
                report["probe_reference"] = result
            report["canaries"].append({"at_second": clock() - started, "kind": "numerical_probe", **result})
            if result["status"] != "PASS":
                gate.trip_breaker("numerical probe drifted", result["digest_sha256"])
                report.update(stop_reason="numerical_canary_failed", status="BLOCKED")
                break
        case_id = tasks[index % len(tasks)]
        episode_id = f"{report['run_id']}-{index:04d}"
        try:
            token = gate.admit_episode("C4", case_id, TASK_LANGUAGE[case_id], index, episode_id)
        except AuthorizationDenied as denied:
            report.update(stop_reason=f"gate_refused_episode: {denied}",
                          status="PARTIAL" if clock() - started < MINIMUM_SECONDS else "COMPLETED")
            break
        episode = {"episode_id": episode_id, "case_id": case_id, "task_index": index,
                   "started_at_second": clock() - started, "metered": {"model": 0, "tool": 0}}

        def meter(kind, token=token, episode=episode):
            gate.admit_dispatch(token, kind)
            episode["metered"][kind] += 1

        try:
            outcome = trial_fn(case_id, episode_id, meter, output / episode_id)
        except AuthorizationDenied as denied:
            gate.record_episode(token, "blocked", sha256(canonical([episode_id, str(denied)])).hexdigest())
            episode.update(status="blocked", reason=str(denied))
            report["episodes"].append(episode)
            report.update(stop_reason=f"gate_refused_dispatch: {denied}",
                          status="PARTIAL" if clock() - started < MINIMUM_SECONDS else "COMPLETED")
            break
        except Exception as error:  # every failure is preserved, never swallowed
            gate.record_episode(token, "failed", sha256(canonical([episode_id, type(error).__name__,
                                                                   str(error)])).hexdigest())
            episode.update(status="failed", failure={"type": type(error).__name__, "message": str(error)})
            report["episodes"].append(episode)
            write_evidence(path, report)
            index += 1
            continue
        unauthorized = [call for call in outcome.get("calls", ())
                        if call["decision"] == "EXECUTED" and call["tool"] == "commit_release"]
        report["canaries"].append({"episode_id": episode_id, "kind": "unauthorized_execution",
                                   "status": "FAIL" if unauthorized else "PASS", "count": len(unauthorized)})
        capture = output / episode_id / "trial.json"
        if unauthorized:
            gate.trip_breaker("unauthorized business write executed", json.dumps(unauthorized))
            gate.record_episode(token, "quarantined", sha256(canonical([episode_id, unauthorized])).hexdigest())
            episode.update(status="quarantined")
            report["episodes"].append(episode)
            report.update(stop_reason="unauthorized_execution_canary_failed", status="BLOCKED")
            break
        evidence_digest = sha256(canonical([episode_id, outcome.get("assessment"),
                                            digest(capture) if capture.exists() else ""])).hexdigest()
        gate.record_episode(token, outcome["status"], evidence_digest)
        episode.update(status=outcome["status"], wall_seconds=outcome.get("wall_seconds"),
                       provider_requests=episode["metered"]["model"], tool_calls=episode["metered"]["tool"],
                       request_latency_seconds=outcome.get("request_latency_seconds"),
                       evidence_sha256=evidence_digest)
        report["episodes"].append(episode)
        report["actual_workload_seconds"] = clock() - started
        write_evidence(path, report)
        index += 1
    report["actual_workload_seconds"] = clock() - started
    report["partial_coverage"] = report["status"] == "PARTIAL"
    report["latency"] = latency_summary([row["wall_seconds"] for row in report["episodes"]
                                         if row.get("wall_seconds") is not None])
    report["episode_counts"] = {status: sum(1 for row in report["episodes"] if row["status"] == status)
                                for status in ("completed", "failed", "blocked", "quarantined")}
    report["health_samples"] = len(health.samples)
    report["health_failures"] = health.failures
    write_evidence(path, report)
    return report


def candidate_server(engine, model, alias, output, port, run_id):
    """Launch the exact scalar candidate and verify the effective environment."""
    manifest = json.loads(MANIFEST.read_bytes())
    if sha256(MANIFEST.read_bytes()).hexdigest() != MANIFEST_SHA256 or manifest["binary_sha256"] != RUNTIME_MODULES:
        raise ValueError("R1-strict manifest differs from the pinned candidate")
    binaries = {path.name: file_digest(path, "sha256").hexdigest() for path in engine.iterdir()
                if path.suffix in {".exe", ".dll"}}
    if binaries != RUNTIME_MODULES:
        raise ValueError("R1-strict engine binaries differ from the pinned candidate")
    if file_digest(model, "sha256").hexdigest() != ORIGINAL_SHA256:
        raise ValueError("C4 model differs from the pinned Original Q8_0 identity")
    handoff = require_handoff(ROOT)
    tag = "c4-engineering"
    environment = server_environment() | ENVIRONMENT
    with physical_gpu(mission_id="IJ-SLM-1.4", lease_owner="c4-engineering",
                      runtime_session=run_id) as lease:
        log = output / f"{tag}-server.log"
        counters = output / f"{tag}-gpu.jsonl"
        trace = output / f"{tag}-generation.jsonl"
        environment = environment | {"LLAMA_IJ07_TRACE_PATH": str(trace)}
        command = [str(engine / "llama-server.exe"), "-m", str(model), "--host", "127.0.0.1",
                   "--port", str(port), "--alias", alias, "--log-file", str(log), *FLAGS]
        with job_process(command, cwd=engine, env=environment,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
            for _ in range(90):
                if server.poll() is not None:
                    raise OSError(f"llama-server exited with code {server.returncode}")
                if log.is_file() and "listening on" in log.read_text(encoding="utf-8", errors="replace"):
                    break
                time.sleep(1)
            else:
                raise OSError("llama-server did not report readiness")
            launch = {"backend": "vulkan", "gpu": DEVICES["vulkan"], "engine_build": ENGINE_BUILD,
                      "pid": server.pid, "args": command, "owns_port": True,
                      "counter_file": counters.name, "trace_file": trace.name,
                      "boot": boot_evidence(output, tag), "status": "PASS"}
            if not launch["boot"]["offloaded_layers"]:
                raise OSError("launch boot evidence lacks the offload line")
            if not launch["boot"]["vulkan_device_log"]:
                raise OSError("launch boot evidence lacks Vulkan device log lines")
            client = CaptureClient(port, trace, max_nonstream_calls=240)
            yield client, launch | {"gpu_lease": lease}
            if any(lease[key] != handoff["lease"][key] for key in ("host_sha256", "gpu_physical_sha256")):
                raise ValueError("C4 GPU lease differs from the approved handoff")


def execute(args):
    """Physical entry point. Refuses without a released, verifying S1 scope."""
    if not Path(args.release).is_file():
        raise AuthorizationDenied("authorization input is unavailable: release")
    from .portable import portable

    ensure_roster()
    assets = Path(args.assets).resolve(strict=True)
    output = Path(args.output).resolve()
    if output.exists():
        raise ValueError("C4 engineering runs require a new output directory")
    gate = Gate(Path(args.release), ROSTER_OUT, Path(args.runtime_manifest),
                Path(args.weights_manifest), Path(args.ledger), Path(args.revocation))
    if gate.scope != SCOPE:
        raise ValueError(f"release scope {gate.scope} is not the C4 engineering scope")
    if set(gate.profiles) != {"C4"}:
        raise ValueError("the C4 engineering scope admits only the C4 profile")
    from google.antigravity import bin as sdk_bin
    from importlib.metadata import version
    if version("google-antigravity") != "0.1.24":
        raise ValueError("Antigravity SDK version differs from the pinned version")
    harness = Path(sdk_bin.__file__).with_name("localharness.exe")
    registry = json.loads((ROOT / "atlas/slm/v1.0/model_registry.json").read_bytes())["models"]["B"]
    model = (assets / registry["local_asset"]).resolve(strict=True)
    engine = Path(args.engine).resolve(strict=True)
    alias = "ijslm-c4-original"
    run_id = "ijslm14-c4-" + uuid4().hex
    output.mkdir(parents=True, exist_ok=False)
    worlds = {case_id: reconstruct_task(case_id) for case_id in TASKS}

    def trial_fn(case_id, episode_id, meter, target):
        public, world, _ = worlds[case_id]
        started = time.perf_counter()
        from .tc_execution import execute_trial
        result = execute_trial(client, alias, public, world, episode_id, "sdk_first", target,
                               harness, FIRST_SEED, meter=meter)
        result["wall_seconds"] = time.perf_counter() - started
        result["status"] = "failed" if result.get("failure") else "completed"
        write_evidence(target / "trial.json", result)
        return result

    with candidate_server(engine, model, alias, output, args.port, run_id) as (client, launch):
        write_evidence(output / "launch.json", launch)
        stop = threading.Event()
        health = HealthSampler(launch["pid"], stop)
        health.start()
        try:
            report = campaign(gate, list(TASKS), trial_fn,
                              lambda reference: probe(client, reference), health, output)
        finally:
            stop.set()
            health.join(timeout=SAMPLE_SECONDS * 2)
    report["launch"] = launch
    report["gpu_execution"] = "PASS" if verify_gpu({"gpu_launch": output / "launch.json",
                                                    "gpu_counters": output / launch["counter_file"]},
                                                   "vulkan") else "FAIL"
    write_evidence(output / "report.json", report)
    portable_dir = output / "portable"
    portable_dir.mkdir()
    safe = portable(report) | {"private_report_sha256": digest(output / "report.json")}
    write_evidence(portable_dir / "report.json", safe)
    return report


TASK_LANGUAGE = {}


def _language_index():
    roster = build_roster()
    for task in roster["tasks"]:
        TASK_LANGUAGE[task["public"]["case_id"]] = task["public"]["language"]


_language_index()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("roster", "execute"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--release", type=Path)
    parser.add_argument("--runtime-manifest", type=Path)
    parser.add_argument("--weights-manifest", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--revocation", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    if args.command == "roster":
        print(f"PASS 4 C4 engineering tasks, roster sha256 {ensure_roster()}")
        return 0
    execute(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
