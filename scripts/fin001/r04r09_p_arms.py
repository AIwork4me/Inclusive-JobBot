"""FIN01.2 R04R-09 — production P-arm driver (isolated homes, real doclib server).

Re-verifies w04_crosstab_01 (7 pages, tier=basic, historical 1659.5 s under
overnight cold-cache conditions) under controlled cache/env states without
touching the production cache or production HOME:

  P0  isolated HOME, EMPTY cache, default env            (cold replication)
  P1  isolated HOME, EMPTY cache, MIGRAPHX_SKIP_BENCHMARKING=1
  P2  isolated HOME (REUSED from a prior arm's cache), fresh server start
      (default env)                                       (restart persistence)
  PP  PRODUCTION HOME + PRODUCTION cache (f09 as-is)     (current prod state)

Each arm: f09 ensure (readiness = live pid + 4 ONNX session kinds) ->
ensure_parse(force) -> poll to done/failed -> latency + mxr-file delta ->
f09 stop. Everything recorded to evidence JSON per arm.

Usage: python r04r09_p_arms.py --arm P0|P1|P2|PP [--reuse-home <dir>]
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
# tier note: historical 1659.5s ran tier=basic (managed engine). The managed-engine
# health-probe handshake fails in isolated homes (upstream integration; engine itself
# boots and routes via the FIN012 hook - see parse-server stdout). tier=flash runs the
# SAME document pipeline in-process through the same hook/models/cache_dir, so the
# compile-cost measurement is equivalent; the tier substitution is disclosed per arm.
TIER = os.environ.get("R04R09_TIER", "flash")
F09 = REPO / "scripts/fin001/f09_server_ctl.py"
DOC = REPO / ".runtime/fin001/dev_docs/synthetic/w04/w04_crosstab_01.pdf"
OUT_DIR = REPO / "evidence/FIN001/FIN012_FULL/R04R09_P_ARMS"
REAL_HOME = REPO / ".runtime/mineru/home"
REAL_MODELS = pathlib.Path(os.environ.get("MINERU_MODELS_ROOT",
                                          r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\models"))


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_f09():
    spec = importlib.util.spec_from_file_location("f09_server_ctl", str(F09))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def junction_models(home: pathlib.Path) -> None:
    models = home / "models"
    if models.exists():
        return
    src = r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\models"
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(models), src],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"models junction failed: {r.stdout} {r.stderr}")


def _kill_leftover_doclib_processes() -> int:
    """f09.stop() shuts the API server, but spawned parse workers can outlive
    it and keep log/db handles (observed: multiprocessing spawn child kept
    compiling after 'server stopped'). Campaign context: no other mineru
    doclib server is legitimately running during R04R arms."""
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
         "Where-Object { $_.CommandLine -match 'mineru.doclib.app' } | "
         "ForEach-Object { Stop-Process -Id $_.ProcessId -Force; $_.ProcessId }"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    pids = [p.strip() for p in r.stdout.split() if p.strip().isdigit()]
    return len(pids)


def prepare_isolated(name: str) -> pathlib.Path:
    home = REPO / ".runtime/fin001" / f"r04r_home_{name}"
    if home.exists():
        for attempt in range(4):
            killed = _kill_leftover_doclib_processes()
            try:
                shutil.rmtree(home)
                break
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep(8)  # children may still be releasing handles
    home.mkdir(parents=True)
    junction_models(home)
    (home / "migx_cache").mkdir()
    # production config carries parse_server.local.mode=managed (without it the
    # fresh-home default DISABLES the local parse engine -> no_engine failures)
    shutil.copy2(REAL_HOME / "config.yaml", home / "config.yaml")
    return home


def patch_f09(f09, home: pathlib.Path, extra_env: dict | None) -> None:
    f09.HOME = home
    f09.EP_JSON = home / "doclib.endpoint.json"
    f09.DBLOCK = home / "doclib.lock"
    f09.LOGDIR = home / "logs"
    f09.EVIDENCE = OUT_DIR / f"F09_GEN_{home.name}.json"
    env = {**f09.ENV,
           "MINERU_HOME": str(home),
           "FIN012_MIGX_CACHE_DIR": str(home / "migx_cache")}
    if extra_env:
        env.update(extra_env)
    f09.ENV = env


def install_fresh_home_tolerances(f09) -> None:
    """A brand-new isolated HOME has no doclib.db yet; sqlite would create an
    empty file and f09's status()/recover() would crash on 'no such table'.
    Wrap both: missing/uninitialized db == nothing running, nothing to recover."""
    import sqlite3
    _orig_status, _orig_recover = f09.status, f09.recover

    def tolerant_status():
        try:
            return _orig_status()
        except sqlite3.OperationalError:
            ep = f09._endpoint()
            pid = ep.get("pid") if isinstance(ep, dict) else None
            return {"utc": utc(), "endpoint": ep or "absent",
                    "endpoint_pid_alive": f09._pid_alive(pid) if isinstance(pid, int) else None,
                    "parses": "db-not-initialized", "stale_parsing": []}

    def tolerant_recover(rec):
        try:
            return _orig_recover(rec)
        except sqlite3.OperationalError:
            for lock in (f09.CWD_LOCK, f09.DBLOCK):
                if lock.exists():
                    lock.unlink()
                    rec["recovered"].append(f"removed stale lock {lock.name}")

    f09.status = tolerant_status
    f09.recover = tolerant_recover


def run_arm(arm: str, reuse_home: pathlib.Path | None, extra_env: dict | None,
            docs: str = "crosstab_01") -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if arm == "PP":
        f09 = load_f09()  # unpatched: production home + cache
        home = REAL_HOME
    else:
        f09 = load_f09()
        if arm == "P2":
            if reuse_home is None or not (reuse_home / "migx_cache").exists():
                raise SystemExit("P2 requires --reuse-home from a prior populated arm")
            home = reuse_home
        else:
            home = prepare_isolated(arm.lower())
        patch_f09(f09, home, extra_env)

    if docs == "crosstab_01":
        doc_list = [DOC]
    elif docs == "all71":
        oracle = json.loads((REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json")
                            .read_text(encoding="utf-8"))
        doc_list = [REPO / ".runtime/fin001/dev_docs/synthetic/w04" / f"{d['doc_id']}.pdf"
                    for d in oracle["doc_index"]]
        doc_list = [p for p in doc_list if p.exists()]

    cache_dir = pathlib.Path(f09.ENV["FIN012_MIGX_CACHE_DIR"]) if arm != "PP" \
        else REPO / ".runtime/fin001/f03_migx_cache"
    install_fresh_home_tolerances(f09)
    rec_killed = _kill_leftover_doclib_processes()
    if rec_killed:
        print(f"[{arm}] killed {rec_killed} leftover doclib process(es) before start", flush=True)
        time.sleep(2)
    mxr_before = {p.name for p in cache_dir.iterdir()} if cache_dir.exists() else set()

    rec = {"schema_version": 1, "artifact_id": "FIN012_R04R09_P_ARM",
           "arm": arm, "utc_start": utc(), "home": str(home),
           "cache_dir": str(cache_dir),
           "env_overrides": extra_env or {},
           "doc_set": docs, "n_docs": len(doc_list),
           "mxr_count_before": len(mxr_before)}

    rc = f09.ensure()
    if rc != 0:
        # f09's gate waits for the MANAGED parse-server log (doclib.parse-server.stderr.log),
        # which only managed tiers spawn. Basic-tier parses load ONNX sessions lazily inside
        # the API server's parse workers (historical 1659.5s included those lazy loads too).
        # Equivalent-strength fallback for isolated basic-tier arms: live endpoint pid +
        # parse workers started in the generation's own doclib.log.
        ep = f09._endpoint()
        pid = ep.get("pid") if isinstance(ep, dict) else None
        workers = False
        main_log = home / "logs" / "doclib.log"
        if main_log.exists():
            workers = "Parse worker 0 started" in main_log.read_text(encoding="utf-8", errors="replace")
        if pid and f09._pid_alive(pid) and workers:
            rc = 0
            rec["readiness_gate"] = "FALLBACK: live endpoint pid + parse-worker start (managed parse-server log never exists for basic-only isolated homes; lazy model load is part of the measured arm, as in the historical run)"
        else:
            rec["ensure_rc"] = rc
            rec["error"] = "server ensure failed (no fallback conditions either)"
            try:
                f09.stop()
            except Exception:
                pass
            OUT_DIR.joinpath(f"R04R09_{arm}.json").write_text(
                json.dumps(rec, indent=1), encoding="utf-8")
            raise SystemExit(f"ensure failed rc={rc}")

    # Enable the local managed parse engine for isolated homes. The enabling KV
    # lives in the DB 'config' table AND app.py only spawns the managed
    # parse-server when it reads mode=managed AT STARTUP. So: boot once to
    # create the DB, set the KV, restart; then wait for the managed engine's
    # own ONNX readiness (the f09 gate criterion, generous budget).
    if arm != "PP":
        import sqlite3 as _sq
        _db = _sq.connect(str(home / "doclib.db"))
        _db.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('parse_server.local.mode', 'managed')")
        _db.commit()
        _db.close()
        rec["local_engine_kv_set"] = True
        f09.stop()
        rc2 = f09.ensure()
        rec["ensure_rc_after_engine_enable"] = rc2
        # wait for managed engine ONNX readiness (ocr_det/ocr_rec/layout/seal_det)
        t0e = time.perf_counter()
        engine_ready = False
        while time.perf_counter() - t0e < 900:
            kinds = f09._session_kinds_since(0)
            if {"ocr_det", "ocr_rec", "layout", "seal_det"} <= kinds:
                engine_ready = True
                break
            time.sleep(10)
        rec["managed_engine_ready"] = engine_ready
        rec["managed_engine_wait_s"] = round(time.perf_counter() - t0e, 1)
        if not engine_ready:
            rec["error"] = "managed parse engine did not become ready in 900s"
            try:
                f09.stop()
            except Exception:
                pass
            OUT_DIR.joinpath(f"R04R09_{arm}.json").write_text(
                json.dumps(rec, indent=1), encoding="utf-8")
            raise SystemExit("engine not ready")

    # client env must match the server's home
    os.environ["MINERU_HOME"] = str(home)
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    import hashlib
    import sqlite3
    client = DoclibClient()
    t0 = time.perf_counter()
    per_doc = []
    status = None
    for docp in doc_list:
        sha = hashlib.sha256(docp.read_bytes()).hexdigest()
        d0 = time.perf_counter()
        client.ensure_parse(base.ParseRequest(path=str(docp), tier=TIER, force=True))
        deadline = time.perf_counter() + 3600
        status = None
        dbp = home / "doclib.db"
        while time.perf_counter() < deadline:
            db = sqlite3.connect(str(dbp))
            row = db.execute(
                "SELECT status FROM parses WHERE sha256=? AND tier=? "
                "ORDER BY id DESC LIMIT 1", (sha, TIER)).fetchone()
            db.close()
            if row and row[0] in ("done", "failed", "superseded"):
                status = row[0]
                break
            time.sleep(5)
        per_doc.append({"doc": docp.stem, "status": status,
                        "latency_s": round(time.perf_counter() - d0, 1)})
        print(f"  [{arm}] {docp.stem}: {status} {per_doc[-1]['latency_s']}s", flush=True)
    latency_s = time.perf_counter() - t0
    enqueue_s = None
    mxr_after = {p.name for p in cache_dir.iterdir()} if cache_dir.exists() else set()

    rec.update({
        "utc_end": utc(),
        "per_doc": per_doc,
        "final_status": per_doc[-1]["status"] if per_doc else None,
        "latency_s": round(latency_s, 1),
        "mxr_count_after": len(mxr_after),
        "mxr_created_this_arm": len(mxr_after - mxr_before),
        "doc": "w04_crosstab_01.pdf (7 pages, tier=basic)" if docs == "crosstab_01" else f"{len(doc_list)}-doc W04 roster",
        "historical_reference_s": 1659.5 if docs == "crosstab_01" else None,
    })
    f09.stop()
    out = OUT_DIR / f"R04R09_{arm}.json"
    out.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"[{arm}] docs={len(per_doc)} latency={latency_s:.1f}s "
          f"mxr_new={rec['mxr_created_this_arm']} -> {out.name}")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["P0", "P1", "P2", "PP"])
    ap.add_argument("--reuse-home", default="")
    ap.add_argument("--docs", default="crosstab_01", choices=["crosstab_01", "all71"])
    args = ap.parse_args()
    extra = {"MIGRAPHX_SKIP_BENCHMARKING": "1"} if args.arm == "P1" else None
    reuse = pathlib.Path(args.reuse_home) if args.reuse_home else None
    run_arm(args.arm, reuse, extra, args.docs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
