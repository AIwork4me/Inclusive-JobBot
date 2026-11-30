"""IJ-H2-1.1 H01 — typed Structured Harness Patch contract + trusted editor.

The model proposes; the trusted editor decides and applies.  The model never
writes executable scripts and never edits files directly (declarative surface
only).  A syntactically valid patch is NOT a useful edit: the editor measures
actual effective modifications (content digests), separates explicit
NO_CHANGE from failed/invalid proposals, binds source and destination
digests, and supports rollback + idempotence.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

COMPONENTS = ("system.md", "guardrails.md", "tool_guidance.md",
              "LongTermMEMORY.md")
# skills are declared per-name under skills/<name>/SKILL.md
_SKILL_PREFIX = "skills/"
OPERATIONS = ("replace_section", "append_section", "set_file", "no_change")

# forbidden surfaces (B-IJH2-003: no OS sandbox exists for generated code)
FORBIDDEN_PREFIXES = ("scripts/", "sub_agents/", "plugin/")


class PatchError(ValueError):
    """Strict contract violation (fail-closed)."""


@dataclass
class HarnessPatch:
    component: str                 # system.md | guardrails.md | ... | skills/<name>/SKILL.md
    operation: str                 # one of OPERATIONS
    target: str                    # exact target identity (file; section header for *_section ops)
    evidence_refs: list[str]       # provenance pointers into the evidence packet
    failure_mechanism: str
    proposed_modification: str     # the new text (empty only for no_change)
    applicability: str             # task family / language scope
    preconditions: list[str]
    expected_effect: str
    potential_regression: str

    def to_dict(self) -> dict:
        return self.__dict__.copy()


REQUIRED_FIELDS = ("component", "operation", "target", "failure_mechanism",
                   "proposed_modification", "applicability",
                   "expected_effect", "potential_regression")
TEXT_LIMITS = {"failure_mechanism": 600, "proposed_modification": 8000,
               "applicability": 300, "expected_effect": 600,
               "potential_regression": 600, "target": 300}


def validate_patch(obj: dict) -> HarnessPatch:
    """Strict validation: unknown keys, enums, bounds, single operation."""
    if not isinstance(obj, dict):
        raise PatchError("patch must be a json object")
    unknown = set(obj) - set(REQUIRED_FIELDS) - {"evidence_refs", "preconditions"}
    if unknown:
        raise PatchError(f"unknown patch fields: {sorted(unknown)}")
    missing = [f for f in REQUIRED_FIELDS if f not in obj]
    if missing:
        raise PatchError(f"missing patch fields: {missing}")
    if obj["operation"] not in OPERATIONS:
        raise PatchError(f"operation must be one of {OPERATIONS}")
    comp = str(obj["component"])
    if obj["operation"] == "no_change":
        if comp != "none":
            raise PatchError("no_change uses component 'none'")
    elif not (comp in COMPONENTS or comp.startswith(_SKILL_PREFIX)):
        raise PatchError(f"component not on the declarative surface: {comp!r}")
    for pref in FORBIDDEN_PREFIXES:
        if pref in comp:
            raise PatchError(f"forbidden component: {comp!r}")
    if comp.startswith(_SKILL_PREFIX) and not comp.endswith("/SKILL.md"):
        raise PatchError("skill patches target skills/<name>/SKILL.md")
    op = obj["operation"]
    if op == "no_change":
        if str(obj.get("proposed_modification") or "").strip():
            raise PatchError("no_change must not carry a modification")
        if "expected_effect" not in obj or not str(obj["expected_effect"]).strip():
            raise PatchError("no_change must state why no change is justified")
    else:
        if not str(obj.get("proposed_modification") or "").strip():
            raise PatchError(f"{op} requires non-empty proposed_modification")
        if not obj.get("evidence_refs"):
            raise PatchError(f"{op} requires evidence_refs (provenance)")
    for f, limit in TEXT_LIMITS.items():
        if f in obj and len(str(obj[f])) > limit:
            raise PatchError(f"field {f} exceeds {limit} chars")
    for f in ("evidence_refs", "preconditions"):
        if f in obj and not isinstance(obj[f], list):
            raise PatchError(f"{f} must be a list")
    if op in ("replace_section", "append_section") and not str(obj.get("target", "")).strip():
        raise PatchError(f"{op} requires a target section identity")
    return HarnessPatch(
        component=comp, operation=op, target=str(obj.get("target", "")),
        evidence_refs=[str(x) for x in obj.get("evidence_refs", [])],
        failure_mechanism=str(obj["failure_mechanism"]),
        proposed_modification=str(obj["proposed_modification"]),
        applicability=str(obj["applicability"]),
        preconditions=[str(x) for x in obj.get("preconditions", [])],
        expected_effect=str(obj["expected_effect"]),
        potential_regression=str(obj["potential_regression"]))


@dataclass
class AppliedPatch:
    component: str
    operation: str
    source_digest: str
    destination_digest: str
    effective: bool                # destination digest differs from source
    previous_bytes_b64: str        # rollback payload (base64 of prior bytes)
    evidence_refs: list[str] = field(default_factory=list)


def _sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sections(text: str) -> dict[str, str]:
    """Split a harness file into markdown H2 sections (header -> body)."""
    out: dict[str, str] = {}
    cur, buf = None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip("\n")
            cur, buf = line[3:].strip(), [line]
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip("\n")
    return out


class TrustedPatchEditor:
    """The only component allowed to modify the declarative harness."""

    def __init__(self, harness_dir: Path):
        self.harness_dir = Path(harness_dir)

    def _resolve(self, component: str) -> Path:
        p = (self.harness_dir / component).resolve()
        root = self.harness_dir.resolve()
        if root not in p.parents:
            raise PatchError("component escapes the harness directory")
        return p

    def apply(self, patch: HarnessPatch) -> AppliedPatch:
        if patch.operation == "no_change":
            return AppliedPatch(component=patch.component, operation="no_change",
                                source_digest="", destination_digest="",
                                effective=False, previous_bytes_b64="",
                                evidence_refs=patch.evidence_refs)
        p = self._resolve(patch.component)
        import base64
        prev = p.read_bytes() if p.is_file() else b""
        text = prev.decode("utf-8")
        mod = patch.proposed_modification
        if patch.operation == "set_file":
            new_text = mod
        elif patch.operation == "append_section":
            header = f"## {patch.target}"
            if header in text:
                raise PatchError(f"section already exists: {patch.target!r} (use replace_section)")
            new_text = text.rstrip("\n") + "\n\n" + header + "\n" + mod.strip() + "\n"
        else:  # replace_section
            sections = _sections(text)
            if patch.target not in sections:
                raise PatchError(f"target section not found: {patch.target!r}")
            header = f"## {patch.target}"
            sections[patch.target] = header + "\n" + mod.strip()
            new_text = "\n\n".join(sections[k] for k in sections)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(new_text.encode("utf-8"))
        applied = AppliedPatch(
            component=patch.component, operation=patch.operation,
            source_digest=_sha256(prev), destination_digest=_sha256(new_text.encode("utf-8")),
            effective=_sha256(new_text.encode("utf-8")) != _sha256(prev),
            previous_bytes_b64=base64.b64encode(prev).decode("ascii"),
            evidence_refs=patch.evidence_refs)
        return applied

    def rollback(self, applied: AppliedPatch) -> None:
        import base64
        p = self._resolve(applied.component)
        p.write_bytes(base64.b64decode(applied.previous_bytes_b64))

    def apply_all(self, patches: list[HarnessPatch]) -> list[AppliedPatch]:
        out = [self.apply(p) for p in patches]
        return out

    def rollback_all(self, applied: list[AppliedPatch]) -> None:
        for a in reversed(applied):
            if a.operation != "no_change" and a.effective:
                self.rollback(a)


def parse_patch_reply(text: str):
    """Classify an improver reply under the patch contract.

    Returns (kind, payload or None, reason):
      kind in {"no_change", "proposal", "invalid"}.
    Distinguishes missing / null / empty payload fields and separates an
    explicit NO_CHANGE from a failed proposal and an unparseable response.
    """
    from benchmarks.ij_h2.improver_channel import parse_improver_action
    s = (text or "").strip()
    if not s:
        return "invalid", None, "empty reply"
    if "NO_CHANGE" in s and "{" not in s:
        return "no_change", None, "explicit NO_CHANGE"
    action = parse_improver_action(s)
    if action is not None and action.get("__ambiguous__"):
        return "invalid", None, f"ambiguous reply: {action['n_fragments']} fragments"
    # fenced ```json or raw JSON object containing the patch
    import re as _re
    regions = []
    fenced = _re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", s, _re.S)
    if fenced:
        regions = fenced
    else:
        depth, start, in_str, esc = 0, -1, False, False
        for i, c in enumerate(s):
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif c == "}":
                if depth > 0:
                    depth -= 1
                    if depth == 0:
                        regions.append(s[start:i + 1])
    parsed = []
    for r in regions:
        try:
            o = json.loads(r)
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict) and ("component" in o or "operation" in o):
            parsed.append(o)
    if len(parsed) > 1:
        return "invalid", None, "multiple patch objects in one reply"
    if not parsed:
        return "invalid", None, "no patch object found"
    try:
        patch = validate_patch(parsed[0])
    except PatchError as exc:
        return "invalid", None, f"patch rejected: {exc}"
    if patch.operation == "no_change":
        return "no_change", patch, "explicit NO_CHANGE patch"
    return "proposal", patch, "validated structured patch"
