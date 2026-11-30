"""IJ-NANO-14A reasoning-capture extension tests (AUTH-0, CPU only).

Covers the P1-F1 runner extension: reasoning-policy flag mapping,
reasoning-channel extraction in telemetry, content-addressed reasoning
artifact persistence with raw-text stripping, and the experiment-
identity guard (renderer digest must differ from the sealed 48H
digest). No GPU, no server, no network: HTTP is monkeypatched.
"""
import json
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmarks.ij_nano.n03h import campaign as campaign_mod
from benchmarks.ij_nano.n03h.transport import (ChatTransport,
                                               REASONING_POLICY_FLAGS,
                                               renderer_digest)

SEALED_48H_RENDERER_SHA = ("e5943794644ae98ea4c12c7da719684e282d3d979"
                           "c364febc77af52de6516384")


def _fake_response(content="final answer", reasoning="thinking hard",
                   reasoning_tokens=None, finish="stop"):
    message = {"role": "assistant", "content": content}
    if reasoning is not None:
        message["reasoning_content"] = reasoning
    usage = {"prompt_tokens": 10, "completion_tokens": 5,
             "total_tokens": 15}
    if reasoning_tokens is not None:
        usage["completion_tokens_details"] = {
            "reasoning_tokens": reasoning_tokens}
    return {"choices": [{"message": message, "finish_reason": finish}],
            "usage": usage}


class ReasoningPolicyMapping(unittest.TestCase):
    def test_all_preregistered_policies_present(self):
        self.assertEqual(sorted(REASONING_POLICY_FLAGS),
                         ["T0", "T1", "T2-128", "T2-256", "T2-512",
                          "T2-64"])

    def test_t0_is_flag_free_and_reproduces_sealed_config(self):
        # T0 must add nothing on top of the frozen context flags
        self.assertEqual(REASONING_POLICY_FLAGS["T0"], [])

    def test_t1_disables_thinking(self):
        self.assertEqual(REASONING_POLICY_FLAGS["T1"],
                         ["--reasoning", "off"])

    def test_t2_budgets_use_the_native_flag(self):
        for n in (64, 128, 256, 512):
            self.assertEqual(REASONING_POLICY_FLAGS[f"T2-{n}"],
                             ["--reasoning-budget", str(n)])

    def test_unknown_policy_rejected(self):
        with self.assertRaises(ValueError):
            ChatTransport("m", pathlib.Path("w.gguf"), 1,
                          pathlib.Path("."), reasoning_policy="T9")


class ReasoningExtraction(unittest.TestCase):
    def _transport(self):
        tr = ChatTransport.__new__(ChatTransport)
        tr.alias = "m"
        tr.lora_file = None
        tr.reasoning_policy = "T2-64"
        tr.base = "http://127.0.0.1:1"
        return tr

    def test_reasoning_captured_into_telemetry(self):
        tr = self._transport()
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=_fake_response(reasoning="thoughts",
                                                    reasoning_tokens=4)):
            content, tele = tr.submit({"public_payload": {
                "instruction": "x", "a": "b"}})
        self.assertEqual(content, "final answer")
        self.assertEqual(tele["reasoning_policy"], "T2-64")
        self.assertEqual(tele["reasoning_chars"], len("thoughts"))
        self.assertEqual(tele["reasoning_tokens_observable"], 4)
        self.assertEqual(tele["reasoning_content"], "thoughts")
        self.assertEqual(
            tele["actual_provider_request"]["reasoning_policy"], "T2-64")

    def test_no_reasoning_channel_is_backward_compatible(self):
        tr = self._transport()
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=_fake_response(reasoning=None)):
            content, tele = tr.submit({"public_payload": {
                "instruction": "x"}})
        self.assertEqual(content, "final answer")
        self.assertNotIn("reasoning_content", tele)
        self.assertEqual(tele["reasoning_chars"], 0)
        self.assertIsNone(tele["reasoning_tokens_observable"])


class ReasoningPersistence(unittest.TestCase):
    def _campaign(self, tmp):
        camp = campaign_mod.Campaign.__new__(campaign_mod.Campaign)
        camp.workdir = tmp
        return camp

    def test_reasoning_persisted_content_addressed_and_stripped(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            camp = self._campaign(tmp)
            tele = {"reasoning_content": "chain of thought",
                    "reasoning_chars": 16}
            note = camp._persist_reasoning("t1", "LFM3-1.7B", "chat",
                                           "n03-C02-project-d00", tele)
            self.assertNotIn("reasoning_content", tele)
            self.assertIn("reasoning_artifact_sha256", note)
            sha = note["reasoning_artifact_sha256"]
            f = tmp / "artifacts_reasoning" / f"{sha[:24]}.json"
            self.assertTrue(f.is_file())
            art = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(art["reasoning_content"],
                             "chain of thought")
            self.assertEqual(art["model"], "LFM3-1.7B")
            self.assertNotIn("expected", json.dumps(art))

    def test_absent_reasoning_writes_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            camp = self._campaign(tmp)
            note = camp._persist_reasoning("t1", "m", "chat", "c", {})
            self.assertEqual(note, {})
            self.assertFalse((tmp / "artifacts_reasoning").exists())


class ExperimentIdentityGuard(unittest.TestCase):
    def test_renderer_digest_changed_since_sealed_48h(self):
        # the capture extension is an intentional identity change; the
        # sealed 48H digest must never be reproduced by the 14A tree
        self.assertNotEqual(renderer_digest(), SEALED_48H_RENDERER_SHA)


if __name__ == "__main__":
    unittest.main()
