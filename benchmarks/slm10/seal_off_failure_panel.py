"""Verify and seal the eight targeted Off-panel launches."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from scripts.tools.verify_ij06_evidence import read_rows, verify_gpu
from .residual_scores import compare
from .runtime_closure import ROOT, digest, fingerprint, sha256

EVIDENCE = ROOT / "evidence/IJSLM/13"
HISTORY = EVIDENCE.parent / "RUNTIME_CLOSURE"
ROSTER = EVIDENCE / "off-failure-panel-roster.json"
OUTPUT = EVIDENCE / "off-expanded-results.json"


def load(path):
    return json.loads(path.read_bytes())


def seal(private):
    spec = load(ROSTER)
    atlas = load(EVIDENCE / "atlas-summary.json")
    if digest(EVIDENCE / "atlas-summary.json") != spec["historical_atlas_sha256"]:
        raise ValueError("Archived failure roster differs")
    target = load(EVIDENCE / "off-target-results.json")["archive_array_backfill"]
    expanded = []
    output = {"schema_version": 1, "roster_sha256": digest(ROSTER), "profiles": {}}
    for profile in ("r0", "r1-strict"):
        private_run = private / profile
        path = private_run / "report.json"
        report = load(path)
        archived = load(HISTORY / f"{profile}-off-repeat-panel.json")
        if (report["dataset_sha256"] != digest(ROSTER) or report["core_trial_attribution"] != 0
                or list(report["arms"]) != list(spec["weights"]) or report["flash_attention"] != "off"
                or any(report[k] != archived[k] for k in ("engine", "base", "runtime"))):
            raise ValueError(f"Invalid source/physical provenance for {profile}")
        for key, source in (("capture_runner_sha256", "benchmarks/slm10/off_failure_panel.py"),
                            ("runner_sha256", "benchmarks/slm10/runtime_closure.py"),
                            ("mission_order_sha256", "docs/IJSLM_13_MISSION_ORDER.md")):
            blob = subprocess.check_output(["git", "show", f"{report['git_sha']}:{source}"], cwd=ROOT)
            if report[key] != sha256(blob).hexdigest():
                raise ValueError(f"Unbound source receipt for {profile}/{source}")
        for weight, arm in report["arms"].items():
            location = private_run / weight
            counters = location / "gpu.jsonl"
            proof_path = location / "launch.json"
            launch = arm["launch"]
            if (launch != load(proof_path) or not verify_gpu({"gpu_launch": proof_path, "gpu_counters": counters}, "vulkan")
                    or arm["physical_gpu"] != "PASS" or launch.get("layers_offloaded") != 25
                    or digest(counters) != arm["telemetry"]["counters_sha256"]
                    or arm["loaded_runtime_module_sha256"] != report["engine"]["binary_sha256"]):
                raise ValueError(f"Invalid GPU evidence for {profile}/{weight}")
            rows = [r for r in read_rows(counters) if r.get("instance", "").startswith(f'pid_{launch["pid"]}_')]
            arm["physical_proof"] = {
                "active_counter": next(x for x in rows if x["kind"] == "gpu_engine"
                                       and x["engtype"] in ("3D", "Compute") and 0 < x["utilization"] <= 100),
                "memory_counter": next(x for x in rows if x["kind"] == "gpu_process_memory"
                                       and x["committed_bytes"] > 0),
            }
            summary = Counter()
            observed = arm["observed"]
            historical = {row["case_id"]: row for row in archived["arms"][weight]["observed"]}
            for group, planned in zip(observed["groups"], spec["weights"][weight], strict=True):
                if ((group["witness"], group["historical_preceding"])
                        != (planned["witness"], planned["historical_preceding"]) or len(group["captures"]) != 6):
                    raise ValueError("Off witness roster drift")
                case_id = group["witness"]
                initial = group["captures"][1]["response"]
                old = historical[case_id]
                available = {}
                for cell in group["captures"][1:]:
                    if cell["case_id"] != case_id:
                        raise ValueError("Off capture prompt drift")
                    response = cell["response"]
                    available[fingerprint(response["logprobs"])] = cell
                summary["baseline_matches_archive"] += fingerprint(initial["logprobs"]) == fingerprint(old["initial"]["logprobs"])
                for repeat_index, pair in enumerate(old["repeats"], 1):
                    live = group["repeats"][repeat_index - 1]["comparison"]
                    summary["new_numeric_" + live["numerical_equivalence"]] += 1
                    summary["new_token_" + live["token_equivalence"]] += 1
                    match = available.get(pair["score_sha256"])
                    if match and match["response"]["tokens"] == pair["tokens"]:
                        expanded.append({
                            "profile": profile + "-off", "weight": weight, "case_id": case_id,
                            "repeat_index": repeat_index, "matching_capture_cell": match["cell"],
                            "repeat_score_sha256": pair["score_sha256"], "source_run_id": report["run_id"],
                            "analysis": compare(old["initial"], match["response"]),
                        })
                        summary["archive_matches"] += 1
            arm["comparison_summary"] = dict(summary)
        output["profiles"][profile] = {"raw_report_sha256": digest(path), "report": report}
    # Normalize the earlier human-readable weight names to the archived arm keys.
    keys = {"Original": "Original", "OpenCode": "HA-O", "Pi": "HA-P", "Hermes": "HA-H"}
    identity = lambda row: (row["profile"], keys.get(row["weight"], row["weight"]), row["case_id"], row["repeat_index"])
    joined = {identity(row): row for row in [*target, *expanded]}
    if len(joined) > 2 * len(atlas["off_failure_match"]):
        raise ValueError("Recovered array count exceeds frozen failure coverage")
    output["matched_failed_archive_arrays_in_expanded_run"] = len(expanded)
    output["unique_failed_archive_arrays_recovered"] = len(joined)
    output["archive_array_backfill"] = [joined[key] for key in sorted(joined)]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = seal(args.private)
    data = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Expanded Off replay bytes differ")
    else:
        OUTPUT.write_bytes(data)
    print(f"PASS 8 physical receipts and {result['unique_failed_archive_arrays_recovered']} recovered historical arrays")


if __name__ == "__main__":
    main()
