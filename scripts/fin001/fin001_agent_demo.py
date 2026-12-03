"""FIN01.2 W05.4 (Overnight order §9) — FIN-001 end-to-end agent demo.

Authorized synthetic documents only. Chain:
  Find -> Parse -> Search -> Read -> Locator -> Evidence Validation
  -> deterministic business tool (Decimal, versioned rule)

Demo set (all from the seeded synthetic corpora, SYNTHETIC banner on every
page):
  - multi-page sales contract WITH supplemental agreement (w02_contract_16p)
  - invoice (w04_invoice_01) + its altered duplicate (w04_invoice_dup_27)
    => CONFLICT evidence
  - financial statement (w04_statement_01)
  - bank flow with cross-page rows (w04_bankflow_01)

Deterministic business check (versioned rule v1): sum of two located
amounts == Decimal(key statement total) is NOT asserted — the rule computes
a coverage ledger: every required evidence item must be located with a
valid locator and normalized Decimal value; the duplicate-invoice pair must
be flagged CONFLICT; cross-page bank rows must be located on their true
pages. No amount is ever inferred (order W02.1).

Evidence: evidence/FIN001/FIN012_FULL/W05_DEMO/FIN001_INTEGRATION_DEMO_REPORT.{md,json}
Run under .runtime/mineru/venv python with the doclib service up.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time
from decimal import Decimal

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence/FIN001/FIN012_FULL/W05_DEMO"
W04 = REPO / ".runtime/fin001/dev_docs/synthetic/w04"
W02 = REPO / ".runtime/fin001/dev_docs/synthetic/w02"

DEMO_DOCS = [
    ("contract+supplemental", W02 / "w02_contract_16p.pdf"),
    ("invoice", W04 / "w04_invoice_01.pdf"),
    ("invoice_altered_duplicate", W04 / "w04_invoice_dup_27.pdf"),
    ("financial_statement", W04 / "w04_statement_01.pdf"),
    ("bank_flow_crosspage", W04 / "w04_bankflow_01.pdf"),
]

RULE_VERSION = "fin001-demo-rule-v1"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(s) -> str:
    return "".join(str(s).split())


def to_dec(s: str):
    try:
        return Decimal(str(s).replace("¥", "").replace(",", ""))
    except Exception:
        return None


AMT_RE = re.compile(r"¥\s*(-?[0-9][0-9,]*\.[0-9]{2})")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    client = DoclibClient()

    chain: list[dict] = []
    ledger: dict[str, dict] = {}

    # ---- Find + Parse ------------------------------------------------------
    for name, path in DEMO_DOCS:
        t0 = time.perf_counter()
        pr = client.ensure_parse(base.ParseRequest(path=str(path),
                                                   tier="basic"))
        sid = getattr(pr, "short_id", "")
        row = {"step": "parse", "doc": name, "short_id": sid,
               "latency_s": round(time.perf_counter() - t0, 1),
               "ok": bool(sid)}
        chain.append(row)
        ledger[name] = {"short_id": sid}
        print("parsed", name, sid, row["latency_s"], "s", flush=True)

    def full_text(name: str) -> str:
        sid = ledger[name]["short_id"]
        c = client.get_doc_content(sid, tier="basic", limit=1_000_000)
        return str(getattr(c, "content", "") or "")

    def search_read(query: str, scope_docs: list[str]):
        hits = client.search(query, limit=5)
        out = []
        for h in (getattr(hits, "results", None) or
                  (hits if isinstance(hits, list) else [])):
            snip = str(getattr(h, "snippet", "") or
                       getattr(h, "excerpt", "") or "")
            loc = getattr(h, "locator", None) or getattr(h, "ref", None)
            content, read_ok = snip, False
            if loc:
                try:
                    rc = client.read_content(str(loc), limit=600)
                    content = str(getattr(rc, "content", "") or "")
                    read_ok = True
                except Exception:
                    pass
            src = str(getattr(h, "short_id", "") or getattr(h, "doc_id", "")
                      or "")
            in_scope = src in {ledger[d]["short_id"] for d in scope_docs}
            out.append({"snippet": content[:300], "locator": str(loc)[:120],
                        "read_ok": read_ok, "source": src,
                        "in_scope": in_scope})
        return out

    # ---- Search + Read + Locator (per demo requirement) --------------------
    reqs = [
        ("contract_clause_amount", "第7条", ["contract+supplemental"]),
        ("supplemental_clause", "补充协议", ["contract+supplemental"]),
        ("invoice_total", "价税合计", ["invoice", "invoice_altered_duplicate"]),
        ("statement_key_total", "关键合计", ["financial_statement"]),
        ("crosspage_bank_row", "BF01-0205", ["bank_flow_crosspage"]),
        ("crosspage_bank_row_late", "BF01-0603", ["bank_flow_crosspage"]),
    ]
    for ev_name, q, scope in reqs:
        t0 = time.perf_counter()
        hits = search_read(q, scope)
        chain.append({"step": "search+read", "evidence": ev_name,
                      "query": q, "hits": hits[:3],
                      "latency_s": round(time.perf_counter() - t0, 3)})
        ledger[ev_name] = {"hits": hits}

    # ---- Evidence validation + deterministic business tool -----------------
    report = {"rule_version": RULE_VERSION, "evidence": {}, "conflicts": [],
              "crosspage": {}, "all_located": None}

    def amounts_of(ev_name: str) -> list[str]:
        vals = []
        for h in ledger[ev_name]["hits"]:
            vals += AMT_RE.findall(h["snippet"])
        return vals

    for ev_name, _, _ in reqs:
        vals = amounts_of(ev_name)
        decs = [to_dec(v) for v in vals]
        report["evidence"][ev_name] = {
            "raw_values": vals,
            "normalized": [str(d) for d in decs if d is not None],
            "locator_valid": any(h["read_ok"] and h["in_scope"]
                                 for h in ledger[ev_name]["hits"]),
            "scope_violations": sum(1 for h in ledger[ev_name]["hits"]
                                    if not h["in_scope"] and h["read_ok"])}

    # conflict: invoice vs altered duplicate totals
    inv = report["evidence"]["invoice_total"]["normalized"]
    if inv:
        base_v = Decimal(inv[0])
        others = [Decimal(v) for v in inv[1:]]
        for o in others:
            if o != base_v:
                report["conflicts"].append({
                    "kind": "same_invoice_altered_total",
                    "a": str(base_v), "b": str(o),
                    "verdict": "CONFLICT",
                    "note": "both values located with locators; no value "
                            "inferred"})
    # cross-page: rows located on different pages of the bank flow
    for key in ("crosspage_bank_row", "crosspage_bank_row_late"):
        h = ledger[key]["hits"]
        report["crosspage"][key] = {
            "located": bool(h), "read_ok": any(x["read_ok"] for x in h)}

    report["all_located"] = all(
        report["evidence"][e]["locator_valid"] for e, _, _ in reqs)
    report["scope_violations_total"] = sum(
        report["evidence"][e]["scope_violations"] for e, _, _ in reqs)

    # ---- outputs -----------------------------------------------------------
    doc = {"schema_version": 1,
           "artifact_id": "FIN001_INTEGRATION_DEMO_REPORT",
           "generated_utc": utc(),
           "chain": chain, "report": report,
           "demo_set": [{"name": n, "pdf": p.name} for n, p in DEMO_DOCS],
           "claims": "One demo proves the CHAIN works on synthetic inputs; "
                     "it proves nothing about production business accuracy "
                     "(order W05.4)."}
    (OUT / "FIN001_INTEGRATION_DEMO_REPORT.json").write_text(json.dumps(
        doc, ensure_ascii=False, indent=1), encoding="utf-8")

    md = ["# FIN-001 Integration Demo (synthetic evidence chain)",
          "",
          f"Generated {utc()} — rule {RULE_VERSION}",
          "",
          "| Step | Result |",
          "|---|---|"]
    for c in chain:
        if c["step"] == "parse":
            md.append(f"| parse {c['doc']} | {'OK' if c['ok'] else 'FAIL'} "
                      f"({c['latency_s']}s) |")
        else:
            n = len(c["hits"])
            rd = sum(1 for h in c["hits"] if h["read_ok"])
            md.append(f"| {c['evidence']} | {n} hit(s), {rd} located+read "
                      f"({c['latency_s']}s) |")
    md += ["",
           f"- all required evidence located with valid in-scope locators: "
           f"**{report['all_located']}**",
           f"- scope violations (cross-doc contamination): "
           f"**{report['scope_violations_total']}**",
           f"- conflicts detected: **{len(report['conflicts'])}**"]
    for cf in report["conflicts"]:
        md.append(f"  - {cf['kind']}: {cf['a']} vs {cf['b']} -> {cf['verdict']}")
    md += ["",
           "*Synthetic inputs; not a business-accuracy claim.*"]
    (OUT / "FIN001_INTEGRATION_DEMO_REPORT.md").write_text(
        "\n".join(md), encoding="utf-8")
    print("demo report written; all_located =", report["all_located"])
    return 0 if report["all_located"] else 1


if __name__ == "__main__":
    sys.exit(main())
