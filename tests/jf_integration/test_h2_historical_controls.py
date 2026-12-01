"""CPU reproduction of pinned H2-D06..D10. The research source stays unchanged."""
import importlib.util
import json
import multiprocessing as mp
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
PIN="7eb3695681f5dbb0370095c5f0822bbb4483c749"


def load_old(path):
    spec=importlib.util.spec_from_file_location("pinned_roster",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def worker(source,roster_path,journal_path,slot,ready,start,result):
    try:
        old=load_old(source)
        roster=old.ReleasedRoster(Path(roster_path))
        journal=old.DispatchJournal(Path(journal_path),"E","R",1)
        orig=journal.enforce_budget
        def synchronized():
            remaining=orig()
            ready.put(True)
            if not start.wait(15):
                raise RuntimeError("barrier timeout")
            return remaining
        journal.enforce_budget=synchronized
        old.SlotGatedDispatch(roster=roster,journal=journal).dispatch(slot,experiment="E")
        result.put("ADMITTED")
    except Exception as exc:
        result.put("ERROR:"+type(exc).__name__)


class HistoricalH2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        self.source=self.dir/"pinned_roster.py"
        self.source.write_bytes(subprocess.check_output(
            ["git","show",PIN+":benchmarks/ij_h2/roster_enforcement.py"],cwd=ROOT))
        self.old=load_old(self.source)
        self.rows=[{"slot_id":f"s{i}","model":"M","arm":"A","task_id":f"T{i}","kind":"rollout"} for i in (1,2)]
        self.path=self.dir/"roster.json"
        self.path.write_text(json.dumps({"experiment":"E","slots":self.rows}),encoding="utf-8")

    def gate(self,path=None,limit=1):
        return self.old.SlotGatedDispatch(
            roster=self.old.ReleasedRoster(self.path),
            journal=self.old.DispatchJournal(path or self.dir/"journal.jsonl","E","R",limit))

    def test_d06_claim_then_dispatch_refuses_legal_slot(self):
        gate=self.gate()
        with self.assertRaisesRegex(self.old.SlotError,"duplicate"):
            gate.dispatch_claimed(model="M",arm="A",task_id="T1",kind="rollout",experiment="E")

    def test_d07_two_processes_overspend(self):
        ctx=mp.get_context("spawn")
        ready,result,start=ctx.Queue(),ctx.Queue(),ctx.Event()
        journal=self.dir/"journal.jsonl"
        children=[ctx.Process(target=worker,args=(str(self.source),str(self.path),str(journal),r,ready,start,result)) for r in self.rows]
        try:
            for proc in children:
                proc.start()
            for proc in children:
                self.assertTrue(ready.get(timeout=20))
            start.set()
            self.assertEqual(sorted(result.get(timeout=20) for proc in children),["ADMITTED","ADMITTED"])
        finally:
            start.set()
            for proc in children:
                if proc.pid is not None:
                    proc.join(5)
                    if proc.is_alive():
                        proc.terminate()
                        proc.join(5)
        # The invariant is TWO admitted calls for ONE authorized budget.
        # Unsynchronized append can also lose one record (observed Windows CI).
        # The return receipts above are the primary independent observation.
        try:
            recorded=self.gate().journal.count_for_release()
        except self.old.SlotError:
            print("H2 historical witness: admitted=2, journal corrupt")
        else:
            self.assertIn(recorded,(1,2))
            print(f"H2 historical witness: admitted=2, recorded={recorded}")

    def test_d08_restart_repeats_slot(self):
        self.gate(limit=2).dispatch(self.rows[0],experiment="E")
        self.gate(limit=2).dispatch(self.rows[0],experiment="E")
        self.assertEqual(self.gate(limit=2).journal.count_for_release(),2)

    def test_d09_separate_output_dirs_overspend(self):
        for i,row in enumerate(self.rows):
            self.gate(self.dir/str(i)/"journal.jsonl").dispatch(row,experiment="E")
        self.assertEqual(sum(self.gate(self.dir/str(i)/"journal.jsonl").journal.count_for_release() for i in (0,1)),2)

    def test_d10_missing_authority_and_fsync_error_not_refused(self):
        gate=self.gate()
        self.assertIsNone(gate.auth_gate)
        with patch.object(self.old.os,"fsync",side_effect=OSError("injected")):
            gate.dispatch(self.rows[0],experiment="E")
        self.assertEqual(gate.journal.count_for_release(),1)
