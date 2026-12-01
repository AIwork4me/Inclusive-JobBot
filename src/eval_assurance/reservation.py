"""JF01: local, transactional slot reservations; NOT an authorization issuer.

One authority-provisioned database per ledger domain; all consumers must use the
same protected path. SQLite local filesystem only, trusted writers, no defense
against malicious DB replacement/rollback. A reservation is accounting evidence,
not permission to execute a model. No physical dispatcher is exposed here.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from contextlib import contextmanager

FIELDS = {"slot_id", "task_id", "language", "arm", "stage", "model",
          "weights_sha256", "adapter_sha256", "runtime_sha256", "harness_sha256",
          "repeat", "seed"}
HASH_FIELDS = {"weights_sha256", "adapter_sha256", "runtime_sha256", "harness_sha256"}
TERMINAL = {"completed", "failed", "uncertain"}


class ReservationDenied(RuntimeError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def _hex(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _slot(slot):
    if not isinstance(slot, dict) or set(slot) != FIELDS:
        raise ReservationDenied("incomplete or unknown slot fields")
    for field, value in slot.items():
        if field in HASH_FIELDS:
            if not _hex(value):
                raise ReservationDenied("invalid digest: " + field)
        elif field in {"repeat", "seed"}:
            if type(value) is not int or value < 0:
                raise ReservationDenied("invalid integer: " + field)
        elif not isinstance(value, str) or not value.strip():
            raise ReservationDenied("missing identity: " + field)
    return dict(slot)


def release_manifest(release_id, experiment, limit, slots):
    if not _hex(release_id) or not isinstance(experiment, str) or not experiment.strip():
        raise ReservationDenied("release/experiment identity missing")
    if type(limit) is not int or limit <= 0 or not isinstance(slots, list) or not slots:
        raise ReservationDenied("invalid roster or budget")
    rows = [_slot(s) for s in slots]
    if len({s["slot_id"] for s in rows}) != len(rows) or limit > len(rows):
        raise ReservationDenied("duplicate slot id or budget beyond roster")
    # Two distinct slot IDs cannot represent the same logical attempt.
    if len({digest({k: v for k, v in s.items() if k != "slot_id"}) for s in rows}) != len(rows):
        raise ReservationDenied("duplicate logical attempt")
    return {"schema": "reservation/1", "release_id": release_id,
            "experiment": experiment, "limit": limit, "slots": rows}


class ReservationLedger:
    """CPU candidate: durable reservation counts even when outcome is unknown.

    Missing database is a refusal on reopen. Creating a replacement is an
    authority operation, not a recovery path. No retry/refund/reset API.
    """
    def __init__(self, path, manifest):
        self.path = Path(path).resolve()
        self.manifest = release_manifest(manifest["release_id"], manifest["experiment"],
                                         manifest["limit"], manifest["slots"])
        if manifest != self.manifest:
            raise ReservationDenied("unknown release schema/fields")
        self.identity = digest(self.manifest)
        self.release = self.manifest["release_id"]
        self.slots = {s["slot_id"]: canonical(s) for s in self.manifest["slots"]}
        with self._transaction() as db:
            if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise ReservationDenied("database integrity failed")

    @classmethod
    def provision(cls, path, manifest):
        """Explicit one-time initialization; never overwrite existing state."""
        manifest = release_manifest(manifest["release_id"], manifest["experiment"],
                                    manifest["limit"], manifest["slots"])
        p = Path(path).resolve()
        # Exclusive create also prevents two initializers from replacing state.
        with p.open("xb"):
            pass
        db = sqlite3.connect(p, isolation_level=None, timeout=10)
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE release (id TEXT PRIMARY KEY, digest TEXT NOT NULL, manifest TEXT NOT NULL)")
            db.execute("CREATE TABLE reservation (slot TEXT PRIMARY KEY, binding TEXT NOT NULL)")
            db.execute("CREATE TABLE outcome (slot TEXT PRIMARY KEY REFERENCES reservation(slot), status TEXT NOT NULL, evidence TEXT NOT NULL)")
            db.execute("INSERT INTO release VALUES (?, ?, ?)",
                       (manifest["release_id"], digest(manifest), canonical(manifest)))
            db.execute("COMMIT")
        finally:
            db.close()
        return cls(p, manifest)

    @contextmanager
    def _transaction(self):
        try:
            db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True,
                                 isolation_level=None, timeout=10)
        except sqlite3.Error as exc:
            raise ReservationDenied("ledger unavailable") from exc
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT id, digest, manifest FROM release").fetchall() != [
                    (self.release, self.identity, canonical(self.manifest))]:
                raise ReservationDenied("release binding mismatch")
            yield db
            db.execute("COMMIT")
        except sqlite3.Error as exc:
            raise ReservationDenied("ledger transaction failed") from exc
        finally:
            if db.in_transaction:
                db.rollback()
            db.close()

    def reserve(self, slot):
        """Atomically validate slot, enforce durable dedup and budget, reserve.

        Caller may NOT treat this receipt as EAE authority or dispatch consent.
        """
        row = _slot(slot)
        binding = canonical(row)
        key = row["slot_id"]
        if self.slots.get(key) != binding:
            raise ReservationDenied("slot outside released roster")
        with self._transaction() as db:
            if db.execute("SELECT 1 FROM reservation WHERE slot=?", (key,)).fetchone():
                raise ReservationDenied("slot already reserved")
            count = db.execute("SELECT COUNT(*) FROM reservation").fetchone()[0]
            if count >= self.manifest["limit"]:
                raise ReservationDenied("release budget exhausted")
            db.execute("INSERT INTO reservation VALUES (?, ?)", (key, binding))
        return {"release_id": self.release, "manifest_sha256": self.identity,
                "slot_id": key, "scope": "ACCOUNTING_ONLY"}

    def finish(self, slot_id, status, evidence_sha256):
        if status not in TERMINAL or not _hex(evidence_sha256):
            raise ReservationDenied("invalid terminal outcome")
        with self._transaction() as db:
            if not db.execute("SELECT 1 FROM reservation WHERE slot=?", (slot_id,)).fetchone():
                raise ReservationDenied("unreserved slot")
            if db.execute("SELECT 1 FROM outcome WHERE slot=?", (slot_id,)).fetchone():
                raise ReservationDenied("outcome already sealed")
            db.execute("INSERT INTO outcome VALUES (?, ?, ?)", (slot_id, status, evidence_sha256))

    def snapshot(self):
        with self._transaction() as db:
            rows = db.execute("SELECT r.slot, r.binding, o.status, o.evidence FROM reservation r LEFT JOIN outcome o ON r.slot=o.slot ORDER BY r.slot").fetchall()
            return [{"slot": json.loads(binding), "status": status or "uncertain",
                     "evidence_sha256": evidence} for _, binding, status, evidence in rows]
