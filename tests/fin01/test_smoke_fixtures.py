"""FIN01-09 smoke fixtures: does the blueprint actually determine an answer?

These tests are the only place the toy oracle and the hand-computed expectations meet.
They are deliberately small. Their purpose is to fail loudly if the declared metric
semantics are ambiguous, not to measure any model.
"""

import json
import pathlib
import sys
import unittest
from decimal import Decimal

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from fin01.oracle_toy import evaluate  # noqa: E402


class SmokeFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "datasets/FIN001/fixtures/FIN01_SMOKE_FIXTURES.json"
        cls.fixture = json.loads(cls.path.read_text(encoding="utf-8"))

    def effective(self, case):
        """Case facts inherit the fixture header defaults for period and VAT rate."""
        out = dict(case)
        out.setdefault("period", self.fixture["period"])
        out.setdefault("vat_rate", self.fixture["vat_rate"])
        return out

    def test_fixture_is_labelled_synthetic(self):
        self.assertEqual(self.fixture["classification"], "SYNTHETIC_FIXTURE")
        self.assertIn("NOT", self.fixture["NOT_A_BENCHMARK"])
        self.assertEqual(self.fixture["case_count"], len(self.fixture["cases"]))

    def test_every_case_matches_its_hand_computed_expectation(self):
        for case in self.fixture["cases"]:
            cid = case["case_id"]
            with self.subTest(case=cid):
                got = evaluate(self.effective(case))
                for metric, expected in case["expected"].items():
                    self.assertIn(metric, got, cid + " missing metric " + metric)
                    actual = got[metric]
                    self.assertEqual(actual["status"], expected["status"], cid + " " + metric + " status")
                    if expected["value"] is None:
                        self.assertIsNone(actual["value"], cid + " " + metric + " should be None")
                    else:
                        self.assertIsNotNone(actual["value"], cid + " " + metric + " unexpectedly None")
                        self.assertEqual(Decimal(actual["value"]), Decimal(expected["value"]),
                                         cid + " " + metric + " value")

    def test_amounts_are_strings_not_floats(self):
        for case in self.fixture["cases"]:
            value = case["facts"].get("contract_value")
            if value is not None:
                self.assertIsInstance(value, str)

    def test_unknown_is_never_zero(self):
        case = next(c for c in self.fixture["cases"] if c["case_id"] == "S02")
        got = evaluate(self.effective(case))
        self.assertIsNone(got["M04"]["value"])
        self.assertEqual(got["M04"]["status"], "MISSING_EVIDENCE")

    def test_zero_denominator_yields_unavailable(self):
        case = next(c for c in self.fixture["cases"] if c["case_id"] == "S06")
        got = evaluate(self.effective(case))
        self.assertEqual(got["M04"]["value"], Decimal("0.00"))
        self.assertIsNone(got["M10_MARGIN"]["value"])


if __name__ == "__main__":
    unittest.main()
