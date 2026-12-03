#!/usr/bin/env python3
"""C02 + v1.2 A01/A02 — independent content oracle for VLM scenarios.

v2 (amendment A01/A02): the v1 digits-only canonicalization had real false
positives ('1234.56' == '123456' after digit-stripping; '100.00' substring of
'2100.00'; sign and currency blind). Amounts are now matched as TOKENS with
Decimal semantics: legal format conversions accepted, numeric semantic
changes rejected.

Axes (each must be explicit, non-empty and applicable — no vacuous PASS):
  finish classification | fields | amounts (Decimal, sign, currency, field/
  row binding) | tables (structure AND cells AND coordinates) | page coverage
  (multi-page sentinels) | determinism.

Mutation-testable by construction: every axis has a negative detector.
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

_WS = re.compile(r"[\s\u3000]+")

# ---------------------------------------------------------------- normalizing

def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "")
    t = t.replace("\u200b", "").replace("\ufeff", "")
    return _WS.sub(" ", t).strip()


def normalize_nospace(text: str) -> str:
    return _WS.sub("", unicodedata.normalize("NFKC", text or ""))


# ------------------------------------------------------- amount token parsing

_CURRENCIES = {
    "¥": "CNY", "$": "USD", "€": "EUR", "£": "GBP",
    "CNY": "CNY", "RMB": "CNY", "USD": "USD", "EUR": "EUR", "GBP": "GBP",
    "元": "CNY", "美元": "USD", "欧元": "EUR",
}
_NUMTOK = re.compile(
    r"(?P<sign>[-−+]?)\s*"
    r"(?P<curr1>[¥$€£]|CNY|RMB|USD|EUR|GBP|元|美元|欧元)?\s*"
    r"(?P<num>\d[\d.,\s]*\d|\d)"
    r"\s*(?P<curr2>[¥$€£]|CNY|RMB|USD|EUR|GBP|元|美元|欧元)?")


def _decimal_from(raw_num: str) -> Decimal | None:
    """Legal format conversions only. Returns None when unparseable.

    Rules: last separator of the kind that appears with 1-2 trailing digits
    is the decimal point (money convention); repeated separators are
    grouping; single separator with 3 trailing digits is grouping (EU
    thousands); '1234.56' -> 1234.56, '123456' -> 123456, '1 234 567,89' ->
    1234567.89, '1,234,567.89' -> 1234567.89.
    """
    s = re.sub(r"[¹²³]", "", raw_num)
    s = s.replace("\u00a0", " ").replace("　", " ")
    s = re.sub(r"(?<=\d)[\s]+(?=\d{3}\b)", "", s)  # digit-group spacing
    if not s or not re.fullmatch(r"\d[\d.,]*", s):
        return None
    dots, commas = s.count("."), s.count(",")
    if dots and commas:
        dec_sep = "." if s.rfind(".") > s.rfind(",") else ","
        grp_sep = "," if dec_sep == "." else "."
        parts = s.split(dec_sep)
        if len(parts) != 2 or not re.fullmatch(r"\d{1,2}", parts[1]):
            return None  # malformed decimals after separator disambiguation
        whole, frac = parts[0].replace(grp_sep, ""), parts[1]
    elif dots or commas:
        sep = "." if dots else ","
        parts = s.split(sep)
        if len(parts) == 2 and re.fullmatch(r"\d{1,2}", parts[1]):
            whole, frac = parts
        else:
            # repeated separator or 3-digit tail => grouping
            if any(len(p) != 3 for p in parts[1:]) or parts[0] == "":
                return None
            whole, frac = "".join(parts), ""
    else:
        whole, frac = s, ""
    if not re.fullmatch(r"\d+", whole):
        return None
    try:
        return Decimal(f"{whole}.{frac}" if frac else whole)
    except InvalidOperation:
        return None


def parse_amount_tokens(text: str) -> list[dict[str, Any]]:
    """All numeric tokens with Decimal value, sign, currency and location."""
    out: list[dict[str, Any]] = []
    for i, line in enumerate((text or "").splitlines()):
        for m in _NUMTOK.finditer(line):
            val = _decimal_from(m.group("num"))
            if val is None:
                continue
            neg = m.group("sign") in ("-", "−")
            if neg:
                val = -val
            curr = m.group("curr2") or m.group("curr1")
            out.append({
                "value": val,
                "signed": neg,
                "currency": _CURRENCIES.get(curr.strip(), None) if curr else None,
                "line_index": i,
                "line": line,
                "raw": m.group(0).strip(),
            })
    return out


# ------------------------------------------------------------------- checks

def check_fields(text: str, expected_fields: dict[str, Any]) -> dict[str, Any]:
    n_text = normalize_nospace(text)
    per = {k: (normalize_nospace(str(v)) in n_text) for k, v in expected_fields.items()}
    return {"per_field": per, "all_present": all(per.values()),
            "missing": [k for k, ok in per.items() if not ok]}


_SEGMENT_SPLIT = re.compile(r"[；;，,]")


def _token_segments(token: dict[str, Any]) -> list[str]:
    """Binding contexts for a token: its clause segments when the line was
    segmented (a line may carry several labeled amounts), else the line."""
    segs = [s for s in _SEGMENT_SPLIT.split(token["line"]) if token["raw"] in s]
    if len(_SEGMENT_SPLIT.split(token["line"])) > 1:
        return segs  # clause-strict: no whole-line fallback when segmented
    return segs + [token["line"]]


def _bind(token: dict[str, Any], spec: dict[str, Any], text_lines: list[str],
          tables: list[dict[str, Any]]) -> bool:
    """Optional currency / field / row-label binding for one amount token."""
    cur = spec.get("currency")
    if cur and (token["currency"] or "") != cur:
        return False
    contexts = _token_segments(token)
    field = spec.get("field")
    if field:
        f = normalize_nospace(str(field))
        if not any(normalize_nospace(c).find(f) >= 0 for c in contexts):
            # allow table-row binding: the row containing the field label
            # must contain the token raw form
            if not any(normalize_nospace(str(r)).find(f) >= 0
                       and token["raw"] in str(r)
                       for t in tables for r in t["rows_raw"]):
                return False
    row_label = spec.get("row_label")
    if row_label:
        lbl = normalize_nospace(str(row_label))
        if not any(normalize_nospace(c).find(lbl) >= 0 for c in contexts) and not any(
                normalize_nospace(str(r)).find(lbl) >= 0 and token["raw"] in str(r)
                for t in tables for r in t["rows_raw"]):
            return False
    return True


def check_amounts(text: str, expected_amounts: list[Any],
                  field_texts: dict[str, Any] | None = None) -> dict[str, Any]:
    """Decimal-equality token match. Entries: '1,234.56' or
    {'value': '-500.00', 'currency': 'CNY', 'field': '营业收入',
     'row_label': '净利润'}."""
    tokens = parse_amount_tokens(text)
    tables = parse_md_tables(text)
    lines = (text or "").splitlines()
    per: dict[str, bool] = {}
    reasons: dict[str, str] = {}
    for e in expected_amounts:
        spec = {"value": e} if isinstance(e, str) else dict(e)
        raw = str(spec["value"])
        want_neg = raw.strip().startswith(("- ", "-", "−", "+-"))
        want = _decimal_from(re.sub(r"[^\d.,]", "", raw))
        if want is not None and want_neg:
            want = -want
        label = str(e)
        if want is None:
            per[label] = False
            reasons[label] = "unparseable expectation"
            continue
        hit = next((t for t in tokens
                    if t["value"] == want and _bind(t, spec, lines, tables)), None)
        per[label] = hit is not None
        if hit is None:
            near = [t for t in tokens if abs(t["value"]) == abs(want)]
            if near and all((t["value"] < 0) != (want < 0) for t in near):
                reasons[label] = "value present with WRONG SIGN"
            elif near:
                reasons[label] = "no Decimal-equal token (format-only near-misses exist)"
            else:
                reasons[label] = "amount token not found"
    return {"per_amount": per, "all_present": all(per.values()),
            "token_count": len(tokens),
            "missing": [k for k, ok in per.items() if not ok],
            "reasons": reasons}


# ------------------------------------------------------------------ tables

_TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")


def parse_md_tables(text: str) -> list[dict[str, Any]]:
    tables, cur = [], []
    for line in (text or "").splitlines():
        m = _TABLE_ROW.match(line)
        if m:
            cur.append([c.strip() for c in m.group(1).split("|")])
        elif cur:
            tables.append(_table_summary(cur)); cur = []
    if cur:
        tables.append(_table_summary(cur))
    # A12.4: the official Generation Contract's table postprocess
    # (otsl2html) emits HTML tables - assess them with the same summary.
    tables.extend(_parse_html_tables(text))
    return tables


_HTML_TR = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
_HTML_TD = re.compile(r"<t[dh]([^>]*)>(.*?)</t[dh]>", re.S | re.I)
_HTML_TABLE = re.compile(r"<table[^>]*>(.*?)</table>", re.S | re.I)
_HTML_COLSPAN = re.compile(r"colspan\s*=\s*[\"']?(\d+)", re.I)


def _parse_html_tables(text: str) -> list[dict[str, Any]]:
    out = []
    for tm in _HTML_TABLE.finditer(text or ""):
        rows = []
        for tr in _HTML_TR.finditer(tm.group(1)):
            cells: list[str] = []
            for g in _HTML_TD.finditer(tr.group(1)):
                val = re.sub(r"\s+", " ", g.group(2)).strip()
                span_m = _HTML_COLSPAN.search(g.group(1) or "")
                span = int(span_m.group(1)) if span_m else 1
                cells.append(val)
                # colspan expands the cell's column footprint (empty
                # padding keeps later cells' column indices truthful)
                cells.extend([""] * (span - 1))
            if any(c for c in cells):
                rows.append(cells)
        if rows:
            out.append(_table_summary(rows))
    return out


def _table_summary(rows: list[list[str]]) -> dict[str, Any]:
    ncols = [len(r) for r in rows]
    consistent = len(set(ncols)) == 1
    is_sep = all(re.fullmatch(r":?-{2,}:?", c) for c in rows[1]) if len(rows) > 1 else False
    return {"rows": len(rows), "columns": ncols[0] if consistent else ncols,
            "column_count_consistent": consistent,
            "has_header_separator": is_sep,
            "cells": [c for r in rows for c in r if c],
            "rows_raw": [" ".join(r) for r in rows],
            "matrix": rows}


def check_tables(text: str, required_cells: list[str],
                 cell_coordinates: list[dict[str, str]] | None = None) -> dict[str, Any]:
    tables = parse_md_tables(text)
    n_cells = [normalize_nospace(c) for t in tables for c in t["cells"]]
    per = {c: (normalize_nospace(c) in n_cells) for c in required_cells}
    structural_ok = bool(tables) and all(
        t["column_count_consistent"] and t["rows"] >= 2 for t in tables)
    coords_per: dict[str, bool] = {}
    if cell_coordinates:
        for i, cc in enumerate(cell_coordinates):
            want_row = normalize_nospace(str(cc.get("row", "")))
            want_col = normalize_nospace(str(cc.get("col", "")))
            want_val = normalize_nospace(str(cc.get("value", "")))
            ok = False
            for t in tables:
                hdr = t["matrix"][0] if t["matrix"] else []
                for ri, row in enumerate(t["matrix"][1:], start=1):
                    if want_row and want_row not in normalize_nospace(str(row[0] if row else "")):
                        continue
                    for ci, cell in enumerate(row):
                        col_name = hdr[ci] if ci < len(hdr) else ""
                        if (want_val == normalize_nospace(cell)
                                and (not want_col or want_col in normalize_nospace(col_name))):
                            ok = True
                            break
                    if ok:
                        break
                if ok:
                    break
            coords_per[f"{cc.get('row','?')}x{cc.get('col','?')}"] = ok
    return {"tables_found": len(tables), "structural_ok": structural_ok,
            "table_shapes": [(t["rows"], t["columns"]) for t in tables],
            "per_required_cell": per, "all_cells_present": all(per.values()),
            "missing_cells": [c for c, ok in per.items() if not ok],
            "per_cell_coordinate": coords_per,
            "all_coordinates_present": all(coords_per.values()) if coords_per else None}


_SPECIAL_TOKEN = re.compile(r"<\|[^|<>]{1,32}\|>")


def strip_special_tokens(text: str) -> str:
    """Remove llama.cpp transport syntax (<|im_end|>, <|txt_contd_src|>, …).
    These are control tokens, not content; with --special they leak into the
    text and would corrupt pipe-based table heuristics."""
    return _SPECIAL_TOKEN.sub("", text or "")


# ------------------------------------------------------------------- finish

def classify_finish(resp_fields: dict[str, Any]) -> dict[str, Any]:
    fr = resp_fields.get("finish_reason")
    ctok = resp_fields.get("completion_tokens") or 0
    mtok = resp_fields.get("max_tokens")
    text = strip_special_tokens(resp_fields.get("text") or "")
    nonempty = [l for l in text.splitlines() if l.strip()]
    last = nonempty[-1].rstrip() if nonempty else ""
    notes: list[str] = []

    if fr == "length":
        cls = "MAX_TOKENS"
    elif fr == "content_filter":
        cls = "SERVER_TRUNCATION"
    elif ctok and mtok and ctok >= mtok and mtok > 0:
        cls = "MAX_TOKENS_INFERRED"
        notes.append(f"completion_tokens={ctok} >= max_tokens={mtok}")
    elif ctok <= 1:
        cls = "EARLY_STOP"
    elif fr == "stop":
        cls = "EOS_NORMAL"
    else:
        cls = "UNKNOWN_FINISH"
        notes.append(f"finish_reason={fr!r} unclassified")

    if cls == "EOS_NORMAL":
        if "|" in last and not last.endswith("|"):
            cls = "SERIALIZATION_SUSPECT"
            notes.append("output ends inside a markdown table row")
        elif re.search(r"[\d,]*\d[.,]?$", last) and len(last.rstrip("0123456789,.")) > 0:
            # ends mid-number/mid-cell after real content (e.g. '14,757.27 13')
            cls = "EOS_MID_CONTENT"
            notes.append("EOS while content actively mid-line (unfinished cell/number)")
    return {"class": cls, "finish_reason": fr, "completion_tokens": ctok,
            "max_tokens": mtok, "notes": notes}


def check_page_coverage(text: str, page_sentinels: list[str]) -> dict[str, Any]:
    """Each page's sentinel content must appear (multi-page integrity)."""
    n = normalize_nospace(text)
    per = {s: (normalize_nospace(s) in n) for s in page_sentinels}
    return {"per_page": per, "all_pages_covered": all(per.values()),
            "missing_pages": [i for i, ok in enumerate(per.values()) if not ok]}


