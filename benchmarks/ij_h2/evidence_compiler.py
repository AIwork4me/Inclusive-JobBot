"""IJ-H2-1.1 H01 — Evidence Compiler (deterministic, bounded, score-blind).

Constructs the structured evidence packet the recovered Improver protocols
consume.  Deterministic given the same inputs, token-aware, provenance-
preserving, and score-blind at construction time: the compiler consumes only
PUBLIC score-blind trajectories and refuses any file that carries evaluator
verdict lines (H2-D02 lesson: exclusion by filename alone is insufficient --
the content is inspected).

Sections (mission order H01):
  public task description / current harness / relevant tool contracts /
  permitted action observations / actual failure symptoms / editable
  component inventory / remaining resource budget.

Mandatory business constraints (the task brief) are never truncated;
optional evidence sections are bounded with explicit truncation records.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

# a public trajectory must not carry evaluator verdicts (H2-D02)
_VERDICT_LINE = re.compile(r"^verdict=\S+", re.M)

EDITABLE_COMPONENTS = ("system.md", "guardrails.md", "tool_guidance.md",
                       "LongTermMEMORY.md")


def estimate_tokens(text: str) -> int:
    """Deterministic local token estimate (heuristic: ~4 chars/token)."""
    return max(1, (len(text) + 3) // 4)


@dataclass
class Observation:
    """One permitted action observation with provenance."""
    source_run: str
    path: str
    turn: int
    kind: str          # reply | obs | invalid_action | terminal
    content: str


@dataclass
class EvidencePacket:
    task_id: str
    language: str
    task_brief: str                       # MANDATORY: never truncated
    harness: dict[str, str]               # current declarative harness
    tool_contracts: str
    observations: list[Observation]
    failure_symptoms: list[str]
    editable_components: list[str]
    budget_remaining_tokens: int
    packet_tokens: int
    truncated: list[str] = field(default_factory=list)
    provenance_digest: str = ""

    def render(self) -> str:
        """Render the bounded packet text for an improver context."""
        parts = [f"# Evidence packet: {self.task_id} ({self.language})",
                 self.task_brief, "", "## Current harness"]
        for name in EDITABLE_COMPONENTS:
            body = self.harness.get(name, "").strip()
            if body:
                parts.append(f"### {name}\n{body}")
        parts.append("## Tool contracts\n" + self.tool_contracts)
        parts.append(f"## Permitted action observations ({len(self.observations)})")
        for o in self.observations:
            parts.append(f"- [{o.kind} t{o.turn} {o.source_run}::{o.path}] {o.content}")
        parts.append("## Failure symptoms")
        for s in self.failure_symptoms:
            parts.append(f"- {s}")
        parts.append("## Editable components: "
                     + ", ".join(self.editable_components))
        parts.append(f"## Remaining budget: ~{self.budget_remaining_tokens} tokens")
        if self.truncated:
            parts.append("## Truncation records")
            for t in self.truncated:
                parts.append(f"- {t}")
        parts.append("## Provenance digest: " + self.provenance_digest)
        return "\n".join(parts)


def _refuse_verdict_bearing(text: str, path: str) -> str | None:
    if _VERDICT_LINE.search(text):
        return path
    return None


def parse_public_trajectory(md: str) -> list[Observation]:
    """Extract observations from a score-blind public trajectory file."""
    obs: list[Observation] = []
    turn = 0
    section = None
    reply_buf: list[str] = []
    for line in md.splitlines():
        m = re.match(r"^## turn (\d+)", line)
        if m:
            if section == "reply" and reply_buf:
                obs.append(Observation("", "", turn, "reply", " ".join(reply_buf)))
            reply_buf = []
            turn = int(m.group(1))
            section = None
            continue
        if line.startswith("reply: "):
            section = "reply"
            reply_buf = [line[7:]]
        elif line.startswith("obs: "):
            if section == "reply" and reply_buf:
                obs.append(Observation("", "", turn, "reply", " ".join(reply_buf)))
                reply_buf = []
            obs.append(Observation("", "", turn, "obs", line[5:]))
            section = "obs"
        elif section == "reply" and line.strip():
            reply_buf.append(line.strip())
    if section == "reply" and reply_buf:
        obs.append(Observation("", "", turn, "reply", " ".join(reply_buf)))
    return obs


class EvidenceCompiler:
    """Deterministic bounded packet construction (same inputs -> same bytes)."""

    def __init__(self, *, token_budget: int = 6000,
                 max_observations: int = 40):
        self.token_budget = int(token_budget)
        self.max_observations = int(max_observations)

    def compile(self, *, task_id: str, language: str, task_brief: str,
                harness: dict[str, str], tool_contracts: str,
                trajectory_files: list[tuple[str, Path]],
                remaining_rollouts: int, rollout_cost_tokens: int = 800) -> EvidencePacket:
        truncated: list[str] = []
        # score-blind gate: refuse verdict-bearing files outright (content-
        # level inspection, not filename exclusion)
        observations: list[Observation] = []
        for source_run, path in trajectory_files:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
            bad = _refuse_verdict_bearing(text, str(path))
            if bad:
                raise ValueError(
                    f"score-blind violation: private verdict line found in {bad}; "
                    "the Evidence Compiler refuses verdict-bearing files")
            for o in parse_public_trajectory(text):
                o.source_run = source_run
                o.path = Path(path).name
                observations.append(o)
        # bounded observation window: keep the tail (most recent behavior),
        # record the truncation
        if len(observations) > self.max_observations:
            dropped = len(observations) - self.max_observations
            truncated.append(
                f"observations: dropped {dropped} oldest of {len(observations)} "
                f"(bounded window {self.max_observations})")
            observations = observations[-self.max_observations:]
        failure_symptoms = derive_failure_symptoms(observations)
        harness = {k: (harness.get(k) or "") for k in EDITABLE_COMPONENTS}
        packet = EvidencePacket(
            task_id=task_id, language=language, task_brief=task_brief,
            harness=harness, tool_contracts=tool_contracts,
            observations=observations, failure_symptoms=failure_symptoms,
            editable_components=list(EDITABLE_COMPONENTS),
            budget_remaining_tokens=0, packet_tokens=0,
            truncated=truncated, provenance_digest="")
        rendered = packet.render()
        packet.packet_tokens = estimate_tokens(rendered)
        packet.budget_remaining_tokens = max(
            0, self.token_budget - packet.packet_tokens
            - remaining_rollouts * rollout_cost_tokens)
        # provenance digest binds every consumed observation (source, path, turn)
        h = hashlib.sha256()
        for o in packet.observations:
            h.update(f"{o.source_run}::{o.path}::{o.turn}::{o.kind}::{o.content}".encode("utf-8"))
        packet.provenance_digest = h.hexdigest()[:32]
        final = packet.render()
        packet.packet_tokens = estimate_tokens(final)
        return packet


def derive_failure_symptoms(observations: list[Observation]) -> list[str]:
    """Deterministic public symptom extraction from permitted observations."""
    symptoms: list[str] = []
    invalid = sum(1 for o in observations if o.kind == "reply"
                  and ("__unparseable__" in o.content or '"obs": "invalid_action"' in o.content))
    if invalid:
        symptoms.append(f"unparseable/invalid replies observed: {invalid} turn(s)")
    if any('draft_recorded' in o.content for o in observations if o.kind == "obs"):
        if not any('final_answer_recorded' in o.content for o in observations if o.kind == "obs"):
            symptoms.append("draft recorded but episode never reached a recorded final answer")
    if any('sku_not_found' in o.content for o in observations if o.kind == "obs"):
        symptoms.append("SKU looked up by short name returned sku_not_found (exact catalog id required)")
    if observations and observations[-1].kind == "obs" and "terminal" not in observations[-1].content:
        symptoms.append("episode ended without a terminal observation")
    return symptoms
