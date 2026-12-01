"""A01 effective data-use authorization gate tests.

The first test is the C00-V10 bypass reproduced red: ADMITTED + ALLOWED +
reviewer NOT_ASSIGNED must NOT authorize execution. Everything else pins the
fail-closed behaviour axis by axis.
"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from fin01.authorization import Decision, evaluate_use, gate_use, may_acquire  # noqa: E402
import factories as fx  # noqa: E402

SHA = fx.SHA_A
OTHER_SHA = "1111222233334444555566667777888899990000aaaabbbbccccddddeeeeffff"


def auth_registry(**over):
    base = {
        "registry_id": "FIN01_DATA_USE_AUTHORIZATION_REGISTRY",
        "review_status": "INDEPENDENTLY_REVIEWED",
        "decisions": [approved_record()],
    }
    base.update(over)
    return base


def approved_record(**over):
    base = {
        "dataset_id": "CORD",
        "artifact_sha256": [SHA],
        "approved_purposes": ["internal_research_evaluation"],
        "license_assessment_ref": {"registry_id": "V2", "dataset_id": "CORD", "status": "FINAL"},
        "privacy_assessment_ref": "V2 privacy block",
        "author_identity": "authoring session",
        "reviewer": {"role": "independent data reviewer", "identity": "EXT-REVIEWER-1",
                     "independent_of_author": True},
        "decision_status": "APPROVED",
        "valid_until": None,
    }
    base.update(over)
    return base


def admission(state="ADMITTED", **over):
    ds = fx.dataset(admission_state=state, **over)
    ds["artifacts"] = [{"url": "https://example.org/cord.zip", "sha256": SHA, "bytes": 100}]
    return {"registry_id": "V2", "review_status": "DRAFT_READY", "datasets": [ds]}


class EffectiveUseGateTests(unittest.TestCase):
    def test_c00_v10_bypass_is_closed(self):
        """ADMITTED + ALLOWED + reviewer NOT_ASSIGNED must not authorize."""
        reg = auth_registry(decisions=[approved_record(
            reviewer={"role": "self-audit", "identity": "NOT_ASSIGNED", "independent_of_author": False})])
        d = gate_use(reg, admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("independent" in r or "reviewer" in r for r in d.reasons), d.reasons)

    def test_happy_path_approves(self):
        d = gate_use(auth_registry(), admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertEqual(d, Decision(True, ()))

    def test_draft_authorization_registry_denies(self):
        d = gate_use(auth_registry(review_status="DRAFT_READY"), admission(),
                     "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_pending_decision_denies(self):
        d = gate_use(auth_registry(decisions=[approved_record(decision_status="PENDING_REVIEW")]),
                     admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_mismatched_artifact_digest_denies(self):
        d = gate_use(auth_registry(), admission(), "CORD", "internal_research_evaluation", OTHER_SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("artifact" in r for r in d.reasons), d.reasons)

    def test_unapproved_purpose_denies(self):
        d = gate_use(auth_registry(), admission(), "CORD", "sft", SHA)
        self.assertFalse(d.allowed)

    def test_unknown_purpose_denies(self):
        d = gate_use(auth_registry(), admission(), "CORD", "moon_mining", SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("unknown purpose" in r for r in d.reasons))

    def test_quarantined_dataset_denies(self):
        d = gate_use(auth_registry(), admission(state="QUARANTINED"),
                     "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_record_without_digests_authorizes_nothing(self):
        d = gate_use(auth_registry(decisions=[approved_record(artifact_sha256=[])]),
                     admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_self_reviewer_identity_denies(self):
        d = gate_use(auth_registry(decisions=[approved_record(
            author_identity="EXT-REVIEWER-1",
            reviewer={"role": "r", "identity": "EXT-REVIEWER-1", "independent_of_author": True})]),
            admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("equals author" in r for r in d.reasons), d.reasons)

    def test_draft_license_assessment_denies(self):
        d = gate_use(auth_registry(decisions=[approved_record(
            license_assessment_ref={"registry_id": "V2", "dataset_id": "CORD", "status": "DRAFT"})]),
            admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("DRAFT" in r for r in d.reasons), d.reasons)

    def test_expired_authorization_denies(self):
        d = gate_use(auth_registry(decisions=[approved_record(valid_until="2026-11-30")]),
                     admission(), "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)
        self.assertTrue(any("expired" in r for r in d.reasons))

    def test_privacy_risk_without_controls_denies(self):
        adm = admission()
        adm["datasets"][0]["privacy"] = {"risk": "HIGH", "controls": []}
        d = gate_use(auth_registry(), adm, "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_missing_dataset_denies(self):
        d = gate_use(auth_registry(), admission(), "NOT_A_DATASET", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)

    def test_registry_file_state_denies_everything(self):
        """The committed registry (all PENDING_REVIEW) authorizes nothing."""
        p = pathlib.Path(__file__).resolve().parents[2] / "contracts" / "FIN001" / "authorization" / "DATA_USE_AUTHORIZATION_REGISTRY.json"
        if not p.is_file():
            self.skipTest("registry not built yet")
        import json
        reg = json.loads(p.read_text(encoding="utf-8"))
        repo = p.parents[3]
        v2 = json.loads((repo / "datasets" / "FIN001" / "manifests" /
                         "DATASET_ADMISSION_REGISTRY_V2.json").read_text(encoding="utf-8"))
        man = json.loads((repo / "datasets" / "FIN001" / "manifests" /
                          "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
        digest = next(a["sha256"] for e in man["entries"] for a in e["artifacts"])
        d = gate_use(reg, v2, "CUAD", "internal_research_evaluation", digest)
        self.assertFalse(d.allowed, "the committed PENDING_REVIEW registry must authorize nothing")


class AcquisitionPermissionTests(unittest.TestCase):
    def test_restricted_dataset_with_verified_license_may_be_acquired(self):
        self.assertTrue(may_acquire(admission(state="RESTRICTED"), "CORD").allowed)

    def test_quarantined_dataset_may_not_be_acquired(self):
        self.assertFalse(may_acquire(admission(state="QUARANTINED"), "CORD").allowed)

    def test_unverified_license_may_not_be_acquired(self):
        adm = admission()
        adm["datasets"][0]["license"]["verified"] = False
        self.assertFalse(may_acquire(adm, "CORD").allowed)

    def test_acquisition_permission_is_not_execution_authorization(self):
        adm = admission(state="RESTRICTED")
        self.assertTrue(may_acquire(adm, "CORD").allowed)
        d = gate_use({"review_status": "DRAFT_READY", "decisions": []}, adm,
                     "CORD", "internal_research_evaluation", SHA)
        self.assertFalse(d.allowed)


if __name__ == "__main__":
    unittest.main()
