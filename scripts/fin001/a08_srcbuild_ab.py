"""FIN01.2 A08 — HIP source-build candidate vs official prebuilt A/B test.

Same model pair, same quantization, same boot args (frozen M03 recipe +
--verbose for residency lines), same inputs, same sampling. Gates:

  G1 both engines boot and report device ROCm0 (RX 7900 XTX)
  G2 identical deterministic vision output A == B (exact string)
  G3 per-engine determinism (repeat request within engine)
  G4 residency log lines present (mmproj buffers, 25/25 layers, KV dev)
  G5 timings + mmproj CPU-buffer size recorded (A09 re-adjudication input)

The candidate engine is NEVER installed over the prebuilt; it runs from
its own srcbuild dir. Exit 0 only if all gates pass.
Run under .runtime/mineru/venv python (pypdfium2).
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r09_vlm_admission as r09  # noqa: E402

REPO = r09.REPO
MODELS = r09.MODELS
ENG_PREBUILT = REPO / ".runtime/upstream/llamacpp-b9892-win-hip/extracted"
ENG_CAND = (REPO / ".runtime/upstream/llamacpp-b9892-win-hip-srcbuild-devel/bin")
DEVEL = (REPO / ".runtime/rocm102-devel/venv/Lib/site-packages/_rocm_sdk_devel")
LOGDIR = ENG_CAND.parent
OUT = REPO / "evidence/FIN001/FIN012_FULL/A08_SRCBUILD_AB.json"

FROZEN_ARGS = ["-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf")]


def boot(engine_dir: pathlib.Path, port: int, tag: str):
    args = [str(engine_dir / "llama-server.exe"),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", "all", "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro", "--verbose",
            "--host", "127.0.0.1", "--port", str(port)]
    # AUGMENT PATH: engine dir first, then the SDK bins (candidate's
    # ggml-hip.dll imports hipblas.dll from the devel SDK tree)
    import os
    path = ";".join([str(engine_dir), str(DEVEL / "bin"), str(DEVEL)]
                    + [str(b) for b in r09.ROCM_BINS])
    env = {**os.environ, "PATH": path + ";" + os.environ.get("PATH", "")}
    log = (LOGDIR / f"a08_{tag}.log").open("w", encoding="utf-8")
    proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            env=env, cwd=str(engine_dir))
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 240:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/health", timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    return proc, round(time.perf_counter() - t0, 1)
        except Exception:
            pass
    proc.kill()
    raise SystemExit(f"boot failed: {tag}")


def vision_request(port: int, b64: str, max_tokens: int = 512) -> dict:
    body = {"model": "mineru-pro", "temperature": 0,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": [
                {"type": "image_url",
                 "image_url": {"url": "data:image/png;base64," + b64}},
                {"type": "text", "text":
                 "Extract all text from this image in reading order. "
                 "Output plain text only."}]}]}
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=900).read())
    dt_s = round(time.perf_counter() - t0, 2)
    ch = resp["choices"][0]
    usage = resp.get("usage", {})
    return {"text": ch["message"]["content"],
            "finish_reason": ch.get("finish_reason"),
            "wall_s": dt_s,
            "usage": usage,
            "timings": resp.get("timings")}


def parse_log(tag: str) -> dict:
    lines = (LOGDIR / f"a08_{tag}.log").read_text(
        encoding="utf-8", errors="replace").splitlines()
    grab = lambda kw: [l for l in lines if kw in l]  # noqa: E731
    return {
        "device_enum": [l for l in grab("ROCm0") if "RX 7900" in l][:2],
        "mmproj_fit": grab("fit_params_target for device")[:2],
        "mmproj_reserve_cpu": [l for l in grab("compute buffer size")
                               if "CPU" in l][:1],
        "mmproj_reserve_gpu": [l for l in grab("reserve_compute_meta")
                               if "ROCm0" in l][:1],
        "layers_offloaded": grab("offloaded 25/25 layers")[:1],
        "kv_dev": len([l for l in grab("llama_kv_cache") if "ROCm0" in l]),
        "clip_backend": grab("CLIP using")[:1],
        "splits": [l for l in grab("graph splits")][:3],
    }


def main() -> int:
    rec = {"schema_version": 1,
           "artifact_id": "FIN012_A08_SRCBUILD_AB",
           "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
               "%Y-%m-%dT%H:%M:%SZ"),
           "engines": {
               "prebuilt": {
                   "path": str(ENG_PREBUILT),
                   "sha256": hashlib.sha256(
                       (ENG_PREBUILT / "llama-server.exe").read_bytes()
                   ).hexdigest()},
               "candidate": {
                   "path": str(ENG_CAND),
                   "sha256": hashlib.sha256(
                       (ENG_CAND / "llama-server.exe").read_bytes()
                   ).hexdigest(),
                   "toolchain": "rocm[devel] 10.2.0 wheels; hipcc 7.17.26434; "
                                "AMD clang 24.0.0git (bdc35841); source b9892 "
                                "ee445f93"}},
           "model": {"gguf": "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf",
                     "mmproj": "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf",
                     "sha_gguf": r09.GGUF_SHA, "sha_mmproj": r09.MMPROJ_SHA},
           "boot_args": "frozen M03 recipe + --verbose",
           "results": {}, "gates": {}}

    # fixed input page (fin_table synthetic statement)
    b64, png = r09.png_b64("statements/cn_statement_syn_01.pdf", scale=2.0)
    rec["input_png"] = png

    outputs = {}
    for tag, eng, port in (("prebuilt", ENG_PREBUILT, 8806),
                           ("candidate", ENG_CAND, 8807)):
        proc, boot_s = boot(eng, port, tag)
        try:
            r1 = vision_request(port, b64)
            r2 = vision_request(port, b64)  # determinism probe
            outputs[tag] = {"boot_s": boot_s, "req1": r1, "req2": r2,
                            "log": parse_log(tag)}
            rec["results"][tag] = outputs[tag]
        finally:
            r09.stop(proc)

    # gates
    pb, cd = rec["results"]["prebuilt"], rec["results"]["candidate"]
    rec["gates"]["G1_both_boot_ROCm0"] = all(
        any("RX 7900" in l for l in r["log"]["device_enum"])
        for r in (pb, cd))
    rec["gates"]["G2_output_exact_match"] = (
        pb["req1"]["text"] == cd["req1"]["text"])
    rec["gates"]["G3_determinism_prebuilt"] = (
        pb["req1"]["text"] == pb["req2"]["text"])
    rec["gates"]["G3_determinism_candidate"] = (
        cd["req1"]["text"] == cd["req2"]["text"])
    rec["gates"]["G4_residency_lines"] = all(
        r["log"]["layers_offloaded"] and r["log"]["kv_dev"] >= 25
        and r["log"]["clip_backend"] for r in (pb, cd))
    rec["gates"]["G5_timing_buffers_recorded"] = all(
        r["req1"].get("timings") and r["log"]["mmproj_reserve_cpu"]
        for r in (pb, cd))
    rec["text_head"] = {"prebuilt": pb["req1"]["text"][:120],
                        "candidate": cd["req1"]["text"][:120]}

    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    ok = all(rec["gates"].values())
    print(json.dumps(rec["gates"], indent=1))
    print("text equal:", rec["gates"]["G2_output_exact_match"],
          "| head:", rec["text_head"]["prebuilt"][:60].replace("\n", " "))
    print("wrote", OUT, "verdict:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
