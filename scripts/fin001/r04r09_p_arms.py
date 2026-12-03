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
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"models junction failed: {r.stdout} {r.stderr}")


def prepare_isolated(name: str) -> pathlib.Path:
    home = REPO / ".runtime/fin001" / f"r04r_home_{name}"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)
    junction_models(home)
    (home / "migx_cache").mkdir()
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


def run_arm(arm: str, reuse_home: pathlib.Path | None, extra_env: dict | None) -> dict:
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

    cache_dir = pathlib.Path(f09.ENV["FIN012_MIGX_CACHE_DIR"]) if arm != "PP" \
        else REPO / ".runtime/fin001/f03_migx_cache"
    mxr_before = {p.name for p in cache_dir.iterdir()} if cache_dir.exists() else set()

    rec = {"schema_version": 1, "artifact_id": "FIN012_R04R09_P_ARM",
           "arm": arm, "utc_start": utc(), "home": str(home),
           "cache_dir": str(cache_dir),
           "env_overrides": extra_env or {},
           "mxr_count_before": len(mxr_before)}

    rc = f09.ensure()
    if rc != 0:
        rec["ensure_rc"] = rc
        rec["error"] = "server ensure failed"
        OUT_DIR.joinpath(f"R04R09_{arm}.json").write_text(
            json.dumps(rec, indent=1), encoding="utf-8")
        raise SystemExit(f"ensure failed rc={rc}")

    # client env must match the server's home
    os.environ["MINERU_HOME"] = str(home)
    from mineru.doclib import DoclibClient
    import mineru.doclib.base as base
    import hashlib
    import sqlite3
    sha = hashlib.sha256(DOC.read_bytes()).hexdigest()
    client = DoclibClient()
    t0 = time.perf_counter()
    resp = client.ensure_parse(base.ParseRequest(path=str(DOC), tier="basic", force=True))
    enqueue_s = time.perf_counter() - t0
    deadline = time.perf_counter() + 3600
    status = None
    dbp = home / "doclib.db"
    while time.perf_counter() < deadline:
        db = sqlite3.connect(str(dbp))
        row = db.execute(
            "SELECT status FROM parses WHERE sha256=? AND tier='basic' "
            "ORDER BY id DESC LIMIT 1", (sha,)).fetchone()
        db.close()
        if row and row[0] in ("done", "failed", "superseded"):
            status = row[0]
            break
        time.sleep(5)
    latency_s = time.perf_counter() - t0
    mxr_after = {p.name for p in cache_dir.iterdir()} if cache_dir.exists() else set()

    rec.update({
        "utc_end": utc(), "enqueue_s": round(enqueue_s, 3),
        "final_status": status, "latency_s": round(latency_s, 1),
        "mxr_count_after": len(mxr_after),
        "mxr_created_this_arm": len(mxr_after - mxr_before),
        "doc": "w04_crosstab_01.pdf (7 pages, tier=basic)",
        "historical_reference_s": 1659.5,
    })
    f09.stop()
    out = OUT_DIR / f"R04R09_{arm}.json"
    out.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"[{arm}] status={status} latency={latency_s:.1f}s "
          f"mxr_new={rec['mxr_created_this_arm']} (hist 1659.5s) -> {out.name}")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["P0", "P1", "P2", "PP"])
    ap.add_argument("--reuse-home", default="")
    args = ap.parse_args()
    extra = {"MIGRAPHX_SKIP_BENCHMARKING": "1"} if args.arm == "P1" else None
    reuse = pathlib.Path(args.reuse_home) if args.reuse_home else None
    run_arm(args.arm, reuse, extra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
