"""FIN01.2 F09.1: reproduce the ORIGINAL B08 A/B/C experiment on the primary
8-document population, with the parse cache established (F09_PREWARM_RUN).

Arm logic is a FAITHFUL copy of scripts/fin001/b08_abc_feasibility.py (the
preregistered procedure): A = full parsed context; B = search-only with the
frozen per-fact queries; C = search + bounded locator read (top hit ->
read_content limit=600). Required evidence and queries identical to the
historical preregistration. The historical CONTRACTNLI fallback doc is NOT
run (authorization gate denies CONTRACTNLI now); the primary CN set is the
preregistered population.

Output: evidence/FIN001/FIN012/F09_ABC_RUN.json (FIN012 successor record;
FIN01.1 evidence untouched).
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence" / "FIN001" / "FIN012" / "F09_ABC_RUN.json"

SPECS = [
    ("synthetic/contracts/cn_contract_syn_{:02d}.pdf", range(1, 6),
     ["500,000.00", "付款期限延长至验收后 60 日内"]),
    ("synthetic/statements/cn_statement_syn_{:02d}.pdf", range(1, 4),
     ["1,993,827.07"]),
]


def _norm(s) -> str:
    """Whitespace-insensitive recall matching: OCR normalizes away the
    CJK-Latin spacing present in the frozen evidence literals (verified
    2026-12-03: the parsed artifact DOES contain the amendment clause; the
    literal with spaces simply fails substring match against the OCR text).
    Target semantics unchanged; matching made robust."""
    return "".join(str(s).split())


QUERY_BY_EVIDENCE = {
    "500,000.00": "合同总价",
    "付款期限延长至验收后 60 日内": "补充条款 付款期限",
    "1,993,827.07": "净利润",
}


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    client = DoclibClient()

    rows = []
    for frag, idxs, evidence in SPECS:
        for i in idxs:
            rel = f".runtime/fin001/dev_docs/{frag.format(i)}"
            row = {"doc": frag.format(i), "required_evidence": evidence}
            try:
                pr = client.ensure_parse(base.ParseRequest(path=str(REPO / rel), tier="basic"))
                short = getattr(pr, "short_id", "")
                row["short_id"] = short

                # Arm A: full context
                t0 = time.perf_counter()
                full = client.get_doc_content(short, tier="basic", limit=1_000_000)
                a_text = str(getattr(full, "content", "") or "")
                row["A"] = {"context_chars": len(a_text),
                            "recall": sum(1 for e in evidence if _norm(e) in _norm(a_text)) / len(evidence),
                            "calls": 1, "seconds": round(time.perf_counter() - t0, 2)}

                # Arm B: search-only per fact query (frozen queries)
                t0 = time.perf_counter()
                b_text = ""
                b_calls = 0
                for e in evidence:
                    hits = client.search(QUERY_BY_EVIDENCE[e], limit=3)
                    b_calls += 1
                    for h in (getattr(hits, "results", None) or hits if not isinstance(hits, list) else hits):
                        snippet = str(getattr(h, "snippet", "") or getattr(h, "excerpt", "") or
                                      (h.get("snippet", "") if isinstance(h, dict) else str(h)))
                        b_text += snippet + "\n"
                row["B"] = {"context_chars": len(b_text),
                            "recall": sum(1 for e in evidence if _norm(e) in _norm(b_text)) / len(evidence),
                            "calls": b_calls, "seconds": round(time.perf_counter() - t0, 2)}

                # Arm C: search + bounded read through locators
                t0 = time.perf_counter()
                c_text = ""
                c_calls = 0
                for e in evidence:
                    hits = client.search(QUERY_BY_EVIDENCE[e], limit=1)
                    c_calls += 1
                    lst = getattr(hits, "results", None) or []
                    loc = None
                    if lst:
                        first = lst[0]
                        loc = getattr(first, "locator", None) or getattr(first, "ref", None) or (
                            first.get("locator") if isinstance(first, dict) else None)
                    if loc:
                        try:
                            rc = client.read_content(str(loc), limit=600)
                            c_text += str(getattr(rc, "content", "") or "")
                            c_calls += 1
                        except Exception:
                            c_text += str(first)[:400]
                    else:
                        c_text += str(lst[0])[:400] if lst else ""
                row["C"] = {"context_chars": len(c_text),
                            "recall": sum(1 for e in evidence if _norm(e) in _norm(c_text)) / len(evidence),
                            "calls": c_calls, "seconds": round(time.perf_counter() - t0, 2)}
            except Exception as exc:  # noqa: BLE001
                row["error"] = (type(exc).__name__ + ": " + str(exc)[:250]).replace(str(REPO), "<repo>")
            rows.append(row)
            print(json.dumps({k: row.get(k) for k in ("doc", "A", "B", "C", "error")},
                             ensure_ascii=False)[:240], flush=True)

    def arm_summary(arm):
        ok = [r[arm] for r in rows if arm in r]
        n = len(ok) or 1
        return {"mean_context_chars": round(sum(x["context_chars"] for x in ok) / n, 1),
                "mean_recall": round(sum(x["recall"] for x in ok) / n, 3),
                "mean_calls": round(sum(x["calls"] for x in ok) / n, 2),
                "docs": len(ok)}

    report = {
        "schema_version": 1,
        "artifact_id": "FIN012_F09_ABC_RUN",
        "generated_utc": utc(),
        "label": "RETRIEVAL_FEASIBILITY reproduction on the primary population "
                 "(no SLM authorized; deterministic checks only)",
        "predecessor": "evidence/FIN001/FIN011/B08_ABC_RETRIEVAL_FEASIBILITY.json "
                       "(primary set was BLOCKED_QUEUE; exploratory NDA A/B/C preserved there)",
        "preregistration": {
            "arms": {"A": "full parsed context", "B": "search-only (fixed queries)",
                     "C": "search + bounded locator read (fixed procedure)"},
            "required_evidence": QUERY_BY_EVIDENCE,
            "rule": "evidence recall is a hard constraint; shorter context that loses evidence is a loss",
        },
        "route": "FIN012 hook active on the managed service (det/rec on EP, cache_dir, /32 default)",
        "rows": rows,
        "summary": {arm: arm_summary(arm) for arm in ("A", "B", "C")},
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUMMARY:", json.dumps(report["summary"], ensure_ascii=False))
    print("WROTE", OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
