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


class KnowledgeSourceTests(unittest.TestCase):
    """FIN01-06/07: an AI guess must never become statutory truth."""

    def test_baseline_is_clean(self):
        self.assertEqual(errors(inv.validate_knowledge_sources(fx.source_inventory(), fx.reference_policy())), [])

    def test_duplicate_source_id(self):
        doc = fx.source_inventory([fx.source(), fx.source()])
        self.assertIn("FIN01-KNW-001", codes(inv.validate_knowledge_sources(doc, fx.reference_policy())))

    def test_invalid_effective_period(self):
        src = fx.source(effective_from="2026-01-01", effective_to="2025-01-01")
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([src]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-002", got)

    def test_unfetched_source_cannot_be_reviewed(self):
        src = fx.source(fetched=False, review_status="DRAFT_READY")
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([src]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-003", got)

    def test_ai_generated_knowledge_cannot_be_authoritative(self):
        src = fx.source(evidence_level="E5", review_status="INDEPENDENTLY_REVIEWED")
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([src]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-004", got)

    def test_supersession_must_reference_existing_source(self):
        src = fx.source(effective_to="2026-01-01", superseded_by="MOF-999")
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([src]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-005", got)

    def test_supersession_must_not_overlap(self):
        old = fx.source(source_id="MOF-001", effective_to="2027-01-01")
        new = fx.source(source_id="MOF-002", effective_from="2026-06-01")
        old["superseded_by"] = "MOF-002"
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([old, new]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-007", got)

    def test_reference_profile_mismatch(self):
        src = fx.source()
        src["applicability"]["reference_profile"] = "SOME-OTHER-PROFILE"
        got = codes(inv.validate_knowledge_sources(fx.source_inventory([src]), fx.reference_policy()))
        self.assertIn("FIN01-KNW-006", got)


class ReferencePolicyTests(unittest.TestCase):
    def test_baseline_is_clean(self):
        self.assertEqual(errors(inv.validate_reference_policy(fx.reference_policy(), fx.source_inventory())), [])

    def test_missing_rounding(self):
        pol = fx.reference_policy()
        del pol["rounding"]
        self.assertIn("FIN01-POL-003", codes(inv.validate_reference_policy(pol, fx.source_inventory())))

    def test_unknown_source_reference(self):
        pol = fx.reference_policy(source_refs=[{"source_id": "MOF-404"}])
        self.assertIn("FIN01-POL-004", codes(inv.validate_reference_policy(pol, fx.source_inventory())))

    def test_source_takes_effect_after_policy_start(self):
        src = fx.source(effective_from="2026-06-01")
        pol = fx.reference_policy()
        got = codes(inv.validate_reference_policy(pol, fx.source_inventory([src])))
        self.assertIn("FIN01-POL-005", got)

    def test_independent_review_requires_reviewer(self):
        pol = fx.reference_policy(review_status="INDEPENDENTLY_REVIEWED")
        got = codes(inv.validate_reference_policy(pol, fx.source_inventory()))
        self.assertIn("FIN01-POL-006", got)


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.sources = fx.source_inventory()
        self.metrics = fx.metric_dictionary()

    def test_baseline_is_clean(self):
        got = inv.validate_rule_registry(fx.rule_registry(), self.sources, self.metrics)
        self.assertEqual(errors(got), [])

    def test_rule_needs_authoritative_source(self):
        r = fx.rule(source_refs=[{"source_id": "MOF-404", "locator": "x"}])
        got = codes(inv.validate_rule_registry(fx.rule_registry([r]), self.sources, self.metrics))
        self.assertIn("FIN01-RUL-001", got)

    def test_unknown_metric(self):
        r = fx.rule(metrics=["M99"])
        got = codes(inv.validate_rule_registry(fx.rule_registry([r]), self.sources, self.metrics))
        self.assertIn("FIN01-RUL-002", got)

    def test_established_rule_cannot_rest_on_ai_generated_source(self):
        src = fx.source(evidence_level="E5", review_status="REVIEW_PENDING", fetched=True)
        r = fx.rule()
        got = codes(inv.validate_rule_registry(fx.rule_registry([r]), fx.source_inventory([src]), self.metrics))
        self.assertIn("FIN01-RUL-003", got)

    def test_review_required_rule_cannot_emit_verified(self):
        r = fx.rule(uncertainty="REVIEW_REQUIRED")
        got = codes(inv.validate_rule_registry(fx.rule_registry([r]), self.sources, self.metrics))
        self.assertIn("FIN01-RUL-005", got)

    def test_conflicting_rules_are_detected(self):
        a = fx.rule(rule_id="R-REV-001", metrics=["M04"])
        b = fx.rule(rule_id="R-REV-002", metrics=["M04"],
                    action={"kind": "BLOCK", "deterministic": True, "output_status": "MISSING_EVIDENCE"})
        got = codes(inv.validate_rule_registry(fx.rule_registry([a, b]), self.sources, self.metrics))
        self.assertIn("FIN01-RUL-004", got)

    def test_non_overlapping_rules_do_not_conflict(self):
        a = fx.rule(rule_id="R-REV-001", metrics=["M04"], effective={"from": "2021-01-01", "to": "2024-12-31"})
        b = fx.rule(rule_id="R-REV-002", metrics=["M04"], effective={"from": "2025-01-01", "to": None},
                    action={"kind": "BLOCK", "deterministic": True, "output_status": "MISSING_EVIDENCE"})
        got = codes(inv.validate_rule_registry(fx.rule_registry([a, b]), self.sources, self.metrics))
        self.assertNotIn("FIN01-RUL-004", got)
