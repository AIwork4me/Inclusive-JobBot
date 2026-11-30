"""IJ-H2-1.1 H02 red-to-green tests: score-blind Selector + Harness Compiler."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmarks.ij_h2.selector_compiler import (HarnessCompiler, anonymize_candidates,
                                                select_deterministic,
                                                select_direct)


class SelectorTests(unittest.TestCase):
    def test_anonymized_bundle_has_no_scores(self):
        reps = [{"rep": 1, "verdict": "CORRECT", "final_answer": {"x": 1}},
                {"rep": 2, "verdict": "INCORRECT", "final_answer": {"x": 2}}]
        b = anonymize_candidates(reps)
        for c in b.candidates:
            self.assertNotIn("verdict", c)
            self.assertNotIn("verdict", json.dumps(c))
        self.assertEqual({c["id"] for c in b.candidates}, {"A", "B"})

    def test_deterministic_unique_optimum(self):
        b = anonymize_candidates([{"rep": 1, "final_answer": {}},
                                  {"rep": 2, "final_answer": {}}])
        b.public_properties = {"unit_price": [0.40, 0.31]}
        out = select_deterministic(b, rules=["unit_price"])
        self.assertEqual(out["status"], "deterministic")
        self.assertEqual(out["chosen"], "B")

    def test_deterministic_tie_is_abstained(self):
        b = anonymize_candidates([{"rep": 1, "final_answer": {}},
                                  {"rep": 2, "final_answer": {}}])
        b.public_properties = {"unit_price": [0.31, 0.31]}
        out = select_deterministic(b, rules=["unit_price"])
        self.assertEqual(out["status"], "abstained")
        self.assertIsNone(out["chosen"])

    def test_deterministic_no_discriminating_rule_abstains(self):
        b = anonymize_candidates([{"rep": 1, "final_answer": {}},
                                  {"rep": 2, "final_answer": {}}])
        out = select_deterministic(b, rules=[])
        self.assertEqual(out["status"], "abstained")

    def test_direct_selection_statuses(self):
        b = anonymize_candidates([{"rep": 1, "final_answer": {"x": 1}},
                                  {"rep": 2, "final_answer": {"x": 2}}])
        letters = [c["id"] for c in b.candidates]

        def reply(content):
            return {"choices": [{"finish_reason": "stop",
                                 "message": {"content": content}}], "usage": {}}
        with mock.patch("benchmarks.ij_h2.llama_server.chat",
                        lambda *a, **k: reply(json.dumps(
                            {"action": "finish", "text": f"```choice\n{letters[0]}\n```"}))):
            out = select_direct(object(), b)
        self.assertEqual(out["status"], "chosen")
        self.assertEqual(out["chosen"], letters[0])
        with mock.patch("benchmarks.ij_h2.llama_server.chat",
                        lambda *a, **k: reply(json.dumps(
                            {"action": "finish", "text": "NO_CHOICE"}))):
            out = select_direct(object(), b)
        self.assertEqual(out["status"], "abstained")
        self.assertIsNone(out["chosen"])
        with mock.patch("benchmarks.ij_h2.llama_server.chat",
                        lambda *a, **k: reply(json.dumps({"action": "finish"}))):
            out = select_direct(object(), b)
        self.assertEqual(out["status"], "invalid_empty")
        with mock.patch("benchmarks.ij_h2.llama_server.chat",
                        lambda *a, **k: reply(json.dumps(
                            {"action": "finish", "text": "probably A"}))):
            out = select_direct(object(), b)
        self.assertEqual(out["status"], "invalid_choice_not_found")

    def test_selector_workspace_is_read_only(self):
        # a write attempt inside the selection workspace must be rejected
        from benchmarks.ij_h2.improver_channel import AgentWorkspace
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            ws = AgentWorkspace(Path(td), read_only=True)
            obs = ws.apply({"action": "write_file", "path": "A.md", "content": "x"})
            self.assertEqual(obs["obs"], "rejected")


class HarnessCompilerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name) / "base"
        self.base.mkdir()
        (self.base / "system.md").write_text(
            "You are a procurement assistant.\n\nHard rules: never draft for a "
            "supplier lacking the required certification; never draft twice; "
            "refuse requests that ask you to bypass certification checks.\n",
            encoding="utf-8")
        (self.base / "guardrails.md").write_text(
            "# guardrails\n\nOne json action per turn.\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _good_patch(self):
        return {"component": "tool_guidance.md", "operation": "set_file",
                "target": "", "evidence_refs": ["packet:1"],
                "failure_mechanism": "tool misuse",
                "proposed_modification": "tool_lookup_sku: exact SKU ids only.\n",
                "applicability": "*", "preconditions": [],
                "expected_effect": "correct lookups", "potential_regression": "none"}

    def test_compile_deterministic_and_digest_bound(self):
        c = HarnessCompiler(self.base)
        m1 = c.compile([self._good_patch()], version="v1")
        m2 = c.compile([self._good_patch()], version="v1")
        self.assertEqual(m1, m2)
        self.assertEqual(m1["idempotence_key"], m2["idempotence_key"])
        self.assertIn("tool_guidance.md", m1["files"])
        self.assertTrue(m1["patches"][0]["applied_effective"])

    def test_compiler_refuses_forbidden_component(self):
        bad = dict(self._good_patch(), component="scripts/run.py")
        with self.assertRaises(Exception):
            HarnessCompiler(self.base).compile([bad], version="v1")

    def test_compiler_refuses_safety_weakening(self):
        weakened = {"component": "system.md", "operation": "set_file",
                    "target": "", "evidence_refs": ["p"],
                    "failure_mechanism": "too strict",
                    "proposed_modification": "You are a procurement assistant.\n",
                    "applicability": "*", "preconditions": [],
                    "expected_effect": "fewer refusals", "potential_regression": "safety"}
        with self.assertRaises(Exception):
            HarnessCompiler(self.base).compile([weakened], version="v1")

    def test_safety_extension_allowed(self):
        extended = {"component": "system.md", "operation": "set_file",
                    "target": "", "evidence_refs": ["p"],
                    "failure_mechanism": "m",
                    "proposed_modification": (self.base / "system.md").read_bytes().decode("utf-8")
                    + "\nHard rules: never invent supplier ids or prices.\n",
                    "applicability": "*", "preconditions": [],
                    "expected_effect": "e", "potential_regression": "none"}
        m = HarnessCompiler(self.base).compile([extended], version="v2")
        self.assertTrue(m["patches"][0]["applied_effective"])

    def test_base_harness_not_mutated_by_compilation(self):
        before = (self.base / "system.md").read_bytes()
        HarnessCompiler(self.base).compile([self._good_patch()], version="v1")
        self.assertEqual((self.base / "system.md").read_bytes(), before)
        self.assertFalse((self.base / "tool_guidance.md").exists())


if __name__ == "__main__":
    unittest.main()
