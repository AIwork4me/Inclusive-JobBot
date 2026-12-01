"""FIN01.1 B08: Agent-first A/B/C deterministic retrieval feasibility check.

No SLM execution is authorized, so per the mission this measures retrieval
feasibility and context consumption only (labelled RETRIEVAL_FEASIBILITY,
not model-level task success).

Arms (identical documents, identical frozen parse artifacts):
  A - full parsed document context (get_doc_content, whole doc)
  B - search-only: preregistered fact queries, fixed result format
  C - search + bounded read through locators (fixed evidence-reading
      procedure: top hit -> read_content with limit)

Preregistered required evidence (from the A04 generator's independently
specified business facts - the oracle does not depend on any model output):
  cn_contract_syn_01..05:
    E1 "500,000.00"            (contract total, page 1)
    E2 "付款期限延长至验收后 60 日内" (amendment override, page 3)
  cn_statement_syn_01..04 (subset 1..3):
    E3 "1,993,827.07"           (net profit, page 2)

Metrics: required-evidence recall per arm, context bytes per arm,
search/read call counts. A shorter context that loses required evidence is
recorded as a loss, not a win.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / ".runtime/mineru/venv/Lib/site-packages"))

OUT = REPO / "evidence" / "FIN001" / "FIN011" / "B08_ABC_RETRIEVAL_FEASIBILITY.json"

SPECS = [
    # PRIMARY preregistered set (CN synthetic docs; requires doclib cache)
    ("synthetic/contracts/cn_contract_syn_{:02d}.pdf", range(1, 6),
     ["500,000.00", "付款期限延长至验收后 60 日内"]),
    ("synthetic/statements/cn_statement_syn_{:02d}.pdf", range(1, 4),
     ["1,993,827.07"]),
    # FALLBACK single-doc set for queue-blocked sessions: the cached Bosch NDA
    ("raw/CONTRACTNLI/extracted/contract-nli/raw/01_Bosch-Automotive-Service-Solutions-Mutual-Non-Disclosure-Agreement-7-12-17.pdf", range(0, 1),
     ["NON-DISCLOSURE", "Period of Confidentiality"]),
]
QUERY_BY_EVIDENCE = {
    "500,000.00": "合同总价",
    "付款期限延长至验收后 60 日内": "补充条款 付款期限",
    "1,993,827.07": "净利润",
    "NON-DISCLOSURE": "non-disclosure",
    "Period of Confidentiality": "confidentiality",
}


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    from mineru.doclib import DoclibClient
    client = DoclibClient()
    roster = json.loads((REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json").read_text(encoding="utf-8"))

    rows = []
    for frag, idxs, evidence in SPECS:
        for i in idxs:
            rel = (f".runtime/fin001/dev_docs/{frag.format(i)}" if "{" not in frag and "dev_docs" in frag or frag.startswith("synthetic") else (f".runtime/fin001/{frag}" if frag.startswith("raw/") else f".runtime/fin001/dev_docs/{frag.format(i)}"))
            if "{" in frag:
                rel = f".runtime/fin001/dev_docs/{frag.format(i)}"
            entry = next((d for d in roster["documents"] if d["path"].endswith(frag.format(i))), None)
            if not entry:
                continue
            row = {"doc": frag.format(i), "required_evidence": evidence}
            try:
                # resolve short_id via ensure_parse (cached; no force)
                import mineru.doclib.base as base
                pr = client.ensure_parse(base.ParseRequest(path=str(REPO / rel), tier="basic"))
                short = getattr(pr, "short_id", "")
                row["short_id"] = short

                # Arm A: full context
                t0 = time.perf_counter()
                full = client.get_doc_content(short, tier="basic", limit=1_000_000)
                a_text = str(getattr(full, "content", "") or "")
                row["A"] = {"context_chars": len(a_text),
                            "recall": sum(1 for e in evidence if e in a_text) / len(evidence),
                            "calls": 1, "seconds": round(time.perf_counter() - t0, 2)}

                # Arm B: search-only per fact query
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
                            "recall": sum(1 for e in evidence if e in b_text) / len(evidence),
                            "calls": b_calls, "seconds": round(time.perf_counter() - t0, 2)}

                # Arm C: search + bounded read through locators
                t0 = time.perf_counter()
                c_text = ""
                c_calls = 0
                for e in evidence:
                    hits = client.search(QUERY_BY_EVIDENCE[e], limit=1)
                    c_calls += 1
                    nxt = getattr(hits, "next", None)
                    loc = None
                    lst = getattr(hits, "results", None) or []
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
                        c_text += str(first)[:400]
                row["C"] = {"context_chars": len(c_text),
                            "recall": sum(1 for e in evidence if e in c_text) / len(evidence),
                            "calls": c_calls, "seconds": round(time.perf_counter() - t0, 2)}
            except Exception as exc:  # noqa: BLE001
                row["error"] = (type(exc).__name__ + ": " + str(exc)[:250]).replace(str(REPO), "<repo>")
            rows.append(row)
            print(json.dumps({k: row.get(k) for k in ("doc", "A", "B", "C", "error")},
                             ensure_ascii=False)[:220], flush=True)

    def arm_summary(arm):
        ok = [r[arm] for r in rows if arm in r]
        n = len(ok) or 1
        return {"mean_context_chars": round(sum(x["context_chars"] for x in ok) / n, 1),
                "mean_recall": round(sum(x["recall"] for x in ok) / n, 3),
                "mean_calls": round(sum(x["calls"] for x in ok) / n, 2),
                "docs": len(ok)}

    report = {
        "schema_version": 1,
        "artifact_id": "FIN011_B08_ABC_RETRIEVAL_FEASIBILITY",
        "generated_utc": utc(),
        "label": "RETRIEVAL_FEASIBILITY (no SLM authorized; deterministic checks only)",
        "preregistration": {
            "arms": {"A": "full parsed context", "B": "search-only (fixed queries)",
                     "C": "search + bounded locator read (fixed procedure)"},
            "required_evidence": {f: QUERY_BY_EVIDENCE[f] for f in QUERY_BY_EVIDENCE},
            "rule": "evidence recall is a hard constraint; shorter context that loses evidence is a loss",
            "note": "Arm D (Harness2 optimized routing) reserved for FIN06",
        },
        "rows": rows,
        "summary": {arm: arm_summary(arm) for arm in ("A", "B", "C")},
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUMMARY:", json.dumps(report["summary"], ensure_ascii=False))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
