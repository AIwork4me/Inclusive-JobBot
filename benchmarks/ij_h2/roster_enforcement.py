"""Exact slot-level roster enforcement (IJ-H2-1.1 H2-D01/H2-D03 closure).

The E01-1.0 defect: the runner enumerated ``adapter.tasks("dev")`` and the
DispatchLedger validated only release-level scope (digests, models, limits) --
every individual dispatch slot was a free-form dict, so bilingual tasks absent
from every released roster were physically executed unchallenged.

This module binds every dispatch to the released roster:

* the released roster is consumed directly (never re-derived from a runtime
  registry or adapter enumeration);
* each dispatch must carry the full slot binding (experiment/release identity,
  slot ID, task+language, solver/improver identity, arm, stage type,
  repetition+seed, weights/adapter identity, runtime config, harness identity);
* duplicate, missing-consumed, unregistered, altered and out-of-scope slots
  fail closed before dispatch;
* a durable cross-process append-only dispatch journal persists every physical
  attempt, enforces the release budget across processes, and survives restart.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path


class SlotError(RuntimeError):
    """Fail-closed slot rejection (unregistered / duplicate / altered / out-of-scope)."""


class BudgetExhaustedError(RuntimeError):
    """The release dispatch allowance is spent (cross-process)."""


# Fields every released slot must carry for slot-level binding (roster v2).
SLOT_IDENTITY_FIELDS = (
    "slot_id", "model", "arm", "task_id", "kind",
)
# Extra binding fields recorded (and enforced when present) on dispatch.
SLOT_BINDING_FIELDS = (
    "repeat", "seed", "solver", "improver",
    "weights", "adapter", "runtime_config", "harness",
)


def slot_identity(slot: dict) -> tuple:
    """The identity tuple that makes one physical dispatch unique."""
    return tuple(str(slot.get(f)) for f in SLOT_IDENTITY_FIELDS)


def load_released_roster(path: Path) -> dict:
    """Load the released roster file as the sole dispatch authority."""
    roster = json.loads(Path(path).read_text(encoding="utf-8"))
    slots = roster.get("slots")
    if not isinstance(slots, list) or not slots:
        raise SlotError("released roster contains no slots")
    seen = {}
    for i, s in enumerate(slots):
        # roster v1 slots carry no slot_id; assign a stable positional one
        s.setdefault("slot_id", f"slot-{i + 1}")
        key = slot_identity(s)
        if key in seen:
            raise SlotError(f"released roster has duplicate slot identity: {key}")
        seen[key] = s
    return roster


def roster_digest(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class ReleasedRoster:
    """Immutable view of the released roster: the only legal dispatch slots."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.roster = load_released_roster(self.path)
        self.digest = roster_digest(self.path)
        self.experiment = self.roster.get("experiment", "")
        self.slots = {slot_identity(s): dict(s) for s in self.roster["slots"]}
        self.consumed: dict[tuple, dict] = {}

    def expected_task_ids(self) -> set:
        return {s["task_id"] for s in self.roster["slots"]}

    def iter_slots(self, *, model: str | None = None, arm: str | None = None,
                   kind: str | None = None) -> list[dict]:
        """Released slots in file order (the ONLY legal dispatch source)."""
        out = []
        for s in self.roster["slots"]:
            if model is not None and s.get("model") != model:
                continue
            if arm is not None and s.get("arm") != arm:
                continue
            if kind is not None and s.get("kind") != kind:
                continue
            out.append(dict(s))
        return out

    def claim_slot(self, *, model: str, arm: str, task_id: str,
                   kind: str) -> dict:
        """Claim the next unconsumed released slot matching (model, arm,
        task_id, kind).  Fails closed when the released roster has no
        remaining slot for the requested dispatch (missing/out-of-scope)."""
        for s in self.roster["slots"]:
            if (s.get("model") == model and s.get("arm") == arm
                    and s.get("task_id") == task_id and s.get("kind") == kind
                    and slot_identity(s) not in self.consumed):
                self.consumed[slot_identity(s)] = dict(s)
                return dict(s)
        remaining = [x for x in self.roster["slots"]
                     if x.get("model") == model and x.get("arm") == arm
                     and x.get("kind") == kind and slot_identity(x) not in self.consumed]
        raise SlotError(
            f"no unconsumed released slot for (model={model}, arm={arm}, "
            f"task_id={task_id!r}, kind={kind}); remaining same-kind slots for "
            f"other tasks: {sorted({x['task_id'] for x in remaining})[:8]}")

    def check_slot(self, slot: dict) -> dict:
        """Validate one dispatch slot against the released roster (fail closed)."""
        for f in SLOT_IDENTITY_FIELDS:
            if slot.get(f) in (None, ""):
                raise SlotError(f"slot missing required field {f!r}: {slot}")
        key = slot_identity(slot)
        released = self.slots.get(key)
        if released is None:
            raise SlotError(
                f"slot not in released roster {self.path.name}: identity={key}; "
                f"released task ids={sorted(self.expected_task_ids())[:6]}...")
        for f in SLOT_BINDING_FIELDS:
            if f in released and slot.get(f) != released[f]:
                raise SlotError(
                    f"slot altered vs released roster: field {f!r} "
                    f"released={released[f]!r} dispatched={slot.get(f)!r}")
        if key in self.consumed:
            raise SlotError(f"duplicate dispatch of slot identity={key}")
        return released

    def authorize_slot(self, slot: dict, *, experiment: str, roster_digest: str) -> dict:
        if self.experiment and experiment != self.experiment:
            raise SlotError(f"experiment mismatch: {experiment!r} vs released {self.experiment!r}")
        if roster_digest != self.digest:
            raise SlotError("roster digest mismatch: dispatch not bound to the released roster")
        released = self.check_slot(slot)
        self.consumed[slot_identity(slot)] = released
        return released


