"""FIN01.2 W04 — corpus parse driver with per-doc visibility and cutoff.

The doclib worker serializes parses; first-encounter shapes cost cold
MIGraphX compiles (~1-2 min each). This driver walks the 71-doc corpus in
roster order, enqueues each parse, waits for done/failed, and records
per-doc latency. A global cutoff stops new enqueues; remaining docs stay
honestly NOT_PARSED (Layer-1 preserves NOT_RUN slots for them).

Writes evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST/PARSE_INDEX.json
(done docs only) + PARSE_DRIVER_LOG.jsonl.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import sqlite3
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "evidence/FIN001/FIN012_FULL/W04_AGENT_FIRST"
ORACLE = REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"
CUTOFF_LOCAL = "2026-12-04T04:30"


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base

    home = pathlib.Path(os.environ["MINERU_HOME"])
    dbp = home / "doclib.db"
    client = DoclibClient()
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    docs = oracle["doc_index"]

    index = {}
    log_p = OUT / "PARSE_DRIVER_LOG.jsonl"
    cutoff = dt.datetime.fromisoformat(CUTOFF_LOCAL)
    n_done = n_fail = 0
    for d in docs:
        if dt.datetime.now() >= cutoff:
            print(f"cutoff reached; stopping enqueue at {d['doc_id']}",
                  flush=True)
            break
        pdf = REPO / ".runtime/fin001/dev_docs/synthetic/w04" / \
            f"{d['doc_id']}.pdf"
        if not pdf.exists():
            continue
        sha = sha256_file(pdf)
        t0 = time.perf_counter()
        try:
            pr = client.ensure_parse(base.ParseRequest(path=str(pdf),
                                                       tier="basic"))
            sid = getattr(pr, "short_id", "")
        except Exception as exc:  # noqa: BLE001
            n_fail += 1
            row = {"doc": d["doc_id"], "status": "ENQUEUE_FAIL",
                   "error": repr(exc)[:200].replace(str(REPO), "<repo>"),
                   "ts": dt.datetime.now().isoformat(timespec="seconds")}
            with log_p.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(row["doc"], "ENQUEUE_FAIL", row["error"][:80], flush=True)
            continue
        # wait for the worker
        status = None
        while time.perf_counter() - t0 < 1800:
            db = sqlite3.connect(str(dbp))
            r = db.execute(
                "SELECT status FROM parses WHERE sha256=? AND tier='basic' "
                "ORDER BY id DESC LIMIT 1", (sha,)).fetchone()
            db.close()
            if r and r[0] in ("done", "failed", "superseded"):
                status = r[0]
                break
            time.sleep(5)
        lat = round(time.perf_counter() - t0, 1)
        if status == "done":
            n_done += 1
            index[d["doc_id"]] = {"short_id": sid, "pages": d["pages"],
                                  "parse_s": lat}
        else:
            n_fail += 1
        row = {"doc": d["doc_id"], "status": status or "TIMEOUT",
               "short_id": sid, "latency_s": lat,
               "ts": dt.datetime.now().isoformat(timespec="seconds")}
        with log_p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        (OUT / "PARSE_INDEX.json").write_text(json.dumps(
            index, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{d['doc_id']}: {row['status']} {lat}s "
              f"(done={n_done} fail={n_fail})", flush=True)
    (OUT / "PARSE_INDEX.json").write_text(json.dumps(
        index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"driver complete: done={n_done} fail={n_fail} "
          f"index_docs={len(index)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
