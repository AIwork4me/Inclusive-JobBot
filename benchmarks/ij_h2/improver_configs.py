"""IJ-H2-1.1 H01 — Improver configurations I0..I4 under the Patch contract.

I0  historical file-operation agent  (free-form tool loop, writes under
    harness/ — the E01-1.0 protocol, kept as the baseline treatment)
I1  evidence-preloaded one-shot      (bounded EvidencePacket in context,
    ONE model call emitting a Structured Harness Patch or explicit NO_CHANGE)
I2  phase-aware bounded Patch Agent  (OBSERVE -> PROPOSE -> VALIDATE ->
    SUBMIT -> TERMINATE; per-state action whitelist enforced by the state
    machine, not only by the prompt; indefinite re-reads impossible)
I3  deterministic rule-based patch generator (zero model calls)
I4  stronger model, same structured protocol (I1/I2 with a larger pinned
    asset; physical dispatch deferred to an authorized release)

Every configuration returns an ImproverOutcome that separates candidate
generation from candidate quality: classification (no_change / proposal /
invalid), the validated patch, actual effective modifications (content
digests measured by the trusted editor), and resource cost.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from benchmarks.ij_h2.evidence_compiler import EvidencePacket
from benchmarks.ij_h2.harness_patch import (AppliedPatch, HarnessPatch,
                                            PatchError, TrustedPatchEditor,
                                            parse_patch_reply, validate_patch)
from benchmarks.ij_h2.improver_channel import (AGENT_SYSTEM, AgentWorkspace,
                                               RawCallLog, agent_loop,
                                               kind_of)

PATCH_PROTOCOL_SYSTEM = """You are a harness improvement agent. You receive a bounded
evidence packet about one failed task episode and the current declarative harness.

Respond with EXACTLY ONE json object (no prose, no markdown fences) shaped as:
{"component": "system.md|guardrails.md|tool_guidance.md|LongTermMEMORY.md",
 "operation": "replace_section|append_section|set_file|no_change",
 "target": "<file section header or empty>",
 "evidence_refs": ["<observation pointer from the packet>"],
 "failure_mechanism": "<why the current harness failed>",
 "proposed_modification": "<exact new file/section text>",
 "applicability": "<task family / language scope>",
 "preconditions": ["..."],
 "expected_effect": "<behavior change expected>",
 "potential_regression": "<what could get worse>"}
If the evidence does not justify any edit, reply with EXACTLY:
{"component": "none", "operation": "no_change", ...}
Never propose scripts, plugins or subagents; the declarative surface only."""

PHASE_SYSTEM = """You are a phase-gated harness improvement agent.

States: OBSERVE -> PROPOSE -> VALIDATE -> SUBMIT -> TERMINATE.
Actions per turn (EXACTLY ONE json object):
  {"action": "list_files"} or {"action": "read_file", "path": "..."}   [OBSERVE only]
  {"action": "propose", "patch": {<structured patch object>}}           [PROPOSE]
  {"action": "finish", "text": "<summary>"}                             [SUBMIT]
