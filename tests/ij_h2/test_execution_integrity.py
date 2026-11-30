"""IJ-H2-1.1 H00 red-to-green execution-integrity tests (CPU-only).

Each class pins one reproduced defect from evidence/IJH2/11/defect_matrix.json
and asserts the fail-closed behavior that was missing during E01-1.0:

* H2-D01  slot-level roster enforcement (out-of-scope/duplicate/altered/
          missing slots rejected; released roster consumed directly)
* H2-D02  score-blind public evidence (sentinel verdict cannot reach any
          context the Harness2 compiler copies into improver evidence)
* H2-D03  durable cross-process dispatch accounting (budget, restart,
          failures journaled) + in-run canary/breaker in the real path
* H2-D04  improver/selector trust boundaries (read-only workspaces,
          Reply.ok semantics, ambiguity rejection, raw telemetry,
          missing/null/empty distinction, NO_CHANGE separation)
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
sys.path.insert(0, str(ROOT / "scripts" / "ij_h2"))

from benchmarks.ij_h2.roster_enforcement import (  # noqa: E402
    BudgetExhaustedError, DispatchJournal, ReleasedRoster, SlotError,
    SlotGatedDispatch, load_released_roster)


def write_roster(path: Path, slots: list[dict], experiment="TEST-EXP-v1") -> Path:
    path.write_text(json.dumps({"schema": "ijh2.e01.roster.v2",
                                "experiment": experiment,
                                "slots": slots}, indent=1), encoding="utf-8")
    return path


def sample_slots() -> list[dict]:
    out = []
    for i, tid in enumerate([f"P-{c}1-en" for c in "AB"]):
        out.append({"slot_id": f"s{i + 1}", "model": "M", "arm": "A0",
                    "task_id": tid, "kind": "rollout", "repeat": "single",
                    "seed": 91001})
    out.append({"slot_id": "s3", "model": "M", "arm": "A0", "task_id": "P-A1-en",
                "kind": "stage", "repeat": "inv"})
    return out


class RosterEnforcementTests(unittest.TestCase):
    """H2-D01: exact authorized roster membership."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.roster_path = write_roster(self.dir / "roster.json", sample_slots())
        self.roster = ReleasedRoster(self.roster_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_out_of_scope_task_rejected(self):
        # the E01-1.0 defect: zh tasks absent from every release were executed
        slot = {"slot_id": "sx", "model": "M", "arm": "A0",
                "task_id": "P-A1-zh", "kind": "rollout"}
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(slot, experiment="TEST-EXP-v1",
                                       roster_digest=self.roster.digest)

    def test_duplicate_slot_rejected(self):
        slot = self.roster.iter_slots(model="M", arm="A0", kind="rollout")[0]
        self.roster.authorize_slot(slot, experiment="TEST-EXP-v1",
                                   roster_digest=self.roster.digest)
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(dict(slot), experiment="TEST-EXP-v1",
                                       roster_digest=self.roster.digest)

    def test_altered_slot_rejected(self):
        slot = {"slot_id": "s1", "model": "M", "arm": "A0",
                "task_id": "P-A1-en", "kind": "rollout", "repeat": "rep2",
                "seed": 99999}
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(slot, experiment="TEST-EXP-v1",
                                       roster_digest=self.roster.digest)

    def test_missing_required_field_rejected(self):
        slot = {"model": "M", "arm": "A0", "task_id": "P-A1-en", "kind": "rollout"}
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(slot, experiment="TEST-EXP-v1",
                                       roster_digest=self.roster.digest)

    def test_experiment_and_digest_binding(self):
        slot = sample_slots()[0]
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(slot, experiment="OTHER",
                                       roster_digest=self.roster.digest)
        with self.assertRaises(SlotError):
            self.roster.authorize_slot(slot, experiment="TEST-EXP-v1",
                                       roster_digest="0" * 64)

    def test_claim_slot_exhaustion(self):
        self.roster.claim_slot(model="M", arm="A0", task_id="P-A1-en",
                               kind="rollout")  # the only released one
        with self.assertRaises(SlotError):
            self.roster.claim_slot(model="M", arm="A0", task_id="P-A1-en",
                                   kind="rollout")

    def test_claim_slot_out_of_scope_task(self):
        with self.assertRaises(SlotError):
            self.roster.claim_slot(model="M", arm="A0", task_id="P-A1-zh",
                                   kind="rollout")

    def test_released_roster_is_the_only_dispatch_source(self):
        # the runner must see exactly the released slots, not adapter.tasks()
        released = self.roster.iter_slots(model="M", arm="A0", kind="rollout")
        self.assertEqual(len(released), 2)
        self.assertEqual({s["task_id"] for s in released},
                         {"P-A1-en", "P-B1-en"})

    def test_duplicate_slot_identity_refused_at_load(self):
        slots = sample_slots() + [dict(sample_slots()[0])]
        with self.assertRaises(SlotError):
            load_released_roster(write_roster(self.dir / "bad.json", slots))


class ScoreBlindEvidenceTests(unittest.TestCase):
    """H2-D02: private verdicts never reach public optimization evidence."""

    def _episode(self):
        from benchmarks.ij_h2.solver import EpisodeResult
        from benchmarks.ij_h2.worlds import registry
        case = next(c for c in registry.all_cases() if c["case_id"] == "P-A1")
        world = registry.build_case(case, "en")
        res = EpisodeResult(verdict="CORRECT", turns=3, invalid_actions=0)
        res.transcript = [{"turn": 1, "reply": "{}", "obs": {"obs": "sku"}}]
        return world, res

    def test_public_transcript_has_no_sentinel_verdict(self):
        from benchmarks.ij_h2.solver import transcript_markdown
        world, res = self._episode()
        pub = transcript_markdown(world, res)  # score-blind default
        self.assertNotIn("verdict=", pub)
        self.assertNotIn("CORRECT", pub)

    def test_private_transcript_keeps_verdict(self):
        from benchmarks.ij_h2.solver import private_transcript_markdown
        world, res = self._episode()
        priv = private_transcript_markdown(world, res)
        self.assertIn("verdict=CORRECT", priv)

    def test_sentinel_verdict_cannot_reach_public_evidence(self):
        # sentinel planted in the private verdict: prove it cannot appear in
        # any file the Harness2 context compiler copies (trajectory.md)
        from benchmarks.ij_h2.solver import transcript_markdown
        from benchmarks.ij_h2.worlds import registry
        case = next(c for c in registry.all_cases() if c["case_id"] == "P-A1")
        world = registry.build_case(case, "en")
        sentinel = "SENTINEL-VERDICT-7f3a"
        res = self._episode()[1]
        res.verdict = sentinel
        pub = transcript_markdown(world, res)
        self.assertNotIn(sentinel, pub)
        # the leak_globs defense alone is insufficient by design: the public
        # trajectory must be clean at the SOURCE, not excluded by filename
        self.assertNotIn("verdict", pub.splitlines()[1])

    def test_run_episode_transcript_records_finish_reason_and_usage(self):
        # H2-D03 telemetry: exact finish reasons + token usage preserved
        from benchmarks.ij_h2.solver import run_episode
        from benchmarks.ij_h2.worlds import registry

        class FakeResp:
            def __init__(self):
                self.payload = {"choices": [{"finish_reason": "stop",
                                             "message": {"content":
                                                         '{"action": "final", "answer": {}}'}}],
                                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                                "_latency_s": 0.1}

        def fake_chat(server, messages, **kwargs):
            return FakeResp().payload

        case = next(c for c in registry.all_cases() if c["case_id"] == "P-A1")
        world = registry.build_case(case, "en")
        with mock.patch("benchmarks.ij_h2.solver.llama_server.chat", fake_chat):
            res = run_episode(object(), world, "harness", seed=1)
        self.assertEqual(res.transcript[0]["finish_reason"], "stop")
        self.assertEqual(res.transcript[0]["usage"], {"prompt_tokens": 10,
                                                      "completion_tokens": 5})


class DurableAccountingTests(unittest.TestCase):
    """H2-D03: durable cross-process dispatch accounting + canary/breaker."""

    @classmethod
    def setUpClass(cls):
        # scripts/ is not a package: load the runner module from its file
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "ijh2_run_e01", ROOT / "scripts" / "ij_h2" / "run_e01.py")
        cls.run_e01 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.run_e01)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.roster_path = write_roster(self.dir / "roster.json", sample_slots())

    def tearDown(self):
        self.tmp.cleanup()

    def _journal(self):
        return DispatchJournal(self.dir / "dispatch_journal.jsonl",
                               experiment="TEST-EXP-v1",
                               release_identity="relA:3", max_dispatches=3)

    def test_cross_process_budget_enforced(self):
        j1 = self._journal()
        j2 = self._journal()  # a fresh process would build a new instance
        slot = {"slot_id": "s1", "model": "M", "arm": "A0",
                "task_id": "P-A1-en", "kind": "rollout"}
        for _ in range(3):
            j1.record_dispatch(slot, checksum="c", authority_digest="d",
                               binding={})
        with self.assertRaises(BudgetExhaustedError):
            j2.enforce_budget()

    def test_journal_survives_restart(self):
        j1 = self._journal()
        slot = {"slot_id": "s1", "model": "M", "arm": "A0",
                "task_id": "P-A1-en", "kind": "rollout"}
        j1.record_dispatch(slot, checksum="c", authority_digest="d", binding={})
        j2 = self._journal()
        self.assertEqual(j2.count_for_release(), 1)

    def test_failures_and_uncertain_attempts_persisted(self):
        j = self._journal()
        j.record_failure({"slot_id": "s1", "model": "M", "task_id": "P-A1-en",
                          "arm": "A0", "kind": "rollout"},
                         stage="episode", error="transport timeout")
        rows = j.read()
        self.assertEqual(rows[0]["outcome"], "failed")
        self.assertEqual(rows[0]["stage"], "episode")
        self.assertIn("transport timeout", rows[0]["error"])
        # failed attempts never count against the dispatched budget
        self.assertEqual(j.count_for_release(), 0)

    def test_slot_gate_order_budget_roster_auth(self):
        # auth refusal must leave no dispatched row behind
        class RefusingGate:
            def authorize_dispatch(self, slot):
                raise RuntimeError("EAE checksum failed")

        gate = SlotGatedDispatch(
            roster=ReleasedRoster(self.roster_path),
            journal=self._journal(), auth_gate=RefusingGate())
        slot = {"slot_id": "s1", "model": "M", "arm": "A0",
                "task_id": "P-A1-en", "kind": "rollout"}
        with self.assertRaises(RuntimeError):
            gate.dispatch(slot, experiment="TEST-EXP-v1")
        self.assertEqual(gate.journal.count_for_release(), 0)

    def test_breaker_opens_after_three_failures(self):
        RunBreaker = self.run_e01.RunBreaker
        b = RunBreaker(self.dir)
        slot = {"model": "M", "arm": "A0", "task_id": "P-A1-en"}
        b.record_failure(slot, "conn reset")
        b.record_failure(slot, "conn reset")
        b.check_open()  # still closed
        b.record_failure(slot, "conn reset")
        with self.assertRaises(RuntimeError):
            b.check_open()  # OPEN after 3 consecutive failures
        self.assertTrue(b.cb.is_open)

    def test_breaker_reset_by_success(self):
        RunBreaker = self.run_e01.RunBreaker
        b = RunBreaker(self.dir)
        slot = {"model": "M", "arm": "A0", "task_id": "P-A1-en"}
        b.record_failure(slot, "e1")
        b.record_failure(slot, "e2")
        b.record_success()
        b.record_failure(slot, "e3")
        b.record_failure(slot, "e4")
        b.check_open()  # counter reset by the success, only 2 consecutive

    def test_inproc_canary_sweeps_real_legs(self):
        # continuous canary in the REAL execution path: fresh witness sweep
        run_inproc_canary = self.run_e01.run_inproc_canary
        rep = run_inproc_canary(self.dir)
        self.assertTrue(rep["passed"], rep)
        self.assertGreaterEqual(rep["witness_positive"], 15)
        self.assertTrue(rep["mutation_all_detected"])
        self.assertEqual(rep["gt_verdict"], "VALID")
        log = self.dir / "canary_inproc.jsonl"
        self.assertTrue(log.is_file())


