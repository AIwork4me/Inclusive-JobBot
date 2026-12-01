"""FIN01.2 F02.4 negative controls for the fail-closed admission engine.

Every control uses a deterministic FAKE child process (no GPU, no MinerU):
these are ENGINE controls proving the runner/evaluator reject each tamper
class. They are not physical evidence and are labelled as such.

Controls map to the mission F02.4 list; red = the FIN01.1 runner accepted or
miscounted the equivalent scenario (see WAVE0_HISTORICAL_AUDIT.json).
"""

import json
import pathlib
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts/fin001"))

from fin01.admission import (  # noqa: E402
    AttemptLedger, AttemptVerdicts, OracleContract, derive_backend_verdict,
    evaluate_against_oracle, summary_verdict)
from f02_admission_run import run_attempt  # noqa: E402

FAKE_CHILD = r'''
import json, os, sys, tempfile
doc, tier, out, run_id, attempt_id = sys.argv[1:6]
mode = os.environ.get("FAKE_MODE", "ok")
if mode == "crash_before_write":
    sys.exit(3)
rec = {"path": doc, "tier": tier, "status": "FUNCTIONAL_OUTPUT",
       "run_id": run_id, "attempt_id": attempt_id,
       "pages": 3, "blocks": 10, "middle_chars": 5000, "seconds": 0.1,
       "backend_profile": {}, "serialized_text": os.environ.get("FAKE_TEXT", ""),
       "critical_fields": json.loads(os.environ.get("FAKE_FIELDS", "{}")),
       "table_cells": json.loads(os.environ.get("FAKE_CELLS", "[]"))}
if mode == "stale_no_write":
    sys.exit(0)          # exits fine but writes nothing (stale file stays)
if mode == "wrong_echo":
    rec["attempt_id"] = "OTHER:RUN:a001"
if mode == "fail_status":
    rec["status"] = "FAIL_EMPTY"
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(out))
with os.fdopen(fd, "w") as fh:
    json.dump(rec, fh)
os.replace(tmp, out)
sys.exit(0)
'''


