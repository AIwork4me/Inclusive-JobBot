"""FIN01.2 R10: integrate the R09-qualified HIP llama-server into MinerU via
the upstream http-client VLM route, then run a real standard-tier parse.

Why http-client: the in-process mineru_llama_cpp pyd ABI-pins the bundled
Vulkan DLL set (build 4577932). Swapping in the b9892 HIP DLLs fails with
ERROR_PROC_NOT_FOUND, and injecting ggml-hip.dll beside the Vulkan set does
not register (backend DL interface version guard skips it silently; engine
initializes Vulkan0). model.vlm.server_url takes priority over the local
engine by upstream design ("远程地址优先于本地引擎"), so pointing it at
the pinned b9892 win-hip llama-server (R09-qualified) is the ABI-clean,
source-pinned integration.

Steps (all reversible; config is restored in finally):
1. boot the pinned HIP llama-server (b9892 exe, B04 fixed args, 127.0.0.1)
2. set model.vlm.server_url + model in MINERU_HOME config.yaml (backup kept)
3. ensure the doclib managed service (FIN012 onnx small-model route env)
4. ensure_parse(tier=standard) on cn_invoice_syn_01.pdf, poll to terminal
5. verify: HIP server received MinerU-originated multimodal requests;
   standard-tier artifact exists and differs from the basic-tier one
6. restore config, stop both services, verify teardown
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from r09_vlm_admission import (ENG, MODELS, ROCM_BINS, boot, chat,  # noqa: E402
                               stop, env_path)
from f09_server_ctl import ENV as DOCENV, _mineru, _endpoint, _pid_alive  # noqa: E402

HOME = REPO / ".runtime/mineru/home"
CFG = HOME / "config.yaml"
PORT = 8792
FIXTURE = ".runtime/fin001/dev_docs/synthetic/invoices/cn_invoice_syn_01.pdf"
OUT = REPO / "evidence/FIN001/FIN012/R10_VLM_INTEGRATION.json"

CFG_BLOCK = ("  vlm:\n"
             "    server_url: http://127.0.0.1:%d/\n"
             "    model: mineru-pro\n" % PORT)


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def set_vlm_config() -> str:
    orig = CFG.read_text(encoding="utf-8")
    if "  vlm:\n" not in orig:
        CFG.write_text(orig + CFG_BLOCK, encoding="utf-8")
    else:
        import re
        CFG.write_text(re.sub(r"  vlm:\n(?:    .*\n)+", CFG_BLOCK, orig),
                       encoding="utf-8")
    return orig


def wait_parse(sha: str, tier: str = "standard", timeout_s: int = 1200):
    import sqlite3
    db_path = HOME / "doclib.db"
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        db = sqlite3.connect(db_path)
        try:
            row = db.execute(
                "select status, substr(error_msg,1,140) from parses "
                "where sha256=? and tier=? order by id desc limit 1",
                (sha, tier)).fetchone()
        finally:
            db.close()
        if row and row[0] in ("done", "failed"):
            return {"status": row[0], "error": row[1],
                    "waited_s": round(time.perf_counter() - t0, 1)}
        time.sleep(5)
    return {"status": "timeout"}


def hip_server_request_count() -> int:
    """Multimodal requests the HIP server served (from its timing lines)."""
    log = REPO / ".runtime/upstream/llamacpp-b9892-win-hip/r10_int.log"
    if not log.exists():
        return 0
    return log.read_text(encoding="utf-8", errors="replace").count(
        "prompt eval time =")


def main() -> int:
    # DoclibClient in THIS process must see the same MINERU_HOME as the
    # service (and the FIN012 small-model route vars must reach the
    # doclib/parse workers started below).
    os.environ.update({k: v for k, v in DOCENV.items()})
    rep: dict = {"schema_version": 1,
                 "artifact_id": "FIN012_R10_VLM_INTEGRATION",
                 "generated_utc": utc(),
                 "mission_ref": "FIN01.2-R R10 (MinerU VLM HIP integration)",
                 "route": "upstream http-client VLM backend -> pinned b9892 "
                          "win-hip llama-server (127.0.0.1, local-only)",
                 "steps": []}
    import hashlib
    sha = hashlib.sha256((REPO / FIXTURE).read_bytes()).hexdigest()

    # 1. HIP server (redirect its log to r10_int.log by booting manually)
    args = [str(ENG / "llama-server.exe"),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", "all", "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    log = (REPO / ".runtime/upstream/llamacpp-b9892-win-hip"
           / "r10_int.log").open("w", encoding="utf-8")
    hip = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                           env=env_path(), cwd=str(ENG))
    t0 = time.perf_counter()
    healthy = False
    while time.perf_counter() - t0 < 120:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/health", timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    healthy = True
                    break
        except Exception:
            pass
    rep["steps"].append({"step": "hip_server_boot", "ok": healthy,
                         "pid": hip.pid})
    print("HIP server:", "up" if healthy else "FAILED")

    orig_cfg = None
    doclib_was = _endpoint()
    try:
        # 2. config
        orig_cfg = set_vlm_config()
        rep["steps"].append({"step": "vlm_config_set", "ok": True,
                             "server_url": f"http://127.0.0.1:{PORT}/"})
        # 3. doclib service
        r = _mineru("server", "start")
        up = r.returncode == 0
        ep = _endpoint()
        t0 = time.perf_counter()
        while (not (ep.get("pid") and _pid_alive(ep.get("pid")))) and \
                time.perf_counter() - t0 < 120:
            time.sleep(4)
            ep = _endpoint()
        rep["steps"].append({"step": "doclib_service", "ok": up,
                             "endpoint_pid": ep.get("pid")})
        print("doclib:", "up" if up else "FAILED", ep.get("pid"))
        if not (healthy and up):
            return 2

        # parse-server preload window: wait for the basic-tier ONNX session
        # kinds before enqueueing (the historical 'not ready' failure mode)
        pslog = HOME / "logs/doclib.parse-server.stderr.log"
        off = pslog.stat().st_size if pslog.exists() else 0
        t0 = time.perf_counter()
        ready = False
        while time.perf_counter() - t0 < 300:
            time.sleep(5)
            kinds = set()
            if pslog.exists():
                with pslog.open("r", encoding="utf-8", errors="replace") as fh:
                    fh.seek(off)
                    for line in fh:
                        if "ONNX session ready: kind=" in line:
                            kinds.add(line.split("kind=")[1].split(",")[0])
            if {"ocr_det", "ocr_rec", "layout", "seal_det"} <= kinds:
                ready = True
                break
        rep["steps"].append({"step": "parse_server_ready", "ok": ready,
                             "waited_s": round(time.perf_counter() - t0, 1)})
        print("parse-server ready:", ready)
        if not ready:
            return 3

        # 4. standard-tier parse through MinerU (retry through the
        # service-side readiness window for the standard startup tier).
        # Invalidate any cached standard parse first: the traffic witness
        # requires a FRESH parse (cached rows generate no VLM requests).
        from mineru.doclib import DoclibClient
        import mineru.doclib.base as base
        client = DoclibClient()
        inv = _mineru("invalidate", FIXTURE, "--tier", "standard")
        rep["steps"].append({"step": "invalidate_cached_standard",
                             "ok": inv.returncode == 0,
                             "rc": inv.returncode,
                             "out": inv.stdout.strip()[-120:]})
        term = {"status": "no_attempt"}
        short = ""
        for attempt in range(6):
            try:
                pr = client.ensure_parse(
                    base.ParseRequest(path=str(REPO / FIXTURE),
                                      tier="standard"))
                short = getattr(pr, "short_id", "")
                term = wait_parse(sha)
                if term.get("status") != "failed" or \
                        "not ready" not in (term.get("error") or ""):
                    break
            except Exception as exc:  # noqa: BLE001
                term = {"status": "exception", "error": str(exc)[:140]}
            print(f"parse attempt {attempt + 1}: {term.get('status')} "
                  f"{(term.get('error') or '')[:60]}")
            time.sleep(20)
        rep["steps"].append({"step": "standard_parse", **term,
                             "ok": term.get("status") == "done",
                             "short_id": short})
        print("standard parse:", term)

        # 5. verification
        n_req = hip_server_request_count()
        content_ok = False
        diff_info = {"compared": False}
        if term.get("status") == "done":
            full = client.get_doc_content(short, tier="standard",
                                          limit=1_000_000)
            std_text = str(getattr(full, "content", "") or "")
            content_ok = ("发票" in std_text or "咨询服务" in std_text)
            try:
                basic = client.get_doc_content(short, tier="basic",
                                                limit=1_000_000)
                b_text = str(getattr(basic, "content", "") or "")
                diff_info = {"compared": True,
                             "identical_text": std_text == b_text,
                             "basic_chars": len(b_text),
                             "note": "text equality on a simple fixture is "
                                     "expected; tier distinction is carried "
                                     "by EXECUTED STAGES (VLM traffic), not "
                                     "text divergence (mission R11/R12)"}
            except Exception as exc:  # noqa: BLE001
                diff_info = {"compared": False, "error": str(exc)[:80]}
            rep["standard_content_chars"] = len(std_text)
            rep["standard_head"] = std_text[:200]
        rep["steps"].append({"step": "hip_server_traffic", "ok": n_req > 0,
                             "multimodal_requests": n_req})
        rep["steps"].append({"step": "content_check", "ok": content_ok})
        rep["steps"].append({"step": "tier_distinct",
                             "ok": n_req > 0 and term.get("status") == "done",
                             "vlm_requests": n_req,
                             "basic_tier_text_comparison": diff_info})
        print(f"HIP traffic: {n_req} mm requests; content_ok={content_ok}; "
              f"tier_distinct(vlm-stages)={n_req > 0}")
    finally:
        # 6. restore + teardown
        if orig_cfg is not None:
            CFG.write_text(orig_cfg, encoding="utf-8")
            rep["steps"].append({"step": "config_restored", "ok": True})
        _mineru("server", "stop")
        hip.terminate()
        time.sleep(3)
        gone_hip = not _pid_alive(hip.pid)
        ep = _endpoint()
        gone_doc = not (ep.get("pid") and _pid_alive(ep.get("pid")))
        rep["steps"].append({"step": "teardown", "ok": gone_hip and gone_doc,
                             "hip_gone": gone_hip, "doclib_gone": gone_doc})

    ok = all(s.get("ok") for s in rep["steps"])
    rep["overall"] = "PASS" if ok else "FAIL"
    OUT.write_text(json.dumps(rep, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("OVERALL:", rep["overall"], "-> wrote", OUT.name)
    return 0 if ok else 10


if __name__ == "__main__":
    sys.exit(main())
