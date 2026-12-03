"""FIN01.2 A12.2 — controlled single-variable causal experiments for the
VLM generation failures F1-F4, against the FROZEN OFFICIAL_GENERATION_CONTRACT.

Variants (each differs from V0 by exactly one axis unless labeled ablation):
  V0 baseline        : temperature=0, max_tokens=4096, EXTRACT_PROMPT
                       (the configuration that exposed F1 in C02 phase 2)
  V1 +sampling       : V0 + official sampling body (presence_penalty=1.0,
                       frequency_penalty=0.05, repeat_penalty=1.0,
                       repeat_last_n=512, top_p=0.01, top_k=1)
  V2 +prompt         : V0 + official per-block prompt ("\\nText Recognition:")
  V3 V1+V2           : ablation of the interaction
  V4 -max_tokens     : V0 without max_tokens (engine-bound, official policy)

Scenarios (synthetic library, fixed pages):
  S1 statement  (F1 class: table-heavy financial page)
  S2 contract   (long text page)
  S3 invoice    (short page)
  S4 formula    (F3 probe: special/LaTeX tokens)
  S5 multipage  (2 images in one request, F4 context-pressure probe)

Metrics per run: finish_reason, token counts, timings, repetition metrics
(longest repeated suffix cycle; share of repeated 10-grams in the 2nd half).
F1 evidence = degenerate repetition at/near cap; closure = V1 (or V3)
eliminating repetition WITHOUT truncating content (finish stop, amounts
present via simple string probes).
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r09_vlm_admission as r09  # noqa: E402

REPO = r09.REPO
MODELS = r09.MODELS
ENG = r09.ENG
PORT = 8808
OUT = REPO / "evidence/FIN001/FIN012_FULL/VLM_GENERATION_CAUSAL_STUDY.json"
LOG = ENG.parent / "a12_causal.log"

EXTRACT_PROMPT = ("Extract all text from this image in reading order. "
                  "Output plain text only.")
OFFICIAL_TEXT_PROMPT = "\nText Recognition:"

VARIANTS = {
    "V0_baseline": {"temperature": 0, "max_tokens": 4096,
                    "prompt": EXTRACT_PROMPT},
    "V1_official_sampling": {
        "temperature": 0, "max_tokens": 4096, "prompt": EXTRACT_PROMPT,
        "top_p": 0.01, "top_k": 1, "presence_penalty": 1.0,
        "frequency_penalty": 0.05, "repeat_penalty": 1.0,
        "repeat_last_n": 512},
    "V2_official_prompt": {"temperature": 0, "max_tokens": 4096,
                           "prompt": OFFICIAL_TEXT_PROMPT},
    "V3_sampling_and_prompt": {
        "temperature": 0, "max_tokens": 4096, "prompt": OFFICIAL_TEXT_PROMPT,
        "top_p": 0.01, "top_k": 1, "presence_penalty": 1.0,
        "frequency_penalty": 0.05, "repeat_penalty": 1.0,
        "repeat_last_n": 512},
    "V4_no_max_tokens": {"temperature": 0, "prompt": EXTRACT_PROMPT},
}

SCENARIOS = {
    "S1_statement": ["statements/cn_statement_syn_01.pdf"],
    "S2_contract": ["contracts/cn_contract_syn_01.pdf"],
    "S3_invoice": ["invoices/cn_invoice_syn_01.pdf"],
    "S4_formula": ["formulas/cn_formula_syn_01.pdf"],
    "S5_multipage": ["statements/cn_statement_syn_01.pdf",
                     "contracts/cn_contract_syn_01.pdf"],
}

AMOUNT_PROBES = {
    "S1_statement": ["12,345,678.90", "利润表"],
    "S3_invoice": ["SYN-2026-000001"],
}


def boot():
    args = [str(ENG / "llama-server.exe"),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", "8192", "-np", "1", "-ngl", "all", "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    log = LOG.open("w", encoding="utf-8")
    proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            env=r09.env_path(), cwd=str(ENG))
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 240:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/health", timeout=5) as h:
                if json.loads(h.read()).get("status") == "ok":
                    return proc
        except Exception:
            pass
    proc.kill()
    raise SystemExit("boot failed")


def request(images_b64: list[str], variant: dict) -> dict:
    content = [{"type": "image_url",
                "image_url": {"url": "data:image/png;base64," + b}}
               for b in images_b64]
    content.append({"type": "text", "text": variant["prompt"]})
    body = {"model": "mineru-pro", "temperature": variant["temperature"],
            "messages": [{"role": "user", "content": content}]}
    for k in ("max_tokens", "top_p", "top_k", "presence_penalty",
              "frequency_penalty", "repeat_penalty", "repeat_last_n"):
        if k in variant:
            body[k] = variant[k]
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=1800).read())
    ch = resp["choices"][0]
    return {"text": ch["message"]["content"],
            "finish_reason": ch.get("finish_reason"),
            "wall_s": round(time.perf_counter() - t0, 1),
            "completion_tokens": resp.get("usage", {}).get(
                "completion_tokens"),
            "prompt_tokens": resp.get("usage", {}).get("prompt_tokens"),
            "timings": resp.get("timings")}


def repetition_metrics(text: str) -> dict:
    toks = text.split()
    n = len(toks)
    # longest repeated suffix cycle: k such that last k tokens == previous k
    k = 0
    for cand in range(1, min(400, n // 2) + 1):
        if n >= 2 * cand and toks[n - cand:] == toks[n - 2 * cand:n - cand]:
            k = cand
    # repeated 10-gram share in the second half
    half = toks[n // 2:]
    grams = [" ".join(half[i:i + 10]) for i in range(len(half) - 9)]
    uniq = len(set(grams))
    rep10 = round(1 - uniq / len(grams), 4) if grams else 0.0
    return {"n_tokens_split": n, "suffix_cycle": k, "rep10_second_half": rep10}


def main() -> int:
    rec = {"schema_version": 1,
           "artifact_id": "FIN012_VLM_GENERATION_CAUSAL_STUDY",
           "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
               "%Y-%m-%dT%H:%M:%SZ"),
           "engine": "HIP_PREBUILT_REFERENCE b9892 (production lane)",
           "design": "single-variable variants vs V0; S1-S5 fixed synthetic "
                     "pages; temp 0 everywhere; one server boot (frozen "
                     "M03 args)",
           "matrix": {}}
    pages = {}
    for scen, rels in SCENARIOS.items():
        pages[scen] = [r09.png_b64(rel, scale=2.0)[0] for rel in rels]

    proc = boot()
    try:
        for scen in SCENARIOS:
            rec["matrix"][scen] = {}
            for vname, variant in VARIANTS.items():
                t0 = time.perf_counter()
                try:
                    r = request(pages[scen], variant)
                    m = repetition_metrics(r.pop("text") if False else r["text"])
                    probes = AMOUNT_PROBES.get(scen)
                    r["amount_probes"] = (
                        {p: (p in r["text"]) for p in probes} if probes
                        else None)
                    r["metrics"] = m
                    r["variant_s"] = round(time.perf_counter() - t0, 1)
                except Exception as e:  # noqa: BLE001
                    r = {"error": str(e)[:200]}
                rec["matrix"][scen][vname] = r
                print(f"{scen} {vname}: finish={r.get('finish_reason')} "
                      f"tok={r.get('completion_tokens')} "
                      f"cycle={r.get('metrics', {}).get('suffix_cycle')} "
                      f"rep10={r.get('metrics', {}).get('rep10_second_half')}",
                      flush=True)
    finally:
        r09.stop(proc)

    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