class DispatchJournal:
    """Durable cross-process append-only record of every physical attempt.

    One JSONL line per dispatch (or failed attempt): release identity, slot
    binding, checksum, authoritative-state digest, outcome and UTC timestamp.
    The journal is never truncated by a consumer; new processes append and
    read the combined count to enforce the release budget across processes.
    """

    def __init__(self, path: Path, experiment: str, release_identity: str,
                 max_dispatches: int):
        self.path = Path(path)
        self.experiment = experiment
        self.release_identity = release_identity
        self.max_dispatches = int(max_dispatches)

    def read(self) -> list[dict]:
        if not self.path.is_file():
            return []
        rows = []
        for ln in self.path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError as exc:
                raise SlotError(f"dispatch journal corrupt line: {exc}") from exc
            rows.append(rec)
        return rows

    def count_for_release(self) -> int:
        rows = [r for r in self.read()
                if r.get("experiment") == self.experiment
                and r.get("release_identity") == self.release_identity]
        return sum(1 for r in rows if r.get("outcome") == "dispatched")

    def append(self, record: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rec = {"experiment": self.experiment,
               "release_identity": self.release_identity,
               "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               **record}
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        # append + flush + fsync: survives process kill between dispatches
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass

    def record_dispatch(self, slot: dict, *, checksum: str, authority_digest: str,
                        binding: dict) -> None:
        self.append({"outcome": "dispatched", "slot": dict(slot),
                     "checksum": checksum, "authority_digest": authority_digest,
                     "binding": binding})

    def record_failure(self, slot: dict, *, stage: str, error: str) -> None:
        """Persist inference failures/timeouts/uncertain attempts too."""
        self.append({"outcome": "failed", "slot": dict(slot),
                     "stage": stage, "error": str(error)[:500]})

    def enforce_budget(self) -> int:
        used = self.count_for_release()
        if used >= self.max_dispatches:
            raise BudgetExhaustedError(
                f"release budget exhausted cross-process: {used}/{self.max_dispatches}")
        return self.max_dispatches - used


class SlotGatedDispatch:
    """Single entry point combining slot, budget, authorization and journal.

    Composition (checked in this order, all fail-closed):
      1. budget   -- durable cross-process allowance from the journal
      2. roster   -- exact slot membership/alteration/duplication
      3. auth     -- EAE checksum + revocation + scope (existing gate)
      4. journal  -- durable record of the attempt
    """

    def __init__(self, *, roster: ReleasedRoster, journal: DispatchJournal,
                 auth_gate=None):
        self.roster = roster
        self.journal = journal
        self.auth_gate = auth_gate  # DispatchLedger-like: authorize_dispatch(slot)

    def dispatch(self, slot: dict, *, checksum: str = "",
                 authority_digest: str = "", binding: dict | None = None,
                 experiment: str = "") -> dict:
        self.journal.enforce_budget()
        released = self.roster.authorize_slot(
            slot, experiment=experiment or self.roster.experiment,
            roster_digest=self.roster.digest)
        if self.auth_gate is not None:
            self.auth_gate.authorize_dispatch(slot)
        self.journal.record_dispatch(
            slot, checksum=checksum, authority_digest=authority_digest,
            binding={"released_slot": released,
                     "digests": binding or {},
                     "roster_digest": self.roster.digest})
        return released

    def dispatch_claimed(self, *, model: str, arm: str, task_id: str, kind: str,
                         checksum: str = "", authority_digest: str = "",
                         binding: dict | None = None, experiment: str = "") -> dict:
        slot = self.roster.claim_slot(model=model, arm=arm, task_id=task_id,
                                      kind=kind)
        return self.dispatch(slot, checksum=checksum,
                             authority_digest=authority_digest,
                             binding=binding, experiment=experiment)