# ------------------------------------------------------------------ verdict

_TRUNCATION_CLASSES = {"MAX_TOKENS", "MAX_TOKENS_INFERRED", "SERVER_TRUNCATION"}
_FAIL_CLASSES = {"EARLY_STOP", "SERIALIZATION_SUSPECT", "UNKNOWN_FINISH",
                 "EOS_MID_CONTENT"}


def scenario_verdict(name: str, resp_fields: dict[str, Any],
                     oracle: dict[str, Any]) -> dict[str, Any]:
    """A02: no vacuous PASS. Verdict PASS requires a NON-EMPTY applicable
    oracle with every axis satisfied. finish_only scenarios must say so."""
    fin = classify_finish(resp_fields)
    text = strip_special_tokens(resp_fields.get("text") or "")
    axes: dict[str, Any] = {"finish": fin}

    has_fields = bool(oracle.get("expected_fields"))
    has_amounts = bool(oracle.get("expected_amounts"))
    has_cells = bool(oracle.get("required_cells"))
    has_coords = bool(oracle.get("cell_coordinates"))
    has_tables_flag = bool(oracle.get("require_tables"))
    has_pages = bool(oracle.get("page_sentinels"))
    has_det = bool(oracle.get("determinism_hashes"))
    finish_only = bool(oracle.get("finish_only"))

    applicable = [a for a, on in (("fields", has_fields), ("amounts", has_amounts),
                                  ("tables", has_cells or has_coords or has_tables_flag),
                                  ("pages", has_pages), ("determinism", has_det))
                  if on]
    if not applicable and not finish_only:
        return {"scenario": name, "verdict": "FAIL_NO_ORACLE",
                "reason": "empty oracle: every scenario must define an explicit, "
                          "non-empty, applicable independent oracle (A02)",
                "content_assessable": False, "axes": axes}

    if has_fields:
        axes["fields"] = check_fields(text, oracle["expected_fields"])
    if has_amounts:
        axes["amounts"] = check_amounts(text, oracle["expected_amounts"])
    if has_cells or has_coords or has_tables_flag:
        axes["tables"] = check_tables(text, oracle.get("required_cells") or [],
                                      oracle.get("cell_coordinates"))
    if has_pages:
        axes["pages"] = check_page_coverage(text, oracle["page_sentinels"])
    if has_det:
        h = oracle["determinism_hashes"]
        axes["determinism"] = {"repeat_count": len(h),
                               "identical": len(set(h)) == 1}

    if fin["class"] in _FAIL_CLASSES:
        return {"scenario": name, "verdict": f"FAIL_{fin['class']}",
                "reason": "; ".join(fin["notes"]) or fin["class"],
                "content_assessable": fin["class"] not in
                ("EARLY_STOP", "SERIALIZATION_SUSPECT"),
                "axes": axes}
    if fin["class"] in _TRUNCATION_CLASSES and (applicable or finish_only):
        return {"scenario": name, "verdict": "NOT_ASSESSABLE_TRUNCATED",
                "reason": f"output cut ({fin['class']}); completeness unprovable",
                "content_assessable": False, "axes": axes}

    ok = True
    if "fields" in axes:
        ok = ok and axes["fields"]["all_present"]
    if "amounts" in axes:
        ok = ok and axes["amounts"]["all_present"]
    if "tables" in axes:
        t = axes["tables"]
        cell_ok = t["all_cells_present"] if has_cells else True
        struct_ok = t["structural_ok"] if (has_tables_flag or has_cells or has_coords) else True
        coord_ok = t["all_coordinates_present"]
        coord_ok = True if coord_ok is None else coord_ok
        ok = ok and cell_ok and struct_ok and coord_ok
    if "pages" in axes:
        ok = ok and axes["pages"]["all_pages_covered"]
    if "determinism" in axes:
        ok = ok and axes["determinism"]["identical"]

    if ok:
        return {"scenario": name, "verdict": "PASS", "reason": "",
                "content_assessable": True, "axes": axes}
    missing = []
    for ax, key in (("fields", "all_present"), ("amounts", "all_present"),
                    ("pages", "all_pages_covered")):
        if ax in axes and not axes[ax][key]:
            missing.append(f"{ax}:{axes[ax].get('missing')}")
    if "tables" in axes and not ok:
        t = axes["tables"]
        if has_cells and not t["all_cells_present"]:
            missing.append(f"cells:{t['missing_cells']}")
        if not t["structural_ok"]:
            missing.append("table-structure")
        if t.get("all_coordinates_present") is False:
            missing.append("cell-coordinates")
    return {"scenario": name, "verdict": "FAIL_CONTENT", "reason": "; ".join(missing),
            "content_assessable": True, "axes": axes}
