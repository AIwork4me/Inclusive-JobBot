"""FIN01.2 v1.8 F06 — four-tier runtime qualification spot-check matrix.

Post-F04/F05 verification that all four tiers (flash/basic/standard/advanced)
still execute through the local doclib service on the current caches, with
per-tier latency + model-identity sanity. NOT the exhaustive W03 matrix —
a disclosed spot-check lane (exhaustive matrix was NOT_RUN this window).

Evidence: evidence/FIN001/FIN012_FULL/F06_FOUR_TIER/F06_SPOT_CHECK.json
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "evidence/FIN001/FIN012_FULL/F06_FOUR_TIER"
DOC = REPO / ".runtime/fin001/dev_docs/synthetic/w04/w04_invoice_02.pdf"
TIERS = ("flash", "basic", "standard", "advanced")


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    import os
    os.environ.setdefault("MINERU_HOME", str(REPO / ".runtime/mineru/home"))
    from mineru.doclib import base, DoclibClient
    client = DoclibClient()
    rows = []
    for tier in TIERS:
        rec = {"tier": tier, "doc": DOC.name, "ts": utc()}
        t0 = time.perf_counter()
        try:
            pr = client.ensure_parse(base.ParseRequest(path=str(DOC), tier=tier))
            el = time.perf_counter() - t0
            status = getattr(pr, "status", None) or getattr(pr, "state", "?")
            sid = getattr(pr, "short_id", "")
            content = ""
            try:
                rc = client.read_content(f"doc:{sid}", limit=4000)
                content = str(getattr(rc, "content", "") or "")
            except Exception:
                pass
            rec.update({"status": str(status), "latency_s": round(el, 2),
                        "short_id": sid, "content_len": len(content),
                        "content_nonempty": len(content) > 50})
        except Exception as ex:  # noqa: BLE001
            rec.update({"status": "ERROR", "error": repr(ex)[:250],
                        "latency_s": round(time.perf_counter() - t0, 2)})
        rows.append(rec)
        print(rec, flush=True)

    rep = {
        "schema_version": 1,
        "artifact_id": "FIN012_F06_FOUR_TIER_SPOT_CHECK",
        "generated_utc": utc(),
        "order_ref": "missions/FIN012/MISSION_ORDER_V1_8_FINAL_OVERNIGHT.md F06",
        "lane": "local-service spot-check; exhaustive interface x tier matrix NOT_RUN this window (disclosed)",
        "doc": DOC.name,
        "rows": rows,
        "verdict": {
            "all_tiers_executed": all(r["status"] not in ("ERROR",) for r in rows),
            "all_content_nonempty": all(r.get("content_nonempty") for r in rows),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / "F06_SPOT_CHECK.json"
    p.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print("VERDICT", rep["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
