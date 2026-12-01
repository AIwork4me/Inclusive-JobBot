"""FIN01.2 F06.3 tier-policy tests: deterministic ladder, escalation rules,
no silent downgrade, conflict non-merging."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))

from fin01.tier_policy import (  # noqa: E402
    DocumentFacts, TierPolicyError, escalate, guard_requested_tier,
    reconcile_tier_values, select_tier)


class LadderTests(unittest.TestCase):
    def test_native_valid_first(self):
        d = select_tier(DocumentFacts(format_class="native_structured",
                                      native_data_valid=True))
        self.assertEqual(d.route, "NATIVE_ROUTE")
        self.assertTrue(d.reason_chain)

    def test_native_invalid_falls_through(self):
        d = select_tier(DocumentFacts(format_class="native_structured",
                                      native_data_valid=False,
                                      task_requires_comprehensive_evidence=True))
        self.assertEqual(d.route, "standard")

    def test_discovery_flash(self):
        d = select_tier(DocumentFacts(format_class="digital_pdf",
                                      task_is_discovery_or_preview=True))
        self.assertEqual(d.route, "flash")

    def test_office_native_flash(self):
        d = select_tier(DocumentFacts(format_class="office_native"))
        self.assertEqual(d.route, "flash")

    def test_basic_only_when_validated(self):
        d = select_tier(DocumentFacts(format_class="digital_pdf",
                                      basic_capability_validated_for_task=True))
        self.assertEqual(d.route, "basic")
        d2 = select_tier(DocumentFacts(format_class="digital_pdf",
                                       basic_capability_validated_for_task=False))
        self.assertEqual(d2.route, "standard")

    def test_comprehensive_evidence_standard(self):
        d = select_tier(DocumentFacts(format_class="scanned_pdf" if False else "scanned_image",
                                      task_requires_comprehensive_evidence=True))
        self.assertEqual(d.route, "standard")

    def test_plain_text_native_path(self):
        d = select_tier(DocumentFacts(format_class="plain_text"))
        self.assertEqual(d.route, "NATIVE_ROUTE")


class EscalationTests(unittest.TestCase):
    def test_standard_to_advanced_on_evidence_fail(self):
        d = escalate("standard", "standard_evidence_check_failed",
                     "missing payment-terms clause", True, [3, 4])
        self.assertEqual(d.route, "advanced")
        self.assertEqual(d.page_scope, "targeted:3,4")

    def test_ceiling_review_required(self):
        d = escalate("advanced", "chart_or_image_interpretation_required",
                     "chart values unverifiable", False)
        self.assertEqual(d.route, "REVIEW_REQUIRED")

    def test_unknown_trigger_rejected(self):
        with self.assertRaises(TierPolicyError):
            escalate("basic", "just_feels_right", "x", False)

    def test_missing_deficiency_rejected(self):
        with self.assertRaises(TierPolicyError):
            escalate("basic", "complex_layout_unresolved", "", False)


class GuardTests(unittest.TestCase):
    def test_no_silent_downgrade(self):
        self.assertEqual(guard_requested_tier("advanced"), "advanced")
        with self.assertRaises(TierPolicyError):
            guard_requested_tier("turbo")

    def test_ceiling_enforced(self):
        with self.assertRaises(TierPolicyError):
            guard_requested_tier("advanced", allowed_ceiling="standard")


class ReconcileTests(unittest.TestCase):
    def test_agreement(self):
        r = reconcile_tier_values({"standard": "1130.00", "advanced": "1130.00"})
        self.assertEqual(r["status"], "AGREEMENT")
        self.assertEqual(r["value"], "1130.00")

    def test_conflict_never_merged(self):
        r = reconcile_tier_values({"flash": "999.00", "standard": "1130.00"})
        self.assertEqual(r["status"], "CONFLICT")
        self.assertNotIn("value", r)
        self.assertEqual(r["adjudication"], "REVIEW_REQUIRED - no merging")


if __name__ == "__main__":
    unittest.main()