class EngineControlBase(unittest.TestCase):
    """label: ENGINE CONTROL (fake child; not physical evidence)"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = pathlib.Path(self.tmp.name)
        self.child = self.base / "fake_child.py"
        self.child.write_text(FAKE_CHILD, encoding="utf-8")
        self.docs = self.base / "dev_docs" / "synthetic"
        self.docs.mkdir(parents=True)
        self.artifact = self.docs / "doc.pdf"
        self.artifact.write_bytes(b"%PDF-fixture-contents-v1")
        self.ledger = AttemptLedger(self.base / "ledger.jsonl")
        self.attempts = self.base / "attempts"
        self.oracle = OracleContract(
            slot_id=1,
            expected={"page_count": 3,
                      "critical_fields": [
                          {"name": "total_amount", "value": "1130.00"},
                          {"name": "currency", "value": "CNY"}],
                      "table_cells": [{"value": "Q1"}, {"value": "1200"}],
                      "required_evidence": ["payment terms: net 30"]},
            source="synthetic fixture ledger (independent)")
        self.authz = REPO / "contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json"
        self.doc = {"path": str(self.artifact), "kind": "invoice",
                    "stratum": "S3_SYNTHETIC"}

    _UNSET = object()

    def run_one(self, run_id="T1", mode="ok", oracle=_UNSET, env_extra=None):
        import os
        import subprocess
        # run_attempt spawns subprocess with env=ENV; FAKE_MODE must ride along
        import f02_admission_run as runner_mod
        orig_env = dict(runner_mod.ENV)
        runner_mod.ENV.update(env_extra or {})
        try:
            rec = run_attempt(
                run_id=run_id, slot_id=1, doc=self.doc,
                roster_dir=self.docs, child_script=self.child,
                attempts_dir=self.attempts, ledger=self.ledger,
                authz_registry=self.authz,
                oracle=self.oracle if oracle is EngineControlBase._UNSET else oracle,
                environment_id="ENGINE_CONTROL", model_manifest_digest="fake",
                venv_py=None, python_exe=sys.executable, timeout_s=60)
        finally:
            runner_mod.ENV.clear()
            runner_mod.ENV.update(orig_env)
        return rec


class C1PlausibleWrongContent(EngineControlBase):
    def test_wrong_amount_fails_quality(self):
        rec = self.run_one(env_extra={
            "FAKE_FIELDS": json.dumps({"total_amount": "999.00", "currency": "CNY"}),
            "FAKE_TEXT": "payment terms: net 30",
            "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "1200"}])})
        self.assertEqual(rec["verdicts"]["functional"], "FUNCTIONAL_OUTPUT")
        self.assertEqual(rec["verdicts"]["quality"], "FAIL")
        self.assertEqual(rec["summary"], "QUALITY_FAIL")


class C2MissingPage(EngineControlBase):
    def test_page_count_mismatch(self):
        rec = self.run_one(env_extra={
            "FAKE_FIELDS": json.dumps({"total_amount": "1130.00", "currency": "CNY"}),
            "FAKE_TEXT": "payment terms: net 30",
            "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "1200"}])})
        # oracle expects page_count 5 while fake child reports 3
        oracle5 = OracleContract(slot_id=1,
                                 expected={"page_count": 5}, source="t")
        rec5 = self.run_one(oracle=oracle5, env_extra={"FAKE_FIELDS": "{}"})
        self.assertEqual(rec["verdicts"]["quality"], "PASS")
        self.assertEqual(rec5["verdicts"]["quality"], "FAIL")
        self.assertTrue(any(f["check"] == "page_count" and not f["ok"]
                            for f in rec5["oracle_findings"]))


class C3WrongTableCell(EngineControlBase):
    def test_table_cell_mismatch(self):
        rec = self.run_one(env_extra={
            "FAKE_FIELDS": json.dumps({"total_amount": "1130.00", "currency": "CNY"}),
            "FAKE_TEXT": "payment terms: net 30",
            "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "9999"}])})
        self.assertEqual(rec["verdicts"]["quality"], "FAIL")
        self.assertTrue(any(f["check"] == "table_cell" and not f["ok"]
                            for f in rec["oracle_findings"]))


class C4MissingEvidence(EngineControlBase):
    def test_required_evidence_absent(self):
        rec = self.run_one(env_extra={
            "FAKE_FIELDS": json.dumps({"total_amount": "1130.00", "currency": "CNY"}),
            "FAKE_TEXT": "nothing about payment here",
            "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "1200"}])})
        self.assertEqual(rec["verdicts"]["quality"], "FAIL")
        self.assertTrue(any(f["check"] == "required_evidence" and not f["ok"]
                            for f in rec["oracle_findings"]))


class C5StaleChildOutputResurrection(EngineControlBase):
    """RED control: FIN01.1 runner ingested a stale slot file when the child
    crashed (rc consulted only if the file was missing)."""

    def test_crash_with_stale_pass_file(self):
        slot_dir = self.attempts / "run_T5" / "slot_01"
        slot_dir.mkdir(parents=True)
        stale = slot_dir / "attempt_001.json"
        stale.write_text(json.dumps({
            "status": "PASS", "run_id": "OLD", "attempt_id": "OLD:a001",
            "pages": 9, "seconds": 1.0}), encoding="utf-8")
        rec = self.run_one(run_id="T5", mode="crash_before_write",
                           env_extra={"FAKE_MODE": "crash_before_write"})
        self.assertNotEqual(rec["verdicts"]["functional"], "FUNCTIONAL_OUTPUT")
        self.assertEqual(rec["verdicts"]["functional"], "FAIL_CHILD_RC")
        self.assertNotEqual(rec.get("child_status"), "PASS")

    def test_silent_no_write_rejected(self):
        rec = self.run_one(run_id="T5b", mode="stale_no_write",
                           env_extra={"FAKE_MODE": "stale_no_write"})
        self.assertTrue(str(rec["verdicts"]["functional"]).startswith("FAIL"))


class C6FailedChildOldPassReceipt(EngineControlBase):
    def test_in_band_fail_status(self):
        rec = self.run_one(run_id="T6", env_extra={"FAKE_MODE": "fail_status"})
        self.assertEqual(rec["verdicts"]["functional"], "FAIL_FAIL_EMPTY")


class C7IdentityEchoMismatch(EngineControlBase):
    def test_wrong_echo_rejected(self):
        rec = self.run_one(run_id="T7", env_extra={"FAKE_MODE": "wrong_echo"})
        self.assertEqual(rec["verdicts"]["functional"], "FAIL_IDENTITY_ECHO")
        self.assertFalse(rec["identity_echo_ok"])


class C8ResumeOnlyByIdentity(EngineControlBase):
    def _ok_env(self):
        return {"FAKE_FIELDS": json.dumps({"total_amount": "1130.00",
                                           "currency": "CNY"}),
                "FAKE_TEXT": "payment terms: net 30",
                "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "1200"}])}

    def test_reuse_labelled_and_counted_as_reused(self):
        first = self.run_one(run_id="T8", env_extra=self._ok_env())
        self.assertNotIn("reused", first)
        second = self.run_one(run_id="T8", env_extra=self._ok_env())
        self.assertTrue(second.get("reused"))
        self.assertEqual(second["attempt_id"], first["attempt_id"])
        # ledger holds exactly one physical execution for the identity
        entries = self.ledger.attempts_for_slot(1, "T8")
        self.assertEqual(len(entries), 1)

    def test_changed_input_same_path_not_reused(self):
        self.run_one(run_id="T8b", env_extra=self._ok_env())
        self.artifact.write_bytes(b"%PDF-fixture-contents-v2-CHANGED")
        rec = self.run_one(run_id="T8b", env_extra=self._ok_env())
        self.assertNotIn("reused", rec)
        self.assertEqual(len(self.ledger.attempts_for_slot(1, "T8b")), 2)

    def test_changed_oracle_not_reused(self):
        self.run_one(run_id="T8c", env_extra=self._ok_env())
        other = OracleContract(slot_id=1,
                               expected={"page_count": 3,
                                         "critical_fields": [
                                             {"name": "total_amount",
                                              "value": "1130.00"},
                                             {"name": "currency",
                                              "value": "CNY"}]},
                               source="changed oracle v2")
        rec = self.run_one(run_id="T8c", oracle=other, env_extra=self._ok_env())
        self.assertNotIn("reused", rec)


class C9BackendVerdicts(EngineControlBase):
    def test_missing_witness_not_established(self):
        self.assertEqual(derive_backend_verdict(None), "NOT_ESTABLISHED")

    def test_cpu_learned_route_is_mixed(self):
        self.assertEqual(
            derive_backend_verdict({"learned_components": {
                "ocr_rec": {"execution": "AMDGPU_EP"},
                "ocr_det": {"execution": "CPU"}}}),
            "MIXED_BACKEND_FUNCTIONAL_PASS")

    def test_all_approved_is_full_gpu(self):
        self.assertEqual(
            derive_backend_verdict({"learned_components": {
                "ocr_det": {"execution": "AMDGPU_EP"},
                "vlm": {"execution": "ROCM102_HIP"}}}),
            "FULL_GPU")


class C10UnapprovedDataset(EngineControlBase):
    def test_unknown_dataset_blocked(self):
        plain = self.base / "plain"
        plain.mkdir(exist_ok=True)
        art0 = plain / "doc.pdf"
        art0.write_bytes(b"%PDF-no-dataset-segment")
        doc = {"path": str(art0), "kind": "invoice"}
        import f02_admission_run as rm
        rec = rm.run_attempt("T10", 1, doc, self.docs, self.child,
                             self.attempts, self.ledger, self.authz,
                             self.oracle, "ENGINE_CONTROL", "fake",
                             venv_py=None, python_exe=sys.executable)
        self.assertEqual(rec["verdicts"]["authorization"], "BLOCKED_AUTHORIZATION")
        self.assertEqual(rec["verdicts"]["functional"], "NOT_RUN")
        self.assertEqual(rec["summary"], "BLOCKED_AUTHORIZATION")

    def test_pending_registry_record_blocked(self):
        """A registry record with ADMITTED bytes but PENDING decision denies
        effective use (the committed registry is exactly this state)."""
        doc = {"path": str(self.artifact), "kind": "invoice"}
        # fabricate a roster path that maps to a registry dataset id
        fat_dir = self.docs / "raw" / "FATURA"
        fat_dir.mkdir(parents=True, exist_ok=True)
        art2 = fat_dir / "x.jpg"
        art2.write_bytes(b"img-bytes")
        doc2 = {"path": str(art2), "kind": "invoice"}
        rec = None
        import f02_admission_run as rm
        rec = rm.run_attempt("T10b", 2, doc2, self.docs, self.child,
                             self.attempts, self.ledger, self.authz,
                             None, "ENGINE_CONTROL", "fake",
                             venv_py=None, python_exe=sys.executable)
        self.assertEqual(rec["verdicts"]["authorization"], "BLOCKED_AUTHORIZATION")
        self.assertTrue(rec["authorization"]["reasons"])


class C11NoOracleNotEstablished(EngineControlBase):
    def test_quality_not_established(self):
        rec = self.run_one(run_id="T11", oracle=None)
        self.assertEqual(rec["verdicts"]["quality"], "NOT_ESTABLISHED")
        self.assertEqual(rec["verdicts"]["evidence_correctness"], "NOT_ESTABLISHED")


class C12SummaryConsistency(EngineControlBase):
    def test_go_requires_all_dimensions(self):
        v = AttemptVerdicts(functional="FUNCTIONAL_OUTPUT", quality="PASS",
                            evidence_correctness="PASS", backend="FULL_GPU",
                            reproducibility="NOT_ESTABLISHED",
                            authorization="AUTHORIZED")
        self.assertEqual(summary_verdict(v), "PASS")
        v2 = AttemptVerdicts(functional="FUNCTIONAL_OUTPUT", quality="FAIL",
                             authorization="AUTHORIZED")
        self.assertEqual(summary_verdict(v2), "QUALITY_FAIL")
        v3 = AttemptVerdicts(functional="FUNCTIONAL_OUTPUT", quality="PASS",
                             backend="MIXED_BACKEND_FUNCTIONAL_PASS",
                             authorization="AUTHORIZED")
        self.assertEqual(summary_verdict(v3), "MIXED_BACKEND_FUNCTIONAL_PASS")
        v4 = AttemptVerdicts(functional="FUNCTIONAL_OUTPUT", quality="PASS",
                             backend="FULL_GPU", authorization="BLOCKED_AUTHORIZATION")
        self.assertEqual(summary_verdict(v4), "BLOCKED_AUTHORIZATION")


class C13LedgerIntegrity(EngineControlBase):
    def test_corrupt_ledger_raises(self):
        self.run_one(run_id="T13")
        with open(self.ledger.path, "a", encoding="utf-8") as fh:
            fh.write("{corrupt json\n")
        with self.assertRaises(RuntimeError):
            self.ledger.entries()

    def test_duplicate_slots_kept_separately(self):
        art2 = self.docs / "doc2.pdf"
        art2.write_bytes(b"%PDF-fixture-contents-v2-DIFFERENT")
        doc2 = {"path": str(art2), "kind": "invoice", "stratum": "S3_SYNTHETIC"}
        import f02_admission_run as rm
        env = {"FAKE_FIELDS": json.dumps({"total_amount": "1130.00",
                                          "currency": "CNY"}),
               "FAKE_TEXT": "payment terms: net 30",
               "FAKE_CELLS": json.dumps([{"value": "Q1"}, {"value": "1200"}])}
        orig = dict(rm.ENV); rm.ENV.update(env)
        try:
            rm.run_attempt("T13b", 1, self.doc, self.docs, self.child,
                           self.attempts, self.ledger, self.authz, self.oracle,
                           "ENGINE_CONTROL", "fake",
                           venv_py=None, python_exe=sys.executable)
            rm.run_attempt("T13b", 1, doc2, self.docs, self.child,
                           self.attempts, self.ledger, self.authz, self.oracle,
                           "ENGINE_CONTROL", "fake",
                           venv_py=None, python_exe=sys.executable)
        finally:
            rm.ENV.clear(); rm.ENV.update(orig)
        self.assertEqual(len(self.ledger.attempts_for_slot(1, "T13b")), 2)


class C14OracleEvaluatorUnits(unittest.TestCase):
    def test_forbidden_value(self):
        o = OracleContract(slot_id=1,
                           expected={"forbidden_values": ["8,888.88"]},
                           source="t")
        v, f = evaluate_against_oracle(
            {"serialized_text": "total 8,888.88 CNY"}, o)
        self.assertEqual(v, "FAIL")

    def test_empty_oracle_not_established(self):
        o = OracleContract(slot_id=1, expected={}, source="t")
        v, _ = evaluate_against_oracle({"pages": 3}, o)
        self.assertEqual(v, "NOT_ESTABLISHED")


if __name__ == "__main__":
    unittest.main()
