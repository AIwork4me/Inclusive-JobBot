"""Witness tests: adaptive cognitive budget controller (order 21-22).

Structural guarantees: the input contract excludes hidden answers;
selection is deterministic; transfer-audit use requires a frozen
table; the policy vocabulary matches the benchmarks-side frozen
mapping (drift guard). CPU-only.
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from nanoagent.core.cognitive_budget import (  # noqa: E402
    AdaptiveCognitiveBudgetController, CognitivePolicy,
    PolicyObservables, POLICY_VOCABULARY)


def _obs(**kw):
    base = dict(model_identity="LFM3-1.7B",
                public_task_category="planning",
                output_representation="native",
                input_length_tokens=400,
                visible_constraint_count=2,
                available_tool_count=0,
                observable_dependency_depth=2,
                prior_permitted_state="none",
                resources_available=True)
    base.update(kw)
    return PolicyObservables(**base)


class InputContractGuards(unittest.TestCase):
    def test_observables_have_exactly_the_order_21_fields(self):
        self.assertEqual(
            {f for f in PolicyObservables.__slots__},
            {"model_identity", "public_task_category",
             "output_representation", "input_length_tokens",
             "visible_constraint_count", "available_tool_count",
             "observable_dependency_depth", "prior_permitted_state",
             "resources_available"})

    def test_hidden_answer_has_no_channel(self):
        # slots: a prohibited kwarg must be structurally impossible
        with self.assertRaises(TypeError):
            _obs(expected_answer="E_TIMEOUT")
        with self.assertRaises(TypeError):
            _obs(evaluator_label="CORRECT")

    def test_non_observables_input_rejected(self):
        c = AdaptiveCognitiveBudgetController()
        with self.assertRaises(TypeError):
            c.select_for_development({"public_task_category": "planning"})


class DeterminismGuards(unittest.TestCase):
    def test_same_inputs_same_policy(self):
        c = AdaptiveCognitiveBudgetController()
        o = _obs()
        p1 = c.select_for_development(o)
        p2 = c.select_for_development(o)
        self.assertEqual(p1, p2)

    def test_load_monotone_default_ladder(self):
        c = AdaptiveCognitiveBudgetController()
        low = c.select_for_development(
            _obs(observable_dependency_depth=0,
                 visible_constraint_count=0,
                 input_length_tokens=100, available_tool_count=0))
        high = c.select_for_development(
            _obs(observable_dependency_depth=5,
                 visible_constraint_count=4,
                 input_length_tokens=2000, available_tool_count=2))
        self.assertEqual(low.reasoning_policy, "T1")
        self.assertEqual(high.reasoning_policy, "T2-256")


class FreezeDiscipline(unittest.TestCase):
    def test_transfer_audit_requires_freeze(self):
        c = AdaptiveCognitiveBudgetController()
        with self.assertRaises(RuntimeError):
            c.select_for_transfer_audit(_obs())

    def test_freeze_then_no_retools(self):
        c = AdaptiveCognitiveBudgetController()
        c.set_policy_table({"planning": CognitivePolicy("T2-256")})
        d = c.freeze()
        self.assertTrue(len(d), 64)
        with self.assertRaises(RuntimeError):
            c.set_policy_table({"planning": CognitivePolicy("T1")})
        # frozen selection uses the table
        p = c.select_for_transfer_audit(_obs())
        self.assertEqual(p.reasoning_policy, "T2-256")
        self.assertEqual(p.policy_class, "B3")

    def test_table_entries_must_be_policies(self):
        c = AdaptiveCognitiveBudgetController()
        with self.assertRaises(TypeError):
            c.set_policy_table({"planning": "T2-256"})


class VocabularyDriftGuard(unittest.TestCase):
    def test_policy_vocabulary_matches_benchmarks_mapping(self):
        from benchmarks.ij_nano.n03h.transport import \
            REASONING_POLICY_FLAGS
        self.assertEqual(sorted(POLICY_VOCABULARY),
                         sorted(REASONING_POLICY_FLAGS))

    def test_invalid_policy_rejected(self):
        with self.assertRaises(ValueError):
            CognitivePolicy("T9")
        with self.assertRaises(ValueError):
            CognitivePolicy("T1", generation_budget=999)


if __name__ == "__main__":
    unittest.main()
