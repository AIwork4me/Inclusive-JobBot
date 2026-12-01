"""Deterministic CPU controls; true subprocess contention, no inference."""
import json
import multiprocessing as mp
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from eval_assurance.reservation import ReservationLedger, ReservationDenied, release_manifest


def slot(n):
    return dict(slot_id=f"s{n}", task_id="task", language="en", arm="A",
                stage="solve", model="synthetic", weights_sha256="a"*64,
                adapter_sha256="b"*64, runtime_sha256="c"*64,
                harness_sha256="d"*64, seed=n, repeat=n)


def contender(path, manifest, row, ready, start, result):
    try:
        ledger = ReservationLedger(path, manifest)
        ready.put(True)
        if not start.wait(15):
            raise RuntimeError("barrier timeout")
        ledger.reserve(row)
        result.put("RESERVED")
    except ReservationDenied:
        result.put("DENIED")
    except Exception as exc:
        result.put("ERROR:" + type(exc).__name__)


class ReservationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.sqlite"
        self.rows = [slot(1), slot(2)]
        self.manifest = release_manifest("e"*64, "synthetic", 1, self.rows)
        self.ledger = ReservationLedger.provision(self.path, self.manifest)

    def test_strict_slot_binding(self):
        for row in [dict(slot(1), seed=99), dict(slot(1), task_id="other"),
                    dict(slot(1), language="zh"), {"slot_id":"s1"}, slot(3)]:
            with self.assertRaises(ReservationDenied):
                self.ledger.reserve(row)
        self.assertEqual(self.ledger.snapshot(), [])

    def test_reopen_dedup_uncertain_charged(self):
        self.assertEqual(self.ledger.reserve(slot(1))["scope"], "ACCOUNTING_ONLY")
        new = ReservationLedger(self.path, self.manifest)
        self.assertEqual(new.snapshot()[0]["status"], "uncertain")
        for row in self.rows:
            with self.assertRaises(ReservationDenied):
                new.reserve(row)
        new.finish("s1", "failed", "f"*64)
        with self.assertRaises(ReservationDenied):
            new.finish("s1", "completed", "f"*64)
        with self.assertRaises(ReservationDenied):
            new.reserve(slot(2))

    def test_invalid_identity_and_no_recreate(self):
        bad = release_manifest("e"*64, "changed", 1, self.rows)
        with self.assertRaises(ReservationDenied):
            ReservationLedger(self.path, bad)
        with self.assertRaises(FileExistsError):
            ReservationLedger.provision(self.path, self.manifest)
        self.path.unlink()
        with self.assertRaises(ReservationDenied):
            ReservationLedger(self.path, self.manifest)

    def test_duplicate_logical_slot(self):
        other = dict(slot(1), slot_id="s2")
        with self.assertRaises(ReservationDenied):
            release_manifest("e"*64, "synthetic", 1, [slot(1), other])

    def test_real_process_contention_last_budget(self):
        self._race(self.rows)

    def test_real_process_contention_same_slot(self):
        self._race([self.rows[0], self.rows[0]])

    def _race(self, rows):
        ctx = mp.get_context("spawn")
        ready, result, start = ctx.Queue(), ctx.Queue(), ctx.Event()
        children = [ctx.Process(target=contender, args=(
            str(self.path), self.manifest, row, ready, start, result)) for row in rows]
        try:
            for proc in children:
                proc.start()
            for proc in children:
                self.assertTrue(ready.get(timeout=20))
            start.set()
            observed = sorted(result.get(timeout=20) for proc in children)
            self.assertEqual(observed, ["DENIED", "RESERVED"])
        finally:
            start.set()
            for proc in children:
                if proc.pid is not None:
                    proc.join(5)
                    if proc.is_alive():
                        proc.terminate()
                        proc.join(5)
        self.assertEqual(len(self.ledger.snapshot()), 1)
