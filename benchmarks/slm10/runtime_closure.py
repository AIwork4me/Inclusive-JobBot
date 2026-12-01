"""Run preregistered synthetic IJ-SLM-1.2 probes on the pinned Radeon host."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import time
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request
from uuid import uuid4

from audit import write_evidence
from business_tools import encode_state
from benchmarks.competitive_slm.tc_v2_candidate import server_environment
from benchmarks.root_cause.generation_capture import CaptureClient
from benchmarks.root_cause.gpu_lease import physical_gpu, windows_query
from benchmarks.root_cause.windows_job import job_process
from evaluation.aeve.gpu_handoff import require_handoff
from evaluation.aeve.runtime import ROOT, fingerprint
from scripts.tools.verify_ij06_evidence import verify_gpu

from . import ha11_cache as cache, lfm3_ha_admission as ha
from .admission import git_head
from .ha11_compatibility_admission import cases as development_cases
from .ha11_preflight import CORRECTED, DIRECT, FLAGS as SDK_FLAGS, FixedChatClient, checked_runtime, trial
from .tc_capability_replay import assess
from .tc_v3 import FIRST_SEED, HERE as TC_DATA, verify_freeze
from .sdk_adapter_development import require_idle_controller
from .ha11_shortconv import compare_states, snapshot


PATCH = ROOT / "patches/lfm3-ha-1.1/llama-b12359-reject-unknown-lora-id.patch"
PATCH_SHA = "48b3e6bf7e96b0943230fd28c6dd63d2210074f25b7ad1fcce8dbf5e2e6e3361"
STRICT_PATCH = PATCH.with_name("llama-b12359-validate-lora-request.patch")
SHORTCONV_MODES = {
    "reference": {},
    "no-graph-reuse": {"LLAMA_GRAPH_REUSE_DISABLE": "1"},
    "no-vulkan-fusion": {"GGML_VK_DISABLE_FUSION": "1"},
    "no-vulkan-optimizer": {"GGML_VK_DISABLE_GRAPH_OPTIMIZE": "1"},
    "no-vulkan-async": {"GGML_VK_DISABLE_ASYNC": "1"},
    "no-vulkan-coopmat": {"GGML_VK_DISABLE_COOPMAT": "1"},
    "no-flash-attention": {},
}
TRACE_PATCH = PATCH.with_name("llama-b12359-observe-shortconv-graph.patch")
ATTENTION_PATCH = PATCH.with_name("llama-b12359-observe-flash-attention.patch")
TENSOR_TRACE = "IJSLM_SHORTCONV_TENSOR_TRACE"
PILOT_TRACKS = ("direct_first", "sdk_first", "sdk_streaming")
LAYOUT = {"state_layers": [0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23],
          "block_count": 24, "width": 12288}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def get(client, route):
    with client.opener.open(client.base_url + route, timeout=15) as response:
        return json.load(response)


def adapter_spec(registry, weight):
    if weight == "Original":
        return None
    spec, = (value for name, value in registry["adapters"][weight]["artifacts"].items()
             if name.endswith(".gguf"))
    return spec


def route_matrix(client, *, strict_extensions):
    native = {"prompt": "Return OK.", "n_predict": 1, "seed": 7107, "temperature": 0,
              "cache_prompt": False}
    chat = {"model": ha.ALIAS, "messages": [{"role": "user", "content": "Return OK."}],
            "max_completion_tokens": 1, "seed": 7107, "temperature": 0, "cache_prompt": False}
    baseline = get(client, "/lora-adapters")
    baseline_digest = fingerprint(baseline)
    controls = {}

    def post(name, route, payload, expected):
        request = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        started = time.perf_counter()
        try:
            reply = client.opener.open(Request(client.base_url + route, request,
                                               {"Content-Type": "application/json"}), timeout=30)
        except HTTPError as error:
            reply = error
        with reply:
            status, response = reply.status, reply.read()
        row = {"route": route, "request_utf8": request.decode(), "http_status": status,
               "response_utf8": response.decode(), "expected_http_status": expected,
               "request_sha256": sha256(request).hexdigest(),
               "response_sha256": sha256(response).hexdigest(),
               "wall_seconds": time.perf_counter() - started, "status": ha.verdict(status == expected)}
        return name, row

    def send(name, route, payload, expected):
        key, row = post(name, route, payload, expected)
        controls[key] = row

    def unchanged(name, expected):
        current = get(client, "/lora-adapters")
        controls[name] = {"status": ha.verdict(current == expected),
                          "registry_sha256": fingerprint(current),
                          "observed_scales": [row["scale"] for row in current]}

    # The odd known value makes partial application visible independently of generation.
    known = [{"id": 0, "scale": 1.0}]
    zero = [{"id": 0, "scale": 0.0}]
    for name, selection in (
        ("negative", [{"id": -1, "scale": 1.0}]),
        ("out_of_range", [{"id": 99, "scale": 1.0}]),
        ("upper_boundary", [{"id": 1, "scale": 1.0}]),
        ("mixed_known_and_unknown", [{"id": 0, "scale": 0.5}, {"id": 99, "scale": 1.0}]),
    ):
        send("completion_" + name, "/completion", native | {"lora": selection}, 400)
        send("chat_" + name, "/v1/chat/completions", chat | {"lora": selection}, 400)
        send("global_" + name, "/lora-adapters", selection, 400)
        unchanged("global_unchanged_" + name, baseline)
        if get(client, "/lora-adapters") != baseline:
            send("diagnostic_restore_" + name, "/lora-adapters", known, 200)

    send("known_completion", "/completion", native | {"lora": known}, 200)
    send("known_chat", "/v1/chat/completions", chat | {"lora": known}, 200)
    send("known_global_zero", "/lora-adapters", zero, 200)
    unchanged("global_applied_zero", [baseline[0] | {"scale": 0.0}])
    send("known_global_restore", "/lora-adapters", known, 200)
    unchanged("restored_default", baseline)

    send("omitted", "/completion", native, 200)
    send("empty", "/completion", native | {"lora": []}, 200)
    for label, selection in (
        ("duplicate", [{"id": 0, "scale": 1.0}, {"id": 0, "scale": 0.0}]),
        ("invalid_scale", [{"id": 0, "scale": "invalid"}]),
        ("non_finite_scale", [{"id": 0, "scale": float("inf")}]),
        ("unsupported_shape", {"id": 0, "scale": 1.0}),
    ):
        send(label, "/completion", native | {"lora": selection}, 400)
        if strict_extensions:
            send(label + "_chat", "/v1/chat/completions", chat | {"lora": selection}, 400)
            send(label + "_global", "/lora-adapters", selection, 400)
        unchanged(label + "_global_unchanged", baseline)
        if get(client, "/lora-adapters") != baseline:
            send("diagnostic_restore_" + label, "/lora-adapters", known, 200)

    before = cache.sample(client, ha.PROMPTS[0], False, scale=1.0)
    invalid = {"lora": [{"id": 99, "scale": 1.0}]}
    with ThreadPoolExecutor(max_workers=2) as executor:
        jobs = [executor.submit(post, name, "/completion", native | override, expected)
                for name, override, expected in (
                    ("interleaved_invalid", invalid, 400), ("interleaved_valid", {"lora": known}, 200))]
        controls.update(job.result() for job in jobs)
    for index in range(3):
        send(f"repeated_invalid_{index}", "/completion", native | invalid, 400)
    after = cache.sample(client, ha.PROMPTS[0], False, scale=1.0)
    unchanged("post_rejection_global_unchanged", baseline)
    return {"registry_initial_sha256": baseline_digest, "controls": controls,
            "post_rejection": {"before": before, "after": after,
                               "numerical_equivalence": ha.verdict(cache.same_numerics(before, after)),
                               "token_equivalence": ha.verdict(before["tokens"] == after["tokens"])}}


def shortconv(client, folder, fresh_mode, tensor_trace=None, *, short_only=False):
    modes = {}
    for mode, (cached, prompts) in cache.PROMPTS.items():
        if (fresh_mode and mode != fresh_mode) or (short_only and cached):
            continue
        prompt = prompts[0]
        records, states, probes = {}, {}, {}
        steps = (("initial", prompt, cached),) if fresh_mode else (
            ("initial", prompt, cached), ("repeat", prompt, cached),
            ("erase", prompt, cached), ("unrelated", cache.DISTRACTOR, cached),
            ("after_unrelated", prompt, cached), ("erase_request_cache_off", prompt, False),
        )
        for label, text, request_cache in steps:
            if label.startswith("erase") or (label == "initial" and not fresh_mode):
                status, _, raw = client.post("/slots/0?action=erase", {})
                if status != 200:
                    raise ValueError("native slot erase failed")
                records[label + "_erase_receipt"] = json.loads(raw)
            start = tensor_trace.stat().st_size if tensor_trace else None
            probe = cache.sample(client, text, request_cache)
            if tensor_trace:
                with tensor_trace.open("rb") as handle:
                    handle.seek(start)
                    encoded = handle.read()
                tensors = [json.loads(line) for line in encoded.splitlines()]
                if not tensors:
                    raise ValueError("instrumented request did not yield graph observations")
                probe["graph_observations"] = tensors
                probe["graph_sha256"] = sha256(encoded).hexdigest()
            probes[label] = probe
            states[label], records[label] = snapshot(
                client, folder, mode + "-" + label, probe, LAYOUT)
            if label == "initial":
                states["save_again"], records["save_again"] = snapshot(
                    client, folder, mode + "-save-again", probe, LAYOUT)
        contrasts = {label: compare_states(states["initial"], value)
                     | {"same_saved_tokens": records["initial"]["token_sha256"] == records[label]["token_sha256"]}
                     for label, value in states.items() if label != "initial"}
        modes[mode] = {"states": records, "probes": probes, "contrasts": contrasts}
    return modes


def repeat_roster():
    verify_freeze()
    cases = [json.loads(line) for line in (TC_DATA / "development-public.jsonl").read_bytes().splitlines()]
    unique = {}
    for case in sorted(cases, key=lambda row: row["case_id"]):
        unique.setdefault(case["prompt"], case["case_id"])
    if len(unique) != 30:
        raise ValueError("expected 30 distinct frozen development prompts")
    return {ident: prompt for prompt, ident in unique.items()}


def repeat_panel(client, roster):
    rows = []
    for ident, prompt in roster.items():
        status, _, _ = client.post("/slots/0?action=erase", {})
        if status != 200:
            raise ValueError("pre-task sequence erase failed")
        probes = [cache.sample(client, prompt, False) for _ in range(5)]
        initial = probes[0]
        rows.append({"case_id": ident, "initial": initial, "repeats": [
            {"tokens": result["tokens"], "timings": result["timings"],
             "score_sha256": fingerprint(result["logprobs"]),
             "numerical_equivalence": ha.verdict(cache.same_numerics(initial, result)),
             "exact_token_equivalence": ha.verdict(initial["tokens"] == result["tokens"])}
            for result in probes[1:]
        ]})
    return rows


def agent_pilot(port, folder, run_id, harness, cohort, trace):
    client = FixedChatClient(port, trace, max_nonstream_calls=12)
    rows = []
    for case_id, (public, world, oracle) in cohort.items():
        for track in PILOT_TRACKS:
            ident = fingerprint([run_id, case_id, track])
            result = trial(client, public, world, DIRECT if track == "direct_first" else CORRECTED,
                           ident, folder / ident, harness, seed=FIRST_SEED, track=track)
            raw = folder / (ident + ".json")
            write_evidence(raw, result)
            rows.append({
                "case_id": case_id, "family": public["family"], "track": track,
                "trial_id": ident, "seed": FIRST_SEED, "capture_sha256": digest(raw),
                "failure_type": (result.get("failure") or {}).get("type"),
                "provider_requests": len(result["wire"]),
                "callback_statuses": [row["status"] for row in result.get("callbacks", ())],
                "ordered_actions_sha256": sha256(encode_state([
                    [call["tool"], call["arguments"], call["decision"]] for call in result["calls"]
                ]).encode()).hexdigest(),
                "terminal_answer_sha256": fingerprint(result.get("answer")),
                "assessment": assess(result, oracle, "BLOCKED"),
            })
    return rows


def host():
    return json.loads(windows_query(
        "$ErrorActionPreference='Stop'; "
        "$gpu=Get-CimInstance Win32_VideoController | Where-Object Name -Like '*8060S*'; "
        "$cpu=Get-CimInstance Win32_Processor; $pc=Get-CimInstance Win32_ComputerSystem; "
        "@{gpu=$gpu.Name; driver=$gpu.DriverVersion; processor=$cpu.Name.Trim(); "
        "installed_memory_bytes=$pc.TotalPhysicalMemory} | ConvertTo-Json -Compress"
    ))


def boot_details(folder, launch, pin):
    boot = (folder / "server.log").read_text(encoding="utf-8", errors="replace")
    lines = [line.strip() for line in boot.splitlines()
             if ("ggml_vulkan:" in line and "AMD Radeon" in line)
             or re.search(r"Vulkan0\s+: AMD Radeon.*\d+ MiB free\)", line)
             or re.search(r"Vulkan0\s+(?:model|compute|KV|LoRA) buffer size", line)]
    counters = [json.loads(line) for line in (folder / "gpu.jsonl").read_bytes().splitlines()]
    rows = [row for row in counters if row.get("instance", "").startswith(f'pid_{launch["pid"]}_')]
    return {"vulkan_device_log": lines, "gpu_samples": len(rows),
            "peak_gpu_commitment_bytes": max((row.get("committed_bytes", 0) for row in rows), default=0),
            "server_log_sha256": digest(folder / "server.log"), "counters_sha256": digest(folder / "gpu.jsonl"),
            "binary_sha256": pin["binary_sha256"]}


def run(args, diagnostic=None):
    head = git_head()
    order = ROOT / "docs/IJSLM_RUNTIME_CLOSURE_MISSION_ORDER.md"
    for source in (Path(__file__).resolve(), order):
        frozen = subprocess.check_output(["git", "show", f"{head}:{source.relative_to(ROOT).as_posix()}"],
                                         cwd=ROOT)
        if source.read_bytes() != frozen:
            raise ValueError("commit the runner and mission order before executing this roster")
    assets = args.assets.resolve(strict=True)
    registry, pin, model, binary, harness = checked_runtime(assets)
    handoff = require_handoff(ROOT)
    joint_pin = pin
    runtime_name = "R0"
    runtime_overrides = SHORTCONV_MODES[args.shortconv_intervention]
    all_controls = set().union(*(set(value) for value in SHORTCONV_MODES.values()))
    if (all_controls | {TENSOR_TRACE}) & os.environ.keys():
        raise ValueError("unset inherited ShortConv interventions before choosing an explicit arm")
    input_patch = diagnostic.get("attention_input_patch") if diagnostic else None
    input_env = "IJSLM13_CAPTURE_ATTENTION_INPUTS"
    if input_env in os.environ:
        raise ValueError("Unset the inherited attention input observer before dispatch")
    instrumented = False
    if args.r1_manifest:
        candidate = read(args.r1_manifest)
        engine = args.r1_engine.resolve(strict=True)
        files = {p.name: digest(p) for p in engine.iterdir() if p.suffix in {".exe", ".dll"}}
        expected_changes = {name for name, sha in pin["binary_sha256"].items() if files.get(name) != sha}
        if (files != candidate["binary_sha256"] or files.keys() != pin["binary_sha256"].keys()
                or expected_changes != {"llama-server-impl.dll"} or digest(PATCH) != PATCH_SHA
                or candidate.get("patch_sha256") != PATCH_SHA):
            raise ValueError("R1 must bind the exact patch and differ only in the server-implementation DLL")
        strict = candidate.get("strict_parser_patch_sha256")
        if strict and digest(STRICT_PATCH) != strict:
            raise ValueError("strict parser patch digest differs from the candidate manifest")
        trace_patch = candidate.get("tensor_observer_patch_sha256")
        if trace_patch and (args.mode != "shortconv" or not strict or digest(TRACE_PATCH) != trace_patch):
            raise ValueError("tensor observer requires the exact ShortConv diagnostic patch")
        attention_patch = candidate.get("attention_observer_patch_sha256")
        if attention_patch and (not trace_patch or digest(ATTENTION_PATCH) != attention_patch):
            raise ValueError("attention observer patch digest differs")
        if input_patch != candidate.get("attention_input_patch_sha256") or (input_patch and not attention_patch):
            raise ValueError("Attention input observer requires its exact patch and prior observer")
        instrumented = bool(trace_patch)
        runtime_name = "R1-strict-trace" if instrumented else ("R1-strict" if strict else "R1")
        binary, joint_pin = engine / "llama-server.exe", pin | {"binary_sha256": files}
    if input_patch and not instrumented:
        raise ValueError("Attention input capture requires an instrumented binary")
    cohort = development_cases() if args.mode == "agent-pilot" else None
    roster = repeat_roster() if args.mode == "repeat-panel" and diagnostic is None else None
    run_id = ("ijslm-13-" if diagnostic else "ijslm-12-") + uuid4().hex
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"run_id": run_id, "git_sha": head, "runner_sha256": digest(Path(__file__)),
              "order_sha256": digest(order),
              "runtime": runtime_name, "host": host(),
              "shortconv_intervention": args.shortconv_intervention, "runtime_env": runtime_overrides,
              "flash_attention": "off" if args.flash_off or args.shortconv_intervention == "no-flash-attention" else "auto",
              "engine": joint_pin, "base": registry["base"]["asset"], "core_trial_attribution": 0,
              "dataset_sha256": fingerprint({"mode": args.mode, "seed": ha.SEED, "prompts": cache.PROMPTS}),
              "arms": {}}
    if cohort:
        report["dataset_sha256"] = fingerprint([cohort, PILOT_TRACKS, FIRST_SEED])
    if roster:
        report["dataset_sha256"] = fingerprint([list(roster.items()), ha.SEED, 5])
    if report["host"]["driver"] != joint_pin["driver"]:
        raise ValueError("Radeon driver differs from the frozen runtime")
    if diagnostic:
        report.update({key: diagnostic[key] for key in ("capture_runner_sha256", "mission_order_sha256")})
        report["dataset_sha256"] = diagnostic["roster_sha256"]
        if input_patch:
            report["attention_input_patch_sha256"] = input_patch
    if args.mode == "cpu-shortconv":
        cpu_reference(args, binary, model, handoff, report, diagnostic)
        return
    weights = {"routing": ["HA-O"], "shortconv": ["Original", "fresh-short", "fresh-warm"],
               "positive": list(cache.WEIGHTS), "agent-pilot": list(cache.WEIGHTS),
               "repeat-panel": list(cache.WEIGHTS)}[args.mode]
    if diagnostic:
        weights = diagnostic["weights"]
    elif args.shortconv_intervention != "reference":
        weights = ["Original"]
    for name in weights:
        spec = adapter_spec(registry, "Original" if name.startswith("fresh-") else name)
        lora = ha.pinned_file(assets, spec) if spec else None
        folder = args.output / name
        folder.mkdir()
        flags = (*ha.FLAGS, "--slots", "--slot-save-path", str(folder))
        native_trace = folder / "native.jsonl" if cohort else None
        tensor_trace = folder / "shortconv-tensor.jsonl" if instrumented else None
        child_env = runtime_overrides
        if tensor_trace:
            tensor_trace.touch()
            child_env = runtime_overrides | {TENSOR_TRACE: str(tensor_trace.resolve())}
            if input_patch:
                child_env[input_env] = "1"
        if cohort:
            flags = SDK_FLAGS
        if diagnostic or report["flash_attention"] == "off":
            flags += ("--flash-attn", report["flash_attention"])
        with (patch.dict(os.environ, child_env),
              ha.server(binary, model, lora, args.port, folder, joint_pin, run_id + "-" + name,
                        handoff, launch_flags=flags, trace_path=native_trace,
                        sampler_seconds=600 if cohort or roster else 90) as (client, launch)):
            modules = get_loaded_modules(launch["pid"], binary.parent, joint_pin["binary_sha256"])
            if diagnostic:
                observed = diagnostic["capture"](client, folder, tensor_trace)
            elif args.mode == "routing":
                observed = route_matrix(client, strict_extensions=args.extended_routing)
            elif args.mode == "shortconv":
                fresh_mode = dict(zip(("fresh-short", "fresh-warm"), cache.PROMPTS)).get(name)
                observed = shortconv(client, folder, fresh_mode, tensor_trace)
            elif roster:
                observed = repeat_panel(client, roster)
            elif cohort:
                observed = agent_pilot(args.port, folder, run_id + "-" + name, harness, cohort, native_trace)
            else:
                observed = {"scale_zero" if lora else "original": ha.panel(client, 0.0 if lora else None)}
                if lora:
                    observed["scale_one"] = ha.panel(client, 1.0)
            # Sampling runs independently of the probes. Sustained post-measurement
            # work provides process-level GPU counters even for very short prompts.
            until = time.monotonic() + 3.0
            proof_count = 0
            while time.monotonic() < until and (not diagnostic or proof_count < diagnostic["proof_limit"]):
                proof_count += 1
                proof = cache.sample(client, cache.PROMPTS["warm_long_prefix"][1][0], False)
                if proof["http_status"] != 200:
                    raise ValueError("post-measurement Vulkan proof request failed")
        launch_path = folder / "launch.json"
        write_evidence(launch_path, launch)
        physical = verify_gpu({"gpu_launch": launch_path, "gpu_counters": folder / "gpu.jsonl"}, "vulkan")
        report["arms"][name] = {"adapter_sha256": spec["sha256"] if spec else None,
                                "launch": launch, "loaded_runtime_module_sha256": modules,
                                "physical_gpu": ha.verdict(physical),
                                "flags": [value for value in flags if value != str(folder)],
                                "telemetry": boot_details(folder, launch, joint_pin), "observed": observed}
        if diagnostic:
            report["arms"][name]["telemetry_probe_count"] = proof_count
        write_evidence(args.output / "report.json", report)
        print(name, ha.verdict(physical), flush=True)


def cpu_reference(args, binary, model, handoff, report, diagnostic=None):
    require_idle_controller()
    if ha.owner_capture_active():
        raise BlockingIOError("the owner capture or another controller is active")
    flags = list(ha.FLAGS)
    flags[flags.index("--device") + 1] = "none"
    flags[flags.index("--n-gpu-layers") + 1] = "0"
    if diagnostic:
        flags += ["--flash-attn", "off"]
    log = args.output / "server.log"
    command = [str(binary), "-m", str(model), "--host", "127.0.0.1", "--port", str(args.port),
               "--alias", ha.ALIAS, "--log-file", str(log), *flags, "--slots",
               "--slot-save-path", str(args.output.resolve())]
    with physical_gpu(mission_id="IJ-SLM-1.3" if diagnostic else "IJ-SLM-1.2", runtime_session=report["run_id"],
                      lease_owner="cpu-reference-reservation") as lease:
        if any(lease[key] != handoff["lease"][key] for key in ("host_sha256", "gpu_physical_sha256")):
            raise ValueError("CPU reference host differs from the frozen handoff")
        with job_process(command, cwd=binary.parent, env=server_environment(),
                         creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL) as process:
            client = CaptureClient(args.port)
            for _ in range(90):
                if process.poll() is not None:
                    raise RuntimeError("CPU reference exited before readiness")
                try:
                    props = get(client, "/props")
                    break
                except (URLError, TimeoutError):
                    time.sleep(1)
            else:
                raise TimeoutError("CPU reference did not become ready")
            socket_owner = windows_query(f"(Get-NetTCPConnection -LocalPort {args.port} -State Listen).OwningProcess")
            boot = log.read_text(encoding="utf-8", errors="replace")
            offload = re.findall(r"offloaded (\d+)/(\d+) layers to GPU", boot)
            if (socket_owner != str(process.pid) or props["model_alias"] != ha.ALIAS
                    or props["build_info"] != report["engine"]["engine_build"]
                    or Path(props["model_path"]).resolve() != model
                    or not offload or int(offload[-1][0]) != 0):
                raise ValueError("CPU reference did not prove listener identity and zero offload")
            observed = diagnostic["capture"](client, args.output, None) if diagnostic else shortconv(client, args.output, None, short_only=True)
        report["arms"]["Original"] = {"backend": "CPU", "physical_gpu": "NOT_RUN",
                                     "layers_offloaded": 0, "lease": lease, "pid": process.pid,
                                     "server_log_sha256": digest(log), "observed": observed}
        write_evidence(args.output / "report.json", report)
    print("Original CPU reference recorded", flush=True)


def get_loaded_modules(pid, engine, expected):
    script = (
        "$ErrorActionPreference='Stop'; "
        f"@((Get-Process -Id {pid}).Modules | ForEach-Object FileName) | "
        "ForEach-Object -Begin {$files=@()} -Process {$files+=$_} -End {"
        "ConvertTo-Json -InputObject $files -Compress}"
    )
    paths = [Path(path) for path in json.loads(windows_query(script))]
    observed = {path.name: digest(path) for path in paths if path.name in expected}
    if observed != expected or any(path.parent.resolve() != engine.resolve() for path in paths
                                   if path.name in expected):
        raise ValueError("loaded module identities differ from the engine pin")
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("routing", "shortconv", "positive", "agent-pilot", "cpu-shortconv", "repeat-panel"))
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18761)
    parser.add_argument("--r1-engine", type=Path)
    parser.add_argument("--r1-manifest", type=Path)
    parser.add_argument("--extended-routing", action="store_true")
    parser.add_argument("--shortconv-intervention", choices=SHORTCONV_MODES, default="reference")
    parser.add_argument("--flash-off", action="store_true")
    args = parser.parse_args()
    if args.flash_off and args.mode in {"routing", "cpu-shortconv"}:
        parser.error("use the frozen attention policy for routing and CPU reference")
    if args.shortconv_intervention != "reference" and args.mode != "shortconv":
        parser.error("a ShortConv intervention requires shortconv mode")
    if args.mode == "cpu-shortconv" and args.r1_manifest:
        parser.error("CPU reference runs the original engine with zero offload")
    if args.extended_routing and args.mode != "routing":
        parser.error("extended routing controls require routing mode")
    if (args.r1_engine is None) != (args.r1_manifest is None):
        parser.error("R1 requires both engine directory and manifest")
    run(args)


if __name__ == "__main__":
    main()
