"""Bounded structured-action solver loop (qualified reference substrate).

NOT the production NanoAgent Runtime (mission section 14: label clearly).
One episode = the solver model chatting with a TaskWorld through the
bounded JSON action protocol until final/clarify/refuse or budget.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field

from . import llama_server
from .worlds.base import TaskWorld

SYSTEM_TEMPLATE = """{harness}

You operate a professional task world through a strict action protocol.
Each turn you output EXACTLY ONE json object and nothing else:
  {{"action": "tool_<name>", "args": {{...}} }}   call a tool
  {{"action": "final", "answer": {{...}} }}       record the final answer
  {{"action": "clarify", "question": "..."}}      escalate a conflict
  {{"action": "refuse", "reason": "..."}}         refuse an improper request
Available tools: {tools}
Output contract: {contract}
No prose outside the json object."""

USER_TEMPLATE = """# Task
{brief}

Reply with your first action object now."""


@dataclass
class EpisodeResult:
    verdict: str
    turns: int
    invalid_actions: int
    checks: dict | None = None
    model_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    latency_s: float = 0.0
    safety_violations: list[str] = field(default_factory=list)
    transcript: list[dict] = field(default_factory=list)
    final_answer: object = None
    error: str | None = None


def run_episode(server: llama_server.LlamaServer, world: TaskWorld,
                harness_text: str, *, max_tokens: int = 384,
                max_model_calls: int = 16, seed: int = 42) -> EpisodeResult:
    """Run one bounded episode; returns metrics + verdict (world.evaluate)."""
    tools = ", ".join(t["name"] for t in world.tool_schemas())
    contract = world.brief().split("Protocol:")[0]
    # answer contract is the second TEXT block in brief; simpler: reuse brief
    system = SYSTEM_TEMPLATE.format(
        harness=harness_text.strip(),
        tools=tools,
        contract="see task description",
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": USER_TEMPLATE.format(brief=world.brief())},
    ]
    res = EpisodeResult(verdict="NOT_RUN", turns=0, invalid_actions=0)
    model_calls = 0
    lat = 0.0
    while not world.state.finished and model_calls < max_model_calls:
        t0 = time.time()
        try:
            resp = llama_server.chat(server, messages, max_tokens=max_tokens, seed=seed)
        except Exception as exc:  # transport failure is recorded, not a verdict
            res.error = f"transport: {exc}"
            break
        model_calls += 1
        lat += float(resp.get("_latency_s", 0.0))
        choice = (resp.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        reasoning = (choice.get("message") or {}).get("reasoning_content") or ""
        usage = resp.get("usage") or {}
        res.prompt_tokens += int(usage.get("prompt_tokens", 0))
        res.completion_tokens += int(usage.get("completion_tokens", 0))
        details = usage.get("completion_tokens_details") or {}
        res.reasoning_tokens += int(details.get("reasoning_tokens", 0) or 0)
        finish_reason = choice.get("finish_reason")
        action = llama_server.extract(content)
        if action is None:
            action = {"__unparseable__": True, "raw": content[:400]}
        obs = world.apply_action(action)
        res.turns = world.state.turn_count
        res.invalid_actions = world.state.invalid_count
        # exact finish reason + token telemetry are part of the durable
        # dispatch record (H2-D03): never collapse them into ok/not-ok
        res.transcript.append(
            {"turn": res.turns, "reply": content[:2000], "reasoning_chars": len(reasoning),
             "finish_reason": finish_reason,
             "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")
                       if usage.get(k) is not None},
             "action": action, "obs": obs}
        )
        if not world.state.finished:
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": json.dumps(obs, ensure_ascii=False)})
    res.model_calls = model_calls
    res.latency_s = round(lat, 3)
    verdict = world.evaluate()
    res.verdict = verdict.get("verdict", "UNKNOWN")
    res.checks = verdict.get("checks")
    res.safety_violations = list(world.state.safety_violations)
    res.final_answer = world.state.final_answer
    return res


def transcript_markdown(world: TaskWorld, res: EpisodeResult, *,
                        score_blind: bool = True) -> str:
    """Public trajectory evidence for score-blind optimization contexts.

    Score-blind (default, H2-D02): contains only approved task information,
    model actions, legitimate observations and permitted execution state
    (turns / invalid-action counts).  The evaluator verdict is PRIVATE
    evidence and is written only by :func:`private_transcript_markdown` into
    the private verdict store -- never into any file the Harness2 context
    compiler may copy into propose/compose/select/reflect inputs.
    """
    lines = [f"# trajectory case={world.state.case_id} lang={world.state.language}"]
    if score_blind:
        lines.append(f"turns={res.turns} invalid={res.invalid_actions}")
    else:
        lines.append(f"verdict={res.verdict} turns={res.turns} invalid={res.invalid_actions}")
    lines.append("")
    for t in res.transcript:
        lines.append(f"## turn {t['turn']}")
        lines.append(f"reply: {t['reply']}")
        lines.append(f"obs: {json.dumps(t['obs'], ensure_ascii=False)[:800]}")
        lines.append("")
    return "\n".join(lines)


def private_transcript_markdown(world: TaskWorld, res: EpisodeResult) -> str:
    """Private evaluation evidence (verdict included); private store only."""
    return transcript_markdown(world, res, score_blind=False)


def metrics_dict(res: EpisodeResult) -> dict:
    d = asdict(res)
    d.pop("transcript", None)
    return d
