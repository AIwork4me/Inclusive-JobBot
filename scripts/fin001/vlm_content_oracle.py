#!/usr/bin/env python3
"""C02 — independent content oracle for VLM functional scenarios (order v1.1 §C02).

Replaces keyword-containment-only verdicts ("利润表"/"NPV"/"合计" hits) with
multi-axis structured checks:

  - finish classification: EOS_NORMAL / MAX_TOKENS / CONTEXT_OVERFLOW /
    SERVER_TRUNCATION / EARLY_STOP / SERIALIZATION_SUSPECT — from
    finish_reason + token counts + text-tail shape (the old collector never
    recorded finish_reason; the historical 800/1500-token scenarios are
    reclassifiable as MAX_TOKENS cap cases);
  - content completeness: expected fields with CJK/whitespace/punctuation
    normalization, not raw substring hits;
  - amount integrity: financial amounts matched under canonical formatting
    with grouping-symbol tolerance; ALL expected amounts must appear (a
    keyword hit on one number is not completeness);
  - table structure: markdown table parses; consistent column count; header
    presence; required cells present;
  - truncation-aware verdicts: completeness is NOT_ASSESSABLE_TRUNCATED when
    the output was cut by max_tokens — never silently scored PASS;
  - repeat determinism: exact-output hash equality across repeats.

CPU-only module: pure functions over captured responses so it is unit-testable
without the VLM server. The m03 roster integrates it at the next battery run
(post-driver-uplift requalification).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

_WS = re.compile(r"[\s\u3000]+")
_AMOUNT_CLEAN = re.compile(r"[,.\s\u00a0　]")


def normalize(text: str) -> str:
    """NFKC + collapse whitespace + strip zero-width chars."""
    t = unicodedata.normalize("NFKC", text or "")
    t = t.replace("\u200b", "").replace("\ufeff", "")
    return _WS.sub(" ", t).strip()


def normalize_nospace(text: str) -> str:
    """Aggressive form for CJK field matching: all whitespace removed."""
    return _WS.sub("", unicodedata.normalize("NFKC", text or ""))


def canon_amount(s: str) -> str:
    """Digits-only canonical form: grouping symbols and decimal markers are
    formatting noise ('1,234,567.89' == '1 234 567,89' == '1234567.89')."""
    return _AMOUNT_CLEAN.sub("", normalize_nospace(s))


# ---------------------------------------------------------------- finish ----

def classify_finish(resp_fields: dict[str, Any]) -> dict[str, Any]:
    """Classify how generation ended. resp_fields = telemetry_fields(...) +
    finish_reason (from choices[0].finish_reason) + max_tokens + text."""
    fr = resp_fields.get("finish_reason")
    ctok = resp_fields.get("completion_tokens") or 0
    mtok = resp_fields.get("max_tokens")
    text = resp_fields.get("text") or ""
    tail = text[-24:].rstrip() if text else ""

    reasons: list[str] = []
    if fr == "length":
        cls = "MAX_TOKENS"
    elif fr == "content_filter":
        cls = "SERVER_TRUNCATION"
    elif ctok and mtok and ctok >= mtok:
        cls = "MAX_TOKENS_INFERRED"   # finish_reason absent but cap reached
        reasons.append(f"completion_tokens={ctok} == max_tokens={mtok}")
    elif ctok <= 1:
        # single-token completion on a document task = immediate EOS
        cls = "EARLY_STOP"
    elif fr == "stop":
        cls = "EOS_NORMAL"
    else:
        cls = "UNKNOWN_FINISH"

    # serialization suspects: the last non-empty line looks like a table row
    # that was cut before its closing pipe (a row ending in '|' is complete)
    nonempty = [l for l in (text or "").splitlines() if l.strip()]
    last = nonempty[-1].rstrip() if nonempty else ""
    if cls == "EOS_NORMAL" and "|" in last and not last.endswith("|"):
        cls = "SERIALIZATION_SUSPECT"
        reasons.append("output ends inside a markdown table row")

    return {"class": cls, "finish_reason": fr,
            "completion_tokens": ctok, "max_tokens": mtok,
            "notes": reasons}


# ------------------------------------------------------------- completeness ----

def check_fields(text: str, expected_fields: dict[str, Any]) -> dict[str, Any]:
    """Each expected value must appear (CJK-tolerant normalized)."""
    n_text = normalize_nospace(text)
    per: dict[str, bool] = {}
    for key, val in expected_fields.items():
        per[key] = normalize_nospace(str(val)) in n_text
    return {"per_field": per,
            "all_present": all(per.values()),
            "missing": [k for k, ok in per.items() if not ok]}


def check_amounts(text: str, expected_amounts: list[str]) -> dict[str, Any]:
    """ALL amounts must appear under canonical formatting."""
    n_text = canon_amount(text)
    per = {a: (canon_amount(a) in n_text) for a in expected_amounts}
    return {"per_amount": per, "all_present": all(per.values()),
            "missing": [a for a, ok in per.items() if not ok]}


# ------------------------------------------------------------------ tables ----

_TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")


def parse_md_tables(text: str) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    cur_rows: list[list[str]] = []
    for line in (text or "").splitlines():
        m = _TABLE_ROW.match(line)
        if m:
            cur_rows.append([c.strip() for c in m.group(1).split("|")])
        elif cur_rows:
            tables.append(_table_summary(cur_rows))
            cur_rows = []
    if cur_rows:
        tables.append(_table_summary(cur_rows))
    return tables


def _table_summary(rows: list[list[str]]) -> dict[str, Any]:
    ncols = [len(r) for r in rows]
    consistent = len(set(ncols)) == 1
    is_sep = all(re.fullmatch(r":?-{2,}:?", c) for r in rows[1:2] for c in r)
    return {"rows": len(rows), "columns": ncols[0] if consistent else ncols,
            "column_count_consistent": consistent,
            "has_header_separator": is_sep,
            "cells": [c for r in rows for c in r if c]}


def check_tables(text: str, required_cells: list[str]) -> dict[str, Any]:
    tables = parse_md_tables(text)
    n_cells = [normalize_nospace(c) for t in tables for c in t["cells"]]
    per = {c: (normalize_nospace(c) in n_cells) for c in required_cells}
    structural_ok = bool(tables) and all(
        t["column_count_consistent"] and t["rows"] >= 2 for t in tables)
    return {"tables_found": len(tables), "structural_ok": structural_ok,
            "table_shapes": [(t["rows"], t["columns"]) for t in tables],
            "per_required_cell": per,
            "all_cells_present": all(per.values()),
            "missing_cells": [c for c, ok in per.items() if not ok]}


# ------------------------------------------------------------------ verdict ----

def scenario_verdict(name: str, resp_fields: dict[str, Any],
                     oracle: dict[str, Any]) -> dict[str, Any]:
    """Full structured verdict for one scenario.

    oracle keys (all optional): expected_fields{}, expected_amounts[],
    required_cells[], require_tables(bool), determinism_hashes[list].
    """
    fin = classify_finish(resp_fields)
    text = resp_fields.get("text") or ""
    axes: dict[str, Any] = {"finish": fin}

    if oracle.get("expected_fields"):
        axes["fields"] = check_fields(text, oracle["expected_fields"])
    if oracle.get("expected_amounts"):
        axes["amounts"] = check_amounts(text, oracle["expected_amounts"])
    if oracle.get("required_cells") or oracle.get("require_tables"):
        axes["tables"] = check_tables(text, oracle.get("required_cells") or [])
    if oracle.get("determinism_hashes"):
        hashes = oracle["determinism_hashes"]
        axes["determinism"] = {
            "repeat_count": len(hashes),
            "identical": len(set(hashes)) == 1,
        }

    truncated = fin["class"] in ("MAX_TOKENS", "MAX_TOKENS_INFERRED")
    content_axes = [k for k in ("fields", "amounts", "tables") if k in axes]
    if truncated and content_axes:
        # keyword hits inside a capped output cannot certify completeness
        verdict = "NOT_ASSESSABLE_TRUNCATED"
        reason = (f"output cut at {fin['completion_tokens']} tokens "
                  f"(max_tokens={fin['max_tokens']}); completeness unprovable")
    elif fin["class"] in ("EARLY_STOP",):
        verdict = "FAIL_EARLY_STOP"
        reason = f"generation stopped at {fin['completion_tokens']} token(s)"
    elif fin["class"] == "SERIALIZATION_SUSPECT":
        verdict = "FAIL_SERIALIZATION"
        reason = fin["notes"][0] if fin["notes"] else "serialization suspect"
    else:
        ok = all(axes[k].get("all_present", axes[k].get("structural_ok", True))
                 for k in content_axes)
        if "determinism" in axes:
            ok = ok and axes["determinism"]["identical"]
        verdict = "PASS" if ok else "FAIL_CONTENT"
        reason = "" if ok else "missing: " + "; ".join(
            f"{k}:{axes[k].get('missing') or axes[k].get('missing_cells')}"
            for k in content_axes if not axes[k].get(
                "all_present", axes[k].get("structural_ok", True)))

    return {"scenario": name, "verdict": verdict, "reason": reason,
            "content_assessable": not truncated, "axes": axes}
