"""IJ-NANO-14A R-0 Runner integrity tests (AUTH-0, CPU only).

Reproduces (red) and then locks in (green) the seven Runner integrity
defects R0-D01..R0-D07 from docs/IJNANO_14A_R0_MISSION_ORDER.md at the
consumer revision that first executes the released
``N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1`` roster.

No GPU, no server, no network: HTTP and transports are faked; the real
pinned EAE (pin 1bff10d) is exercised only in subprocess helpers (one
EAE pin revision per process, same rule as test_n03h_bootstrap).
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmarks.ij_nano.n03h import campaign as campaign_mod   # noqa: E402
from benchmarks.ij_nano.n03h import eae as eae_mod             # noqa: E402
from benchmarks.ij_nano.n03h.transport import (                # noqa: E402
    ChatTransport, REASONING_POLICY_FLAGS)

R0_SCOPE = "AUTH-1-R0"
R0_RELEASE_CHECKSUM = ("452cf6b3eb207bc234db507e91b82a10c94f4905421eeb8"
                       "9c27cf6e1e1d5aaa4")
R0_ROSTER_DIGEST = ("0ad89739cba4c018a2cb75f7abd53170989c0d3c4cb51e88a"
                    "dcf88906b01d0fa")
R0_SLOT_COUNT = 48
NL = chr(10)

# released per-model/per-policy counts (diagnostic_roster.json)
PER_POLICY = {"T0": 3, "T1": 3, "T2-64": 2, "T2-128": 2, "T2-256": 3,
              "T2-512": 3}


def r0_roster_slots():
    ev = (eae_mod._pin_paths("1bff10d")["pin"] / "evidence" / "IJEVAL" /
          "N14A_R0" / "diagnostic_roster.json")
    return json.loads(ev.read_text(encoding="utf-8"))["slots"]


class _FakeBreaker:
    def __init__(self):
        self.is_open = False

    def may_dispatch(self, tid):
        return None

    def register_dispatch(self, tid):
        return None

    def complete_dispatch(self, tid):
        return None

    def open(self, reason="", affected_scope=""):
        self.is_open = True


def bare_campaign(scope=R0_SCOPE, workdir=None):
    """Campaign skeleton without EAE bootstrap (plan/identity tests)."""
    camp = campaign_mod.Campaign.__new__(campaign_mod.Campaign)
    camp.scope = scope
    camp.roster_slots = r0_roster_slots()
    camp.workdir = pathlib.Path(workdir or tempfile.mkdtemp())
    camp.experiment_id = eae_mod.SCOPES[scope]["experiment_id"]
    camp.dispatch_budget = len(camp.roster_slots)
    camp.port_base = 8230
    camp.weights_root = ROOT          # paths resolve but files absent
    camp.identity_version = "v2" if scope in \
        campaign_mod.IDENTITY_V2_SCOPES else "legacy"
    camp.roster_digest = R0_ROSTER_DIGEST
    camp.retry_allowance = 0
    camp._weight_sha_cache = {"MiniCPM5-2B": "w", "LFM3-1.7B": "w",
                              "Qwen3.5-2B": "w"}
    camp.dispatch_ledger = None
    camp.reasoning_policy = None
    camp.breaker = _FakeBreaker()
    camp.session = _FakeSession(camp.workdir)
    camp.canary = _FakeCanary()
    camp._eae = _fake_eae(camp)
    camp.state = {"physical_attempts": 0, "completed_trial_ids": [],
                  "quarantine_transport": 0,
                  "consecutive_transport_failures": 0,
                  "blocks_done": 0, "paused": False}
    return camp


class _FakeTransport:
    """Records construction identity + submissions; never touches the
    network. When ``_digest`` is bound (by the campaign's own identity
    computation) it simulates a CORRECTLY configured transport;
    otherwise its digest matches nothing (mismatch controls)."""

    instances = []

    def __init__(self, label="fake", policy="T0", fail=False,
                 responses=None):
        self.label = label
        self.alias = label
        self.reasoning_policy = policy
        self.started = True
        self.fail = fail
        self.responses = list(responses or [])
        self.calls = 0
        self._digest = None
        type(self).instances.append(self)

    def identity_digest(self):
        if self._digest is not None:
            return self._digest
        return "digest:" + self.label + ":" + self.reasoning_policy

    def runtime_identity(self):
        return {"model": self.label, "reasoning_policy":
                self.reasoning_policy}

    def start(self):
        return {"health": "ok"}

    def stop(self):
        self.started = False

    def submit(self, case):
        self.calls += 1
        if self.fail:
            raise ConnectionError("fake transport failure")
        if self.responses:
            return self.responses.pop(0)
        return "answer", {}


def _wire_response(content="final", reasoning=None, finish="stop",
                   reasoning_tokens=None, drop_choices=False,
                   raw_reasoning="keep"):
    message = {"role": "assistant", "content": content}
    if raw_reasoning == "keep" and reasoning is not None:
        message["reasoning_content"] = reasoning
    usage = {"prompt_tokens": 10, "completion_tokens": 5,
             "total_tokens": 15}
    if reasoning_tokens is not None:
        usage["completion_tokens_details"] = {
            "reasoning_tokens": reasoning_tokens}
    body = {"usage": usage}
    if not drop_choices:
        body["choices"] = [{"message": message, "finish_reason": finish}]
    return body


# ---------------------------------------------------------------------------
# R0-D01 authoritative roster preservation
# ---------------------------------------------------------------------------
class TestR0D01RosterPreservation(unittest.TestCase):
    def test_plan_preserves_all_48_released_slots(self):
        camp = bare_campaign()
        plan = camp.execution_plan()
        rows = [t for b in plan for t in b["trials"]]
        self.assertEqual(len(rows), R0_SLOT_COUNT)
        self.assertEqual(sorted(t["slot"] for t in rows),
                         list(range(1, R0_SLOT_COUNT + 1)))

    def test_plan_membership_exactly_equals_released_roster(self):
        camp = bare_campaign()
        plan = camp.execution_plan()
        rows = [t for b in plan for t in b["trials"]]
        released = {s["slot"]: s for s in camp.roster_slots}
        self.assertEqual(len(rows), len(released))
        for t in rows:
            s = released[t["slot"]]
            self.assertEqual(t["case_id"], s["case_id"])
            self.assertEqual(t["model"], s["model"])
            self.assertEqual(t["reasoning_policy"], s["reasoning_policy"])
            self.assertEqual(t["protocol"], s["protocol"])
            self.assertEqual(t["probe_purpose"], s["probe_purpose"])

    def test_plan_per_model_and_per_policy_counts(self):
        camp = bare_campaign()
        rows = [t for b in camp.execution_plan() for t in b["trials"]]
        by_model = {}
        for t in rows:
            by_model.setdefault(t["model"], {}).setdefault(
                t["reasoning_policy"], 0)
            by_model[t["model"]][t["reasoning_policy"]] += 1
        self.assertEqual(sorted(by_model),
                         sorted(["MiniCPM5-2B", "LFM3-1.7B",
                                 "Qwen3.5-2B"]))
        for model, counts in by_model.items():
            self.assertEqual(counts, PER_POLICY, model)
        self.assertEqual(sum(sum(c.values()) for c in by_model.values()),
                         R0_SLOT_COUNT)

    def test_resume_refuses_when_roster_diverges_from_freeze(self):
        # the execution-time roster must equal the roster the campaign
        # state was created with; dropping a released slot after the
        # freeze must refuse (R0-D01: never execute a divergent plan)
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp._init_run_state(roster_digest=R0_ROSTER_DIGEST)
        camp.roster_slots = camp.roster_slots[:-1]   # one slot dropped
        camp.roster_digest = eae_mod.sha256_file(
            eae_mod._pin_paths("1bff10d")["pin"] / "evidence" /
            "IJEVAL" / "N14A_R0" / "diagnostic_roster.json")
        # simulate a mutated roster file: digest no longer matches state
        camp.roster_digest = "f" * 64
        with self.assertRaises(RuntimeError):
            camp.resume_integrity_check()

    def test_legacy_single_policy_rosters_keep_balanced_rotation(self):
        camp = bare_campaign()
        camp.roster_slots = [{"case_id": f"c{i:03d}",
                              "model": ["m1", "m2", "m3"][i % 3]}
                             for i in range(120)]
        plan = camp.execution_plan()
        self.assertEqual(len(plan), 6)          # 120 cases / 20 per block
        first = plan[0]["trials"]
        self.assertEqual(first[0]["case_id"], first[1]["case_id"])
        self.assertEqual(len({t["model"] for t in first[:3]}), 3)


# ---------------------------------------------------------------------------
# R0-D02 per-slot reasoning-policy binding + transport identity
# ---------------------------------------------------------------------------
class TestR0D02PolicyBinding(unittest.TestCase):
    def setUp(self):
        ChatTransport.instances = []

    def _campaign_with_fake_transports(self, tmp):
        camp = bare_campaign(workdir=tmp)
        return camp

    def test_transport_identity_digest_distinguishes_configs(self):
        from benchmarks.ij_nano.n03h.transport import runtime_identity_digest
        a = runtime_identity_digest(model="m", weights_sha="w1",
                                    reasoning_policy="T0")
        b = runtime_identity_digest(model="m", weights_sha="w1",
                                    reasoning_policy="T1")
        c = runtime_identity_digest(model="m", weights_sha="w2",
                                    reasoning_policy="T0")
        d = runtime_identity_digest(model="m", weights_sha="w1",
                                    reasoning_policy="T0")
        self.assertNotEqual(a, b)               # policy changes identity
        self.assertNotEqual(a, c)               # weights change identity
        self.assertEqual(a, d)                  # deterministic

    def test_mismatched_transport_fails_closed_before_dispatch(self):
        from benchmarks.ij_nano.n03h.campaign import TransportMismatch
        camp = self._campaign_with_fake_transports(tempfile.mkdtemp())
        tr = _FakeTransport(label="m", policy="T0")
        slot_t1 = next(s for s in camp.roster_slots
                       if s["reasoning_policy"] == "T1" and
                       s["model"] == "MiniCPM5-2B")
        with self.assertRaises(TransportMismatch):
            camp._bind_transport(slot_t1, tr)   # T0 transport for T1 slot
        self.assertEqual(tr.calls, 0)           # nothing dispatched

    def test_dispatch_uses_slot_policy_not_campaign_global(self):
        import tempfile
        tmp = tempfile.mkdtemp()
        camp = self._campaign_with_fake_transports(tmp)
        constructed = []

        class _RecordingTransport:
            instances = constructed

            def __init__(self, model_alias, weights_path, port, workdir,
                         lora_file=None, reasoning_policy="T0"):
                self.alias = model_alias
                self.reasoning_policy = reasoning_policy
                self.port = port
                self.started = False
                self.constructed_with = reasoning_policy
                type(self).instances.append(self)

            def start(self):
                self.started = True
                return {"health": "ok", "offload": "offloaded 33/33 GPUs"}

            def launch_flags(self):
                return REASONING_POLICY_FLAGS[self.reasoning_policy]

            def identity_digest(self):
                from benchmarks.ij_nano.n03h.transport import \
                    runtime_identity_digest
                return runtime_identity_digest(
                    model=self.alias, weights_sha="w",
                    reasoning_policy=self.reasoning_policy)

            def submit(self, case):
                return "answer", {}

        slot_t1 = next(s for s in camp.roster_slots
                       if s["slot"] == 3)       # MiniCPM C02 T1
        with mock.patch.object(campaign_mod, "ChatTransport",
                               _RecordingTransport):
            with mock.patch.object(campaign_mod.eae_mod, "sha256_file",
                                   return_value="h"):
                try:
                    camp._start_transport_for_slot(slot_t1)
                except RuntimeError:
                    pass                        # offload guard outcome
        self.assertEqual(len(constructed), 1)
        # the transport was constructed with the SLOT's policy, not a
        # campaign-global default
        self.assertEqual(constructed[0].constructed_with, "T1")

    def test_t2_budget_transport_flags_differ(self):
        self.assertNotEqual(REASONING_POLICY_FLAGS["T2-64"],
                            REASONING_POLICY_FLAGS["T2-256"])


# ---------------------------------------------------------------------------
# R0-D03 complete trial identity
# ---------------------------------------------------------------------------
class TestR0D03TrialIdentity(unittest.TestCase):
    def test_all_48_slot_keys_unique(self):
        camp = bare_campaign()
        rows = [t for b in camp.execution_plan() for t in b["trials"]]
        keys = [camp._trial_key(t) for t in rows]
        self.assertEqual(len(set(keys)), R0_SLOT_COUNT)

    def test_completed_t0_does_not_suppress_t1_same_case_model(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp.state = {"physical_attempts": 0, "completed_trial_ids": [],
                      "paused": False}
        s_t0 = next(s for s in camp.roster_slots
                    if s["slot"] == 1)          # MiniCPM C02 T0
        s_t1 = next(s for s in camp.roster_slots
                    if s["slot"] == 3)          # MiniCPM C02 T1
        self.assertNotEqual(camp._trial_key(s_t0), camp._trial_key(s_t1))
        camp.state["completed_trial_ids"].append(camp._trial_key(s_t0))
        self.assertNotIn(camp._trial_key(s_t1),
                         camp.state["completed_trial_ids"])

    def test_completed_t2_64_does_not_suppress_t2_256(self):
        camp = bare_campaign()
        s64 = next(s for s in camp.roster_slots if s["slot"] == 5)
        s256 = next(s for s in camp.roster_slots if s["slot"] == 9)
        self.assertNotEqual(camp._trial_key(s64), camp._trial_key(s256))

    def test_repeat_slot_keeps_own_identity(self):
        camp = bare_campaign()
        primary = next(s for s in camp.roster_slots if s["slot"] == 9)
        repeat = next(s for s in camp.roster_slots if s["slot"] == 13)
        self.assertEqual(primary["case_id"], repeat["case_id"])
        self.assertEqual(primary["model"], repeat["model"])
        self.assertEqual(primary["reasoning_policy"],
                         repeat["reasoning_policy"])
        self.assertNotEqual(camp._trial_key(primary),
                            camp._trial_key(repeat))

    def test_identity_digest_moves_with_every_identity_param(self):
        from benchmarks.ij_nano.n03h.campaign import trial_identity_digest
        base = dict(experiment_version="v2", experiment_id="E",
                    roster_digest="R", slot=1, case_id="c", model="m",
                    reasoning_policy="T0", repeat_index=1, seed=42,
                    capture_id="cap1", evaluator_id="ev1",
                    generation_budget=1024, protocol="chat",
                    weights_sha="w", runtime_sha="r", backend="vulkan",
                    renderer="rd", sampling={"temperature": 0})
        d0 = trial_identity_digest(**base)
        for field, value in [
                ("slot", 2), ("case_id", "c2"), ("model", "m2"),
                ("reasoning_policy", "T1"), ("repeat_index", 2),
                ("seed", 43), ("capture_id", "cap2"),
                ("evaluator_id", "ev2"), ("generation_budget", 2048),
                ("weights_sha", "w2"), ("runtime_sha", "r2"),
                ("renderer", "rd2")]:
            changed = dict(base)
            changed[field] = value
            self.assertNotEqual(
                d0, trial_identity_digest(**changed),
                f"identity digest did not move when {field} changed")
        self.assertEqual(d0, trial_identity_digest(**base))


# ---------------------------------------------------------------------------
# R0-D04 wire evidence preservation
# ---------------------------------------------------------------------------
class TestR0D04WireEvidence(unittest.TestCase):
    def _transport(self):
        tr = ChatTransport.__new__(ChatTransport)
        tr.alias = "m"
        tr.lora_file = None
        tr.reasoning_policy = "T2-64"
        tr.base = "http://127.0.0.1:1"
        return tr

    def _submit(self, **kw):
        tr = self._transport()
        body = _wire_response(**kw)
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=body):
            return tr.submit({"public_payload": {"instruction": "x"}})

    def test_reasoning_field_states_distinguished(self):
        # NONEMPTY
        _, tele = self._submit(reasoning="thinking hard")
        self.assertEqual(tele["reasoning_field_state"], "FIELD_NONEMPTY")
        # EMPTY_STRING
        _, tele = self._submit(reasoning="")
        self.assertEqual(tele["reasoning_field_state"],
                         "FIELD_EMPTY_STRING")
        # NULL
        _, tele = self._submit(reasoning=None, raw_reasoning="null",
                               )
        tr = self._transport()
        body = _wire_response(reasoning=None, raw_reasoning="null")
        body["choices"][0]["message"]["reasoning_content"] = None
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=body):
            _, tele = tr.submit({"public_payload": {"instruction": "x"}})
        self.assertEqual(tele["reasoning_field_state"], "FIELD_NULL")
        # ABSENT
        _, tele = self._submit(reasoning=None)
        self.assertEqual(tele["reasoning_field_state"], "FIELD_ABSENT")
        # INVALID_TYPE
        tr = self._transport()
        body = _wire_response()
        body["choices"][0]["message"]["reasoning_content"] = 7
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=body):
            _, tele = tr.submit({"public_payload": {"instruction": "x"}})
        self.assertEqual(tele["reasoning_field_state"],
                         "FIELD_INVALID_TYPE")

    def test_content_field_states_distinguished(self):
        _, tele = self._submit(content="")
        self.assertEqual(tele["content_field_state"], "FIELD_EMPTY_STRING")
        tr = self._transport()
        body = _wire_response()
        body["choices"][0]["message"].pop("content")
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=body):
            _, tele = tr.submit({"public_payload": {"instruction": "x"}})
        self.assertEqual(tele["content_field_state"], "FIELD_ABSENT")

    def test_raw_request_and_response_preserved(self):
        body = _wire_response(reasoning="t")
        tr = self._transport()
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=body) as pj:
            _, tele = tr.submit({"public_payload": {"instruction": "x"}})
        self.assertEqual(tele["raw_response"], body)
        sent = pj.call_args[0][2]
        self.assertEqual(tele["raw_request"], sent)
        self.assertIn("messages", tele["raw_request"])

    def test_truncation_and_missing_response_states(self):
        _, tele = self._submit(finish="length")
        self.assertEqual(tele["response_state"], "RESPONSE_TRUNCATED")
        tr = self._transport()
        with mock.patch("benchmarks.ij_nano.n03h.transport.post_json",
                        return_value=_wire_response(drop_choices=True)):
            _, tele = tr.submit({"public_payload": {"instruction": "x"}})
        self.assertEqual(tele["response_state"], "RESPONSE_MISSING")

    def test_missing_token_telemetry_is_not_zero(self):
        _, tele = self._submit(reasoning="t")
        self.assertIsNone(tele["reasoning_tokens_observable"])

    def test_capture_implementation_identity_recorded(self):
        _, tele = self._submit(reasoning="t")
        self.assertTrue(tele.get("capture_implement_id"))
        from benchmarks.ij_nano.n03h.transport import CAPTURE_IMPLEMENT_ID
        self.assertEqual(tele["capture_implement_id"],
                         CAPTURE_IMPLEMENT_ID)


# ---------------------------------------------------------------------------
# R0-D05 dispatch limits + physical attempt accounting
# ---------------------------------------------------------------------------
class TestR0D05DispatchAccounting(unittest.TestCase):
    def _ledger(self, tmp, limit=48):
        from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
        return DispatchLedger(pathlib.Path(tmp) / "dispatch_ledger.json",
                              limit=limit)

    def test_every_physical_attempt_is_counted(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger(td)
            for i in range(3):
                it = led.reserve("slot-1", purpose="benchmark")
                led.begin_send(it)
                led.record(it, "RESPONSE_RECEIVED")
            self.assertEqual(led.physical_attempts(), 3)

    def test_dispatch_49_refused_under_48(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger(td, limit=48)
            for i in range(48):
                it = led.reserve(f"slot-{i}", purpose="benchmark")
                led.begin_send(it)
                led.record(it, "RESPONSE_RECEIVED")
            from benchmarks.ij_nano.n03h.dispatch import \
                DispatchBudgetExhausted
            with self.assertRaises(DispatchBudgetExhausted):
                led.reserve("slot-49", purpose="benchmark")

    def test_retry_is_not_free(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger(td, limit=48)
            # one slot, two failed physical attempts then one success:
            # all three consume budget
            for _ in range(2):
                it = led.reserve("slot-1", purpose="benchmark")
                led.begin_send(it)
                led.record(it, "UNCERTAIN")
            it = led.reserve("slot-1", purpose="benchmark")
            led.begin_send(it)
            led.record(it, "RESPONSE_RECEIVED")
            self.assertEqual(led.physical_attempts(), 3)
            self.assertEqual(led.remaining(), 45)

    def test_uncertain_never_classified_as_never_executed(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger(td)
            it = led.reserve("slot-1", purpose="benchmark")
            led.begin_send(it)
            led.record(it, "UNCERTAIN")
            rec = led.intent(it)
            self.assertEqual(rec["state"], "UNCERTAIN")
            self.assertNotEqual(rec["state"], "NOT_EXECUTED")

    def test_r0_campaign_makes_a_single_physical_attempt_per_slot(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp._init_run_state()
        from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
        camp.dispatch_ledger = DispatchLedger(
            tmp / "dispatch_ledger.json",
            limit=camp.dispatch_budget)
        camp.retry_allowance = 0
        tr = _FakeTransport(label="MiniCPM5-2B", policy="T0", fail=True)
        slot = next(s for s in camp.roster_slots if s["slot"] == 1)
        camp._ensure_transport = lambda s, ts: tr
        outcome = camp._execute_slot(slot, outcome_only=True)
        self.assertEqual(tr.calls, 1)           # exactly one POST
        self.assertEqual(outcome["disposition"], "UNCERTAIN")
        self.assertNotIn(camp._trial_key(slot),
                         camp.state["completed_trial_ids"])
        # the consumed allowance stays consumed
        self.assertEqual(camp.dispatch_ledger.physical_attempts(), 1)

    def test_no_retry_under_r0_release(self):
        camp = bare_campaign()
        self.assertEqual(camp.retry_allowance, 0)


# ---------------------------------------------------------------------------
# R0-D06 resume + checkpoint correctness
# ---------------------------------------------------------------------------
class TestR0D06Resume(unittest.TestCase):
    def _ledger_with(self, td, begin_send):
        from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
        led = DispatchLedger(pathlib.Path(td) / "dispatch_ledger.json",
                             limit=48)
        it = led.reserve("slot-1", purpose="benchmark")
        if begin_send:
            led.begin_send(it)
        return led

    def test_reserved_unsent_intent_is_voided_on_resume(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger_with(td, begin_send=False)
            led.save()
            from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
            led2 = DispatchLedger(pathlib.Path(td) / "dispatch_ledger.json",
                                  limit=48)
            reconciled = led2.resume_reconcile()
            self.assertEqual(reconciled["voided"], 1)
            rec = led2.intent(led2.intents()[0]["intent_id"])
            # reserved WITHOUT begin_send is provably unsent
            self.assertEqual(rec["state"], "VOID")

    def test_voided_reservation_restores_budget(self):
        with tempfile.TemporaryDirectory() as td:
            from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
            p = pathlib.Path(td) / "dispatch_ledger.json"
            led = DispatchLedger(p, limit=1)
            it = led.reserve("slot-1", purpose="benchmark")
            led.save()
            led2 = DispatchLedger(p, limit=1)
            led2.resume_reconcile()
            # the VOID intent no longer blocks the budget
            it2 = led2.reserve("slot-1", purpose="benchmark")
            led2.begin_send(it2)
            self.assertEqual(led2.physical_attempts(), 2)
            from benchmarks.ij_nano.n03h.dispatch import \
                DispatchBudgetExhausted
            with self.assertRaises(DispatchBudgetExhausted):
                led2.reserve("slot-1", purpose="benchmark")

    def test_dispatched_unresponded_intent_is_uncertain_on_resume(self):
        with tempfile.TemporaryDirectory() as td:
            led = self._ledger_with(td, begin_send=True)
            led.save()
            from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
            p = pathlib.Path(td) / "dispatch_ledger.json"
            led2 = DispatchLedger(p, limit=48)
            led2.resume_reconcile()
            rec = led2.intent(led2.intents()[0]["intent_id"])
            self.assertEqual(rec["state"], "UNCERTAIN")

    def test_resume_refuses_roster_digest_mismatch(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp._init_run_state(roster_digest="a" * 64)
        camp.roster_digest = "b" * 64
        with self.assertRaises(RuntimeError):
            camp.resume_integrity_check()

    def test_resume_does_not_redispatch_completed_slots(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp._init_run_state(roster_digest=R0_ROSTER_DIGEST)
        s1 = next(s for s in camp.roster_slots if s["slot"] == 1)
        camp.state["completed_trial_ids"].append(camp._trial_key(s1))
        built = []

        def fake_start(slot):
            built.append(slot["slot"])
            tr = _FakeTransport(label=slot["model"],
                                policy=slot["reasoning_policy"])
            # simulate a CORRECTLY configured transport: its identity
            # digest is computed by the campaign's own binding rule
            tr._digest = camp._slot_transport_identity(slot)
            return tr

        camp._start_transport_for_slot = fake_start
        camp.run(max_blocks=1)
        self.assertNotIn(1, built)              # completed slot not re-run
        self.assertGreater(len(built), 0)       # other slots executed


# ---------------------------------------------------------------------------
# R0-D07 real EAE consumer integration (subprocess: one pin/process)
# ---------------------------------------------------------------------------
class TestR0D07EAEIntegration(unittest.TestCase):
    def _probe(self, extra):
        lines = [
            "import sys; sys.path.insert(0, r'%s')" % ROOT,
            "from benchmarks.ij_nano.n03h import eae as e",
            "from benchmarks.ij_nano.n03.authorization import (RunRequest,",
            "    validate_against)",
            "bt = e.bootstrap('AUTH-1-R0')",
            "ident = bt['identity']",
            "req = RunRequest(experiment_id=ident['experiment_id'],",
            "                 dataset_digest=ident['dataset_digest'],",
            "                 roster_digest=ident['roster_digest'],",
            "                 primitives=frozenset(ident['primitives']),",
            "                 protocols=frozenset(ident['protocols']),",
            "                 models=frozenset(ident['models']),",
            "                 eae_revision=ident['eae_revision'],",
            "                 auth_level=ident['auth_level'])",
            "auth = bt['gate'].authorize_physical(req)",
            "validate_against(auth, req)",
        ] + extra + [
            "print('OK')",
        ]
        return subprocess.run(
            [sys.executable, "-c", NL.join(lines)], capture_output=True,
            encoding="utf-8", errors="replace", timeout=300, cwd=str(ROOT))

    def test_r0_release_checksum_reproduces_at_pin(self):
        r = self._probe(["assert auth.checksum == '%s', auth.checksum"
                         % R0_RELEASE_CHECKSUM])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_recheck_refuses_after_durable_revocation(self):
        r = self._probe([
            "import eval_assurance.compat.execution_authorization as ea",
            "ea.REVOCATIONS.revoke(auth.certificate_ref)",
            "try:",
            "    bt['provider'].recheck(auth)",
            "except Exception as e:",
            "    print('REFUSED', type(e).__name__); sys.exit(0)",
            "print('ACCEPTED_AFTER_REVOCATION'); sys.exit(3)",
        ])
        if r.returncode == 3:
            self.fail("provider.recheck accepted an authorization whose "
                      "certificate was revoked (cached-boolean hazard)")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("REFUSED", r.stdout)

    def test_admission_records_scope_pin_revision(self):
        camp = bare_campaign()
        seen_rev = {}

        def fake_verify_pin(rev=None):
            seen_rev["rev"] = rev
            return {"pin_rev": rev, "files_verified": 0}

        with mock.patch.object(campaign_mod.eae_mod, "verify_pin",
                               side_effect=fake_verify_pin):
            adm = camp.admission()
        self.assertEqual(seen_rev["rev"], "1bff10d",
                         "admission must verify the scope's own pin")
        self.assertEqual(adm["eae_pin"]["pin_rev"], "1bff10d")


# ---------------------------------------------------------------------------
# shared fake EAE context for in-process campaign run-loop tests
# ---------------------------------------------------------------------------
class _FakeGate:
    def authorize_physical(self, request):
        from benchmarks.ij_nano.n03.authorization import (
            ExecutionAuthorization)
        return ExecutionAuthorization(
            scope={"primitives": ["C02", "C04"], "protocols": ["chat"],
                   "models": ["MiniCPM5-2B", "LFM3-1.7B", "Qwen3.5-2B"]},
            dataset_digest="d" * 64, roster_digest=R0_ROSTER_DIGEST,
            eae_revision="1.1.1", certificate_ref="fake",
            auth_level="AUTH-1", issued_by="fake",
            qualifying_class="EAE", payload={},
        ).with_checksum()


class _FakeProvider:
    def recheck(self, auth):
        return None


class _FakeCanary:
    def preflight(self):
        return []

    def on_trial(self, tid):
        return []

    class _F:
        passed = True
        family = "f"
        positive_checks = 1
        negative_checks = 1

    def before_seal(self):
        return [self._F()]


class _FakeSession:
    def __init__(self, workdir):
        self.workdir = workdir
        self.quarantine = []
        self.canary_controls = []
        self.trials = {}

    def load(self):
        return False

    def save(self):
        return None

    def run_trial(self, case, expectation, response, model="m",
                  protocol="chat", slot=None):
        from collections import namedtuple
        R = namedtuple("R", "classification production_verdict "
                       "reference_verdict typed_match")
        tid = f"{case.get('case_id')}|{model}|{protocol}"
        if slot is not None:
            tid += f"|slot{slot}"
        self.trials[tid] = {"classification": "CORRECT"}
        return R("CORRECT", "-", "-", False)

    def verify(self):
        return []

    def replay(self, case, expectation, model, protocol, slot=None):
        return {"matches_recorded": True}


def _fake_eae(camp):
    cases = {s["case_id"]: {"case_id": s["case_id"],
                            "primitive": s["primitive"],
                            "family": s["family"],
                            "language": s["language"],
                            "public_payload": {"instruction": "x"}}
             for s in camp.roster_slots}
    return {
        "identity": {
            "experiment_id": camp.experiment_id,
            "dataset_digest": "d" * 64,
            "roster_digest": R0_ROSTER_DIGEST,
            "primitives": ["C02", "C04"], "protocols": ["chat"],
            "models": ["MiniCPM5-2B", "LFM3-1.7B", "Qwen3.5-2B"],
            "eae_revision": "1.1.1", "auth_level": "AUTH-1",
            "dispatch_limits": {"max_trials": 48},
        },
        "gate": _FakeGate(), "provider": _FakeProvider(),
        "canary": _FakeCanary(), "cases_by_id": cases,
        "expectations": {}, "legs": "a",
    }


# ---------------------------------------------------------------------------
# fault-injection recovery: crash after RESPONSE_RECEIVED, before
# completion persistence (order sections 9 / 60: offline evidence
# recovery, never a duplicate physical dispatch)
# ---------------------------------------------------------------------------
class TestR0CrashRecovery(unittest.TestCase):
    def _session_class(self):
        sys.path.insert(0, str(eae_mod.PIN_SRC))
        from benchmarks.ij_nano.n03h.session_b import \
            SlotAwareDualPathSession
        return SlotAwareDualPathSession

    def test_slot_aware_session_evaluates_batch_a_legs(self):
        import tempfile
        # pins the regression for the live fault hit at slot 1: the
        # slot-aware session must evaluate through the pinned module
        # legs (no _evaluate_dual_leg AttributeError)
        S = self._session_class()
        with tempfile.TemporaryDirectory() as td:
            sess = S(pathlib.Path(td))
            case = {"case_id": "c", "primitive": "C22",
                    "public_payload": {"instruction": "x"}}
            res = sess.run_trial(case, {"case_id": "c",
                                        "expected": {}},
                                 "- is_error: true", model="m",
                                 protocol="chat", slot=1)
            self.assertTrue(hasattr(res, "classification"))

    def test_resume_recovers_response_received_slot_offline(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp())
        camp = bare_campaign(workdir=tmp)
        camp._init_run_state(roster_digest=R0_ROSTER_DIGEST)
        from benchmarks.ij_nano.n03h.dispatch import DispatchLedger
        led = DispatchLedger(tmp / "dispatch_ledger.json", limit=48)
        camp.dispatch_ledger = led
        slot = next(s for s in camp.roster_slots if s["slot"] == 1)
        tid = camp._trial_key(slot)
        # simulate the crash: response received, wire artifact
        # persisted, NO result row, NO completed credit
        intent = led.reserve(tid, purpose="benchmark")
        led.begin_send(intent)
        led.record(intent, "RESPONSE_RECEIVED")
        raw_response = _wire_response(content="final answer",
                                      reasoning="thoughts")
        wdir = tmp / "artifacts_wire"
        wdir.mkdir()
        blob = json.dumps({"trial_id": tid, "raw_request": {},
                           "raw_response": raw_response},
                          ensure_ascii=False, sort_keys=True).encode(
                              "utf-8")
        digest = hashlib.sha256(blob).hexdigest()
        (wdir / f"{digest[:24]}.json").write_text(
            blob.decode("utf-8"), encoding="utf-8")
        camp.state["physical_attempts"] = 1
        camp._set_slot_state(tid, "RESPONSE_RECEIVED")
        # resume: the slot must be completed OFFLINE from the wire
        # artifact with ZERO new physical dispatches
        built = []
        camp._start_transport_for_slot = lambda s: built.append(
            s["slot"]) or _FakeTransport()
        before = led.physical_attempts()
        outcome = camp._execute_slot(slot)
        self.assertEqual(outcome["disposition"], "EVALUATED_RECOVERED")
        self.assertIn(tid, camp.state["completed_trial_ids"])
        self.assertEqual(led.physical_attempts(), before,
                         "recovery must not consume a new dispatch")
        self.assertEqual(built, [], "no server may be started")
        rows = [json.loads(l) for l in
                (tmp / "results.jsonl").read_text(
                    encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["dispatch_intent"], intent)
        self.assertTrue(rows[0].get("recovered_from_wire_artifact"))
        self.assertEqual(rows[0]["classification"], "CORRECT")


if __name__ == "__main__":
    unittest.main()
