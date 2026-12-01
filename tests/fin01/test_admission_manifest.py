import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import factories as fx  # noqa: E402
from fin01 import invariants as inv  # noqa: E402


def codes(findings):
    return [f.code for f in findings]


def errors(findings):
    return [f for f in findings if f.severity == inv.ERROR]


class AdmissionRegistryTests(unittest.TestCase):
    """FIN01-02 invariants: unknown permission is not approval."""

    def test_baseline_is_clean(self):
        self.assertEqual(errors(inv.validate_admission_registry(fx.admission_registry())), [])

    def test_duplicate_dataset_id(self):
        doc = fx.admission_registry([fx.dataset(), fx.dataset()])
        self.assertIn("FIN01-ADM-001", codes(inv.validate_admission_registry(doc)))

    def test_admitted_requires_verified_license(self):
        ds = fx.dataset()
        ds["license"]["verified"] = False
        self.assertIn("FIN01-ADM-002", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_admitted_requires_known_commercial_use(self):
        ds = fx.dataset()
        ds["license"]["commercial_use"] = "UNKNOWN"
        self.assertIn("FIN01-ADM-003", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_admitted_requires_artifact_digest(self):
        ds = fx.dataset()
        ds["artifacts"] = []
        self.assertIn("FIN01-ADM-004", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_noncommercial_license_cannot_be_commercially_allowed(self):
        ds = fx.dataset()
        ds["license"]["code"] = "CC-BY-NC-SA-4.0"
        ds["license"]["commercial_use"] = "ALLOWED"
        got = codes(inv.validate_admission_registry(fx.admission_registry([ds])))
        self.assertIn("FIN01-ADM-005", got)

    def test_scid_style_noncommercial_cannot_allow_sft(self):
        ds = fx.dataset()
        ds["license"]["code"] = "CC-BY-NC-SA-4.0"
        ds["license"]["commercial_use"] = "RESTRICTED"
        ds["allowed_uses"]["sft"] = "ALLOWED"
        self.assertIn("FIN01-ADM-005", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_rejected_cannot_allow_any_use(self):
        ds = fx.dataset(admission_state="REJECTED")
        self.assertIn("FIN01-ADM-007", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_quarantined_cannot_allow_training(self):
        ds = fx.dataset(admission_state="QUARANTINED")
        self.assertIn("FIN01-ADM-008", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_high_privacy_risk_needs_controls(self):
        ds = fx.dataset()
        ds["privacy"] = {"contains_personal_data": True, "contains_business_confidential": True,
                         "risk": "HIGH", "controls": []}
        self.assertIn("FIN01-ADM-009", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))

    def test_independent_review_claim_needs_independent_reviewer(self):
        ds = fx.dataset()
        ds["reviewer"]["independent_of_author"] = False
        doc = fx.admission_registry([ds], review_status="INDEPENDENTLY_REVIEWED")
        self.assertIn("FIN01-ADM-010", codes(inv.validate_admission_registry(doc)))

    def test_missing_use_key_detected(self):
        ds = fx.dataset()
        del ds["allowed_uses"]["raw_dataset_redistribution"]
        self.assertIn("FIN01-ADM-011", codes(inv.validate_admission_registry(fx.admission_registry([ds]))))


class DatasetManifestTests(unittest.TestCase):
    def test_baseline_is_clean(self):
        reg = fx.admission_registry()
        self.assertEqual(errors(inv.validate_dataset_manifest(fx.dataset_manifest(), reg)), [])

    def test_state_drift_between_manifest_and_registry(self):
        reg = fx.admission_registry()
        ent = fx.manifest_entry(admission_state="RESTRICTED")
        self.assertIn("FIN01-MAN-001", codes(inv.validate_dataset_manifest(fx.dataset_manifest([ent]), reg)))

    def test_changed_artifact_hash_is_rejected(self):
        reg = fx.admission_registry()
        ent = fx.manifest_entry()
        ent["artifacts"][0]["sha256"] = "c" * 64
        got = codes(inv.validate_dataset_manifest(fx.dataset_manifest([ent]), reg))
        self.assertIn("FIN01-MAN-002", got)

    def test_totals_must_match_entries(self):
        reg = fx.admission_registry()
        man = fx.dataset_manifest()
        man["totals"]["bytes"] = 999999
        self.assertIn("FIN01-MAN-003", codes(inv.validate_dataset_manifest(man, reg)))

    def test_verified_artifact_requires_digest(self):
        reg = fx.admission_registry()
        ent = fx.manifest_entry()
        ent["artifacts"][0]["sha256"] = ""
        got = codes(inv.validate_dataset_manifest(fx.dataset_manifest([ent]), reg))
        self.assertTrue({"FIN01-MAN-004", "FIN01-MAN-002"} & set(got), got)

    def test_high_privacy_dataset_must_not_be_tracked_in_git(self):
        ds = fx.dataset()
        ds["privacy"] = {"contains_personal_data": True, "contains_business_confidential": False,
                         "risk": "HIGH", "controls": ["local only"]}
        reg = fx.admission_registry([ds])
        ent = fx.manifest_entry(reg)
        ent["storage"] = "TRACKED_SAMPLE_ONLY"
        self.assertIn("FIN01-MAN-005", codes(inv.validate_dataset_manifest(fx.dataset_manifest([ent]), reg)))

    def test_unknown_dataset_in_manifest(self):
        ent = fx.manifest_entry()
        ent["dataset_id"] = "NOT_REGISTERED"
        ent["artifacts"][0]["url"] = "https://example.org/x.zip"
        self.assertIn("FIN01-MAN-006", codes(inv.validate_dataset_manifest(fx.dataset_manifest([ent]), fx.admission_registry())))

    def test_duplicate_artifact_digest_within_dataset(self):
        reg = fx.admission_registry()
        man = fx.dataset_manifest()
        man["entries"][0]["artifacts"].append(dict(man["entries"][0]["artifacts"][0]))
        self.assertIn("FIN01-MAN-007", codes(inv.validate_dataset_manifest(man, reg)))
