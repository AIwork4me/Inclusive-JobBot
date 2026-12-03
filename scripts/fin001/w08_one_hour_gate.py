"""FIN01.2 W08 (Overnight order §12) — 1h engineering stability gate.

Real continuous load over the doclib service on synthetic documents:
cycles of parse-cache-hit reads, fresh parse of rotated synthetic docs,
scoped search, page-locator reads. Heartbeat + monotonic counters +
per-request structured failures; atomic JSONL ledger; safe stop file.

Only the 1h gate runs tonight (8h/24h require owner-attended windows);
the runner is duration-parameterized for those later runs.

Usage:
  w08_one_hour_gate.py --duration-min 60
  stop early: create the stop file printed at start.
Evidence: evidence/FIN001/FIN012_FULL/W08_STABILITY/
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence/FIN001/FIN012_FULL/W08_STABILITY"
W04 = REPO / ".runtime/fin001/dev_docs/synthetic/w04"
W02 = REPO / ".runtime/fin001/dev_docs/synthetic/w02"

CYCLE_DOCS = [
    W04 / "w04_invoice_02.pdf",
    W04 / "w04_statement_02.pdf",
    W02 / "w02_statement_02p.pdf",
    W04 / "w04_bankflow_02.pdf",
    W04 / "w04_crosstab_02.pdf",
    W04 / "w04_contract_02.pdf",
]


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration-min", type=int, default=60)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    stop_file = OUT / "STOP"
    if stop_file.exists():
        stop_file.unlink()
    ledger = OUT / "ONE_H_GATE_LEDGER.jsonl"
    run_id = f"1hg-{dt.datetime.now().strftime('%H%M%S')}"
    print(f"run {run_id}; duration {args.duration_min} min; "
          f"stop file: {stop_file}", flush=True)

    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    client = DoclibClient()

    t_end = time.monotonic() + args.duration_min * 60
    cycle = 0
    ok = fail = 0
    latencies: list[float] = []
    failures: list[dict] = []
    heartbeat_p = OUT / "HEARTBEAT.json"

    while time.monotonic() < t_end and not stop_file.exists():
        cycle += 1
        t0 = time.monotonic()
        doc = CYCLE_DOCS[(cycle - 1) % len(CYCLE_DOCS)]
        row = {"run_id": run_id, "cycle": cycle, "ts": utc(),
               "doc": doc.name}
        try:
            pr = client.ensure_parse(base.ParseRequest(path=str(doc),
                                                       tier="basic"))
            sid = getattr(pr, "short_id", "")
            content = client.get_doc_content(sid, tier="basic", limit=100000)
            txt = str(getattr(content, "content", "") or "")
            hits = client.search("价", limit=3)
            n_hits = len(getattr(hits, "results", []) or [])
            if sid and n_hits >= 0:
                loc = f"doc:{sid}/tier:basic/page:1"
                rc = client.read_content(loc, limit=500)
                _ = str(getattr(rc, "content", "") or "")
            lat = round(time.monotonic() - t0, 3)
            latencies.append(lat)
            ok += 1
            row.update({"status": "OK", "latency_s": lat,
                        "content_chars": len(txt), "hits": n_hits})
        except Exception as exc:  # noqa: BLE001
            fail += 1
            rec = {"cycle": cycle, "ts": utc(),
                   "error": repr(exc)[:250].replace(str(REPO), "<repo>")}
            failures.append(rec)
            row.update({"status": "FAIL", "error": rec["error"]})
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        heartbeat_p.write_text(json.dumps({
            "run_id": run_id, "utc": utc(), "cycle": cycle,
            "ok": ok, "fail": fail,
            "elapsed_min": round((time.monotonic() - (t_end -
                             args.duration_min * 60)) / 60, 1),
            "p50_latency_s": sorted(latencies)[len(latencies) // 2]
            if latencies else None,
            "last_error": failures[-1] if failures else None},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"cycle {cycle}: {row['status']} {row.get('latency_s')}s "
              f"(ok={ok} fail={fail})", flush=True)

    lat_sorted = sorted(latencies)
    summary = {
        "schema_version": 1,
        "artifact_id": "FIN012_W08_ONE_HOUR_GATE",
        "run_id": run_id,
        "started_utc": None, "ended_utc": utc(),
        "duration_min_requested": args.duration_min,
        "stopped_early_by_stop_file": stop_file.exists(),
        "cycles": cycle, "ok": ok, "fail": fail,
        "success_rate": round(ok / max(1, ok + fail), 4),
        "p50_latency_s": lat_sorted[len(lat_sorted) // 2] if lat_sorted
        else None,
        "p95_latency_s": lat_sorted[int(len(lat_sorted) * 0.95) - 1]
        if len(lat_sorted) > 1 else None,
        "failures": failures[:20],
        "verdict": "1H_ENGINEERING_GATE_" + (
            "PASS" if fail == 0 and cycle >= 10 else
            ("PASS_WITH_FAILURES" if ok > 0 and fail / max(1, ok + fail) < 0.05
             else "FAIL")),
    }
    # fill start time from first ledger row
    if ledger.exists():
        first = ledger.read_text(encoding="utf-8").splitlines()[0]
        try:
            summary["started_utc"] = json.loads(first)["ts"]
        except Exception:
            pass
    (OUT / "ONE_H_GATE_RESULT.json").write_text(json.dumps(
        summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in (
        "cycles", "ok", "fail", "success_rate", "verdict")}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
