"""Build the FIN01.1 A01 effective data-use authorization registry.

State produced: every decision PENDING_REVIEW with reviewer NOT_ASSIGNED.
That is the honest current state: no independent data reviewer exists, so
nothing is executable yet, and the gate in src/fin01/authorization.py denies
everything until real review records replace these placeholders.

Digests are taken from the acquisition manifest where artifacts exist.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
V2 = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_ADMISSION_REGISTRY_V2.json"
MAN = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_MANIFEST.json"
OUT = REPO / "contracts" / "FIN001" / "authorization" / "DATA_USE_AUTHORIZATION_REGISTRY.json"

#: Purposes FIN01.1 itself needs. Requests only; approval is not implied.
REQUESTED_PURPOSES = {
    "CUAD": ["internal_research_evaluation"],
    "FINQA": ["internal_research_evaluation"],
    "TATQA": ["internal_research_evaluation"],
    "FATURA": ["internal_research_evaluation"],
    "CORD": ["internal_research_evaluation"],
    "CONTRACTNLI": ["internal_research_evaluation"],
}


def main() -> int:
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    man = json.loads(MAN.read_text(encoding="utf-8"))
    digests: dict[str, list[str]] = {}
    for e in man.get("entries", []):
        for a in e.get("artifacts", []):
            if a.get("sha256"):
                digests.setdefault(e["dataset_id"], []).append(a["sha256"])

    states = {d["dataset_id"]: d["admission_state"] for d in v2["datasets"]}
    decisions = []
    for ds_id, purposes in REQUESTED_PURPOSES.items():
        decisions.append({
            "dataset_id": ds_id,
            "admission_state_at_request": states.get(ds_id),
            "artifact_sha256": digests.get(ds_id, []),
            "artifact_binding_note": ("digests from DATASET_MANIFEST.json verified bytes"
                                      if digests.get(ds_id) else
                                      "no verified artifact yet; digests to be bound at acquisition (A02)"),
            "approved_purposes": purposes,
            "license_assessment_ref": {
                "registry_id": "FIN01_DATASET_ADMISSION_REGISTRY_V2",
                "dataset_id": ds_id,
                "status": "DRAFT",
            },
            "privacy_assessment_ref": "privacy block of the V2 admission registry entry",
            "author_identity": "FIN01.1 authoring session",
            "reviewer": {"role": "independent data reviewer", "identity": "NOT_ASSIGNED",
                         "independent_of_author": False},
            "decision_status": "PENDING_REVIEW",
            "decided_utc": None,
            "valid_until": None,
            "review_conditions": ("independent reviewer outside authoring responsibility must verify the "
                                  "A00 rights_v2 evidence and the artifact digests before approval"),
            "approval_reference": None,
        })

    doc = {
        "schema_version": 1,
        "registry_id": "FIN01_DATA_USE_AUTHORIZATION_REGISTRY",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "review_status": "DRAFT_READY",
        "notes": ("FIN01.1 A01 effective-use authorization. Technical availability and license "
                  "assessment do not authorize use; only an APPROVED, independently reviewed record "
                  "bound to the exact artifact digest and purpose does. All decisions start "
                  "PENDING_REVIEW because no independent data reviewer is assigned. The gate is "
                  "src/fin01/authorization.py::gate_use, consumed by data loaders and evaluation "
                  "entry points."),
        "decision_counts": {"PENDING_REVIEW": len(decisions), "APPROVED": 0, "DENIED": 0},
        "decisions": decisions,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)} with {len(decisions)} PENDING_REVIEW decisions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
