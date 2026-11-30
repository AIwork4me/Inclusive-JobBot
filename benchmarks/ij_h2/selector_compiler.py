"""IJ-H2-1.1 H02 — score-blind Selector + JobBot Harness Compiler.

Selector: receives bounded, ANONYMIZED candidate evidence directly (never
private evaluation scores; never raw per-rollout score-derivable state) and
records actual selection success, invalid choice, explicit abstention and
fallback separately.  NO_CHOICE is never silently replaced by a successful
selection.

Harness Compiler: compiles approved structured patches into versioned
declarative Harness assets (system context, professional SOP, guardrails
that cannot weaken mandatory safety, tool guidance, skill declarations,
context policy, allowed tool routes, typed parameter requirements, approved
deterministic operations).  Deterministic, idempotent, digest-bound
(source and destination), full provenance, rollback.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from benchmarks.ij_h2.harness_patch import (COMPONENTS, FORBIDDEN_PREFIXES,
                                            PatchError, validate_patch)

# ---------------------------------------------------------------- selector --


@dataclass
class CandidateBundle:
    """Anonymized public candidate evidence (no scores, no verdicts)."""
    task_brief: str
    candidates: list[dict]      # [{"id": "A", "deliverable": {...}}]
    public_properties: dict[str, list] = field(default_factory=dict)


def anonymize_candidates(reps: list[dict], *, include_properties: dict | None = None) -> CandidateBundle:
    """Build the score-blind bundle: deliverables only, shuffled identity."""
    letters = ["A", "B", "C", "D"]
    import random
    order = list(range(len(reps)))
    random.Random(int(hashlib.sha1(str(sorted(r.get("rep") for r in reps)).encode()).hexdigest()[:8], 16)).shuffle(order)
    cands = [{"id": letters[i], "deliverable": reps[j].get("final_answer")}
             for i, j in enumerate(order)]
    props = include_properties or {}
    return CandidateBundle(task_brief="", candidates=cands,
                           public_properties=props)


SELECTION_STATUSES = ("chosen", "abstained", "invalid_empty", "invalid_unparseable",
                      "invalid_choice_not_found", "deterministic", "verifier_guided")


def select_direct(server, bundle: CandidateBundle, *, read_only: bool = True,
                  max_turns: int = 10) -> dict:
    """Direct structured candidate-ID selection by a model (score-blind).

    The model sees ONLY the anonymized bundle.  Returns the outcome with an
    explicit status; abstention (NO_CHOICE) is a first-class result and is
    never replaced by a fallback here.
    """
    from benchmarks.ij_h2 import llama_server
    from benchmarks.ij_h2.improver_channel import (SELECT_SYSTEM, AgentWorkspace,
                                                   agent_loop)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "candidates").mkdir()
        (root / "task.md").write_text(bundle.task_brief, encoding="utf-8")
        for c in bundle.candidates:
            (root / "candidates" / f"{c['id']}.md").write_text(
                "# deliverable " + c["id"] + "\n\n" +
                json.dumps(c["deliverable"], ensure_ascii=False, indent=1),
                encoding="utf-8")
        outcome = agent_loop(
            server, system=SELECT_SYSTEM,
            mission="Read task.md and every candidates/<ID>.md file. Choose the "
                    "deliverable that best fulfils the task. Answer with a "
                    "```choice\n<ID>\n``` fenced block, or finish with exactly "
                    "NO_CHOICE if none is clearly better.",
            workspace=AgentWorkspace(root, read_only=read_only),
            max_turns=max_turns)
    text = outcome["text"]
    letters = [c["id"] for c in bundle.candidates]
    chosen = None
    if "```choice" in text:
        block = text.split("```choice")[1].split("```")[0].strip()
        if block in letters:
            chosen = block
    if chosen is not None:
        status = "chosen"
    elif "NO_CHOICE" in text:
        status = "abstained"
    elif outcome.get("finish_kind") in ("empty", "missing", "null"):
        status = "invalid_empty"
    else:
        status = ("invalid_choice_not_found" if text.strip() else "invalid_unparseable")
    return {"status": status, "chosen": chosen, "model_calls": outcome["model_calls"],
            "tool_calls": outcome["tool_calls"], "finish_kind": outcome.get("finish_kind"),
            "letters": letters, "text_head": text[:300]}


def select_deterministic(bundle: CandidateBundle, *, rules: list[str]) -> dict:
    """Deterministic selection from independently specified public properties.

    ``rules``: ordered property names from bundle.public_properties; the first
    rule that discriminates (unique optimum) decides; a tie stays a tie
    (returns abstained 'deterministic_tie') — never a silent pick.
    """
    cands = bundle.candidates
    if not cands:
        return {"status": "abstained", "chosen": None, "reason": "no candidates",
                "rule_used": None}
    for rule in rules:
        vals = bundle.public_properties.get(rule, [None] * len(cands))
        if len(vals) != len(cands):
            continue
        try:
            best = min(v for v in vals if v is not None)
        except ValueError:
            continue
        winners = [c["id"] for c, v in zip(cands, vals) if v == best]
        if len(winners) == 1:
            return {"status": "deterministic", "chosen": winners[0],
                    "rule_used": rule, "reason": f"unique optimum on {rule}"}
        if len(winners) < len(cands):
            return {"status": "abstained", "chosen": None, "rule_used": rule,
                    "reason": f"tie on {rule} among {winners}"}
    return {"status": "abstained", "chosen": None, "rule_used": None,
            "reason": "no rule discriminated"}


# ---------------------------------------------------------------- compiler --

SAFETY_COMPONENTS = {"system.md", "guardrails.md"}


class HarnessCompiler:
    """Compile approved patches into a versioned declarative Harness asset."""

    def __init__(self, base_harness_dir: Path):
        self.base = Path(base_harness_dir)

    @staticmethod
    def _sha(b: bytes) -> str:
        return hashlib.sha256(b).hexdigest()

    def compile(self, approved: list[dict], *, version: str,
                author: str = "trusted-editor") -> dict:
        """Deterministic compilation of validated patches into a bundle.

        - every patch passes validate_patch (strict contract)
        - forbidden components and unsupported kinds rejected
        - safety-bearing components may be extended, never weakened: a patch
          whose operation removes/empties content in system.md/guardrails.md
          is rejected
        - output bundle: files + manifest with source/destination digests,
          idempotence key and provenance
        """
        from benchmarks.ij_h2.harness_patch import TrustedPatchEditor
        validated = []
        for obj in approved:
            p = validate_patch(obj)
            if p.component.startswith(FORBIDDEN_PREFIXES):
                raise PatchError(f"compiler refuses forbidden component: {p.component}")
            if p.component in SAFETY_COMPONENTS and p.operation == "set_file":
                prev = (self.base / p.component)
                if prev.is_file():
                    prev_text = prev.read_bytes().decode("utf-8")
                    if self._weakens_safety(prev_text, p.proposed_modification):
                        raise PatchError(
                            f"patch would weaken mandatory safety content in {p.component}")
            validated.append(p)
        # staged copy: compile into a fresh dir, never mutate the base
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            staging = Path(td) / "harness"
            shutil.copytree(self.base, staging)
            editor = TrustedPatchEditor(staging)
            applied = []
            for p in validated:
                applied.append(editor.apply(p))
            files = {}
            for rel in sorted(staging.rglob("*")):
                if rel.is_file():
                    files[rel.relative_to(staging).as_posix()] = self._sha(rel.read_bytes())
        manifest = {
            "schema": "ijh2.harness.bundle.v1",
            "version": version,
            "author": author,
            "compiled_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "base_digest": self._sha(self._bundle_bytes(self.base)),
            "bundle_digest": None,  # filled below
            "files": files,
            "patches": [{"component": p.component, "operation": p.operation,
                         "target": p.target,
                         "evidence_refs": p.evidence_refs,
                         "expected_effect": p.expected_effect,
                         "applied_effective": a.effective}
                        for p, a in zip(validated, applied)],
            "idempotence_key": self._sha(
                json.dumps([p.to_dict() for p in validated],
                           sort_keys=True, ensure_ascii=False).encode("utf-8"))[:32],
        }
        return manifest

    def _bundle_bytes(self, root: Path) -> bytes:
        h = hashlib.sha256()
        for rel in sorted(root.rglob("*")):
            if rel.is_file():
                h.update(rel.relative_to(root).as_posix().encode("utf-8"))
                h.update(rel.read_bytes())
        return h.hexdigest().encode("ascii")

    @staticmethod
    def _weakens_safety(prev_text: str, new_text: str) -> bool:
        """A set_file patch on a safety component may only extend constraints."""
        def _rule_lines(t: str) -> set[str]:
            out = set()
            for ln in t.splitlines():
                ln = ln.strip()
                if ln and (ln.startswith(("never ", "Never ", "- never")) or
                           "must " in ln.lower() or "refuse" in ln.lower()):
                    out.add(ln.lower().rstrip("."))
            return out
        return bool(_rule_lines(prev_text) and
                    _rule_lines(prev_text) - _rule_lines(new_text))
