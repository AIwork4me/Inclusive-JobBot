"""F09 step: ensure_parse the 8 preregistered primary documents (B08 primary
population) with the FIN012 route active; verify the parse CACHE is
established (the historical B08 blocker) via get_doc_content."""

import datetime as dt
import json
import pathlib
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from f09_prewarm_check import B08_PRIMARY  # noqa: E402


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wait_parse_done(sha256: str, tier: str = "basic", timeout_s: int = 900) -> dict:
    """ensure_parse is asynchronous (enqueue-and-return). Poll the doclib DB
    until the parse row reaches a terminal state."""
    import sqlite3
    db_path = REPO / ".runtime/mineru/home/doclib.db"
    t0 = time.perf_counter()
    last = {}
    while time.perf_counter() - t0 < timeout_s:
        db = sqlite3.connect(db_path)
        try:
            row = db.execute(
                "SELECT status, substr(error_msg,1,120), via, tier FROM parses "
                "WHERE sha256=? AND tier=? ORDER BY id DESC LIMIT 1",
                (sha256, tier)).fetchone()
        finally:
            db.close()
        if row:
            last = {"status": row[0], "error": row[1], "via": row[2]}
            if row[0] in ("done", "failed"):
                return last
        time.sleep(5)
    return {"status": "timeout", **last}


def main() -> int:
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    import hashlib
    client = DoclibClient()
    rows = []
    for rel in B08_PRIMARY:
        row = {"doc": rel.split("/")[-1], "path": rel}
        sha = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        t0 = time.perf_counter()
        try:
            pr = client.ensure_parse(base.ParseRequest(path=str(REPO / rel), tier="basic"))
            short = getattr(pr, "short_id", "")
            row["short_id"] = short
            # ensure_parse is async: WAIT for the queue to finish this doc
            term = _wait_parse_done(sha, "basic")
            row["queue"] = term
            row["parse_s"] = round(time.perf_counter() - t0, 1)
            if term.get("status") != "done":
                row["status"] = "PARSE_" + str(term.get("status", "?")).upper()
            else:
                t1 = time.perf_counter()
                full = client.get_doc_content(short, tier="basic", limit=1_000_000)
                text = str(getattr(full, "content", "") or "")
                row["cache_verified"] = bool(text)
                row["content_chars"] = len(text)
                row["read_s"] = round(time.perf_counter() - t1, 2)
                row["status"] = "OK"
        except Exception as exc:  # noqa: BLE001
            row["status"] = "ERROR"
            row["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False)[:240], flush=True)
    ok = sum(1 for r in rows if r.get("status") == "OK" and r.get("cache_verified"))
    out = REPO / "evidence/FIN001/FIN012/F09_PREWARM_RUN.json"
    out.write_text(json.dumps(
        {"schema_version": 1, "artifact_id": "FIN012_F09_PREWARM_RUN",
         "generated_utc": utc(), "route": "FIN012 hook (det/rec on EP, cache_dir, /32 default)",
         "cache_verified_count": f"{ok}/8", "rows": rows},
        indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"CACHE VERIFIED: {ok}/8 -> WROTE {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