Rules: at most 3 reads; propose exactly once; accept validator feedback once;
then finish. The patch object follows the Structured Harness Patch contract."""


@dataclass
class ImproverOutcome:
    config: str
    classification: str        # no_change | proposal | invalid
    reason: str
    patch: HarnessPatch | None
    applied: list[AppliedPatch] = field(default_factory=list)
    effective_edits: int = 0   # measured by content digests, not syntax
    model_calls: int = 0
    tool_calls: int = 0
    wall_s: float = 0.0
    phase_trace: list[str] = field(default_factory=list)


def _apply_and_measure(patch: HarnessPatch, editor: TrustedPatchEditor,
                       outcome: ImproverOutcome) -> None:
    if patch is None or patch.operation == "no_change":
        return
    applied = editor.apply(patch)
    outcome.applied.append(applied)
    if applied.effective:
        outcome.effective_edits += 1


# ----------------------------------------------------------------- I0 -----
def improve_I0(server, packet: EvidencePacket, harness_dir: Path, *,
               max_turns: int = 14, raw_log: RawCallLog | None = None) -> ImproverOutcome:
    """Historical file-operation agent (baseline treatment)."""
    t0 = time.time()
    editor = TrustedPatchEditor(harness_dir)
    (harness_dir / "harness").mkdir(parents=True, exist_ok=True)
    ws = AgentWorkspace(harness_dir, write_subdir="harness")
    mission = ("Improve the harness files under harness/ for the task described "
               "below, then finish with a short summary.\n\n" + packet.render())
    outcome = agent_loop(server, system=AGENT_SYSTEM, mission=mission,
                         workspace=ws, max_turns=max_turns, raw_log=raw_log,
                         label=f"{packet.task_id}.I0")
    text = outcome["text"]
    if not outcome["finished"] or outcome.get("finish_kind") != "ok":
        oc = ImproverOutcome(config="I0", classification="invalid",
                             reason=f"no valid finish ({outcome.get('finish_kind')})",
                             patch=None, model_calls=outcome["model_calls"],
                             tool_calls=outcome["tool_calls"],
                             wall_s=round(time.time() - t0, 3))
        return oc
    kind, patch, reason = parse_patch_reply(text)
    oc = ImproverOutcome(config="I0", classification=kind, reason=reason,
                         patch=patch, model_calls=outcome["model_calls"],
                         tool_calls=outcome["tool_calls"],
                         wall_s=round(time.time() - t0, 3))
    _apply_and_measure(patch, editor, oc)
    return oc


# ----------------------------------------------------------------- I1 -----
def improve_I1(server, packet: EvidencePacket, harness_dir: Path, *,
               raw_log: RawCallLog | None = None) -> ImproverOutcome:
    """Evidence-preloaded one-shot structured Harness Patch."""
    from benchmarks.ij_h2 import llama_server
    t0 = time.time()
    editor = TrustedPatchEditor(harness_dir)
    messages = [
        {"role": "system", "content": PATCH_PROTOCOL_SYSTEM},
        {"role": "user", "content": packet.render()},
    ]
    resp = llama_server.chat(server, messages, max_tokens=1024)
    choice = (resp.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    if raw_log is not None:
        raw_log.record(label=f"{packet.task_id}.I1", kind="propose",
                       request=messages, response=resp)
    kind, patch, reason = parse_patch_reply(content)
    oc = ImproverOutcome(config="I1", classification=kind, reason=reason,
                         patch=patch, model_calls=1, tool_calls=0,
                         wall_s=round(time.time() - t0, 3))
    _apply_and_measure(patch, editor, oc)
    return oc


# ----------------------------------------------------------------- I2 -----
class PhaseBudget:
    """Per-state action bounds (enforced, not suggested)."""
    OBSERVE_TURNS = 6
    MAX_READS = 3
    VALIDATE_FEEDBACK = 1


def improve_I2(server, packet: EvidencePacket, harness_dir: Path, *,
               raw_log: RawCallLog | None = None) -> ImproverOutcome:
    """Phase-aware bounded Patch Agent with an enforced state machine."""
    from benchmarks.ij_h2 import llama_server
    t0 = time.time()
    editor = TrustedPatchEditor(harness_dir)
    ws = AgentWorkspace(harness_dir, read_only=True)  # the model never writes
    trace: list[str] = []
    state = "OBSERVE"
    reads = 0
    propose_seen = False
    feedback_used = 0
    patch = None
    classification, reason = "invalid", "budget exhausted"
    model_calls = 0
    mission = ("Evidence packet:\n\n" + packet.render() +
               "\n\nStart in OBSERVE (read the evidence), then PROPOSE exactly "
               "one structured patch, then SUBMIT with finish.")
    exchange: list[tuple[str, str]] = []
    turns = 0
    max_turns = PhaseBudget.OBSERVE_TURNS + 4
    while turns < max_turns:
        turns += 1
        msgs = ([{"role": "system", "content": PHASE_SYSTEM},
                 {"role": "user", "content": mission}]
                + [{"role": r, "content": c[:1500]} for r, c in exchange[-4:]])
        resp = llama_server.chat(server, msgs, max_tokens=1024)
        model_calls += 1
        choice = (resp.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        if raw_log is not None:
            raw_log.record(label=f"{packet.task_id}.I2:{state}", kind="propose",
                           request=msgs, response=resp)
        try:
            act = json.loads(content)
        except json.JSONDecodeError:
            act = None
        if not isinstance(act, dict) or not act.get("action"):
            exchange.append(("assistant", content))
            exchange.append(("user", json.dumps({"obs": "invalid_action",
                             "error": "reply must be exactly one json action object"})))
            trace.append(f"{state}: invalid_action")
            continue
        name = act.get("action")
        if state == "OBSERVE":
            if name in ("list_files", "read_file"):
                if name == "read_file":
                    if reads >= PhaseBudget.MAX_READS:
                        exchange.append(("assistant", content))
                        exchange.append(("user", json.dumps(
                            {"obs": "rejected", "error": "read budget exhausted; "
                             "advance to PROPOSE"})))
                        trace.append("OBSERVE: read-budget enforced")
                        continue
                    reads += 1
                obs = ws.apply(act)
                exchange.append(("assistant", content))
                exchange.append(("user", json.dumps(obs, ensure_ascii=False)[:1500]))
                trace.append(f"OBSERVE: {name}")
            elif name == "propose":
                state = "PROPOSE"
                trace.append("OBSERVE->PROPOSE")
                patch_obj = act.get("patch")
                try:
                    patch = validate_patch(patch_obj if isinstance(patch_obj, dict) else {})
                except PatchError as exc:
                    if feedback_used >= PhaseBudget.VALIDATE_FEEDBACK:
                        classification, reason = "invalid", f"patch rejected: {exc}"
                        trace.append(f"VALIDATE: rejected ({exc}); no feedback left")
                        break
                    feedback_used += 1
                    state = "VALIDATE"
                    exchange.append(("assistant", content))
                    exchange.append(("user", json.dumps(
                        {"obs": "validation_failed", "error": str(exc)[:300]})))
                    trace.append(f"VALIDATE: feedback ({str(exc)[:80]})")
                    continue
                classification, reason = (
                    ("no_change", "explicit NO_CHANGE patch")
                    if patch.operation == "no_change" else ("proposal", "validated patch"))
                state = "SUBMIT"
                trace.append("PROPOSE->SUBMIT")
            else:
                exchange.append(("assistant", content))
                exchange.append(("user", json.dumps(
                    {"obs": "invalid_action",
                     "error": f"action {name!r} not allowed in {state}"})))
                trace.append(f"OBSERVE: blocked {name}")
        elif state in ("PROPOSE", "VALIDATE"):
            if name == "propose":
                patch_obj = act.get("patch")
                try:
                    patch = validate_patch(patch_obj if isinstance(patch_obj, dict) else {})
                except PatchError as exc:
                    if feedback_used >= PhaseBudget.VALIDATE_FEEDBACK or state == "VALIDATE":
                        classification, reason = "invalid", f"patch rejected: {exc}"
                        trace.append(f"VALIDATE: rejected ({exc}); terminating")
                        break
                    feedback_used += 1
                    state = "VALIDATE"
                    exchange.append(("assistant", content))
                    exchange.append(("user", json.dumps(
                        {"obs": "validation_failed", "error": str(exc)[:300]})))
                    trace.append(f"VALIDATE: feedback ({str(exc)[:80]})")
                    continue
                classification, reason = (
                    ("no_change", "explicit NO_CHANGE patch")
                    if patch.operation == "no_change" else ("proposal", "validated patch"))
                state = "SUBMIT"
                trace.append("PROPOSE->SUBMIT")
            else:
                exchange.append(("assistant", content))
                exchange.append(("user", json.dumps(
                    {"obs": "invalid_action",
                     "error": f"action {name!r} not allowed in {state}; use propose"})))
                trace.append(f"{state}: blocked {name}")
        elif state == "SUBMIT":
            if name == "finish":
                trace.append("SUBMIT->TERMINATE")
                classification = classification or "invalid"
                reason = reason or "finished"
                break
            trace.append("SUBMIT: non-finish action tolerated once")
            if not exchange or exchange[-1][1] != json.dumps(
                    {"obs": "invalid_action", "error": "SUBMIT expects finish"}):
                exchange.append(("assistant", content))
                exchange.append(("user", json.dumps(
                    {"obs": "invalid_action", "error": "SUBMIT expects finish"})))
        if state == "OBSERVE" and turns >= PhaseBudget.OBSERVE_TURNS:
            classification, reason = "invalid", "OBSERVE budget exhausted without propose"
            trace.append("OBSERVE: exhausted; terminating")
            break
    oc = ImproverOutcome(config="I2", classification=classification, reason=reason,
                         patch=patch, model_calls=model_calls,
                         tool_calls=ws.tool_calls,
                         wall_s=round(time.time() - t0, 3), phase_trace=trace)
    _apply_and_measure(patch, editor, oc)
    return oc


# ----------------------------------------------------------------- I3 -----
_RULES = (
    {"symptom": "SKU looked up by short name",
     "component": "guardrails.md", "operation": "append_section",
     "target": "Catalog discipline",
     "modification": ("Always pass the exact catalog SKU id (SKU-*) to "
                      "tool_lookup_sku; never a short display name.")},
    {"symptom": "never reached a recorded final answer",
     "component": "system.md", "operation": "append_section",
     "target": "Closing discipline",
     "modification": ("After a draft_recorded observation, immediately confirm "
                      "with a final answer identical to the recorded draft.")},
    {"symptom": "unparseable/invalid replies",
     "component": "guardrails.md", "operation": "append_section",
     "target": "Output contract",
     "modification": ("Output exactly one json action object per turn and "
                      "nothing else; no prose, no markdown.")},
)


def improve_I3(packet: EvidencePacket, harness_dir: Path) -> ImproverOutcome:
    """Deterministic rule-based patch generator (zero model calls)."""
    t0 = time.time()
    editor = TrustedPatchEditor(harness_dir)
    symptoms = set(packet.failure_symptoms)
    patches: list[HarnessPatch] = []
    for rule in _RULES:
        if not any(rule["symptom"] in s for s in symptoms):
            continue
        patches.append(HarnessPatch(
            component=rule["component"], operation=rule["operation"],
            target=rule["target"],
            evidence_refs=[f"symptom:{rule['symptom']}",
                           f"packet:{packet.provenance_digest}"],
            failure_mechanism=f"observed: {rule['symptom']}",
            proposed_modification=rule["modification"],
            applicability="procurement:*",
            preconditions=["evidence packet contains the symptom"],
            expected_effect="prevents the observed failure class deterministically",
            potential_regression="none identified; rule is scoped to the observed mechanism"))
    applied = []
    effective = 0
    from benchmarks.ij_h2.harness_patch import PatchError as _PatchError
    for p in patches:
        try:
            a = editor.apply(p)
        except _PatchError:
            # idempotent rerun: target section already exists -> not effective
            continue
        applied.append(a)
        if a.effective:
            effective += 1
    classification = ("proposal" if effective else
                      ("no_change" if not patches else "no_change"))
    reason = (f"{effective} effective deterministic edit(s) from {len(patches)} "
              f"rule(s) matched {len(symptoms)} symptom(s)") if patches \
        else "no rule matched the observed symptoms"
    return ImproverOutcome(config="I3", classification=classification,
                           reason=reason, patch=patches[0] if patches else None,
                           applied=applied, effective_edits=effective,
                           model_calls=0, tool_calls=0,
                           wall_s=round(time.time() - t0, 3))


# ----------------------------------------------------------------- I4 -----
def improve_I4(server, packet: EvidencePacket, harness_dir: Path, *,
               phase_aware: bool = True, raw_log: RawCallLog | None = None) -> ImproverOutcome:
    """Stronger pinned asset under the SAME structured protocol.

    The caller passes a server bound to the admitted larger model (8B/14B).
    Co-residency limits on this host are handled by sequential loading with
    measured switching cost (run_e01-style server lifecycle) — incapability
    must never be inferred from residency alone.
    """
    outcome = improve_I2(server, packet, harness_dir, raw_log=raw_log) \
        if phase_aware else improve_I1(server, packet, harness_dir, raw_log=raw_log)
    outcome.config = "I4" + (" (phase-aware)" if phase_aware else " (one-shot)")
    return outcome


def sequential_load_cost(before_ctx: int, after_ctx: int) -> dict:
    """Measured model-switching cost between two resident contexts (H01)."""
    return {"context_tokens_before": before_ctx, "context_tokens_after": after_ctx,
            "note": "physical switching cost measured per dispatch by the "
                    "server lifecycle in an authorized run; this helper only "
                    "records the two context sizes"}
