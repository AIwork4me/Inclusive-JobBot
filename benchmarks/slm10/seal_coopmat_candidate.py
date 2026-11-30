"""Verify and seal the process-local scalar candidate's physical regression."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from scripts.tools.verify_ij06_evidence import read_rows, verify_gpu
from .coopmat_candidate import EVIDENCE, SPEC, TARGET
from .runtime_closure import ROOT, digest, repeat_roster, sha256

OUTPUT = EVIDENCE / "coopmat-candidate-results.json"


def load(path):
    return json.loads(path.read_bytes())


def seal_server(private, stage, spec):
    folder = private / stage
    path = folder / "report.json"
    report = load(path)
    order = ["HA-O"] if stage == "routing" else spec["weights"]
    manifest = load(EVIDENCE.parent / "RUNTIME_CLOSURE/r1-strict-manifest.json")
    if (report["dataset_sha256"] != digest(SPEC) or report["runtime_env"] != spec["environment"]
            or report["flash_attention"] != "off" or report["runtime"] != "R1-strict"
            or report["engine"]["binary_sha256"] != manifest["binary_sha256"]
            or list(report["arms"]) != order):
        raise ValueError("Scalar runtime provenance differs")
    for key, source in (("runner_sha256", "benchmarks/slm10/runtime_closure.py"),
                        ("capture_runner_sha256", "benchmarks/slm10/coopmat_candidate.py"),
                        ("mission_order_sha256", "docs/IJSLM_13_MISSION_ORDER.md")):
        blob = subprocess.check_output(["git", "show", f"{report['git_sha']}:{source}"], cwd=ROOT)
        if report[key] != sha256(blob).hexdigest():
            raise ValueError(f"Scalar candidate source digest differs for {source}")
    for weight, arm in report["arms"].items():
        directory = folder / weight
        proof = directory / "launch.json"
        counters = directory / "gpu.jsonl"
        launch = arm["launch"]
        if (launch != load(proof) or not verify_gpu({"gpu_launch": proof, "gpu_counters": counters}, "vulkan")
                or launch["layers_offloaded"] != 25 or arm["physical_gpu"] != "PASS"
                or arm["loaded_runtime_module_sha256"] != report["engine"]["binary_sha256"]
                or digest(counters) != arm["telemetry"]["counters_sha256"]):
            raise ValueError("Scalar candidate GPU attribution differs")
        matching = [r for r in read_rows(counters) if r.get("instance", "").startswith(f'pid_{launch["pid"]}_')]
        arm["physical_proof"] = {
            "activity": next(x for x in matching if x["kind"] == "gpu_engine"
                             and x["engtype"] in ("3D", "Compute") and 0 < x["utilization"] <= 100),
            "memory": next(x for x in matching if x["kind"] == "gpu_process_memory" and x["committed_bytes"] > 0),
        }
    return {"capture_sha256": digest(path), "report": report}


def seal(private):
    spec = load(SPEC)
    roster = load(TARGET)
    evidence = {"schema_version": 1, "roster_sha256": digest(SPEC), "disposition": "DIAGNOSTIC_ONLY", "stages": {}}
    for stage in spec["stage_order"]:
        path = private / stage / "report.json"
        if not path.is_file():
            evidence["stages"][stage] = {"status": "NOT_RUN"}
            continue
        if stage == "backend":
            backend = load(path)
            if (backend["roster_sha256"] != digest(SPEC) or backend["executable_sha256"] != spec["backend_test_sha256"]
                    or [t["id"] for t in backend["tests"]] != [t["id"] for t in spec["backend_commands"]]
                    or any(digest(path.parent / (t["id"] + ".log")) != t["capture_sha256"] for t in backend["tests"])):
                raise ValueError("Scalar backend test provenance differs")
            evidence["stages"][stage] = {"status": "PASS" if all(t["status"] == "PASS" for t in backend["tests"]) else "FAIL",
                                         "report": backend}
            continue
        sealed = seal_server(private, stage, spec)
        arms = sealed["report"]["arms"]
        summary = {}
        if stage == "routing":
            checks = arms["HA-O"]["observed"]["controls"]
            if len(checks) != spec["routing_controls"]:
                raise ValueError("Frozen routing roster differs")
            summary["routing"] = dict(Counter(x["status"] for x in checks.values()))
        else:
            prompts = list(repeat_roster()) if stage == "full" else None
            for weight, arm in arms.items():
                observed = arm["observed"]
                if stage == "targeted":
                    groups = observed["groups"]
                    if [g["witness"] for g in groups] != [g["witness"] for g in roster["weights"][weight]]:
                        raise ValueError("Targeted scalar roster differs")
                    pairs = [r["comparison"] for group in groups for r in group["repeats"]]
                    passing = observed["passing_control_comparison"]["numerical_equivalence"]
                else:
                    if [g["case_id"] for g in observed] != prompts or any(len(g["captures"]) != 5 for g in observed):
                        raise ValueError("Scalar full regression prompt roster differs")
                    pairs = [r for group in observed for r in group["comparisons"]]
                    passing = None
                summary[weight] = {
                    "numeric": dict(Counter(r["numerical_equivalence"] for r in pairs)),
                    "token": dict(Counter(r["token_equivalence"] for r in pairs)),
                    "max_abs_logprob_delta": max(row["max_abs_logprob_delta"] for row in pairs),
                    "passing_control": passing,
                }
        if stage == "routing":
            ok = summary["routing"] == {"PASS": spec["routing_controls"]}
        else:
            ok = all(set(row["numeric"]) == {"PASS"} and row["passing_control"] != "FAIL" for row in summary.values())
        evidence["stages"][stage] = sealed | {"status": "PASS" if ok else "FAIL", "summary": summary}
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = seal(args.private)
    data = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Candidate regression seal differs")
    else:
        OUTPUT.write_bytes(data)
    print({stage: entry["status"] for stage, entry in result["stages"].items()})


if __name__ == "__main__":
    main()
