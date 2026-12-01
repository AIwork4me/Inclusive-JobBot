"""Merge the pre-fix and post-fix C00 audit runs into the final evidence
package, including the harness-defect supersession record.

Usage:
    python scripts/fin001/c00_merge_results.py
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
EV = REPO / "evidence" / "FIN001" / "FIN011"


def git_sha(rev: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", rev],
                          capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    pre = json.loads((EV / "C00_PRE_FIX.json").read_text(encoding="utf-8"))
    post = json.loads((EV / "C00_POST_FIX.json").read_text(encoding="utf-8"))
    post_by_id = {c["case_id"]: c for c in post["cases"]}

    cases = []
    for c in pre["cases"]:
        p = post_by_id[c["case_id"]]
        deferred = c["case_id"] in pre["summary"]["deferred_corrections"]
        if c["accepted"] and p["accepted"]:
            status = "CONFIRMED_UNMITIGATED_DEFERRED" if deferred else "CONFIRMED_REGRESSION"
        elif c["accepted"] and not p["accepted"]:
            status = "CONFIRMED_AND_REPAIRED"
        else:
            status = "REJECTED_BY_ORIGINAL_CHAIN"
        cases.append({
            "case_id": c["case_id"],
            "title": c["title"],
            "suspected_defect": c["suspected_defect"],
            "fixture_pre": c["fixture"],
            "pre_fix": {"accepted": c["accepted"], "verdict": c["verdict"],
                        "schema_layer": c["schema_layer"]},
            "fixture_post": p["fixture"],
            "post_fix": {"accepted": p["accepted"], "verdict": p["verdict"],
                         "rejecting_codes": p["invariant_errors"],
                         "schema_errors": p["schema_errors"]},
            "status": status,
            "correction_owner": p["correction_owner"],
        })

    report = {
        "schema_version": 1,
        "artifact_id": "FIN011_C00_VALIDATOR_AUDIT",
        "specification": "FIN-001 v0.4.0 (MinerU Agent-first Edition), FIN01.1 C00",
        "generated_utc": post["generated_utc"],
        "method": ("reproduce-first: for each suspected bypass the smallest negative fixture is "
                   "executed against fin01.cli.run_validation (jsonschema layer + invariant layer); "
                   "a suspicion counts as confirmed only when the actual chain accepts the fixture"),
        "supersession_note": (
            "Harness v1 (commit 93c0ffdd) had a write-back defect: mutated fixtures were never "
            "written to the validation tree, so its recorded 'accepted' results validated the "
            "pristine baseline instead of the attack. Its output was discarded. The pre-fix run in "
            "this package was regenerated with the corrected harness inside a worktree pinned at "
            "93c0ffdd (the pre-correction validator state); the v1 bytes remain retrievable from "
            "git history at that commit."),
        "phases": {
            "pre_fix": {
                "validator_state": "commit 93c0ffdd worktree (original invariants, original schema, original factories)",
                "validator_git_sha": pre["validator_git_sha"],
                "control": pre["control"],
                "confirmed_accepted": pre["summary"]["confirmed_accepted"],
            },
            "post_fix": {
                "validator_state": "working tree with C00 corrections (see corrections list)",
                "validator_git_sha": post["validator_git_sha"],
                "control": post["control"],
                "still_accepted": post["summary"]["confirmed_accepted"],
            },
        },
        "corrections_applied": [
            {"codes": ["FIN01-HW-016"], "change": "duplicate/conflicting component_id rejected"},
            {"codes": ["FIN01-HW-017"], "change": "negative control outcome enforced, not just presence by id"},
            {"codes": ["FIN01-HW-018"], "change": "summary PASS verdicts must be derived from family component records"},
            {"codes": ["FIN01-HW-012 (strengthened)"], "change": "PASS requires output_schema_valid exactly True; absence is an error"},
            {"codes": ["FIN01-HW-020"], "change": "document-pipeline PASS requires locator_valid exactly True"},
            {"codes": ["FIN01-HW-021"], "change": "learned-model PASS witnesses must be bound to the evidence run_id"},
            {"codes": ["FIN01-HW-022"], "change": "combined GO requires declared official driver compliance"},
            {"codes": ["schema (additive)"], "change": "witness.run_id and host.driver_compliance added as optional fields"},
            {"codes": ["factories"], "change": "GO fixture rebuilt as honest full-family coverage with run-bound witnesses"},
        ],
        "cases": cases,
        "summary": {
            "suspected": len(cases),
            "confirmed_by_original_chain": sum(1 for c in cases if c["pre_fix"]["accepted"]),
            "repaired_in_c00": sum(1 for c in cases if c["status"] == "CONFIRMED_AND_REPAIRED"),
            "deferred_with_owner": {c["case_id"]: c["correction_owner"] for c in cases
                                    if c["status"] == "CONFIRMED_UNMITIGATED_DEFERRED"},
            "historical_preservation": ("preserved HW08 BLOCKED evidence and the real repository tree still "
                                        "pass the strengthened validation engine (schema layer RUN, 0 errors)"),
        },
    }
    out = EV / "C00_VALIDATOR_AUDIT.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    s = report["summary"]
    print("confirmed=%d repaired=%d deferred=%d" % (
        s["confirmed_by_original_chain"], s["repaired_in_c00"], len(s["deferred_with_owner"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
