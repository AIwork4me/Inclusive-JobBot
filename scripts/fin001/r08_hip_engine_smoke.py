"""FIN01.2 R08/R09: reproducible HIP engine physical smoke on gfx1100.

Reproduces evidence/FIN001/FIN012/R08_R09_HIP_ENGINE_PHYSICAL_SMOKE.json:
1. verify the official b9892 win-hip prebuilt identity (llama-server sha256
   must equal the MinerU-ROCm pinned aaf567c3...);
2. --list-devices with the ROCm 10.2 user-mode wheel bins on PATH (the
   asset hard-imports amdhip64_7.dll + hipblas.dll but does not bundle the
   HIP runtime; no system HIP SDK is installed on this host);
3. start llama-server with the pinned GGUF + mmproj and the B04 fixed args;
4. one real multimodal inference on an authorized synthetic fixture page;
5. stop the server and verify the process tree is gone.

No system-level changes; PATH stitching is process-local (B-003 pattern).
"""

from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
REPO = pathlib.Path(__file__).resolve().parents[2]
ENG = REPO / ".runtime/upstream/llamacpp-b9892-win-hip/extracted"
MODELS = REPO / ".runtime/mineru/home/models/MinerU2.5-Pro-2605-1.2B-GGUF"
ROCM_BINS = [
    REPO / ".runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_core/bin",
    REPO / ".runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_libraries/bin",
]
PINNED_SHA = "aaf567c3f717614370e013e3e28e0a668c9c77a00b11f65932c273f98f121c68"
CANARY_PDF = REPO / ".runtime/fin001/dev_docs/synthetic/statements/cn_statement_syn_01.pdf"
PORT = 8788


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def main() -> int:
    report: dict = {"steps": []}

    exe = ENG / "llama-server.exe"
    got = sha256(exe)
    ok = got == PINNED_SHA
    report["steps"].append({"step": "engine_identity", "ok": ok,
                            "sha256": got, "pinned": PINNED_SHA})
    print("engine identity:", "MATCH" if ok else "MISMATCH", got[:16])
    if not ok:
        return 1

    env = ";".join([str(ENG), *[str(p) for p in ROCM_BINS]])
    # AUGMENT the inherited environment; a PATH-only env breaks HIP init
    full_env = {**__import__("os").environ,
                "PATH": env + ";" + __import__("os").environ.get("PATH", "")}

    r = subprocess.run([str(exe), "--list-devices"], capture_output=True,
                       text=True, env=full_env, timeout=120)
    det = "RX 7900 XTX" in r.stdout and "ROCm0" in r.stdout
    report["steps"].append({"step": "device_detection", "ok": det,
                            "stdout": r.stdout.strip()[:200]})
    print("device detection:", "PASS" if det else "FAIL", r.stdout.strip()[:80])
    if not det:
        return 2

    args = [str(exe),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", "all", "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    logf = open(REPO / ".runtime/upstream/llamacpp-b9892-win-hip/repro_smoke.log",
                "w", encoding="utf-8")
    proc = subprocess.Popen(args, stdout=logf, stderr=subprocess.STDOUT,
                            env=full_env, cwd=str(ENG))
    print("server windows pid:", proc.pid)

    healthy = False
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 120:
        time.sleep(2)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health",
                                        timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    healthy = True
                    break
        except Exception:
            pass
    report["steps"].append({"step": "server_health", "ok": healthy,
                            "pid": proc.pid})
    if not healthy:
        proc.kill()
        return 3

    import pypdfium2 as pdfium
    img = pdfium.PdfDocument(str(CANARY_PDF))[0].render(scale=2.0).to_pil()
    png = REPO / ".runtime/upstream/llamacpp-b9892-win-hip/repro_canary.png"
    img.save(png)
    b64 = base64.b64encode(png.read_bytes()).decode()
    body = {"model": "mineru-pro", "temperature": 0, "max_tokens": 800,
            "messages": [{"role": "user", "content": [
                {"type": "image_url",
                 "image_url": {"url": "data:image/png;base64," + b64}},
                {"type": "text",
                 "text": "Extract all text from this image in reading order. "
                         "Output plain text only."}]}]}
    t1 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=300).read())
    dt = round(time.perf_counter() - t1, 1)
    text = resp["choices"][0]["message"]["content"]
    infer_ok = ("12,345,678.90" in text and "SYNTHETIC" in text.upper())
    report["steps"].append({"step": "multimodal_inference", "ok": infer_ok,
                            "latency_s": dt,
                            "prompt_tokens": resp.get("usage", {}).get(
                                "prompt_tokens"),
                            "output_chars": len(text)})
    print(f"inference: {'PASS' if infer_ok else 'FAIL'} {dt}s "
          f"prompt={resp.get('usage', {}).get('prompt_tokens')} "
          f"chars={len(text)}")
    print("head:", text[:200].replace("\n", " | "))

    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"Stop-Process -Id {proc.pid} -ErrorAction SilentlyContinue"],
                   capture_output=True, timeout=60)
    time.sleep(3)
    alive = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "if (Get-Process llama-server -ErrorAction SilentlyContinue) {'y'} "
         "else {'n'}"], capture_output=True, text=True, timeout=60
    ).stdout.strip().endswith("y")
    report["steps"].append({"step": "teardown", "ok": not alive})
    print("teardown:", "clean" if not alive else "PROCESS LEAK")

    out = REPO / "evidence/FIN001/FIN012/R08_R09_HIP_ENGINE_REPRO.json"
    out.write_text(json.dumps(
        {"schema_version": 1, "artifact_id": "FIN012_R08_R09_HIP_ENGINE_REPRO",
         "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "steps": report["steps"]}, indent=1) + "\n", encoding="utf-8")
    print("wrote", out.name)
    return 0 if (ok and det and healthy and infer_ok and not alive) else 4


if __name__ == "__main__":
    sys.exit(main())
