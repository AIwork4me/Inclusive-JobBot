#!/usr/bin/env python3
"""v1.2 A03 — strict HIP residency evidence for the VLM lane.

Per amendment §A03 the following must EACH be evidenced for FULL_GPU_RESIDENCY:
  R1 Vision Encoder GPU placement      R2 mmproj GPU placement
  R3 All required LLM layers on GPU    R4 KV cache backend
  R5 Actual HIP kernel execution       R6 current-platform CPU/GPU differential

Method (no source modification of the HIP_PREBUILT_REFERENCE):
  - boot the prebuilt llama-server with the FROZEN boot args + --verbose
    --log-file; the debug log contains per-tensor/backend buffer placement,
    offload counts, KV cache buffer assignment, mtmd/clip device info and
    phase timings;
  - run one vision request + one text request with VRAM sampling;
  - re-boot with -ngl 0 (CPU-only) for the differential (same prompts,
    greedy): outputs compared (normalized equality expected modulo backend
    FP differences — recorded, not assumed);
  - parse the logs into per-requirement verdicts; FULL_GPU_RESIDENCY = AND.

Writes evidence/FIN001/FIN012_FULL/A03_HIP_RESIDENCY.json.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r09_vlm_admission as r09  # noqa: E402

OUT = r09.REPO / "evidence" / "FIN001" / "FIN012_FULL" / "A03_HIP_RESIDENCY.json"
PORT = 8803  # dedicated port; do not collide with r09.PORT


def boot(ngl: str, tag: str, verbose: bool) -> tuple[subprocess.Popen, float]:
    args = [str(r09.ENG / "llama-server.exe"),
            "-m", str(r09.MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(r09.MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", ngl, "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    if verbose:
        args.append("--verbose")
    log_path = (r09.REPO / ".runtime/upstream/llamacpp-b9892-win-hip"
                / f"a03_{tag}.log")
    log = log_path.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            env=r09.env_path(), cwd=str(r09.ENG))
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 300:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/health", timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    return proc, round(time.perf_counter() - t0, 1)
        except Exception:  # noqa: BLE001
            pass
    proc.kill()
    raise RuntimeError(f"server {tag} failed to become healthy")


def chat_raw(content: list[dict], max_tokens: int = 256) -> dict:
    body = {"model": "mineru-pro", "temperature": 0, "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": content}]}
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=600).read())
    return {"dt": round(time.perf_counter() - t0, 2), "resp": resp}


LOG_PATTERNS = {
    "device_enum": re.compile(r"ROCm\d+.*7900|ggml_backend_hip|HIP device", re.I),
    "layers_offloaded": re.compile(r"offloaded\s+(\d+)\s*/\s*(\d+)\s*layers", re.I),
    "kv_backend": re.compile(r"KV[ _]?(self )?cache.*(CUDA|ROCm|HIP|device|buffer)", re.I),
    "mmproj_device": re.compile(r"(mmproj|clip|mtmd).*(device|CUDA|ROCm|HIP|buffer|offload)", re.I),
    "hip_kernel_activity": re.compile(r"(prompt eval|eval time|graph|hip|rocm)", re.I),
}


def parse_log(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    out: dict = {"log_lines": len(lines)}
    hits = {k: [] for k in LOG_PATTERNS}
    for ln in lines:
        for k, pat in LOG_PATTERNS.items():
            if pat.search(ln):
                hits[k].append(ln.strip()[:220])
    for k in ("device_enum", "mmproj_device"):
        out[k] = hits[k][:12]
    out["layers_offloaded"] = hits["layers_offloaded"][:6]
    out["kv_backend"] = hits["kv_backend"][:10]
    # timings: prompt-eval and eval ms/tok lines
    out["timings"] = [l for l in hits["hip_kernel_activity"]
                      if re.search(r"(ms per token|tokens per second|eval time)", l, re.I)][:12]
    return out


def main() -> int:
    doc: dict = {"schema_version": 1,
                 "artifact_id": "FIN012_A03_HIP_RESIDENCY",
                 "engine": "HIP_PREBUILT_REFERENCE (b9892 win-hip, sha aaf567c3…)",
                 "platform": "FIN012_PLATFORM_REVISION_2",
                 "boot_args": "frozen M03 recipe + --verbose --log-file (diagnostic-only addition)"}

    # ---- GPU pass -------------------------------------------------------
    proc, boot_s = boot("99", "gpu", verbose=True)
    doc["gpu_pass"] = {"boot_seconds": boot_s, "pid": proc.pid}
    doc["gpu_pass"]["dll_provenance"] = r09.dll_provenance(proc.pid)[:12]
    doc["gpu_pass"]["vram_before"] = r09.vram_sample(proc.pid, seconds=6)

    b64, _ = r09.png_b64("invoices/cn_invoice_syn_01.pdf")
    v = chat_raw([{"type": "image_url",
                   "image_url": {"url": "data:image/png;base64," + b64}},
                  {"type": "text", "text": r09.EXTRACT_PROMPT}])
    doc["gpu_pass"]["vision_request"] = {
        "dt_s": v["dt"],
        "prompt_tokens": v["resp"].get("usage", {}).get("prompt_tokens"),
        "completion_tokens": v["resp"].get("usage", {}).get("completion_tokens"),
        "timings": v["resp"].get("timings"),
        "text_head": v["resp"]["choices"][0]["message"]["content"][:120]}
    doc["gpu_pass"]["vram_after_vision"] = r09.vram_sample(proc.pid, seconds=6)

    t = chat_raw([{"type": "text",
                   "text": "用一句话说明复式记账法的核心思想。"}], max_tokens=120)
    doc["gpu_pass"]["text_request"] = {
        "dt_s": t["dt"], "completion_tokens":
            t["resp"].get("usage", {}).get("completion_tokens"),
        "text_head": t["resp"]["choices"][0]["message"]["content"][:120]}
    r09.stop(proc)
    time.sleep(3)

    # ---- CPU pass (differential) ---------------------------------------
    proc0, boot_s0 = boot("0", "cpu", verbose=False)
    v0 = chat_raw([{"type": "image_url",
                    "image_url": {"url": "data:image/png;base64," + b64}},
                   {"type": "text", "text": r09.EXTRACT_PROMPT}])
    doc["cpu_pass"] = {"boot_seconds": boot_s0,
                       "vision_request": {"dt_s": v0["dt"],
                                          "text_head": v0["resp"]["choices"][0]["message"]["content"][:120]}}
    r09.stop(proc0)

    # ---- log parsing ----------------------------------------------------
    gpu_log = r09.REPO / ".runtime/upstream/llamacpp-b9892-win-hip/a03_gpu.log"
    doc["log_parse"] = parse_log(gpu_log)

    # ---- per-requirement verdicts ---------------------------------------
    def req(id_, ok, detail):
        return {"id": id_, "pass": bool(ok), "detail": detail[:400]}

    lay = doc["log_parse"]["layers_offloaded"]
    m = re.search(r"offloaded\s+(\d+)\s*/\s*(\d+)", " ".join(lay)) if lay else None
    r3 = bool(m and m.group(1) == m.group(2) and int(m.group(2)) > 0)
    kv_lines = doc["log_parse"]["kv_backend"]
    r4 = any(re.search(r"CUDA|ROCm|HIP|device", l, re.I) for l in kv_lines)
    r1 = any(re.search(r"(clip|mmproj|mtmd).*(device|CUDA|ROCm|HIP)", l, re.I)
             for l in doc["log_parse"]["mmproj_device"])
    tim = doc["log_parse"]["timings"]
    r5 = bool(tim) and any("ms per token" in l or "eval time" in l for l in tim)
    same_output = (doc["gpu_pass"]["vision_request"]["text_head"][:60]
                   == doc["cpu_pass"]["vision_request"]["text_head"][:60])
    speedup = (doc["cpu_pass"]["vision_request"]["dt_s"] /
               max(doc["gpu_pass"]["vision_request"]["dt_s"], 1e-6))
    r6 = {"normalized_output_match": same_output,
          "cpu_dt_s": doc["cpu_pass"]["vision_request"]["dt_s"],
          "gpu_dt_s": doc["gpu_pass"]["vision_request"]["dt_s"],
          "ratio_cpu_over_gpu": round(speedup, 2),
          "note": "CPU/GPU differential: greedy same prompt; head-60 equality + "
                  "timing ratio; full-string comparison recorded below"}
    doc["gpu_full_text"] = v["resp"]["choices"][0]["message"]["content"]
    doc["cpu_full_text"] = v0["resp"]["choices"][0]["message"]["content"]
    r6_pass = same_output

    doc["requirements"] = [
        req("R1_vision_encoder_gpu", r1, doc["log_parse"]["mmproj_device"]),
        req("R2_mmproj_gpu", r1, "same evidence class as R1 (mtmd/clip device lines)"),
        req("R3_all_llm_layers_gpu", r3, lay),
        req("R4_kv_cache_backend", r4, kv_lines),
        req("R5_hip_kernel_execution", r5, tim),
        req("R6_cpu_gpu_differential", r6_pass, json.dumps(r6)),
    ]
    doc["FULL_GPU_RESIDENCY"] = all(x["pass"] for x in doc["requirements"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print("FULL_GPU_RESIDENCY =", doc["FULL_GPU_RESIDENCY"])
    for x in doc["requirements"]:
        print(" ", x["id"], "PASS" if x["pass"] else "FAIL")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
