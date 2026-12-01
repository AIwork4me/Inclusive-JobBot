"""FIN01.1 A01 effective data-use authorization gate.

Separates three things that must never be conflated:

1. Technical availability (the artifact exists locally / is downloadable).
2. License assessment (what the license text permits; the A00 rights_v2 work).
3. Effective-use authorization (a reviewed decision that a specific artifact
   may be used for a specific purpose).

The gate is fail-closed: anything that cannot present an approved, unexpired,
reviewer-backed record referencing the exact artifact digest and the exact
purpose is DENIED. ``ADMITTED`` + ``allowed_uses.ALLOWED`` +
reviewer=NOT_ASSIGNED never authorizes execution (the C00-V10 bypass).

No code path here can mint an independent reviewer: independence is a fact
about the reviewer record, and the gate rejects self-review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

ALLOWED_PURPOSES: tuple[str, ...] = (
    "internal_research_evaluation",
    "commercial_oriented_evaluation",
    "sft",
    "rl_harness_adapter",
    "harness2_optimization",
    "public_product_demonstration",
    "derivative_model_distribution",
    "raw_dataset_redistribution",
)

APPROVED = "APPROVED"
PENDING = "PENDING_REVIEW"
DENIED = "DENIED"

SELF_REVIEW_MARKER = "NOT_ASSIGNED"


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reasons: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {"allowed": self.allowed, "reasons": list(self.reasons)}


def _record_matches(rec: dict[str, Any], dataset_id: str, purpose: str, artifact_sha256: str | None) -> bool:
    if rec.get("dataset_id") != dataset_id:
        return False
    purposes = rec.get("approved_purposes") or []
    if purpose not in purposes:
        return False
    digests = rec.get("artifact_sha256") or []
    if artifact_sha256 is not None and digests and artifact_sha256 not in digests:
        return False
    if not digests:
        # A record binding no digest authorizes nothing.
        return False
    return True


def evaluate_use(auth_registry: dict[str, Any],
                 admission_registry: dict[str, Any] | None,
                 dataset_id: str,
                 purpose: str,
                 artifact_sha256: str | None = None,
                 today: str = "2026-12-01") -> Decision:
    """Decide whether *purpose* on *artifact_sha256* of *dataset_id* may run.

    Fail-closed on every axis: registry state, record state, reviewer
    independence, digest binding, purpose membership, expiry, privacy.
    """
    reasons: list[str] = []

    if purpose not in ALLOWED_PURPOSES:
        return Decision(False, (f"unknown purpose {purpose!r}",))

    review_status = auth_registry.get("review_status")
    if review_status != "INDEPENDENTLY_REVIEWED":
        reasons.append(f"authorization registry review_status={review_status!r}; "
                       "only an independently reviewed registry can authorize execution")

    adm = {} if admission_registry is None else admission_registry
    ds = next((d for d in (adm.get("datasets") or []) if d.get("dataset_id") == dataset_id), None)
    if ds is None:
        reasons.append(f"dataset {dataset_id!r} missing from admission registry")
    else:
        state = ds.get("admission_state")
        if state == "QUARANTINED":
            reasons.append(f"dataset {dataset_id!r} is QUARANTINED")
        elif state == "REJECTED":
            reasons.append(f"dataset {dataset_id!r} is REJECTED")
        privacy = ds.get("privacy") or {}
        if privacy.get("risk") in ("HIGH", "MEDIUM") and not privacy.get("controls"):
            reasons.append(f"dataset {dataset_id!r} privacy risk {privacy.get('risk')} with no controls")

    records = [r for r in (auth_registry.get("decisions") or [])
               if _record_matches(r, dataset_id, purpose, artifact_sha256)]
    if not records:
        reasons.append(
            f"no effective-use record covers dataset={dataset_id!r} purpose={purpose!r} "
            f"artifact={'any bound digest' if artifact_sha256 is None else artifact_sha256}")
        return Decision(False, tuple(reasons))

    rec = records[0]
    status = rec.get("decision_status")
    if status != APPROVED:
        reasons.append(f"effective-use record status={status!r} (not {APPROVED})")
        return Decision(False, tuple(reasons))

    reviewer = rec.get("reviewer") or {}
    if reviewer.get("identity") in (None, SELF_REVIEW_MARKER):
        reasons.append("no reviewer identity recorded")
    if reviewer.get("independent_of_author") is not True:
        reasons.append("reviewer is not independent of the author; self-review cannot authorize")
    if reviewer.get("identity") == rec.get("author_identity"):
        reasons.append("reviewer identity equals author identity")

    license_ref = rec.get("license_assessment_ref") or {}
    if license_ref.get("status") == "DRAFT":
        reasons.append("bound license assessment is still DRAFT")
    if license_ref.get("dataset_id") not in (None, dataset_id):
        reasons.append("bound license assessment references a different dataset")

    valid_until = rec.get("valid_until")
    if valid_until and valid_until < today:
        reasons.append(f"authorization expired {valid_until}")

    if reasons:
        return Decision(False, tuple(reasons))
    return Decision(True, ())


def gate_use(auth_registry: dict[str, Any],
             admission_registry: dict[str, Any] | None,
             dataset_id: str,
             purpose: str,
             artifact_sha256: str | None = None) -> Decision:
    """Loader-facing gate; raises nothing, never falls back to allow."""
    return evaluate_use(auth_registry, admission_registry, dataset_id, purpose, artifact_sha256)


def may_acquire(admission_registry: dict[str, Any], dataset_id: str) -> Decision:
    """Acquisition permission (research preparation) is deliberately weaker
    than execution authorization: a non-quarantined dataset whose license
    assessment is not draft may be downloaded for internal research custody.
    It still never authorizes training, demonstration or redistribution."""
    ds = next((d for d in (admission_registry.get("datasets") or [])
               if d.get("dataset_id") == dataset_id), None)
    if ds is None:
        return Decision(False, (f"dataset {dataset_id!r} missing from admission registry",))
    state = ds.get("admission_state")
    if state in ("QUARANTINED", "REJECTED"):
        return Decision(False, (f"dataset {dataset_id!r} is {state}; acquisition not permitted",))
    lic = ds.get("license") or {}
    if not lic.get("verified"):
        return Decision(False, (f"dataset {dataset_id!r} license not verified; acquisition not permitted",))
    if lic.get("commercial_use") == "PROHIBITED":
        # possession for internal research can still be lawful under NC terms;
        # this gate tracks the registry's own conservative assessment.
        uses = ds.get("allowed_uses") or {}
        if uses.get("internal_research_evaluation") != "ALLOWED":
            return Decision(False, ("commercial_use PROHIBITED and internal research use not allowed",))
    return Decision(True, ())
