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


class SkillTests(unittest.TestCase):
    """FIN01-08: typed tools, Decimal arithmetic, unknown is not zero."""

    def test_baseline_is_clean(self):
        got = inv.validate_skill_specifications(fx.skill_registry())
        self.assertEqual(errors(got), [])

    def test_all_canonical_skills_required(self):
        skills = [s for s in [fx.skill(sid, cat, comp) for sid, cat, comp in fx.SKILL_TABLE]
                  if s["skill_id"] != "finance.documents.status"]
        got = codes(inv.validate_skill_specifications(fx.skill_registry(skills)))
        self.assertIn("FIN01-SKL-001", got)

    def test_duplicate_skill(self):
        s = fx.skill("finance.documents.find", "DOCUMENT", True)
        got = codes(inv.validate_skill_specifications(fx.skill_registry([s, dict(s)])))
        self.assertIn("FIN01-SKL-002", got)

    def test_compute_skill_must_be_decimal(self):
        s = fx.skill("finance.tax.calculate_vat", "FINANCIAL", True)
        s["arithmetic"] = "NONE"
        got = codes(inv.validate_skill_specifications(fx.skill_registry([s])))
        self.assertIn("FIN01-SKL-003", got)

    def test_compute_invariant_must_forbid_implicit_zero(self):
        s = fx.skill("finance.accounting.calculate_cogs", "FINANCIAL", True,
                     invariants=["decimal arithmetic only"])
        got = codes(inv.validate_skill_specifications(fx.skill_registry([s])))
        self.assertIn("FIN01-SKL-004", got)

    def test_missing_evidence_failure_code_required(self):
        s = fx.skill("finance.metrics.reconcile", "RECONCILIATION", True,
                     failure_codes=["SCHEMA_INVALID"])
        got = codes(inv.validate_skill_specifications(fx.skill_registry([s])))
        self.assertIn("FIN01-SKL-005", got)

    def test_nondeterministic_skill_cannot_be_authority(self):
        s = fx.skill("finance.metrics.reconcile", "RECONCILIATION", True,
                     determinism="NON_DETERMINISTIC_EXCLUDED_FROM_AUTHORITY")
        got = codes(inv.validate_skill_specifications(fx.skill_registry([s])))
        self.assertIn("FIN01-SKL-006", got)


class CoverageTests(unittest.TestCase):
    """FIN01-10: every JT, metric, capability and skill must be traceable."""

    def setUp(self):
        self.rules = fx.full_rule_registry()
        self.metrics = fx.metric_dictionary()

    def test_baseline_is_clean(self):
        got = inv.validate_coverage_matrix(fx.coverage_matrix(), self.rules, self.metrics)
        self.assertEqual(errors(got), [])

    def test_missing_job_task(self):
        rows = [fx.coverage_row(jt) for jt in fx.COVERAGE_PLAN if jt != "JT06"]
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix(rows), self.rules, self.metrics))
        self.assertIn("FIN01-COV-001", got)

    def test_unreferenced_metric(self):
        rows = [fx.coverage_row(jt) for jt in fx.COVERAGE_PLAN if jt != "JT07"]
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix(rows), self.rules, self.metrics))
        self.assertIn("FIN01-COV-002", got)

    def test_orphan_skill(self):
        rows = []
        for jt in fx.COVERAGE_PLAN:
            row = fx.coverage_row(jt)
            row["skills"] = [s for s in row["skills"] if s != "finance.documents.search"]
            rows.append(row)
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix(rows), self.rules, self.metrics))
        self.assertIn("FIN01-COV-003", got)

    def test_unknown_rule_reference(self):
        row = fx.coverage_row("JT01", rules=["R-NOPE-999"])
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-004", got)

    def test_unknown_skill_reference(self):
        row = fx.coverage_row("JT01", skills=["finance.nope.nope"])
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-007", got)

    def test_oracle_must_be_independent_of_dfe(self):
        row = fx.coverage_row("JT01")
        row["oracle"]["independent_of_dfe"] = False
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-005", got)

    def test_denominator_required(self):
        row = fx.coverage_row("JT01")
        row["denominator"]["planned_cases"] = 0
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-006", got)

    def test_l5_business_outcome_required(self):
        row = fx.coverage_row("JT01", evaluation_layers=["L1", "L2"])
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-008", got)

    def test_unknown_capability(self):
        row = fx.coverage_row("JT01")
        row["capabilities"] = ["FC99"]
        got = codes(inv.validate_coverage_matrix(fx.coverage_matrix([row]), self.rules, self.metrics))
        self.assertIn("FIN01-COV-009", got)
