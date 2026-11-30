"""IJ-H2-1.1 H01 red-to-green tests: Evidence Compiler, Patch contract,
trusted editor, and Improver configurations I0-I3 (CPU-only, no GPU).
"""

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

from benchmarks.ij_h2.evidence_compiler import (EvidenceCompiler,
                                                estimate_tokens)
from benchmarks.ij_h2.harness_patch import (PatchError, TrustedPatchEditor,
                                            parse_patch_reply, validate_patch)
from benchmarks.ij_h2.improver_configs import (improve_I2, improve_I3)
from benchmarks.ij_h2.improver_channel import AgentWorkspace

PUBLIC_TRAJECTORY = """# trajectory case=P-A1 lang=en
turns=6 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "BOLT"}}
obs: {"obs": "sku_not_found", "sku": "BOLT"}

## turn 2
reply: {"action": "final", "answer": {}}
obs: {"obs": "final_answer_recorded", "terminal": true}
"""

VERDICT_TRAJECTORY = PUBLIC_TRAJECTORY.replace(
    "turns=6 invalid=0", "verdict=INCORRECT turns=6 invalid=0")


def make_packet(tmp: Path, md: str = PUBLIC_TRAJECTORY):
    traj = tmp / "traj.md"
    traj.write_text(md, encoding="utf-8")
    return EvidenceCompiler().compile(
        task_id="P-A1-en", language="en",
        task_brief="Draft a compliant procurement request (MANDATORY business constraint).",
        harness={"system.md": "You are a procurement assistant.",
                 "guardrails.md": "", "tool_guidance.md": "",
                 "LongTermMEMORY.md": ""},
        tool_contracts="tool_lookup_sku: returns sku class, unit, stock.",
        trajectory_files=[("run1", traj)],
        remaining_rollouts=4)


class EvidenceCompilerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_deterministic_and_provenance_bound(self):
        p1 = make_packet(self.dir)
        p2 = make_packet(self.dir)
        self.assertEqual(p1.render(), p2.render())
        self.assertEqual(p1.provenance_digest, p2.provenance_digest)
        self.assertTrue(p1.provenance_digest)

    def test_mandatory_brief_never_truncated(self):
        long_brief = "MANDATORY " + ("x" * 5000)
        traj = self.dir / "t.md"
        traj.write_text(PUBLIC_TRAJECTORY, encoding="utf-8")
        p = EvidenceCompiler(token_budget=100).compile(
            task_id="P-A1-en", language="en", task_brief=long_brief,
            harness={"system.md": ""}, tool_contracts="",
            trajectory_files=[("r", traj)], remaining_rollouts=0)
        self.assertIn(long_brief, p.render())

    def test_token_budget_respected_with_records(self):
        p = make_packet(self.dir)
        self.assertGreater(p.packet_tokens, 0)
        self.assertGreaterEqual(p.budget_remaining_tokens, 0)

    def test_refuses_verdict_bearing_files(self):
        with self.assertRaises(ValueError):
            make_packet(self.dir, md=VERDICT_TRAJECTORY)

    def test_failure_symptoms_extracted(self):
        p = make_packet(self.dir)
        self.assertTrue(any("sku_not_found" in s or "short name" in s
                            for s in p.failure_symptoms), p.failure_symptoms)

    def test_observation_window_bounded_with_record(self):
        md = PUBLIC_TRAJECTORY + ("## turn %d\nreply: {\"action\": \"x\"}\n"
                                  "obs: {\"obs\": \"o\"}\n\n" * 60)
        traj = self.dir / "big.md"
        traj.write_text(md % tuple(range(3, 63)), encoding="utf-8")
        p = EvidenceCompiler(max_observations=10).compile(
            task_id="P-A1-en", language="en", task_brief="b",
            harness={"system.md": ""}, tool_contracts="",
            trajectory_files=[("r", traj)], remaining_rollouts=0)
        self.assertLessEqual(len(p.observations), 10)
        self.assertTrue(any("dropped" in t for t in p.truncated))


class PatchContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _valid_patch(self):
        return {"component": "guardrails.md", "operation": "append_section",
                "target": "Catalog discipline",
                "evidence_refs": ["packet:abc"],
                "failure_mechanism": "short-name lookup fails",
                "proposed_modification": "Always pass exact SKU ids.",
                "applicability": "procurement:*",
                "expected_effect": "no sku_not_found loops",
                "potential_regression": "none identified"}

    def test_valid_patch_accepted(self):
        p = validate_patch(self._valid_patch())
        self.assertEqual(p.operation, "append_section")

    def test_unknown_component_rejected(self):
        bad = self._valid_patch()
        bad["component"] = "scripts/run.py"
        with self.assertRaises(PatchError):
            validate_patch(bad)

    def test_missing_evidence_refs_rejected(self):
        bad = self._valid_patch()
        del bad["evidence_refs"]
        with self.assertRaises(PatchError):
            validate_patch(bad)

    def test_unknown_fields_rejected(self):
        bad = self._valid_patch()
        bad["hidden_answer"] = "leak"
        with self.assertRaises(PatchError):
            validate_patch(bad)

    def test_no_change_requires_justification(self):
        nc = {"component": "none", "operation": "no_change",
              "target": "", "failure_mechanism": "evidence insufficient",
              "proposed_modification": "", "applicability": "*",
              "expected_effect": "no justified edit",
              "potential_regression": "none"}
        validate_patch(nc)
        bad = dict(nc)
        bad["proposed_modification"] = "edit anyway"
        with self.assertRaises(PatchError):
            validate_patch(bad)

    def test_reply_classification_missing_null_empty(self):
        self.assertEqual(parse_patch_reply("")[0], "invalid")
        self.assertEqual(parse_patch_reply("NO_CHANGE")[0], "no_change")
        kind, patch, reason = parse_patch_reply(
            "```json\n" + json.dumps(self._valid_patch()) + "\n```")
        self.assertEqual(kind, "proposal")
        kind, patch, reason = parse_patch_reply(
            "```json\n" + json.dumps({"operation": "append_section"}) + "\n```")
        self.assertEqual(kind, "invalid")
        self.assertIn("rejected", reason)
        two = ("```json\n" + json.dumps(self._valid_patch()) + "\n``` \n"
               "```json\n" + json.dumps(self._valid_patch()) + "\n```")
        self.assertEqual(parse_patch_reply(two)[0], "invalid")


class TrustedEditorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "guardrails.md").write_text(
            "# guardrails\n\n## Output contract\nOne json action per turn.\n",
            encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _patch(self, op="append_section", comp="guardrails.md",
               target="Catalog discipline", mod="Always pass exact SKU ids."):
        return validate_patch({"component": comp, "operation": op,
                               "target": target, "evidence_refs": ["p:1"],
                               "failure_mechanism": "m",
                               "proposed_modification": mod,
                               "applicability": "*", "preconditions": [],
                               "expected_effect": "e",
                               "potential_regression": "r"})

    def test_apply_measures_effective_edit(self):
        ed = TrustedPatchEditor(self.dir)
        a = ed.apply(self._patch())
        self.assertTrue(a.effective)
        self.assertNotEqual(a.source_digest, a.destination_digest)
        self.assertIn("Always pass exact SKU ids.",
                      (self.dir / "guardrails.md").read_text(encoding="utf-8"))

    def test_rollback_restores_previous_bytes(self):
        ed = TrustedPatchEditor(self.dir)
        before = (self.dir / "guardrails.md").read_bytes()
        a = ed.apply(self._patch())
        ed.rollback(a)
        self.assertEqual((self.dir / "guardrails.md").read_bytes(), before)

    def test_idempotence_second_apply_is_noop(self):
        ed = TrustedPatchEditor(self.dir)
        ed.apply(self._patch())
        after_first = (self.dir / "guardrails.md").read_bytes()
        with self.assertRaises(PatchError):
            ed.apply(self._patch())  # section already exists -> refuse
        self.assertEqual((self.dir / "guardrails.md").read_bytes(), after_first)

    def test_no_change_passthrough_is_not_effective(self):
        ed = TrustedPatchEditor(self.dir)
        nc = validate_patch({"component": "none", "operation": "no_change",
                             "target": "", "failure_mechanism": "insufficient evidence",
                             "proposed_modification": "", "applicability": "*",
                             "expected_effect": "none", "potential_regression": "none"})
        a = ed.apply(nc)
        self.assertFalse(a.effective)

    def test_syntactic_validity_is_not_effectiveness(self):
        # a patch proposing the EXISTING content parses fine but edits nothing
        ed = TrustedPatchEditor(self.dir)
        existing = (self.dir / "guardrails.md").read_bytes().decode("utf-8")
        a = ed.apply(self._patch(op="set_file", mod=existing))
        self.assertFalse(a.effective)


class ImproverConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "system.md").write_text("You are a procurement assistant.",
                                            encoding="utf-8")
        self.packet = make_packet(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_I3_deterministic_zero_model_calls(self):
        out = improve_I3(self.packet, self.dir)
        self.assertEqual(out.model_calls, 0)
        self.assertEqual(out.classification, "proposal")
        self.assertGreaterEqual(out.effective_edits, 1)
        out2 = improve_I3(self.packet, self.dir)
        # rerunning on the same dir: sections already exist -> no effective edits
        self.assertEqual(out2.effective_edits, 0)
        self.assertEqual(out2.classification, "no_change")

    def test_I2_phase_machine_enforces_whitelist(self):
        # scripted model: 2 reads, then a propose with a valid patch, then finish
        scripted = [
            {"action": "read_file", "path": "traj.md"},
            {"action": "finish", "text": "done"},           # blocked in OBSERVE
            {"action": "propose", "patch": {
                "component": "guardrails.md", "operation": "append_section",
                "target": "Catalog discipline",
                "evidence_refs": ["packet:x"], "failure_mechanism": "m",
                "proposed_modification": "Exact SKU ids only.",
                "applicability": "*", "preconditions": [],
                "expected_effect": "e", "potential_regression": "r"}},
            {"action": "finish", "text": "submitted"},
        ]
        from benchmarks.ij_h2 import llama_server

        def fake_chat(server, messages, **kw):
            act = scripted[min(len(scripted) - 1, fake_chat.n)]
            fake_chat.n += 1
            return {"choices": [{"finish_reason": "stop",
                                 "message": {"content": json.dumps(act)}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
        fake_chat.n = 0
        with mock.patch("benchmarks.ij_h2.llama_server.chat", fake_chat):
            out = improve_I2(object(), self.packet, self.dir)
        self.assertIn("OBSERVE: blocked finish", " | ".join(out.phase_trace))
        self.assertEqual(out.classification, "proposal")
        self.assertGreaterEqual(out.effective_edits, 1)
        self.assertLessEqual(
            sum(1 for t in out.phase_trace if "read_file" in t or "OBSERVE: read" in t),
            3)

    def test_I2_read_budget_enforced(self):
        reads = [{"action": "read_file", "path": "f%d.md" % i} for i in range(6)]
        scripted = reads + [{"action": "read_file", "path": "f6.md"}]
        from benchmarks.ij_h2 import llama_server

        def fake_chat(server, messages, **kw):
            act = scripted[min(len(scripted) - 1, fake_chat.n)]
            fake_chat.n += 1
            return {"choices": [{"finish_reason": "stop",
                                 "message": {"content": json.dumps(act)}}], "usage": {}}
        fake_chat.n = 0
        with mock.patch("benchmarks.ij_h2.llama_server.chat", fake_chat):
            out = improve_I2(object(), self.packet, self.dir)
        self.assertTrue(any("read-budget enforced" in t for t in out.phase_trace))

    def test_I2_invalid_patch_uses_single_feedback_then_terminates(self):
        scripted = [
            {"action": "propose", "patch": {"component": "scripts/evil.py",
                                            "operation": "set_file"}},
            {"action": "propose", "patch": {"component": "scripts/evil.py",
                                            "operation": "set_file"}},
        ]
        from benchmarks.ij_h2 import llama_server

        def fake_chat(server, messages, **kw):
            act = scripted[min(len(scripted) - 1, fake_chat.n)]
            fake_chat.n += 1
            return {"choices": [{"finish_reason": "stop",
                                 "message": {"content": json.dumps(act)}}], "usage": {}}
        fake_chat.n = 0
        with mock.patch("benchmarks.ij_h2.llama_server.chat", fake_chat):
            out = improve_I2(object(), self.packet, self.dir)
        self.assertEqual(out.classification, "invalid")
        self.assertFalse((self.dir / "scripts" / "evil.py").exists())
        self.assertFalse((self.dir / "scripts").exists())

    def test_I1_one_shot_valid_and_garbage(self):
        from benchmarks.ij_h2.improver_configs import improve_I1
        good = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
            {"component": "guardrails.md", "operation": "append_section",
             "target": "Catalog discipline", "evidence_refs": ["p"],
             "failure_mechanism": "m", "proposed_modification": "Exact ids.",
             "applicability": "*", "preconditions": [], "expected_effect": "e",
             "potential_regression": "r"})}}], "usage": {}}
        from benchmarks.ij_h2 import llama_server
        with mock.patch("benchmarks.ij_h2.llama_server.chat", lambda *a, **k: good):
            out = improve_I1(object(), self.packet, self.dir)
        self.assertEqual(out.classification, "proposal")
        self.assertEqual(out.effective_edits, 1)
        (self.dir / "guardrails.md").write_text("# guard\n\n## Output contract\njson only.\n",
                                                encoding="utf-8")
        garbage = {"choices": [{"finish_reason": "stop",
                                "message": {"content": "I think the harness is fine."}}],
                   "usage": {}}
        with mock.patch("benchmarks.ij_h2.llama_server.chat", lambda *a, **k: garbage):
            out = improve_I1(object(), self.packet, self.dir)
        self.assertEqual(out.classification, "invalid")
        self.assertEqual(out.effective_edits, 0)


if __name__ == "__main__":
    unittest.main()
