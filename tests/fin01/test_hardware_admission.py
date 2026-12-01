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


class HardwareAdmissionTests(unittest.TestCase):
    """FIN01-HW: physical admission is fail-closed.

    These tests exercise the invariant engine with fixtures. They do NOT
    constitute physical evidence; the real admission record is produced by the
    hardware run and validated by the same engine.
    """

    def test_baseline_is_clean(self):
        self.assertEqual(errors(inv.validate_hw_evidence(fx.hw_evidence())), [])

    def test_wrong_rocm_release_is_rejected(self):
        doc = fx.hw_evidence()
        doc["release"]["version"] = "10.1.0"
        self.assertIn("FIN01-HW-001", codes(inv.validate_hw_evidence(doc)))

    def test_nightly_channel_is_rejected(self):
        doc = fx.hw_evidence()
        doc["release"]["channel"] = "NIGHTLY"
        doc["release"]["is_nightly"] = True
        got = codes(inv.validate_hw_evidence(doc))
        self.assertIn("FIN01-HW-001", got)

    def test_wrong_gpu_architecture_is_rejected(self):
        doc = fx.hw_evidence()
        doc["gpu"]["gfx_target"] = "gfx1151"
        got = codes(inv.validate_hw_evidence(doc))
        self.assertIn("FIN01-HW-002", got)

    def test_gpu_mismatch_flag_is_rejected(self):
        doc = fx.hw_evidence()
        doc["gpu"]["matches_required_target"] = False
        self.assertIn("FIN01-HW-002", codes(inv.validate_hw_evidence(doc)))

    def test_rocm_pass_requires_execution_witness(self):
        doc = fx.hw_evidence()
        doc["components"][0]["gpu_execution_witness"] = []
        self.assertIn("FIN01-HW-003", codes(inv.validate_hw_evidence(doc)))

    def test_gpu_witness_on_non_rocm_backend_is_rejected(self):
        doc = fx.hw_evidence()
        doc["components"][0]["backend"] = "DirectML"
        self.assertIn("FIN01-HW-004", codes(inv.validate_hw_evidence(doc)))

    def test_cpu_model_execution_cannot_pass_gpu_admission(self):
        doc = fx.hw_evidence()
        doc["components"][0]["backend"] = "CPU"
        doc["components"][0]["is_learned_model"] = True
        doc["components"][0]["gpu_execution_witness"] = []
        self.assertIn("FIN01-HW-005", codes(inv.validate_hw_evidence(doc)))

    def test_invalid_document_output_fails_even_when_process_succeeds(self):
        doc = fx.hw_evidence()
        doc["components"][0]["output_schema_valid"] = False
        self.assertIn("FIN01-HW-012", codes(inv.validate_hw_evidence(doc)))

    def test_missing_negative_controls(self):
        doc = fx.hw_evidence()
        doc["controls"] = doc["controls"][:5]
        self.assertIn("FIN01-HW-006", codes(inv.validate_hw_evidence(doc)))

    def test_partial_coverage_cannot_claim_combined_go(self):
        doc = fx.hw_evidence()
        doc["verdicts"]["paddleocr_learned"] = "BLOCKED"
        got = codes(inv.validate_hw_evidence(doc))
        self.assertIn("FIN01-HW-013", got)

    def test_physical_pass_requires_machine_owner_authorization(self):
        doc = fx.hw_evidence()
        doc["host"]["machine_owner_authorization"] = "NOT_RECORDED"
        self.assertIn("FIN01-HW-007", codes(inv.validate_hw_evidence(doc)))

    def test_remote_inference_forbidden(self):
        doc = fx.hw_evidence()
        doc["evidence_integrity"]["remote_inference_used"] = True
        self.assertIn("FIN01-HW-008", codes(inv.validate_hw_evidence(doc)))

    def test_synthetic_telemetry_forbidden(self):
        doc = fx.hw_evidence()
        doc["evidence_integrity"]["synthetic_telemetry"] = True
        self.assertIn("FIN01-HW-009", codes(inv.validate_hw_evidence(doc)))

    def test_stale_cache_forbidden(self):
        doc = fx.hw_evidence()
        doc["evidence_integrity"]["stale_cache_used"] = True
        self.assertIn("FIN01-HW-010", codes(inv.validate_hw_evidence(doc)))

    def test_unbound_evidence_forbidden(self):
        doc = fx.hw_evidence()
        doc["evidence_integrity"]["bound_to_run_id"] = False
        self.assertIn("FIN01-HW-011", codes(inv.validate_hw_evidence(doc)))
