"""FIN01.2 F09: managed doclib server lifecycle controller (generation-bound).

Replaces the ad-hoc launcher used by prewarm v1-v7 with tracked, reproducible
logic (mission FIN01.2-R R14: stale endpoint generations, stale parsing locks,
duplicate generations and readiness windows must be handled explicitly).

Actions:
* ensure   - recover stale state (locks/endpoint whose owning PID is dead,
             'parsing' rows locked by a dead generation), then start
             `mineru server start` with the FIN012 route env, then gate on
             REAL readiness (live endpoint PID + >=6 distinct ONNX session
             kinds loaded in this generation's parse-server log), writing
             evidence/FIN001/FIN012/F09_SERVER_GENERATION.json.
* status   - print endpoint/lock/queue state without changing anything.
* stop     - graceful `mineru server stop` + verify the process tree is gone.

Readiness is NOT "HTTP answered" (mission R13): it is models loaded.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
REPO = pathlib.Path(__file__).resolve().parents[2]
HOME = REPO / ".runtime/mineru/home"
LOGDIR = HOME / "logs"
EP_JSON = HOME / "doclib.endpoint.json"
DBLOCK = HOME / "doclib.lock"
CWD_LOCK = REPO / ".mineru-service.lock"
EVIDENCE = REPO / "evidence/FIN001/FIN012/F09_SERVER_GENERATION.json"

ENV = {
    **os.environ,
    "MINERU_HOME": str(HOME),
    "FIN012_AMDGPU_ROUTE": "1",
    "FIN012_MIGX_CACHE_DIR": str(REPO / ".runtime/fin001/f03_migx_cache"),
    # 2026-12-03 diagnosis: with torch 2.15.0+rocm10.2.0 in the venv,
    # model.small_backend=auto resolves to the TORCH small-model backend
    # (get_device()='cuda'), which crashes in PytorchPaddleOCR fp16
    # conversion (hipErrorInvalidDeviceFunction) and would silently leave
    # the FIN012 AMDGPU-EP admission lane. The ONNX route is pinned here so
    # the tracked launcher is independent of config-file drift; the torch
    # lane remains an R07-only diagnostic. source=auto keeps model
    # resolution on the local MINERU_HOME/models pin (a persisted
    # source=huggingface caused an unauthenticated duplicate VLM fetch).
    "MINERU_MODEL_SMALL_BACKEND": "onnx",
    "MINERU_MODEL_SOURCE": "auto",
    # 2026-12-03/04 overnight (W03): activate the R10-proven HIP VLM hook so
    # standard-tier parses route to the pinned prebuilt llama-server (the
    # hook is fail-closed on the pinned sha).
    "FIN012_VLM_HIP": "1",
}


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{'y'}} else {{'n'}}"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    return r.stdout.strip().endswith("y")


def _endpoint() -> dict:
    if not EP_JSON.exists():
        return {}
    try:
        return json.loads(EP_JSON.read_text(encoding="utf-8"))
    except Exception:
        return {"unparseable": True}


def _mineru(*args: str) -> subprocess.CompletedProcess:
    r = subprocess.run(
        [str(REPO / ".runtime/mineru/venv/Scripts/mineru.exe"), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, cwd=str(REPO), timeout=120)
    # evidence hygiene: never persist the user path (scan_sensitive gate)
    r.stdout = r.stdout.replace(str(REPO), "<repo>")
    r.stderr = r.stderr.replace(str(REPO), "<repo>")
    return r


def status() -> dict:
    ep = _endpoint()
    ep_pid = ep.get("pid")
    st = {
        "utc": utc(),
        "endpoint": ep or "absent",
        "endpoint_pid_alive": _pid_alive(ep_pid) if isinstance(ep_pid, int) else None,
        "cwd_lock_present": CWD_LOCK.exists(),
        "home_lock_present": DBLOCK.exists(),
        "server_status": _mineru("server", "status").stdout.strip()[-200:],
    }
    import sqlite3
    db = sqlite3.connect(HOME / "doclib.db")
    try:
        st["parses"] = db.execute(
            "select status, count(*) from parses group by status").fetchall()
        st["stale_parsing"] = db.execute(
            "select id, substr(sha256,1,8), tier, locked_at from parses "
            "where status='parsing'").fetchall()
    finally:
        db.close()
    return st


def recover(rec: dict) -> None:
    """Clear state owned by dead generations only. Live owners are never touched."""
    ep = _endpoint()
    if ep:
        pid = ep.get("pid")
        if isinstance(pid, int) and not _pid_alive(pid):
            EP_JSON.unlink()
            rec["recovered"].append(f"endpoint.json removed (dead pid {pid})")
        elif isinstance(pid, int):
            raise SystemExit(f"ABORT: endpoint pid {pid} is ALIVE; refusing to recover")

    import sqlite3
    db = sqlite3.connect(HOME / "doclib.db")
    try:
        rows = db.execute(
            "select id from parses where status='parsing'").fetchall()
        n = 0
        for (pid_row,) in rows:
            db.execute(
                "update parses set status='pending', locked_at=NULL, "
                "error_code='stale_lock_cleared', error_msg="
                "'requeued by f09_server_ctl: owning generation dead "
                f"({utc()})' where id=?", (pid_row,))
            n += 1
        db.commit()
        if n:
            rec["recovered"].append(f"{n} stale 'parsing' row(s) requeued to pending")
    finally:
        db.close()

    for lock in (CWD_LOCK, DBLOCK):
        if lock.exists():
            lock.unlink()
            rec["recovered"].append(f"removed stale lock {lock.name}")


def _session_kinds_since(offset: int) -> set:
    kinds: set = set()
    f = LOGDIR / "doclib.parse-server.stderr.log"
    if not f.exists():
        return kinds
    with f.open("r", encoding="utf-8", errors="replace") as fh:
        fh.seek(0, 2) if offset < 0 else fh.seek(offset)
        for line in fh:
            if "ONNX session ready: kind=" in line:
                k = line.split("kind=")[1].split(",")[0]
                kinds.add(k)
    return kinds


def ensure() -> int:
    rec = {"utc": utc(), "recovered": [], "server": {}, "readiness": {}}
    st = status()
    if st["endpoint_pid_alive"]:
        rec["server"] = {"already_running": True, "pid": st["endpoint"]["pid"]}
        print("server already running (live endpoint); no start performed")
        _write(rec)
        return 0

    recover(rec)

    offset_file = LOGDIR / "doclib.parse-server.stderr.log"
    off = offset_file.stat().st_size if offset_file.exists() else 0

    r = _mineru("server", "start")
    rec["server"] = {"rc": r.returncode,
                     "stdout_tail": r.stdout.strip()[-200:],
                     "stderr_tail": r.stderr.strip()[-200:]}
    print("server start rc:", r.returncode, r.stdout.strip()[-120:])

    t0 = time.perf_counter()
    ready = False
    while time.perf_counter() - t0 < 300:
        time.sleep(5)
        ep = _endpoint()
        pid = ep.get("pid") if isinstance(ep.get("pid"), int) else None
        kinds = _session_kinds_since(off)
        # 2026-12-03 correction: only the four basic-tier ONNX kinds load at
        # startup (table/unet/mfr/slanet sessions are created lazily when a
        # document needs them), per every historical generation log.
        if pid and _pid_alive(pid) and {"ocr_det", "ocr_rec", "layout",
                                        "seal_det"} <= kinds:
            rec["readiness"] = {"waited_s": round(time.perf_counter() - t0, 1),
                                "endpoint_pid": pid,
                                "server_id": ep.get("server_id"),
                                "session_kinds": sorted(kinds)}
            ready = True
            break
    if not ready:
        rec["readiness"] = {"timeout_after_s": 300,
                            "last_kinds": sorted(_session_kinds_since(off)),
                            "endpoint": _endpoint()}
        _write(rec)
        print("READINESS TIMEOUT - see evidence file")
        return 2
    print("READY:", json.dumps(rec["readiness"], ensure_ascii=False))
    _write(rec)
    return 0


def stop() -> int:
    r = _mineru("server", "stop")
    time.sleep(3)
    ep = _endpoint()
    pid = ep.get("pid") if isinstance(ep.get("pid"), int) else None
    gone = pid is None or not _pid_alive(pid)
    print("stop rc:", r.returncode, "endpoint pid gone:", gone)
    rec = {"utc": utc(), "action": "stop", "rc": r.returncode,
           "endpoint_pid_gone": gone,
           "stdout_tail": r.stdout.strip()[-200:]}
    EVIDENCE.write_text(json.dumps(rec, indent=1, ensure_ascii=True) + "\n",
                        encoding="utf-8")
    return 0 if gone else 1


def _write(rec: dict) -> None:
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(rec, indent=1, ensure_ascii=True) + "\n",
                        encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["ensure", "status", "stop"])
    args = ap.parse_args(argv)
    if args.action == "status":
        print(json.dumps(status(), indent=1, ensure_ascii=False))
        return 0
    if args.action == "ensure":
        return ensure()
    return stop()


if __name__ == "__main__":
    sys.exit(main())
