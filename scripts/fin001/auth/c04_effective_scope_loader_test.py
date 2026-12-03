#!/usr/bin/env python3
"""C04 — real authorization-loader consumption test for EFFECTIVE_SCOPE_LIMITED.

Order v1.1 §C04: "通过真实授权加载器测试 EFFECTIVE_SCOPE_LIMITED 是否得到正确消费"
("test via the real authorization loader that EFFECTIVE_SCOPE_LIMITED is
correctly consumed"). Runs the production gate (src/fin01/authorization.py
evaluate_use) against the REAL registry file — no file-read bypass — and
records:

  A. current state must DENY execution (fail-closed: registry DRAFT_READY,
     decision EFFECTIVE_SCOPE_LIMITED != APPROVED, reviewer NOT_ASSIGNED);
  B. the record's descriptive purpose string is not in the loader's canonical
     vocabulary (disclosed; canonical mapping added to the registry record);
  C. in-memory-only completion of independent review (status -> APPROVED,
     reviewer -> independent, registry -> INDEPENDENTLY_REVIEWED, canonical
     purpose present) flips the SAME record to ALLOWED — proving the record is
     structurally consumable once review completes. Nothing is written.

Emits evidence/FIN001/FIN012/C04_AUTH_LOADER_EFFECTIVE_SCOPE_TEST.json.
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
from datetime import datetime, timezone

IJB = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(IJB / "src"))
from fin01.authorization import evaluate_use  # noqa: E402

REG_PATH = IJB / "contracts" / "FIN001" / "authorization" / "DATA_USE_AUTHORIZATION_REGISTRY.json"
OUT = IJB / "evidence" / "FIN001" / "FIN012" / "C04_AUTH_LOADER_EFFECTIVE_SCOPE_TEST.json"
GT_SHA = "a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496"
DATASET = "OmniDocBench-v1.6"
PURPOSE = "internal_research_evaluation"


def main() -> int:
    registry = json.loads(REG_PATH.read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    results: dict[str, dict] = {}

    # A. current real state: execution must be DENIED, fail-closed
    d_now = evaluate_use(registry, None, DATASET, PURPOSE, GT_SHA, today=today)
    results["A_real_state_denied"] = {
        "allowed": d_now.allowed, "reasons": list(d_now.reasons),
        "expectation": "DENIED (EFFECTIVE_SCOPE_LIMITED is a registration, not an execution grant)",
        "verdict": "PASS" if not d_now.allowed else "FAIL",
    }

    # B. the record's descriptive purpose is outside the canonical vocabulary
    rec = next(r for r in registry["decisions"] if r.get("dataset_id") == DATASET)
    descpur = rec["approved_purposes"][0]
    d_desc = evaluate_use(registry, None, DATASET, descpur, GT_SHA, today=today)
    results["B_descriptive_purpose_not_canonical"] = {
        "record_purpose_string": descpur,
        "loader_decision": {"allowed": d_desc.allowed, "reasons": list(d_desc.reasons)[:2]},
        "note": "canonical vocabulary requires e.g. 'internal_research_evaluation'; "
                "registry repair adds the canonical string (format repair only - "
                "execution still fails closed until independent review)",
        "verdict": "DISCLOSED",
    }

    # C. in-memory completion of independent review flips the same record
    sim = copy.deepcopy(registry)
    sim["review_status"] = "INDEPENDENTLY_REVIEWED"
    sim_rec = next(r for r in sim["decisions"] if r.get("dataset_id") == DATASET)
    sim_rec["decision_status"] = "APPROVED"
    if PURPOSE not in sim_rec["approved_purposes"]:
        sim_rec["approved_purposes"].append(PURPOSE)
    sim_rec["reviewer"] = {"role": "independent data reviewer",
                           "identity": "EXT-REVIEWER-SIMULATED",
                           "independent_of_author": True}
    d_sim = evaluate_use(sim, {"datasets": [{"dataset_id": DATASET,
                                              "admission_state": "ADMITTED",
                                              "privacy": {"risk": "LOW"}}]},
                         DATASET, PURPOSE, GT_SHA, today=today)
    results["C_simulated_review_completion_allows"] = {
        "allowed": d_sim.allowed, "reasons": list(d_sim.reasons),
        "expectation": "ALLOWED with GT digest bound (record structurally consumable)",
        "simulation_note": "in-memory only; NEVER written to the registry; the real "
                           "reviewer remains NOT_ASSIGNED and execution stays denied",
        "verdict": "PASS" if d_sim.allowed else "FAIL",
    }

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_C04_AUTH_LOADER_EFFECTIVE_SCOPE_TEST",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "loader": "src/fin01/authorization.py::evaluate_use (production gate, no bypass)",
        "registry_of_record": "contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json",
        "dataset": DATASET, "purpose": PURPOSE, "artifact_sha256": GT_SHA,
        "results": results,
        "overall": "PASS" if (not d_now.allowed and d_sim.allowed) else "FAIL",
        "consequence": "M05 formal evaluation predictions remain BLOCKED until an "
                       "independent reviewer moves the decision to APPROVED; "
                       "development debugging on small samples proceeds per the "
                       "order-mandated scope recorded in the registry",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"overall={doc['overall']}")
    for k, v in results.items():
        print(f"  {k}: verdict={v['verdict']}")
    print(f"wrote {OUT}")
    return 0 if doc["overall"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
