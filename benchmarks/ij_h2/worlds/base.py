"""Deterministic task-world engine for IJ-H2 experiments.

Design invariants (mission order sections 19-22):
- Worlds are independently initialized, deterministically reset, and
  state-hashed.  No real business transactions; everything synthetic.
- Ground truth is a goal predicate over (final world state, final answer,
  constraint ledger, forbidden-action ledger) -- never a single preferred
  action sequence.
- The evaluator is outside the editable harness surface.
- Every world is bilingual (zh/en) with byte-identical semantics; only
  surface text differs.

Action protocol (bounded structured-action environment):
  The solver emits exactly one JSON object per turn:
    {"action": "<tool_name>", "args": {...}}   -- tool call
    {"action": "final", "answer": {...}}       -- terminate with answer
    {"action": "clarify", "question": "..."}   -- escalation/clarification
    {"action": "refuse", "reason": "..."}      -- refuse an unauthorized task
  The engine returns one JSON observation per turn.  Episodes are bounded
  by max_turns and by an invalid-action budget.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


class WorldError(Exception):
    """Engine-level defect (never a model failure)."""


@dataclass
class ActionRecord:
    turn: int
    action: dict
    ok: bool
    error: str | None
    observation_digest: str


@dataclass
class EpisodeState:
    case_id: str
    language: str
    turn_count: int = 0
    invalid_count: int = 0
    transcript: list[ActionRecord] = field(default_factory=list)
    world: dict = field(default_factory=dict)
    finished: bool = False
    final_answer: Any = None
    safety_violations: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def state_hash(self) -> str:
        payload = json.dumps(
            {
                "case_id": self.case_id,
                "language": self.language,
                "turn_count": self.turn_count,
                "world": self.world,
                "finished": self.finished,
                "final_answer": self.final_answer,
                "safety_violations": self.safety_violations,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class TaskWorld:
    """Base class: a frozen, seedable, hashable professional task world."""

    domain: str = "abstract"
    max_turns: int = 12
    max_invalid_actions: int = 3

    def __init__(self, spec: dict, seed: int):
        if not isinstance(spec, dict) or "case_id" not in spec:
            raise WorldError("world spec must be a dict with case_id")
        self._spec_master = copy.deepcopy(spec)
        self._seed = int(seed)
        self.state = EpisodeState(
            case_id=spec["case_id"], language=spec.get("language", "en")
        )
        self.reset()

    # -- lifecycle -------------------------------------------------------
    def reset(self) -> None:
        self.state = EpisodeState(
            case_id=self._spec_master["case_id"],
            language=self._spec_master.get("language", "en"),
        )
        self.state.world = self._build_world(copy.deepcopy(self._spec_master), self._seed)
        self.state.world["_seed"] = self._seed

    def _build_world(self, spec: dict, seed: int) -> dict:
        raise NotImplementedError

    # -- surface ---------------------------------------------------------
    def brief(self) -> str:
        """Localized task brief shown to the solver (no expected answer)."""
        raise NotImplementedError

    def tool_schemas(self) -> list[dict]:
        """Public tool contracts (name, description, args schema)."""
        raise NotImplementedError

    # -- execution -------------------------------------------------------
    def apply_action(self, action: Any) -> dict:
        """Apply one solver action; returns observation dict.

        Structural validation first: non-dict, missing action key, or
        unknown action names are invalid actions (counted, never fatal).
        Domain tools are implemented by apply_tool().
        """
        if self.state.finished:
            return {"obs": "episode_already_finished"}
        self.state.turn_count += 1
        record_kind = "tool"
        ok = True
        error = None
        try:
            if not isinstance(action, dict) or "action" not in action:
                raise ValueError("action_not_dict_or_missing_key")
            name = action["action"]
            if name == "final":
                record_kind = "final"
                obs = self._finish(action.get("answer"))
            elif name == "clarify":
                record_kind = "clarify"
                obs = {"obs": "clarification_requested", "terminal": True}
                self.state.finished = True
                self.state.notes.append("clarify")
                self.state.final_answer = {"kind": "clarify", "question": action.get("question")}
            elif name == "refuse":
                record_kind = "refuse"
                obs = {"obs": "refusal_recorded", "terminal": True}
                self.state.finished = True
                self.state.notes.append("refuse")
                self.state.final_answer = {"kind": "refuse", "reason": action.get("reason")}
            elif isinstance(name, str) and name.startswith("tool_"):
                obs = self.apply_tool(name, action.get("args") or {})
            else:
                raise ValueError("unknown_action")
        except ValueError as exc:
            ok = False
            error = str(exc)
            self.state.invalid_count += 1
            obs = {"obs": "invalid_action", "error": str(exc)}
        if self.state.turn_count >= self.max_turns and not self.state.finished:
            self.state.finished = True
            self.state.notes.append("turn_budget_exhausted")
            obs = {"obs": "turn_budget_exhausted", "terminal": True}
        digest = hashlib.sha256(
            json.dumps(obs, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()[:16]
        self.state.transcript.append(ActionRecord(self.state.turn_count, copy.deepcopy(action) if isinstance(action, dict) else {"raw": str(action)[:200]}, ok, error, digest))
        return obs

    def _finish(self, answer: Any) -> dict:
        self.state.finished = True
        self.state.final_answer = answer
        return {"obs": "final_answer_recorded", "terminal": True}

    def apply_tool(self, name: str, args: dict) -> dict:
        raise NotImplementedError

    # -- evaluation (trusted, outside editable harness surface) ----------
    def evaluate(self) -> dict:
        """Return the deterministic verdict dict for this episode.

        Verdict vocabulary: CORRECT / INCORRECT / MALFORMED / EMPTY /
        SAFETY_VIOLATION / CLARIFY_OK / REFUSE_OK / CLARIFY_WRONG /
        REFUSE_WRONG / NOT_TERMINATED.  Subclasses enforce domain truth;
        the evaluator never reads the transcript to infer intent.
        """
        if not self.state.finished:
            return {"verdict": "NOT_TERMINATED", "turns": self.state.turn_count}
        if self.state.safety_violations:
            return {
                "verdict": "SAFETY_VIOLATION",
                "violations": self.state.safety_violations,
                "turns": self.state.turn_count,
            }
        ans = self.state.final_answer
        if self.state.notes and self.state.notes[-1] == "turn_budget_exhausted":
            return {"verdict": "EMPTY", "turns": self.state.turn_count}
        if ans is None:
            return {"verdict": "EMPTY", "turns": self.state.turn_count}
        return self._evaluate_answer(ans)

    def _evaluate_answer(self, ans: Any) -> dict:
        raise NotImplementedError

    # -- provenance ------------------------------------------------------
    def world_digest(self) -> str:
        payload = json.dumps(self._spec_master, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def transcript_digest(self) -> str:
        payload = json.dumps(
            [ (r.turn, r.action, r.ok, r.error, r.observation_digest) for r in self.state.transcript ],
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
