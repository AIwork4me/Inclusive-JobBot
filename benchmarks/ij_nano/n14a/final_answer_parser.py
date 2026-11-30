"""Trusted final-answer parser (IJ-NANO-1.4A, order section 16).

Implements docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md v1: recognizes
independently specified final-answer boundaries for the O1/O2/O3
representations and rejects every contract violation class explicitly.
No semantic repair ever happens here; raw evidence is never mutated;
extraction from reasoning channels is structurally impossible (the
accepted boundaries never include pre-boundary reasoning text).

Parse classes (stable string vocabulary, see the contract):
    OK, EMPTY, MULTIPLE_ANSWERS, AMBIGUOUS_BOUNDARY,
    TRUNCATED_AS_COMPLETE, DUPLICATE_KEYS, UNKNOWN_FIELD,
    MISSING_FIELD, INVALID_IDENTIFIER, NON_FINITE,
    UNSUPPORTED_REPRESENTATION
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field

OK = "OK"
EMPTY = "EMPTY"
MULTIPLE_ANSWERS = "MULTIPLE_ANSWERS"
AMBIGUOUS_BOUNDARY = "AMBIGUOUS_BOUNDARY"
TRUNCATED_AS_COMPLETE = "TRUNCATED_AS_COMPLETE"
DUPLICATE_KEYS = "DUPLICATE_KEYS"
UNKNOWN_FIELD = "UNKNOWN_FIELD"
MISSING_FIELD = "MISSING_FIELD"
INVALID_IDENTIFIER = "INVALID_IDENTIFIER"
NON_FINITE = "NON_FINITE"
UNSUPPORTED_REPRESENTATION = "UNSUPPORTED_REPRESENTATION"


@dataclass(frozen=True)
class FinalAnswer:
    value: object
    parse_class: str
    violations: tuple = field(default_factory=tuple)
    surface: str = ""          # json | dsl
    boundary: str = ""         # bare-object | fenced | tagged | dsl-line

    @property
    def ok(self) -> bool:
        return self.parse_class == OK


# ---------------------------------------------------------------------------
# boundary extraction
# ---------------------------------------------------------------------------
_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)\n?\s*```", re.DOTALL)
_TAG_OPEN, _TAG_CLOSE = "<final_answer>", "</final_answer>"

# a fenced block or tagged block or bare object — never surrounding prose
# that merely CONTAINS braces; prose-with-braces is AMBIGUOUS_BOUNDARY.


def _balanced(text: str) -> bool:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0 and not in_str


def _no_duplicate_object(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise _DuplicateKey(dup)
    return dict(pairs)


class _DuplicateKey(ValueError):
    def __init__(self, keys):
        super().__init__(f"duplicate keys: {keys}")
        self.keys = keys


def _extract_candidate(content: str, rep: dict):
    """Return (candidate_text, boundary, is_multiple, ambiguous).

    Boundary forms, per representation contract:
      json_schema (O1): one fenced ```json block, OR one tagged
        <final_answer>..</final_answer> block, OR the whole trimmed
        response being exactly one JSON object ("bare-object").
      grammar/compact DSL (O2/O3): the whole trimmed response is the
        DSL text (line-oriented; the grammar itself is enforced by the
        engine — this parser enforces the DSL line vocabulary).
    """
    kind = rep.get("type")
    text = content.strip()
    if kind == "json_schema":
        fenced = _FENCE_RE.findall(content)
        tagged = re.findall(
            re.escape(_TAG_OPEN) + r"(.*?)" + re.escape(_TAG_CLOSE),
            content, re.DOTALL)
        blocks = [("fenced", b.strip()) for b in fenced] + \
                 [("tagged", b.strip()) for b in tagged]
        if len(blocks) > 1:
            return None, "", True, False
        if len(blocks) == 1:
            return blocks[0][1], blocks[0][0], False, False
        if text.startswith("{"):
            if text.endswith("}") and _balanced(text):
                return text, "bare-object", False, False
            # a bare JSON attempt missing its terminator: truncated,
            # presented as an answer (contract class 3)
            return text, "bare-object-truncated", False, False
        # braces present but no declared boundary -> ambiguous
        if "{" in text:
            return None, "", False, True
        return None, "", False, False     # no JSON surface at all
    if kind in ("grammar", "compact_dsl"):
        if not text:
            return None, "", False, False
        return text, "dsl", False, False
    return None, "", False, False


# ---------------------------------------------------------------------------
# schema walk (fields, identifiers, finiteness)
# ---------------------------------------------------------------------------
def _schema_fields(schema: dict) -> tuple[set, set]:
    props = schema.get("properties")
    if not isinstance(props, dict):
        return set(), set()
    required = schema.get("required")
    req = set(required) if isinstance(required, list) else set()
    return set(props), req


_ID_VOCAB = re.compile(r"^[A-Za-z0-9_.:\-]+$")


def _check_value_errors(value, path) -> list[str]:
    errs = []
    if isinstance(value, float) and not math.isfinite(value):
        errs.append(f"non-finite number at {path}")
    elif isinstance(value, str):
        pass
    elif isinstance(value, dict):
        for k, v in value.items():
            errs.extend(_check_value_errors(v, f"{path}.{k}"))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            errs.extend(_check_value_errors(v, f"{path}[{i}]"))
    return errs


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------
class FinalAnswerParser:
    """Parser for one representation contract (immutable after init)."""

    identity = "ij_nano.14A.final_answer_parser@1"

    def __init__(self, representation: dict):
        self.rep = dict(representation)
        self.kind = self.rep.get("type")
        if self.kind not in ("json_schema", "grammar", "compact_dsl"):
            raise ValueError(
                f"unsupported representation type {self.kind!r}")

    def parse(self, content) -> FinalAnswer:
        if content is None:
            return FinalAnswer(None, EMPTY, ("response is None",))
        if not isinstance(content, str):
            content = str(content)
        if content.strip() == "":
            return FinalAnswer(None, EMPTY, ("empty model output",))
        cand, boundary, multi, ambiguous = _extract_candidate(
            content, self.rep)
        if multi:
            return FinalAnswer(None, MULTIPLE_ANSWERS,
                               ("more than one final-answer block",))
        if ambiguous:
            return FinalAnswer(None, AMBIGUOUS_BOUNDARY,
                               ("JSON-like content without a declared "
                                "final-answer boundary",))
        if cand is None:
            return FinalAnswer(None, AMBIGUOUS_BOUNDARY,
                               ("no final-answer boundary found",))
        if self.kind == "json_schema":
            return self._parse_json(cand, boundary)
        return self._parse_dsl(cand)

    # -- JSON schema representation ---------------------------------------
    def _parse_json(self, cand: str, boundary: str) -> FinalAnswer:
        try:
            obj = json.loads(cand, object_pairs_hook=_no_duplicate_object)
        except _DuplicateKey as exc:
            return FinalAnswer(None, DUPLICATE_KEYS, (str(exc),), "json",
                               boundary)
        except json.JSONDecodeError as exc:
            if not _balanced(cand):
                return FinalAnswer(None, TRUNCATED_AS_COMPLETE,
                                   (f"unbalanced structure: {exc}",),
                                   "json", boundary)
            return FinalAnswer(None, AMBIGUOUS_BOUNDARY,
                               (f"invalid JSON in boundary: {exc}",),
                               "json", boundary)
        if not isinstance(obj, dict):
            return FinalAnswer(None, UNSUPPORTED_REPRESENTATION,
                               ("final answer must be a JSON object",),
                               "json", boundary)
        allowed, req = _schema_fields(self.rep.get("schema") or {})
        violations = []
        if allowed:
            extra = sorted(set(obj) - allowed)
            if extra:
                violations.append(f"unknown fields: {extra}")
            if req:
                missing = sorted(req - set(obj))
                if missing:
                    violations.append(f"missing fields: {missing}")
        violations.extend(_check_value_errors(obj, "$"))
        ids = self.rep.get("identifier_fields") or []
        for f in ids:
            v = obj.get(f)
            if isinstance(v, str) and v and not _ID_VOCAB.match(v):
                violations.append(f"invalid identifier in {f}: {v!r}")
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, str) and item and \
                            not _ID_VOCAB.match(item):
                        violations.append(
                            f"invalid identifier in {f}[]: {item!r}")
        if violations:
            # explicit class priority: non-finite > identifier > field
            # shape (first matching violation text wins, deterministically)
            if any(v.startswith("non-finite") for v in violations):
                cls = NON_FINITE
            elif any(v.startswith("invalid identifier")
                     for v in violations):
                cls = INVALID_IDENTIFIER
            elif any(v.startswith("unknown") for v in violations):
                cls = UNKNOWN_FIELD
            elif any(v.startswith("missing") for v in violations):
                cls = MISSING_FIELD
            else:
                cls = TRUNCATED_AS_COMPLETE
            return FinalAnswer(None, cls, tuple(violations), "json",
                               boundary)
        return FinalAnswer(obj, OK, (), "json", boundary)

    # -- grammar / compact DSL representations ----------------------------
    def _parse_dsl(self, cand: str) -> FinalAnswer:
        lines = [ln for ln in cand.splitlines() if ln.strip()]
        if not lines:
            return FinalAnswer(None, EMPTY, ("no DSL lines",), "dsl")
        vocab = self.rep.get("line_pattern")
        violations = []
        if vocab:
            pat = re.compile(vocab)
            for ln in lines:
                if not pat.match(ln.strip()):
                    violations.append(f"line outside DSL grammar: {ln!r}")
        if violations:
            return FinalAnswer(None, UNSUPPORTED_REPRESENTATION,
                               tuple(violations), "dsl", "dsl")
        return FinalAnswer(lines, OK, (), "dsl", "dsl")
