"""Authoritative physical-dispatch accounting (R0-D05) and the slot
state machine + resume reconciliation (R0-D06), order sections 8-9.

Every physical provider inference request is one ledger intent. The
intent is persisted BEFORE the request is sent (``begin_send`` writes
the DISPATCHED marker first — crash-safety boundary), and the dispatch
budget is consumed atomically at ``reserve`` time. A retry is not free:
every attempt is its own intent against the same release limit.

States (order section 9): a reservation that was never sent is VOID on
resume (provably unsent — no begin_send marker); a DISPATCHED intent
without a recorded response is UNCERTAIN on resume (it may have
reached the server; it is never re-classified as never-executed and
its allowance stays consumed).
"""
from __future__ import annotations

import json
import pathlib
import time
import uuid

PLANNED = "PLANNED"
AUTHORIZED = "AUTHORIZED"
RESERVED = "RESERVED"
DISPATCHED = "DISPATCHED"
RESPONSE_RECEIVED = "RESPONSE_RECEIVED"
EVALUATED = "EVALUATED"
SEALED = "SEALED"
FAILED = "FAILED"
QUARANTINED = "QUARANTINED"
UNCERTAIN = "UNCERTAIN"
BLOCKED = "BLOCKED"
NOT_RUN = "NOT_RUN"
VOID = "VOID"                # reserved, provably never sent (resume)

#: dispatch outcomes that consumed budget
CONSUMED_STATES = {RESPONSE_RECEIVED, FAILED, UNCERTAIN, QUARANTINED}


class DispatchBudgetExhausted(RuntimeError):
    """The release's dispatch limit is consumed; fail closed."""


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class DispatchLedger:
    """Crash-safe ledger of physical dispatch intents.

    ``limit`` is the released dispatch budget (R-0: 48). Every intent
    is one physical attempt: successful, failed, timed-out, cancelled
    or uncertain. The ledger file is written atomically (tmp + replace)
    at every state change.
    """

    def __init__(self, path: pathlib.Path, limit: int):
        self.path = pathlib.Path(path)
        self.limit = int(limit)
        self._intents: dict[str, dict] = {}
        self._load()

    # -- persistence ------------------------------------------------------
    def _load(self) -> None:
        if self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._intents = data["intents"]
            self.limit = data.get("limit", self.limit)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(
            {"schema": "ijnano.n03h.dispatch_ledger.v1",
             "limit": self.limit,
             "intents": self._intents},
            indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    # -- accounting ---------------------------------------------------------
    def physical_attempts(self) -> int:
        return len(self._intents)

    def consumed(self) -> int:
        return sum(1 for r in self._intents.values()
                   if r["state"] in CONSUMED_STATES)

    def remaining(self) -> int:
        # VOID intents are provably-unsent reservations released on
        # resume; only actually-consumed attempts count against budget
        active = sum(1 for r in self._intents.values()
                     if r["state"] != VOID)
        return self.limit - active

    def intents(self) -> list[dict]:
        return [dict(r) for r in self._intents.values()]

    def intent(self, intent_id: str) -> dict:
        return dict(self._intents[intent_id])

    def intents_for_slot(self, slot_key: str) -> list[dict]:
        return [dict(r) for r in self._intents.values()
                if r["slot_key"] == slot_key]

    # -- lifecycle ----------------------------------------------------------
    def reserve(self, slot_key: str, purpose: str = "benchmark") -> str:
        """Atomically consume one dispatch allowance and persist a
        unique intent (order section 8 step 6-7)."""
        if self.remaining() <= 0:
            raise DispatchBudgetExhausted(
                f"dispatch budget exhausted: {self.consumed()}/"
                f"{self.limit} physical attempts used; refusing new "
                "dispatch (a retry is not free)")
        intent_id = uuid.uuid4().hex[:16]
        self._intents[intent_id] = {
            "intent_id": intent_id, "slot_key": slot_key,
            "purpose": purpose, "state": RESERVED,
            "reserved_utc": utc(), "sent_utc": None,
            "resolved_utc": None, "detail": None}
        self.save()
        return intent_id

    def begin_send(self, intent_id: str) -> None:
        """Persist the DISPATCHED marker BEFORE the wire send. This is
        the crash boundary: anything after this point may have reached
        the server."""
        rec = self._intents[intent_id]
        if rec["state"] != RESERVED:
            raise RuntimeError(
                f"intent {intent_id} in state {rec['state']}; "
                "begin_send requires RESERVED")
        rec["state"] = DISPATCHED
        rec["sent_utc"] = utc()
        self.save()

    def record(self, intent_id: str, state: str,
               detail: str | None = None) -> None:
        rec = self._intents[intent_id]
        if rec["state"] not in (DISPATCHED, UNCERTAIN, FAILED):
            raise RuntimeError(
                f"intent {intent_id} in state {rec['state']}; cannot "
                f"record {state}")
        rec["state"] = state
        rec["resolved_utc"] = utc()
        if detail:
            rec["detail"] = str(detail)[:400]
        self.save()

    # -- resume (order section 9) ---------------------------------------------
    def resume_reconcile(self) -> dict:
        """Reconcile unresolved intents left by an interruption.

        - RESERVED (no begin_send marker): provably never sent -> VOID;
          the allowance is restored (the intent stays in the ledger for
          audit but no longer counts against the budget).
        - DISPATCHED without response: may have reached the server ->
          UNCERTAIN; allowance stays consumed; the slot must retain its
          disposition and any retry needs separate authorization.
        """
        changed = {"voided": 0, "uncertain": 0}
        for rec in self._intents.values():
            if rec["state"] == RESERVED:
                rec["state"] = VOID
                rec["resolved_utc"] = utc()
                rec["detail"] = "resume: reserved, provably never sent"
                changed["voided"] += 1
            elif rec["state"] == DISPATCHED:
                rec["state"] = UNCERTAIN
                rec["resolved_utc"] = utc()
                rec["detail"] = ("resume: dispatched, response never "
                                 "recorded; may have reached the server")
                changed["uncertain"] += 1
        if changed["voided"] or changed["uncertain"]:
            self.save()
        return changed

    def slot_disposition(self, slot_key: str) -> str | None:
        """The retained disposition of a slot's dispatches: the latest
        resolved state wins; UNCERTAIN dominates a slot's completed
        status (order: retain the correct disposition, never silently
        redispatch)."""
        recs = [r for r in self._intents.values()
                if r["slot_key"] == slot_key]
        if not recs:
            return None
        states = [r["state"] for r in recs]
        if UNCERTAIN in states:
            return UNCERTAIN
        if RESPONSE_RECEIVED in states:
            return RESPONSE_RECEIVED
        if FAILED in states:
            return FAILED
        return states[-1]
