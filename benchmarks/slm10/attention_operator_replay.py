"""Run the frozen layer-2 isolated operator controls under the Radeon lease."""

import argparse
from array import array
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from benchmarks.root_cause.gpu_lease import physical_gpu
from .runtime_closure import ROOT, digest, git_head

EVIDENCE = ROOT / "evidence/IJSLM/13"


def read(path):
    return json.loads(path.read_bytes())


def floats(path):
    result = array("f")
    result.frombytes(path.read_bytes())
    if sys.byteorder != "little":
        result.byteswap()
    if not result or not all(map(math.isfinite, result)):
        raise ValueError("Unexpected non-finite or empty attention output")
    return result


def max_delta(left, right):
    return max(abs(a - b) for a, b in zip(floats(left), floats(right), strict=True))


def fnv64(path):
    result = 14695981039346656037
    for value in path.read_bytes():
        result = ((result ^ value) * 1099511628211) & ((1 << 64) - 1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--captured", type=Path, required=True)
    parser.add_argument("--replay-inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--control", choices=("scalar", "profile", "non-fused", "kv-role"))
    args = parser.parse_args()
    head = git_head()
    followup = args.control in ("non-fused", "kv-role")
    roster = EVIDENCE / ("operator-followup-roster.json" if followup else "operator-scalar-roster.json")
    committed = (Path(__file__).resolve(), roster, EVIDENCE / "attention-input-results.json",
                 ROOT / "portability/w7900/ijslm13/attention_replay.cpp",
                 ROOT / "portability/w7900/ijslm13/prepare_pairs.py")
    for path in committed:
        if path.read_bytes() != subprocess.check_output(
                ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT):
            raise ValueError("Commit the exact operator controls and input receipt first")
    spec = read(roster)
    controls = spec["followups"][args.control] if followup else spec[f"{args.control}_controls"] if args.control else {}
    variant_environment = spec["scalar_controls"]["environment"] | spec["profile_controls"]["environment"]
    if any(key in os.environ for key in variant_environment):
        raise ValueError("Unset inherited scalar control or profiling settings")
    run_backends = controls.get("backends", spec["backends"])
    treatments = controls.get("treatments", spec["treatments"])
    environment = os.environ | controls.get("environment", {})
    identity = read(EVIDENCE / "attention-input-results.json")
    baselines = identity["report"]["arms"]["Original"]["observed"]
    engine = args.engine.resolve(strict=True)
    exe = engine / "ijslm13-attention-replay.exe"
    if (digest(exe) != controls.get("executable_sha256", identity["operator_executable_sha256"])
            or {p.name: digest(p) for p in engine.glob("*.dll")} != identity["operator_runtime_modules_sha256"]):
        raise ValueError("Isolated operator binary identity differs")
    target = args.output.resolve()
    inputs = args.replay_inputs.resolve()
    captured = args.captured.resolve(strict=True)
    zeroed = inputs / "masked-kv-zeroed.bin"
    mask = identity["mask_analysis"]
    if digest(captured) != mask["captured_payload_sha256"] or digest(zeroed) != mask["zeroed_payload_sha256"]:
        raise ValueError("Isolated operator input identity differs")
    payloads = {treatment: inputs / f"{treatment}.bin" if treatment.startswith("masked-") else captured
                for treatment in treatments}
    for label, expected in controls.get("payloads", {}).items():
        if digest(payloads[label]) != expected:
            raise ValueError("K/V intervention payload differs")
    target.mkdir(parents=True, exist_ok=False)
    run_id = "ijslm-13-op-" + uuid4().hex
    result = {"run_id": run_id, "git_sha": head, "roster_sha256": digest(roster),
              "executable_sha256": digest(exe), "input_receipt_sha256": digest(EVIDENCE / "attention-input-results.json"),
              "module_sha256": identity["operator_runtime_modules_sha256"], "backends": {}, "comparisons": {},
              "runtime_environment": controls.get("environment", {}), "control": args.control}

    with physical_gpu(mission_id="IJ-SLM-1.3", runtime_session=run_id, lease_owner="isolated-attention") as lease:
        prior = identity["report"]["arms"]["Original"]["launch"]["lease"]
        if any(lease[k] != prior[k] for k in ("host_sha256", "gpu_physical_sha256")):
            raise ValueError("The operator test requires the admitted host and device")
        result["lease"] = lease
        for backend in run_backends:
            measurements = {}
            for treatment, payload in payloads.items():
                for mode, cell in zip(spec["capture_mode_order"], baselines, strict=True):
                    stem = target / f"{backend}-{treatment}-{mode}"
                    repetitions = spec["repeats_per_isolated_process"]
                    with stem.with_suffix(".log").open("wb") as log:
                        command = [str(exe), str(engine), backend, str(inputs / f"{mode}.txt"),
                                   str(payload), str(repetitions), str(stem)]
                        if args.control == "non-fused":
                            command.append("non-fused")
                        subprocess.run(command, cwd=engine, env=environment, stdout=log,
                                       stderr=subprocess.STDOUT, check=True, timeout=40)
                    paths = [Path(f"{stem}-{i}.f32") for i in range(repetitions)]
                    hashes = [digest(p) for p in paths]
                    graph = cell["graph_output"][0]
                    expected_size = math.prod(graph["shape"]) * 4
                    if any(p.stat().st_size != expected_size for p in paths):
                        raise ValueError("Replay output shape differs from the source observer")
                    measurements[f"{treatment}-{mode}"] = {
                        "output_sha256": hashes, "reused_process_bitwise": all(h == hashes[0] for h in hashes),
                        "isolated_output_matches_graph_fnv64": fnv64(paths[0]) == graph["fnv1a64"],
                        "log_sha256": digest(stem.with_suffix(".log")),
                        "vulkan_device_receipt": next((line for line in stem.with_suffix(".log").read_text(
                            encoding="utf8", errors="replace").splitlines() if line.startswith("ggml_vulkan: 0 = ")), None),
                    }
            result["backends"][backend] = measurements
            result["comparisons"][backend] = {
                treatment: {
                    mode: max_delta(*(target / f"{backend}-{treatment}-{mode}-{cell}-0.f32" for cell in ("initial", "repeat")))
                    for mode in ("short", "warm")
                } for treatment in treatments
            }
    (target / "receipt.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(run_id, result["comparisons"])


if __name__ == "__main__":
    main()
