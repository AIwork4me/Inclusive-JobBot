"""F05 continuation — parse the remaining 71-doc roster docs (production home
+ cache, PP semantics) after the arm driver's server died mid-run at 28/71.

No force: done parses are cache hits; only missing/failed docs execute.
Records per-doc latency + completion into
evidence/FIN001/FIN012_FULL/R04R09_P_ARMS/R04R09_PP_all71_CONTINUATION.json
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
W04 = REPO / ".runtime/fin001/dev_docs/synthetic/w04"
OUT = REPO / "evidence/FIN001/FIN012_FULL/R04R09_P_ARMS/R04R09_PP_all71_CONTINUATION.json"
TIER = "flash"
POLL_S = 10
DOC_TIMEOUT_S = 1800
TOTAL_BUDGET_S = 4200


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    import os
    os.environ.setdefault("MINERU_HOME", str(REPO / ".runtime/mineru/home"))
    from mineru.doclib import base, DoclibClient
    client = DoclibClient()
    docs = sorted(W04.glob("*.pdf"))
    t_all = time.perf_counter()
    rows = []
    for i, doc in enumerate(docs):
        if time.perf_counter() - t_all > TOTAL_BUDGET_S:
            rows.append({"doc": doc.name, "status": "BUDGET_CUTOFF"})
            break
        t0 = time.perf_counter()
        try:
            pr = client.ensure_parse(base.ParseRequest(path=str(doc), tier=TIER))
            el = round(time.perf_counter() - t0, 1)
            status = str(getattr(pr, "status", "?"))
            # poll to terminal if needed
            waited = 0.0
            while status.lower() in ("pending", "queued", "parsing") and waited < DOC_TIMEOUT_S:
                time.sleep(POLL_S)
                waited += POLL_S
                try:
                    st = client.get_parse_status(str(doc)) if hasattr(client, "get_parse_status") else None
                except Exception:
                    st = None
                status = str(getattr(st, "status", status)) if st else status
            rows.append({"doc": doc.name, "status": status, "latency_s": el,
                         "poll_wait_s": round(waited, 1)})
        except Exception as ex:  # noqa: BLE001
            rows.append({"doc": doc.name, "status": "ERROR",
                         "error": repr(ex)[:200],
                         "latency_s": round(time.perf_counter() - t0, 1)})
        print(f"[{i+1}/{len(docs)}]", rows[-1], flush=True)

    import collections
    st = collections.Counter(r["status"] for r in rows)
    lat = [r["latency_s"] for r in rows if r.get("latency_s") is not None]
    rep = {
        "schema_version": 1,
        "artifact_id": "FIN012_R04R09_PP_ALL71_CONTINUATION",
        "generated_utc": utc(),
        "context": "arm driver server died at 28/71 (ServerNotRunningError mid-roster); "
                   "stale parsing locks reset; service re-ensured; continuation without force "
                   "(done parses = cache hits); PP semantics (production home + f03 cache)",
        "tier": TIER,
        "docs_total": len(docs),
        "statuses": dict(st),
        "latency_sum_s": round(sum(lat), 1) if lat else None,
        "latency_max_s": max(lat) if lat else None,
        "wall_s": round(time.perf_counter() - t_all, 1),
        "note": "28 docs were already done in the pre-crash segment (tonight, flash tier, 0 failures tonight; "
                "the 38 'failed' parses in the DB are HISTORICAL from the 12-03/04 cold-compile night)",
        "rows": rows,
    }
    OUT.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print("STATUSES", dict(st), "WROTE", OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
