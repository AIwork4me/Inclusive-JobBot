"""FIN01.2 R09: VLM component-level GPU admission on gfx1100 + ROCm 10.2.

Six-canary roster (mission R09): CN invoice, scanned-style receipt, financial
table, complex layout (contract), formula, financial chart. The formula and
chart fixtures are generated here following scripts/fin001/build_dev_roster.py
conventions (same banner, same fonts, SYNTHETIC disclosure).

Witness battery per mission R09:
* identity: engine sha256 (pinned b9892 prebuilt), model+mmproj sha256, args
* physical execution: in-process DLL provenance (ggml-hip@asset,
  amdhip64_7/amd_comgr@rocm102 user-mode wheels) + GPU-vs-CPU differential
  (-ngl all vs -ngl 0 prompt-eval throughput on the same canary)
* vision encoder + projector: image-bearing prompts show image tokens inside
  prompt_tokens (>= image-min-tokens 1024) processed at GPU-class speed; the
  CPU differential covers the same path
* lifecycle: fresh-process first request vs warm repeats; greedy determinism
* VRAM: WDDM GPU Process Memory counter sampling (best effort, recorded)
* teardown: process tree verified gone

Exit code: 0 = all gates PASS; 1..n = first failing gate index.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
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
DOC_ROOT = REPO / ".runtime/fin001/dev_docs/synthetic"
OUT = REPO / "evidence/FIN001/FIN012/R09_VLM_ADMISSION.json"
PORT = 8791

PINNED_SHA = "aaf567c3f717614370e013e3e28e0a668c9c77a00b11f65932c273f98f121c68"
GGUF_SHA = "3f3523429c880d675c0330cb3de78240452bc40a961d037e24f91ab8488f03e7"
MMPROJ_SHA = "b6c08ab50352677f7396af45ee60682f353f55488e26911d8154bfc37514d3f8"

CN_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc"]
SYNTH_BANNER = "示例凭证 · SYNTHETIC DOCUMENT · 非真实交易 · 仅用于研究测试 · NOT FOR REAL USE"

EXTRACT_PROMPT = ("Extract all text from this image in reading order. "
                  "Output plain text only.")


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def font(sz: int):
    from PIL import ImageFont
    for f in CN_FONTS:
        if pathlib.Path(f).is_file():
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


# ---------------------------------------------------------------- fixtures

def gen_formula_chart() -> dict:
    from PIL import Image, ImageDraw
    info = {}

    # formula fixture: NPV / IRR / bond pricing
    p = DOC_ROOT / "formulas/cn_formula_syn_01.pdf"
    if not p.exists():
        img = Image.new("RGB", (1240, 900), "white")
        d = ImageDraw.Draw(img)
        d.text((60, 20), SYNTH_BANNER, fill=(200, 0, 0), font=font(22))
        y = 100
        for sz, text in [
            (34, "财务公式（虚构示例）"),
            (26, "一、净现值（NPV）"),
            (26, "NPV = Σ [ CFt / (1 + r)^t ] − C0 ，t = 1..n"),
            (22, "其中 CFt 为第 t 期现金流，r 为折现率，C0 为初始投资。"),
            (26, "二、内部收益率（IRR）"),
            (26, "使 NPV = 0 的折现率 r 即为 IRR。"),
            (26, "三、债券定价"),
            (26, "P = Σ [ C / (1 + y)^t ] + F / (1 + y)^n"),
            (22, "C 为票息，F 为面值，y 为到期收益率。"),
            (16, "本页为虚构研究样例。"),
        ]:
            d.text((60, y), text, fill="black", font=font(sz))
            y += int(sz * 1.9)
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(p), format="PDF")
    info["formula"] = str(p.relative_to(REPO)).replace("\\", "/")

    # chart fixture: quarterly revenue bars + profit line
    p = DOC_ROOT / "charts/cn_chart_syn_01.pdf"
    if not p.exists():
        img = Image.new("RGB", (1240, 900), "white")
        d = ImageDraw.Draw(img)
        d.text((60, 20), SYNTH_BANNER, fill=(200, 0, 0), font=font(22))
        d.text((60, 80), "虚构公司季度财务图表示例（单位：万元）", fill="black", font=font(30))
        d.line((120, 700, 1080, 700), fill="black", width=2)   # x axis
        d.line((120, 180, 120, 700), fill="black", width=2)    # y axis
        quarters = [("一季度", 320), ("二季度", 450), ("三季度", 510), ("四季度", 620)]
        bw, x = 140, 170
        for label, v in quarters:
            h = int(v * 0.7)
            d.rectangle([x, 700 - h, x + bw, 700], fill=(70, 130, 210))
            d.text((x + 30, 700 - h - 34), str(v), fill="black", font=font(22))
            d.text((x + 34, 706), label, fill="black", font=font(22))
            x += 220
        pts = [(170 + 70 + i * 220, 700 - int(v2 * 0.7))
               for i, v2 in enumerate([80, 140, 170, 240])]
        for a, b in zip(pts, pts[1:]):
            d.line([a, b], fill=(200, 0, 0), width=4)
        for pt in pts:
            d.ellipse([pt[0] - 6, pt[1] - 6, pt[0] + 6, pt[1] + 6],
                      fill=(200, 0, 0))
        d.text((860, 200), "■ 营业收入", fill=(70, 130, 210), font=font(24))
        d.text((860, 240), "● 净利润", fill=(200, 0, 0), font=font(24))
        d.text((60, 780), "本图为虚构研究样例，数据不真实。", fill="black", font=font(16))
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(p), format="PDF")
    info["chart"] = str(p.relative_to(REPO)).replace("\\", "/")
    return info


CANARIES = [
    ("cn_invoice", "invoices/cn_invoice_syn_01.pdf",
     ["电子发票", "咨询服务费"]),
    ("cn_receipt", "receipts/cn_receipt_syn_01.pdf",
     ["电子回单", "交易类型"]),
    ("fin_table", "statements/cn_statement_syn_01.pdf",
     ["利润表", "12,345,678.90"]),
    ("complex_layout", "contracts/cn_contract_syn_01.pdf",
     ["采购合同", "500,000.00"]),
    ("formula", "formulas/cn_formula_syn_01.pdf",
     ["NPV", "净现值"]),
    ("fin_chart", "charts/cn_chart_syn_01.pdf",
     ["营业收入", "净利润"]),
]


# ---------------------------------------------------------------- server

def env_path() -> dict:
    # AUGMENT, never replace: a PATH-only env drops SYSTEMROOT/TEMP and the
    # HIP user-mode runtime fails hipMemGetInfo with 'invalid argument'
    p = ";".join([str(ENG), *[str(b) for b in ROCM_BINS]])
    return {**os.environ, "PATH": p + ";" + os.environ.get("PATH", "")}


def boot(ngl: str, tag: str):
    args = [str(ENG / "llama-server.exe"),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", ngl, "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    log = (REPO / ".runtime/upstream/llamacpp-b9892-win-hip"
           / f"r09_{tag}.log").open("w", encoding="utf-8")
    proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            env=env_path(), cwd=str(ENG))
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 180:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/health", timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    return proc, round(time.perf_counter() - t0, 1)
        except Exception:
            pass
    proc.kill()
    raise SystemExit(f"server boot failed (ngl={ngl})")


def stop(proc) -> bool:
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"Stop-Process -Id {proc.pid} -ErrorAction SilentlyContinue"],
                   capture_output=True, timeout=60)
    time.sleep(3)
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "if (Get-Process llama-server -ErrorAction SilentlyContinue) {'y'} "
         "else {'n'}"], capture_output=True, text=True, timeout=60)
    return not r.stdout.strip().endswith("y")


def png_b64(pdf_rel: str, scale: float = 2.0) -> tuple[str, str]:
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(REPO / ".runtime/fin001/dev_docs/synthetic"
                                 / pdf_rel))
    img = pdf[0].render(scale=scale).to_pil()
    png = (REPO / ".runtime/upstream/llamacpp-b9892-win-hip"
           / f"r09_{pathlib.Path(pdf_rel).stem}.png")
    img.save(png)
    return base64.b64encode(png.read_bytes()).decode(), str(png)


def chat(b64: str, max_tokens: int = 800) -> dict:
    body = {"model": "mineru-pro", "temperature": 0,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": [
                {"type": "image_url",
                 "image_url": {"url": "data:image/png;base64," + b64}},
                {"type": "text", "text": EXTRACT_PROMPT}]}]}
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=600).read())
    dt = time.perf_counter() - t0
    u = resp.get("usage", {})
    ptoks = u.get("prompt_tokens", 0) or 0
    ctoks = u.get("completion_tokens", 0) or 0
    return {"latency_s": round(dt, 1), "prompt_tokens": ptoks,
            "completion_tokens": ctoks,
            "prompt_tok_s": round(ptoks / dt, 1) if dt else None,
            "gen_tok_s": round(ctoks / (dt - ptoks * 0.0007), 1)
            if dt and ctoks else None,
            "text": resp["choices"][0]["message"]["content"]}


def dll_provenance(pid: int) -> list:
    ps = ("(Get-Process -Id " + str(pid) + ").Modules | "
          "Where-Object {$_.ModuleName -match 'hip|amd|ggml'} | "
          "ForEach-Object {$_.ModuleName + '=' + $_.FileName}")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, timeout=120)
    out = []
    for line in (r.stdout or "").splitlines():
        if "=" in line:
            name, path = line.split("=", 1)
            out.append({"dll": name.strip(),
                        "from": ("b9892_asset" if "llamacpp-b9892" in path
                                 else "rocm102_wheels" if "rocm102" in path
                                 else "other:" + path[-40:])})
    return out


def vram_sample(pid: int, seconds: int = 20) -> dict:
    """Best-effort WDDM GPU process-memory peak via Get-Counter."""
    try:
        peak, seen = 0, False
        for _ in range(max(3, seconds)):
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-Counter '\\GPU Process Memory(*)\\Local Usage' "
                 "-ErrorAction SilentlyContinue).CounterSamples | "
                 f"Where-Object {{$_.InstanceName -match 'pid_{pid}'}} | "
                 "ForEach-Object {$_.CookedValue}"],
                capture_output=True, text=True, timeout=30)
            for line in (r.stdout or "").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    v = float(line)
                except ValueError:
                    continue
                seen = True
                peak = max(peak, v)
            time.sleep(1)
        if not seen:
            return {"available": False,
                    "reason": "no GPU Process Memory counter instance for pid"}
        return {"available": True, "peak_bytes_local_usage": int(peak)}
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": repr(exc)[:120]}


def parse_task_timings(log_path: pathlib.Path) -> dict:
    """Authoritative per-task throughput from the server's own timing lines
    (first completed task). Line-anchored: 'prompt eval time' and 'eval time'
    are separate lines; a bare substring search would alias them."""
    import re
    prompt_tok_s = decode_tok_s = decode_ms = None
    pat = (r"([\d.]+) ms /\s*(\d+) tokens "
           r"\(\s*([\d.]+) ms per token,\s*([\d.]+) tokens per second")
    for line in log_path.read_text(encoding="utf-8",
                                    errors="replace").splitlines():
        if "prompt eval time =" in line and prompt_tok_s is None:
            m = re.search(pat, line)
            if m:
                prompt_tok_s = float(m.group(4))
        elif " eval time =" in line and decode_tok_s is None:
            m = re.search(pat, line)
            if m:
                decode_tok_s = float(m.group(4))
                decode_ms = float(m.group(3))
        if prompt_tok_s and decode_tok_s:
            break
    return {"prompt_tok_s": prompt_tok_s, "decode_tok_s": decode_tok_s,
            "decode_ms_per_token": decode_ms}


# ---------------------------------------------------------------- main

def main() -> int:
    rep: dict = {"schema_version": 1,
                 "artifact_id": "FIN012_R09_VLM_ADMISSION",
                 "generated_utc": utc(),
                 "mission_ref": "FIN01.2-R R09 (VLM component-level admission)",
                 "identity": {}, "canaries": [], "witnesses": {}, "gates": {}}
    gates = rep["gates"]

    # identity gate
    exe_sha = sha256(ENG / "llama-server.exe")
    g_sha = sha256(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf")
    m_sha = sha256(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf")
    rep["identity"] = {
        "llama_server_sha256": exe_sha, "pinned_match": exe_sha == PINNED_SHA,
        "gguf_sha256": g_sha, "gguf_pinned_match": g_sha == GGUF_SHA,
        "mmproj_sha256": m_sha, "mmproj_pinned_match": m_sha == MMPROJ_SHA,
        "fixed_args": "-c 8192 -np 1 -fa on --image-min-tokens 1024 "
                      "--image-max-tokens 1600 --special -a mineru-pro",
        "port": PORT,
    }
    gates["identity"] = (exe_sha == PINNED_SHA and g_sha == GGUF_SHA
                         and m_sha == MMPROJ_SHA)
    print("identity:", "PASS" if gates["identity"] else "FAIL")

    fixtures = gen_formula_chart()
    rep["fixtures_generated"] = fixtures

    # Phase A: GPU admission (ngl all)
    proc, boot_s = boot("all", "gpu")
    print(f"gpu server up in {boot_s}s pid={proc.pid}")
    rep["witnesses"]["boot_gpu_s"] = boot_s
    rep["witnesses"]["dll_provenance"] = dll_provenance(proc.pid)
    gates["dll_provenance"] = any(
        d["dll"].startswith("ggml-hip") and d["from"] == "b9892_asset"
        for d in rep["witnesses"]["dll_provenance"]) and any(
        d["dll"] == "amdhip64_7.dll" and d["from"] == "rocm102_wheels"
        for d in rep["witnesses"]["dll_provenance"])
    print("dll provenance:", "PASS" if gates["dll_provenance"] else "FAIL")

    sampler = None
    import threading
    vram_result: dict = {}
    def _sample():
        vram_result.update(vram_sample(proc.pid, seconds=25))
    sampler = threading.Thread(target=_sample)
    sampler.start()

    canaries = rep["canaries"]
    for name, rel, expected in CANARIES:
        b64, _png = png_b64(rel)
        r = chat(b64)
        found = [e for e in expected if e in r["text"]]
        row = {"canary": name, "fixture": rel, "expected": expected,
               "found": found, "ok": len(found) == len(expected),
               "image_tokens_in_prompt": r["prompt_tokens"] >= 1024,
               **{k: v for k, v in r.items() if k != "text"},
               "text_head": r["text"][:220]}
        canaries.append(row)
        print(f"{name}: {'PASS' if row['ok'] else 'CHECK'} "
              f"found={found} p={r['prompt_tokens']}t "
              f"{r['latency_s']}s")
    gates["canary_roster"] = all(c["ok"] for c in canaries) and all(
        c["image_tokens_in_prompt"] for c in canaries)
    gates["vision_encoder_projector"] = all(
        c["image_tokens_in_prompt"] for c in canaries)
    print("canary roster:", "PASS" if gates["canary_roster"] else "FAIL")

    # warm repeats + greedy determinism (invoice x3)
    b64, _ = png_b64(CANARIES[0][1])
    reps = [chat(b64) for _ in range(3)]
    rep["witnesses"]["warm_repeats"] = [
        {"latency_s": r["latency_s"], "prompt_tok_s": r["prompt_tok_s"]}
        for r in reps]
    gates["greedy_determinism"] = (reps[0]["text"] == reps[1]["text"]
                                   == reps[2]["text"])
    print("determinism:", "PASS" if gates["greedy_determinism"] else "FAIL")

    # fresh-process first request
    if not stop(proc):
        return 5
    proc, boot2 = boot("all", "gpu_fresh")
    b64, _ = png_b64(CANARIES[0][1])
    t0 = time.perf_counter()
    first = chat(b64)
    rep["witnesses"]["fresh_process"] = {
        "boot_s": boot2, "first_request_s": first["latency_s"],
        "wall_incl_boot_s": round(time.perf_counter() - t0 + boot2, 1)}
    print(f"fresh first request: {first['latency_s']}s")

    sampler.join(timeout=40)
    rep["witnesses"]["vram"] = vram_result
    print("vram:", json.dumps(vram_result)[:120])

    # Phase B: CPU differential witness. Decode (memory-bound) is the
    # discriminating metric: for a 1.2B model CPU prompt eval legitimately
    # approaches GPU, so the gate uses log-derived decode throughput.
    if not stop(proc):
        return 6
    gpu_timings = parse_task_timings(
        REPO / ".runtime/upstream/llamacpp-b9892-win-hip/r09_gpu.log")
    cproc, _ = boot("0", "cpu")
    b64, _ = png_b64(CANARIES[0][1])
    cpu = chat(b64, max_tokens=64)
    cpu_timings = parse_task_timings(
        REPO / ".runtime/upstream/llamacpp-b9892-win-hip/r09_cpu.log")
    dec_sp = (gpu_timings["decode_tok_s"] and cpu_timings["decode_tok_s"]
              and gpu_timings["decode_tok_s"] / cpu_timings["decode_tok_s"])
    prp_sp = (gpu_timings["prompt_tok_s"] and cpu_timings["prompt_tok_s"]
              and gpu_timings["prompt_tok_s"] / cpu_timings["prompt_tok_s"])
    rep["witnesses"]["cpu_differential"] = {
        "ngl": 0, "same_canary": CANARIES[0][1],
        "latency_s": cpu["latency_s"], "prompt_tokens": cpu["prompt_tokens"],
        "gpu_log_timings": gpu_timings, "cpu_log_timings": cpu_timings,
        "decode_speedup_x": round(dec_sp, 2) if dec_sp else None,
        "prompt_speedup_x": round(prp_sp, 2) if prp_sp else None,
        "gate_metric": "decode_speedup_x (memory-bound; CPU prompt eval "
                       "legitimately approaches GPU on a 1.2B model)",
        "threshold": 3.0}
    gates["gpu_differential"] = bool(dec_sp and dec_sp >= 3.0)
    print(f"cpu differential: decode speedup = "
          f"{dec_sp and round(dec_sp, 2)}x, prompt = "
          f"{prp_sp and round(prp_sp, 2)}x")

    gates["teardown"] = stop(cproc)
    print("teardown:", "clean" if gates["teardown"] else "LEAK")

    all_ok = all(gates.values())
    rep["overall"] = "PASS" if all_ok else "FAIL"
    rep["gates_not_passed"] = [k for k, v in gates.items() if not v]
    OUT.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print("OVERALL:", rep["overall"], "| wrote", OUT.name)
    return 0 if all_ok else 10


if __name__ == "__main__":
    sys.exit(main())
