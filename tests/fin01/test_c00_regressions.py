"""C00 regression tests: every validator bypass confirmed by the
reproduce-first audit must now be rejected by the invariant engine.

One test per confirmed defect (C00-V01..C00-V09). C00-V10..V12 are owned by
A01/C01/C02 and get their gates there; see
evidence/FIN001/FIN011/C00_VALIDATOR_AUDIT.json for the audit record.
"""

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


class C00RegressionTests(unittest.TestCase):
    def _family(self, doc, prefix):
        return [c for c in doc["components"] if str(c.get("component_id", "")).startswith(prefix)]

    def test_v01_combined_go_requires_family_component_records(self):
        doc = fx.hw_evidence()
        doc["components"] = [c for c in doc["components"] if not str(c.get("component_id", "")).startswith(
            ("mineru.", "paddleocr.", "native."))]
        got = errors(inv.validate_hw_evidence(doc))
        self.assertIn("FIN01-HW-018", codes(got))
        self.assertIn("FIN01-HW-014", codes(got))

    def test_v02_summary_pass_contradicted_by_blocked_component(self):
        doc = fx.hw_evidence()
        for c in self._family(doc, "mineru.small_models"):
            c["verdict"] = "BLOCKED"
            c["gpu_execution_witness"] = []
        doc["verdicts"]["mineru_small_models"] = "PASS"
        self.assertIn("FIN01-HW-018", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v03_duplicate_component_identities_rejected(self):
        doc = fx.hw_evidence()
        base = self._family(doc, "torch.")[0]
        dup = dict(base)
        dup["backend"] = "CPU"
        dup["gpu_execution_witness"] = []
        doc["components"].append(dup)
        self.assertIn("FIN01-HW-016", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v04_control_present_but_failing_rejected(self):
        doc = fx.hw_evidence()
        doc["controls"][3]["verdict"] = "FAIL"
        got = codes(errors(inv.validate_hw_evidence(doc)))
        self.assertIn("FIN01-HW-017", got)

    def test_v04b_control_attack_accepted_rejected(self):
        doc = fx.hw_evidence()
        doc["controls"][3]["observed"] = "accepted"
        self.assertIn("FIN01-HW-017", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v05_witness_without_run_binding_rejected(self):
        doc = fx.hw_evidence()
        for c in doc["components"]:
            if c.get("is_learned_model"):
                for w in c.get("gpu_execution_witness") or []:
                    w.pop("run_id", None)
        self.assertIn("FIN01-HW-021", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v05b_witness_bound_to_other_run_rejected(self):
        doc = fx.hw_evidence()
        for c in doc["components"]:
            if c.get("is_learned_model"):
                for w in c.get("gpu_execution_witness") or []:
                    w["run_id"] = "HW99-19990101T000000Z-zzzzzz"
        self.assertIn("FIN01-HW-021", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v06_missing_output_schema_validation_rejected(self):
        doc = fx.hw_evidence()
        doc["components"][0].pop("output_schema_valid", None)
        self.assertIn("FIN01-HW-012", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v07_missing_locator_validation_rejected(self):
        doc = fx.hw_evidence()
        target = self._family(doc, "mineru.")[0]
        target.pop("locator_valid", None)
        self.assertIn("FIN01-HW-020", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v08_pass_verdict_without_component_rejected(self):
        doc = fx.hw_evidence()
        doc["components"] = [c for c in doc["components"]
                             if not str(c.get("component_id", "")).startswith("mineru.vlm")]
        doc["verdicts"]["mineru_vlm"] = "PASS"
        self.assertIn("FIN01-HW-018", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v09_go_without_driver_compliance_rejected(self):
        doc = fx.hw_evidence()
        doc["host"].pop("driver_compliance", None)
        self.assertIn("FIN01-HW-022", codes(errors(inv.validate_hw_evidence(doc))))

    def test_v09b_go_with_noncompliant_driver_rejected(self):
        doc = fx.hw_evidence()
        doc["host"]["driver_compliance"]["matches_official_requirement"] = False
        got = codes(errors(inv.validate_hw_evidence(doc)))
        self.assertIn("FIN01-HW-022", got)
        self.assertIn("FIN01-HW-014", got)

    def test_blocked_history_style_evidence_still_valid(self):
        """The preserved HW08-style honest BLOCKED record must remain valid."""
        doc = fx.hw_evidence()
        doc["components"] = [self._family(doc, "torch.")[0]]
        for c in [dict(x) for x in doc["components"]]:
            c["verdict"] = "BLOCKED"
        doc["components"] = [self._family(doc, "torch.")[0]]
        doc["verdicts"] = {"rocm_runtime": "PASS", "mineru_small_models": "BLOCKED",
                           "mineru_vlm": "BLOCKED", "mineru_pipeline": "BLOCKED",
                           "paddleocr_learned": "BLOCKED", "paddleocr_vlm": "BLOCKED",
                           "paddleocr_pipeline": "BLOCKED", "native_parsing": "NOT_RUN",
                           "combined": "FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_BLOCKED"}
        self.assertEqual(errors(inv.validate_hw_evidence(doc)), [])


if __name__ == "__main__":
    unittest.main()