class ImproverTrustBoundaryTests(unittest.TestCase):
    """H2-D04: selector/reflection read-only, ok-semantics, ambiguity."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "candidates").mkdir()
        (self.dir / "candidates" / "A.md").write_text("# deliverable A")

    def tearDown(self):
        self.tmp.cleanup()

    def test_selector_workspace_genuinely_read_only(self):
        from benchmarks.ij_h2.improver_channel import AgentWorkspace
        ws = AgentWorkspace(self.dir, read_only=True)
        obs = ws.apply({"action": "write_file", "path": "evil.md",
                        "content": "x"})
        self.assertEqual(obs["obs"], "rejected")
        self.assertFalse((self.dir / "evil.md").exists())

    def test_reflection_workspace_read_only_at_boundary(self):
        from benchmarks.ij_h2.improver_channel import AgentWorkspace
        ws = AgentWorkspace(self.dir, read_only=True)
        obs = ws.apply({"action": "write_file", "path": "candidates/A.md",
                        "content": "tampered"})
        self.assertEqual(obs["obs"], "rejected")
        self.assertEqual((self.dir / "candidates" / "A.md").read_text(),
                         "# deliverable A")

    def test_missing_null_empty_distinction(self):
        from benchmarks.ij_h2.improver_channel import AgentWorkspace
        ws = AgentWorkspace(self.dir)
        obs_missing = ws.apply({"action": "write_file", "path": "a.md"})
        self.assertEqual(obs_missing["error"], "missing_argument")
        obs_null = ws.apply({"action": "write_file", "path": "a.md",
                             "content": None})
        self.assertEqual(obs_null["error"], "null_argument")
        obs_empty = ws.apply({"action": "write_file", "path": "a.md",
                              "content": ""})
        self.assertEqual(obs_empty["obs"], "written")
        self.assertTrue(obs_empty["empty"])
        rd_missing = ws.apply({"action": "read_file"})
        self.assertEqual(rd_missing["error"], "missing_argument")

    def test_finish_without_text_is_not_ok(self):
        from benchmarks.ij_h2.improver_channel import classify_proposal
        self.assertFalse(classify_proposal(
            {"finished": True, "finish_kind": "empty", "text": ""})["ok"])
        self.assertFalse(classify_proposal(
            {"finished": True, "finish_kind": "null", "text": ""})["ok"])
        self.assertFalse(classify_proposal(
            {"finished": True, "finish_kind": "missing", "text": ""})["ok"])
        self.assertFalse(classify_proposal(
            {"finished": False, "finish_kind": "ok", "text": "x"})["ok"])

    def test_no_change_distinct_from_failed_and_invalid(self):
        from benchmarks.ij_h2.improver_channel import classify_proposal
        nc = classify_proposal({"finished": True, "finish_kind": "ok",
                                "text": "no justified edit: NO_CHANGE"})
        self.assertEqual(nc["kind"], "no_change")
        self.assertTrue(nc["ok"])
        prop = classify_proposal({"finished": True, "finish_kind": "ok",
                                  "text": "<edits>...</edits><experience>...</experience>"},
                                 expected_blocks=("edits", "experience"))
        self.assertEqual(prop["kind"], "proposal")
        bad = classify_proposal({"finished": True, "finish_kind": "ok",
                                 "text": "notes without blocks"},
                                expected_blocks=("edits", "experience"))
        self.assertEqual(bad["kind"], "invalid")

    def test_ambiguous_reply_rejected_not_first_fragment(self):
        from benchmarks.ij_h2.improver_channel import parse_improver_action
        two_json = ('{"action": "read_file", "path": "a.md"}\n'
                    '{"action": "write_file", "path": "b.md", "content": "x"}')
        out = parse_improver_action(two_json)
        self.assertIsNotNone(out)
        self.assertTrue(out.get("__ambiguous__"))
        mixed = ('{"action": "finish", "text": "done"}\n'
                 '<tool_call><function=finish><parameter=text>also done</parameter></tool_call>')
        out = parse_improver_action(mixed)
        self.assertTrue(out.get("__ambiguous__"))

    def test_single_fragments_still_parse(self):
        from benchmarks.ij_h2.improver_channel import parse_improver_action
        single = parse_improver_action('{"action": "list_files"}')
        self.assertEqual(single.get("action"), "list_files")
        xml = parse_improver_action(
            '<tool_call><function=tool_read_file>'
            '<parameter=path>task.md</parameter></tool_call>')
        self.assertEqual(xml.get("action"), "read_file")
        self.assertEqual(xml.get("path"), "task.md")

    def test_raw_telemetry_preserved(self):
        from benchmarks.ij_h2.improver_channel import RawCallLog
        log_path = self.dir / "raw.jsonl"
        raw = RawCallLog(log_path)
        resp = {"choices": [{"finish_reason": "length",
                             "message": {"content": "partial"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7,
                          "total_tokens": 18},
                "_latency_s": 0.4}
        raw.record(label="P-A1-en.propose", kind="propose",
                   request=[{"role": "system", "content": "s"}], response=resp)
        row = json.loads(log_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["finish_reason"], "length")
        self.assertEqual(row["usage"]["completion_tokens"], 7)
        self.assertEqual(row["raw_request"][0]["role"], "system")
        self.assertEqual(row["raw_response_content"], "partial")


if __name__ == "__main__":
    unittest.main()
