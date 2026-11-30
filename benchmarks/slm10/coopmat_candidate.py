"""Regress the process-level R1-strict Off scalar candidate in gate order."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from benchmarks.root_cause.gpu_lease import physical_gpu
from . import runtime_closure as closure
from .off_failure_panel import observe as targeted_panel
from .off_residual import ORDER, capture
from .residual_scores import compare

ROOT = closure.ROOT
EVIDENCE = ROOT / "evidence/IJSLM/13"
SPEC = EVIDENCE / "coopmat-candidate-roster.json"
TARGET = EVIDENCE / "off-failure-panel-roster.json"


def full_panel(client, prompts):
    output = []
    for case_id in prompts:
        rows = capture(client, [(cell, case_id) for cell in ("erase_initial", "repeat1", "repeat2", "repeat3", "repeat4")],
                       prompts)
        initial = rows[0]["response"]
        output.append({"case_id": case_id, "captures": rows, "comparisons": [
            compare(initial, row["response"]) for row in rows[1:]
        ]})
    return output


def require_targeted(folder, spec):
    report = closure.read(folder / "targeted/report.json")
    if (report["dataset_sha256"] != closure.digest(SPEC)
            or report["runtime_env"] != spec["environment"]
            or report["flash_attention"] != "off"
            or list(report["arms"]) != spec["weights"]):
        raise ValueError("Matched targeted candidate receipt differs")
    for arm in report["arms"].values():
        observed = arm["observed"]
        outcomes = [observed["passing_control_comparison"]]
        outcomes.extend(r["comparison"] for group in observed["groups"] for r in group["repeats"])
        if arm["physical_gpu"] != "PASS" or any(row["numerical_equivalence"] != "PASS" for row in outcomes):
            raise ValueError("Targeted numerical or physical acceptance failed")
    return report


def backend_test(folder, spec, engine, head):
    if any(k in os.environ for k in spec["environment"]):
        raise ValueError("Unset inherited cooperative-matrix setting")
    pin = closure.read(EVIDENCE / "attention-input-results.json")["operator_runtime_modules_sha256"]
    engine = engine.resolve(strict=True)
    executable = engine / "test-backend-ops.exe"
    if (closure.digest(executable) != spec["backend_test_sha256"]
            or {p.name: closure.digest(p) for p in engine.glob("*.dll")} != pin):
        raise ValueError("Backend test executable or loaded module pins differ")
    output = folder / "backend"
    output.mkdir(parents=True, exist_ok=False)
    run_id = "ijslm-13-scalar-backend-" + uuid4().hex
    handoff = closure.require_handoff(ROOT)["lease"]
    receipts = []
    with physical_gpu(mission_id="IJ-SLM-1.3", runtime_session=run_id, lease_owner="backend-tests") as lease:
        if any(lease[k] != handoff[k] for k in ("host_sha256", "gpu_physical_sha256")):
            raise ValueError("Backend control host differs")
        for test in spec["backend_commands"]:
            log = output / (test["id"] + ".log")
            with log.open("wb") as stream:
                result = subprocess.run([str(executable), *test["arguments"]], cwd=engine,
                                        env=os.environ | spec["environment"], timeout=180,
                                        stdout=stream, stderr=subprocess.STDOUT)
            text = log.read_text(encoding="utf-8", errors="replace")
            totals = re.findall(r"(\d+)/(\d+) tests passed", text)
            passed, total = (map(int, totals[-1]) if totals else (0, 0))
            receipts.append({"id": test["id"], "status": "PASS" if result.returncode == 0 and passed == total > 0 else "FAIL",
                             "returncode": result.returncode, "passed": passed, "total": total,
                             "capture_sha256": closure.digest(log)})
    report = {"run_id": run_id, "git_sha": head, "roster_sha256": closure.digest(SPEC), "lease": lease,
              "executable_sha256": closure.digest(executable), "modules_sha256": pin, "tests": receipts}
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                                       encoding="utf8", newline="\n")
    if any(row["status"] != "PASS" for row in receipts):
        raise ValueError("Backend acceptance failed or test selection was empty")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("targeted", "backend", "routing", "full"))
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19313)
    parser.add_argument("--backend-engine", type=Path, default=ROOT / ".runtime/ijslm13-operator-engine")
    args = parser.parse_args()
    head = closure.git_head()
    for path in (Path(__file__).resolve(), SPEC, TARGET, ORDER):
        frozen = subprocess.check_output(
            ["git", "show", f"{head}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
        )
        if path.read_bytes() != frozen:
            raise ValueError("Commit the exact candidate roster and runner before dispatch")
    spec, target = closure.read(SPEC), closure.read(TARGET)
    prompts = closure.repeat_roster()
    if (spec["target_roster_sha256"] != closure.digest(TARGET)
            or spec["historical_dataset_sha256"] != closure.fingerprint([list(prompts.items()), closure.ha.SEED, 5])):
        raise ValueError("Candidate comparison roster differs")
    if args.stage != "targeted":
        require_targeted(args.root, spec)
    if args.stage == "backend":
        backend_test(args.root, spec, args.backend_engine, head)
        return
    control = spec["weights"]
    if args.stage == "targeted":
        observe = lambda c, f, _t: targeted_panel(c, f, prompts, target)
    elif args.stage == "routing":
        control = ["HA-O"]
        observe = lambda c, _f, _t: closure.route_matrix(c, strict_extensions=True)
    else:
        backend = closure.read(args.root / "backend/report.json")
        routing = closure.read(args.root / "routing/report.json")
        checks = routing["arms"]["HA-O"]["observed"]["controls"]
        if (backend["roster_sha256"] != closure.digest(SPEC)
                or len(backend["tests"]) != len(spec["backend_commands"])
                or any(x["status"] != "PASS" for x in backend["tests"])
                or routing["dataset_sha256"] != closure.digest(SPEC) or len(checks) != 46
                or any(x["status"] != "PASS" for x in checks.values())):
            raise ValueError("Scalar candidate backend or routing acceptance is missing")
        observe = lambda c, _f, _t: full_panel(c, prompts)
    args.mode, args.shortconv_intervention, args.flash_off = "repeat-panel", "no-vulkan-coopmat", True
    args.output = args.root / args.stage
    args.r1_engine = args.assets / ".scratch/ijslm-12-routing-strict-engine"
    args.r1_manifest = ROOT / "evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-manifest.json"
    if spec["strict_manifest_sha256"] != closure.digest(args.r1_manifest):
        raise ValueError("Scalar candidate server identity differs")
    closure.run(args, diagnostic={
        "weights": control, "capture": observe, "proof_limit": spec["telemetry_probe_limit_per_process"],
        "roster_sha256": closure.digest(SPEC), "capture_runner_sha256": closure.digest(Path(__file__)),
        "mission_order_sha256": closure.digest(ORDER),
    })


if __name__ == "__main__":
    main()
