"""Seal the targeted Off-mode captures and bind recovered arrays to the archive."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts.tools.verify_ij06_evidence import read_rows, verify_gpu
from .residual_scores import compare
from .runtime_closure import ROOT, digest, fingerprint

OUTPUT = ROOT / "evidence/IJSLM/13"
ARCHIVE = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE"
ROSTER = OUTPUT / "off-target-roster.json"


def load(path):
    return json.loads(path.read_bytes())


def seal(private):
    spec = load(ROSTER)
    pin = load(ARCHIVE / "host-admission.json")
    result = {"schema_version": 1, "tolerance": spec["tolerance"], "profiles": {}, "archive_array_backfill": []}
    for profile, runtime in (("r0", "R0"), ("r1-strict", "R1-strict"), ("cpu", "R0")):
        folder = private / profile
        source = folder / "report.json"
        report = load(source)
        weights = ["Original"] if profile == "cpu" else spec["weights"]
        if (report["runtime"] != runtime or report["flash_attention"] != "off"
                or report["dataset_sha256"] != digest(ROSTER) or report["core_trial_attribution"] != 0
                or list(report["arms"]) != weights or report["host"]["driver"] != pin["driver"]):
            raise ValueError(f"Runtime receipt mismatch for {profile}")
        for receipt_key, path in (("runner_sha256", "benchmarks/slm10/runtime_closure.py"),
                                  ("capture_runner_sha256", "benchmarks/slm10/off_residual.py"),
                                  ("mission_order_sha256", "docs/IJSLM_13_MISSION_ORDER.md")):
            blob = subprocess.check_output(["git", "show", f"{report['git_sha']}:{path}"], cwd=ROOT)
            if report[receipt_key] != sha256(blob).hexdigest():
                raise ValueError(f"Committed source binding differs for {profile}/{path}")
        archive = load(ARCHIVE / f"{profile}-off-repeat-panel.json") if profile != "cpu" else None
        if archive and (report["engine"] != archive["engine"] or report["base"] != archive["base"]):
            raise ValueError(f"Physical binary or weight identity differs for {profile}")
        summaries = {}
        for weight, arm in report["arms"].items():
            observed = arm["observed"]
            if [x["cell"] for x in observed] != spec["sequence"]:
                raise ValueError(f"Physical roster differs for {profile}/{weight}")
            reference = {entry["case_id"]: entry["response"] for entry in
                         (observed[0], observed[-2], observed[-4])}
            summary = {"contrasts": {}, "unique_witness_score_sha256": sorted({
                fingerprint(x["response"]["logprobs"]) for x in observed if x["case_id"] == spec["witness"]
            })}
            for cell in observed:
                if cell["response"]["http_status"] != 200:
                    raise ValueError(f"Incomplete native response for {profile}/{weight}")
                summary["contrasts"][cell["cell"]] = compare(reference[cell["case_id"]], cell["response"])
            launch = arm.get("launch")
            lease = launch["lease"] if launch else arm["lease"]
            if any(lease[key] != pin[key] for key in ("host_sha256", "gpu_physical_sha256")):
                raise ValueError("Host-wide lease pin differs")
            if archive:
                capture = folder / weight
                log = capture / "server.log"
                counters = capture / "gpu.jsonl"
                launch_path = capture / "launch.json"
                if (arm["physical_gpu"] != "PASS" or launch != load(launch_path) or launch["layers_offloaded"] != 25
                        or arm["loaded_runtime_module_sha256"] != archive["engine"]["binary_sha256"]
                        or arm["adapter_sha256"] != archive["arms"][weight]["adapter_sha256"]
                        or not verify_gpu({"gpu_launch": launch_path, "gpu_counters": counters}, "vulkan")
                        or arm["telemetry"]["counters_sha256"] != digest(counters)
                        or arm["telemetry"]["server_log_sha256"] != digest(log)
                        or arm["telemetry_probe_count"] > spec["telemetry_probe_limit_per_gpu_process"]):
                    raise ValueError(f"Unverified physical observation for {profile}/{weight}")
                samples = [x for x in read_rows(counters) if x.get("instance", "").startswith(f'pid_{launch["pid"]}_')]
                summary["physical_proof"] = {
                    "activity": next(x for x in samples if x["kind"] == "gpu_engine"
                                     and x["engtype"] in ("3D", "Compute") and 0 < x["utilization"] <= 100),
                    "memory": next(x for x in samples if x["kind"] == "gpu_process_memory"
                                   and x["committed_bytes"] > 0),
                }
                historical = next(x for x in archive["arms"][weight]["observed"] if x["case_id"] == spec["witness"])
                captured = {fingerprint(x["response"]["logprobs"]): x for x in observed
                            if x["case_id"] == spec["witness"]}
                for idx, row in enumerate(historical["repeats"], 1):
                    value = captured.get(row["score_sha256"])
                    if value is not None:
                        result["archive_array_backfill"].append({
                            "profile": profile + "-off", "weight": weight, "case_id": spec["witness"],
                            "repeat_index": idx, "matching_capture_cell": value["cell"],
                            "repeat_score_sha256": row["score_sha256"], "source_run_id": report["run_id"],
                            "analysis": compare(historical["initial"], value["response"]),
                        })
            elif arm["physical_gpu"] != "NOT_RUN" or arm["layers_offloaded"] != 0:
                raise ValueError("CPU reference attributed to GPU")
            summaries[weight] = summary
        result["profiles"][profile] = {"report_sha256": digest(source), "arms": summaries, "report": report}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = seal(args.private)
    output = OUTPUT / "off-target-results.json"
    encoded = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    if args.check:
        if output.read_bytes() != encoded:
            raise ValueError("Sealed Off results do not replay")
    else:
        output.write_bytes(encoded)
    print(f"PASS 5 process receipts and {len(result['archive_array_backfill'])} hash-bound historical arrays")


if __name__ == "__main__":
    main()
