"""Diagnostic semantic interpretation (IJEVAL 14A-PRIORITY section 2).

Separates the UNDERLYING semantic content of structurally-rejected
model outputs into four diagnostic classes (order section 2):

  SEMANTICALLY_CORRECT_STRUCTURALLY_INVALID
  PARTIALLY_SEMANTICALLY_CORRECT
  SEMANTICALLY_INCORRECT
  SEMANTIC_NOT_EVALUABLE

Rules (binding):
  - Truth comes ONLY from the independently specified oracle ground
    truth derivation (oracle_X truth), never from stored expectations
    beyond that derivation.
  - The model's answer is extracted from its own output text by
    independently specified tolerant rules per primitive. The answer is
    NEVER repaired, rewritten or supplemented with expected values:
    extraction captures only what the model actually said, and mixed /
    ambiguous signals classify as NOT_EVALUABLE rather than being
    guessed.
  - Results are DIAGNOSTIC ONLY — never eligible for formal benchmark
    publication (enforced by the result payload field and by callers).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

FULLY = "SEMANTICALLY_CORRECT_STRUCTURALLY_INVALID"
PARTIAL = "PARTIALLY_SEMANTICALLY_CORRECT"
WRONG = "SEMANTICALLY_INCORRECT"
NOT_EVALUABLE = "SEMANTIC_NOT_EVALUABLE"

_ID_TOKEN = re.compile(r"\b([A-Z][A-Z0-9]{1,10}[-_][A-Za-z0-9][A-Za-z0-9_.\-]*)\b")
_YES = {"yes", "true", "y", "是", "对"}
_NO = {"no", "false", "n", "否", "不对"}
_CODE_TOKEN = re.compile(r"\b(E_[A-Z0-9_]+)\b")
_KV = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*[:：=]\s*(true|false|是|否|yes|no)", re.IGNORECASE)


@dataclass(frozen=True)
class DiagnosticSemantics:
    case_id: str
    primitive: str
    diag_class: str
    matched_fields: tuple = field(default_factory=tuple)
    contradicted_fields: tuple = field(default_factory=tuple)
    unevaluable_fields: tuple = field(default_factory=tuple)
    extracted: dict = field(default_factory=dict)
    diagnostic_only: bool = True
    reasons: tuple = field(default_factory=tuple)


def _truth_map(prim: str, truth: dict) -> dict:
    """Required semantic fields per primitive (independently specified
    from the oracle truth derivation's own output keys)."""
    if prim == "C22":
        out = {"is_error": truth.get("is_error")}
        code = truth.get("code")
        if code:
            out["code"] = code
        return out
    if prim == "C17":
        return {"truths." + k: v
                for k, v in (truth.get("truths") or {}).items()}
    if prim == "C04":
        ids = truth.get("ids")
        return {"ids": sorted(ids) if ids else []}
    return {}


def _extract_c22(text: str) -> tuple[dict, tuple]:
    """Tolerant C22 extraction from the model's own words only."""
    low = text.lower()
    extracted: dict = {}
    unevaluable: list[str] = []
    # is_error: explicit error-yes/no statements only
    votes = []
    for m in re.finditer(r"(error|错误)[^.\n]{0,24}?("
                         r"\b(?:yes|no|true|false)\b|是|否|不是)", low):
        tok = m.group(2).lower()
        if tok in _YES:
            votes.append(True)
        elif tok in _NO:
            votes.append(False)
    if votes and len(set(votes)) == 1:
        extracted["is_error"] = votes[0]
    elif votes:
        unevaluable.append("is_error")
    # code: catalog-shaped tokens; ambiguous only if they disagree
    codes = list(dict.fromkeys(m.group(1) for m in
                               _CODE_TOKEN.finditer(text)))
    if len(codes) == 1:
        extracted["code"] = codes[0]
    elif len(codes) > 1:
        unevaluable.append("code")
    return extracted, tuple(unevaluable)


def _extract_c17(text: str) -> tuple[dict, tuple]:
    extracted = {}
    for m in _KV.finditer(text):
        k = m.group(1).lower()
        v = m.group(2).lower()
        extracted[f"truths.{k}"] = v in _YES
    return extracted, ()


def _extract_c04(text: str) -> tuple[dict, tuple]:
    ids = sorted({m.group(1) for m in _ID_TOKEN.finditer(text)})
    return ({"ids": ids}, ()) if ids else ({}, ("ids",))


_EXTRACTORS = {"C22": _extract_c22, "C17": _extract_c17,
               "C04": _extract_c04}


def interpret(prim: str, case_id: str, truth: dict, response) -> DiagnosticSemantics:
    """Classify the semantic content of ONE response. `truth` is the
    oracle's independently derived ground truth (gt.recomputed), never
    raw stored expectations."""
    if response is None or not str(response).strip():
        return DiagnosticSemantics(case_id, prim, NOT_EVALUABLE,
                                   reasons=("empty response",))
    text = str(response)
    want = _truth_map(prim, truth)
    if not want:
        return DiagnosticSemantics(
            case_id, prim, NOT_EVALUABLE,
            reasons=(f"no diagnostic truth mapping for {prim}",))
    ex = _EXTRACTORS.get(prim)
    if ex is None:
        return DiagnosticSemantics(
            case_id, prim, NOT_EVALUABLE,
            reasons=(f"no tolerant extractor for {prim}",))
    extracted, unevaluable = ex(text)
    matched, contradicted = [], []
    for key, want_val in want.items():
        if key in extracted:
            got = extracted[key]
            if key == "ids":
                if sorted(got) == sorted(want_val or []):
                    matched.append(key)
                else:
                    contradicted.append(key)
            elif got == want_val:
                matched.append(key)
            else:
                contradicted.append(key)
        elif key in unevaluable or any(key.endswith("." + u) or u == key
                                       for u in unevaluable):
            pass  # counted unevaluable below
    unevaluable_fields = tuple(
        k for k in want if k not in extracted and k not in contradicted)
    if not want:
        diag = NOT_EVALUABLE
    elif contradicted and matched:
        diag = PARTIAL
    elif contradicted:
        diag = WRONG
    elif len(matched) == len(want):
        diag = FULLY
    elif matched:
        diag = PARTIAL
    else:
        diag = NOT_EVALUABLE
    return DiagnosticSemantics(
        case_id, prim, diag, tuple(matched), tuple(contradicted),
        unevaluable_fields, extracted, True,
        ("diagnostic-only interpretation",))
