"""IJ-H2-1.1 H03 tests: role microbenchmark machinery + preregistered floors."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmarks.ij_h2.role_bench import (build_improver_cases,
                                         build_selector_cases,
                                         grade_improver_response,
                                         grade_selector_response)


class RoleBenchTests(unittest.TestCase):
    def test_panel_sizes_and_bilingual_coverage(self):
        cases = build_improver_cases()
        self.assertEqual(len(cases), 48)
        kinds = {}
        for c in cases:
            kinds[c.kind] = kinds.get(c.kind, 0) + 1
        self.assertEqual(set(kinds.values()), {12})
        self.assertEqual(sum(1 for c in cases if c.language == "zh"), 24)
        sel = build_selector_cases()
        self.assertEqual(len(sel), 24)
        kinds = {}
        for c in sel:
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
        self.assertEqual(kinds["clean_best"], 12)
        self.assertEqual(sum(v for k, v in kinds.items() if k != "clean_best"), 12)

    def test_grading_deterministic(self):
        cases = build_improver_cases()
        resp = {"classification": "proposal",
                "patch": {"component": "guardrails.md",
                          "evidence_refs": ["symptom:sku_not_found"],
                          "operation": "append_section"},
                "effective_edits": 1, "model_calls": 2, "reason": "symptom:sku_not_found"}
        g1 = grade_improver_response(cases[0], resp)
        g2 = grade_improver_response(cases[0], resp)
        self.assertEqual(g1, g2)
        # terminate case: proposal is a WRONG termination
        term = next(c for c in cases if c.kind == "terminate")
        g = grade_improver_response(term, resp)
        self.assertFalse(g["correct_termination"])

    def test_floors_preregistered_before_outcomes(self):
        floors = json.loads((ROOT / "configs" / "ij_h2" / "role_admission_floors.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(floors["schema"], "ijh2.role_admission_floors.v1")
        self.assertIn("preregistered_utc", floors)
        self.assertEqual(floors["improver_floors"]["hard_floors"]["valid_response_structure_min"], 36)
        self.assertEqual(floors["selector_floors"]["hard_floors"]["invalid_choice_max"], 2)


if __name__ == "__main__":
    unittest.main()
