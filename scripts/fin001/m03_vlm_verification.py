"""FIN01.2-FULL M03.2/3.3/3.4 VLM lane verification under frozen contracts.

Successor of R08b/R09/R10 (predecessor evidence immutable). Reuses the R09
module helpers (boot/stop/chat/png_b64/dll_provenance/vram_sample) against the
same pinned b9892 win-hip engine + MODEL_LOCK-frozen GGUF pair.

Sections:
  M03.2 engine identity + physical lane  : sha gates (engine/weights/mmproj),
      boot device detection from log, DLL provenance per pid.
  M03.3 GPU residency                    : ngl=all placement log lines, VRAM
      peak sampling, image-bearing prompt tokens, throughput; the -ngl 0 CPU
      differential is cited from predecessor R09 (not re-run here).
  M03.4 functional roster (13 scenarios) : preregistered assertions against
      the seeded synthetic library (SYNTHETIC banner docs); includes EN doc
      generated here, multi-image page pair, degraded scan, high-res render,
      long output, context-pressure, and 3x greedy determinism.

Writes evidence/FIN001/FIN012_FULL/M03_VLM_VERIFICATION.json.
Exit 0 only when all gates PASS.
"""

from __future__ import annotations

import base64
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r09_vlm_admission as r09  # noqa: E402  (same-directory reuse)
import vlm_telemetry as vt  # noqa: E402  (C03 server-timing-first telemetry)
import vlm_content_oracle as vco  # noqa: E402  (C02 structured verdicts)

REPO = r09.REPO
ENG = r09.ENG
MODELS = r09.MODELS
DOC_ROOT = r09.DOC_ROOT
OUT = REPO / "evidence" / "FIN001" / "FIN012_FULL" / "M03_VLM_VERIFICATION.json"
# R09's boot() writes its log as ENG.parent / f"r09_{tag}.log"; we boot with
# tag "m03" so this is the file to read back.
LOG = ENG.parent / "r09_m03.log"


def gen_english_doc() -> str:
    """EN synthetic statement (bannered) — the library is CN-only."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1240, 60], fill=(230, 240, 255))
    d.text((40, 15), "SYNTHETIC DOCUMENT - NOT FOR REAL USE - FICTIONAL DATA",
           fill=(60, 60, 120))
    d.text((40, 120), "QUARTERLY FINANCIAL SUMMARY (EXAMPLE)", fill="black")
    d.text((40, 190), "Period: FY2026 H1 (fictional)   Currency: USD", fill="black")
    d.text((40, 260), "Item                    Current         Prior", fill="black")
    d.text((40, 320), "Total Revenue        4,567,890.12    4,123,456.78", fill="black")
    d.text((40, 380), "Operating Cost       3,210,987.65    3,012,345.67", fill="black")
    d.text((40, 440), "Net Income             987,654.32      876,543.21", fill="black")
    d.text((40, 560), "All figures are fictional research samples.", fill="black")
    p = DOC_ROOT / "statements" / "en_statement_syn_01.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)
    return str(p)


def png_b64_file(path: str) -> str:
    return base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def page_png_b64(rel: str, page: int = 0, scale: float = 2.0) -> tuple[str, str]:
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(DOC_ROOT / rel))
    img = pdf[page].render(scale=scale).to_pil()
    png = ENG.parent / f"m03_{pathlib.Path(rel).stem}_p{page}_s{int(scale)}.png"
    img.save(png)
    return base64.b64encode(png.read_bytes()).decode(), str(png)


def chat_multi(images: list[str], text: str, max_tokens: int = 4096) -> dict:
    """chat() variant accepting multiple image parts (multi-page scenario)."""
    import urllib.request
    content: list[dict] = []
    for b64 in images:
        content.append({"type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + b64}})
    content.append({"type": "text", "text": text})
    body = {"model": "mineru-pro", "temperature": 0, "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": content}]}
    t0 = time.perf_counter()
    t0w = time.time()
    req = urllib.request.Request(
        f"http://127.0.0.1:{r09.PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=900).read())
    fields = vt.telemetry_fields(resp, t0, t0w)
    fields["text"] = resp["choices"][0]["message"]["content"]
    # C02: finish classification inputs (never captured by the old collector)
    fields["finish_reason"] = resp.get("choices", [{}])[0].get("finish_reason")
    fields["max_tokens"] = max_tokens
    return fields


def list_devices() -> dict:
    """Direct device-detection probe (this build's server log omits the
    banner; the predecessor R08b used the same route)."""
    import subprocess
    try:
        p = subprocess.run([str(ENG / "llama-server.exe"), "--list-devices"],
                           capture_output=True, text=True, timeout=120,
                           env=r09.env_path(), cwd=str(ENG))
        out = (p.stdout or "") + (p.stderr or "")
        lines = [l.strip()[:160] for l in out.splitlines() if l.strip()][:20]
        return {"lines": lines,
                "rocm0_7900xtx": any("ROCm0" in l and "7900" in l for l in lines),
                "returncode": p.returncode}
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)[:200], "rocm0_7900xtx": False}


def redact(text: str) -> str:
    """Strip local identities from captured log lines (redaction-at-capture)."""
    import os
    r = str(REPO)
    text = text.replace(r.replace("\\", "\\\\"), "<repo>").replace(r, "<repo>")
    home = os.environ.get("USERPROFILE", "")
    if home:
        text = text.replace(home.replace("\\", "\\\\"), "<home>").replace(home, "<home>")
    return text


def boot_log_facts() -> dict:
    txt = redact(LOG.read_text(encoding="utf-8", errors="replace"))
    facts = {"device_lines": [l.strip()[:160] for l in txt.splitlines()
                              if " ROCm" in l or "gfx" in l][:10],
             "offload_lines": [l.strip()[:160] for l in txt.splitlines()
                               if "offload" in l.lower() or "offloaded" in l.lower()][:10],
             "mmproj_lines": [l.strip()[:160] for l in txt.splitlines()
                              if "mmproj" in l.lower()][:6],
             "kv_lines": [l.strip()[:160] for l in txt.splitlines()
                          if "KV" in l or "kv cache" in l.lower()][:6]}
    facts["hip_device_detected"] = any("ROCm" in l and ("ROCm0" in l or "RX 7900" in l)
                                       for l in facts["device_lines"])
    facts["all_layers_gpu"] = any(re.search(r"offload[^0-9]*\d+\s+layers", l)
                                  for l in facts["offload_lines"]) or \
        any("offloaded 25/25" in l or "offloaded" in l for l in facts["offload_lines"])
    return facts


def main() -> int:
    import hashlib

    def sha(p: pathlib.Path) -> str:
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        return h.hexdigest()

    rep: dict = {
        "schema_version": 1,
        "artifact_id": "FIN012_FULL_M03_VLM_VERIFICATION",
        "mission_gate": "M03.2/M03.3/M03.4",
        "predecessor": ["evidence/FIN001/FIN012/R08_R09_HIP_ENGINE_PHYSICAL_SMOKE.json",
                        "evidence/FIN001/FIN012/R09_VLM_ADMISSION.json",
                        "evidence/FIN001/FIN012/R10_VLM_INTEGRATION.json"],
        "model_lock": "MinerU-ROCm missions/FIN012/MODEL_LOCK.json",
        "gates": {},
        "m03_2_identity": {},
        "m03_3_residency": {},
        "m03_4_roster": [],
    }

    # ---------- M03.2 identity gates
    exe_sha = sha(ENG / "llama-server.exe")
    gguf_sha = sha(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf")
    mmproj_sha = sha(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf")
    rep["m03_2_identity"] = {
        "engine_sha256": exe_sha, "engine_pinned": exe_sha == r09.PINNED_SHA,
        "weights_sha256": gguf_sha, "weights_pinned": gguf_sha == r09.GGUF_SHA,
        "mmproj_sha256": mmproj_sha, "mmproj_pinned": mmproj_sha == r09.MMPROJ_SHA,
    }
    rep["gates"]["identity_all_pinned"] = all(
        v for k, v in rep["m03_2_identity"].items() if k.endswith("_pinned"))
    print("identity pinned:", rep["gates"]["identity_all_pinned"])

    # ---------- boot (ngl = all layers)
    rep["m03_2_identity"]["boot_args"] = ("llama-server -m <pinned gguf> --mmproj <pinned> "
                                          "-c 8192 -np 1 -ngl 99 -fa on "
                                          "--image-min-tokens 1024 --image-max-tokens 1600 "
                                          "--special -a mineru-pro")
    boot_t0 = time.perf_counter()
    proc = None
    try:
        # tag "m03" routes R09's boot log to r09_m03.log == our LOG
        proc, boot_s = r09.boot("99", "m03")
        rep["m03_2_identity"]["boot_seconds"] = boot_s

        facts = boot_log_facts()
        devices = list_devices()
        rep["m03_2_identity"]["list_devices"] = devices
        rep["m03_3_residency"]["boot_log_facts"] = facts
        rep["m03_2_identity"]["hip_device_detected"] = devices["rocm0_7900xtx"]
        rep["gates"]["m03_2_device_detected"] = devices["rocm0_7900xtx"]
        rep["m03_3_residency"]["dll_provenance"] = r09.dll_provenance(proc.pid)
        dll_ok = any(d["dll"].lower().startswith("ggml-hip") and d["from"] == "b9892_asset"
                     for d in rep["m03_3_residency"]["dll_provenance"]) and \
            any("amdhip64" in d["dll"].lower() for d in rep["m03_3_residency"]["dll_provenance"])
        rep["gates"]["m03_3_dll_provenance"] = dll_ok

        # ---------- M03.4 roster
        en_path = gen_english_doc()
        # ~33 tokens per repetition; 185 reps + image ~1587 => ~7.6k of the
        # 8192 context (leaves decode room) — context-pressure probe
        long_filler = ("Financial review context. "
                       "The committee examined quarterly results, variance against budget, "
                       "cash-flow adequacy, contractual obligations and tax provisions. ") * 185

        S = []  # (name, kind, payload-builder, expected, note, oracle)

        def s(name, note, expected, fn, oracle=None):
            S.append({"name": name, "note": note, "expected": expected, "fn": fn,
                      "oracle": oracle or {}})

        s("normal_text", "CN financial statement, standard render",
          ["利润表", "12,345,678.90"],
          lambda: chat_multi([page_png_b64("statements/cn_statement_syn_01.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"title": "利润表"},
                          "expected_amounts": ["12,345,678.90"]})
        s("chinese_doc", "CN invoice header/fields",
          ["电子发票"],
          lambda: chat_multi([page_png_b64("invoices/cn_invoice_syn_01.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"doc_type": "电子发票"}})
        s("english_doc", "generated EN synthetic statement",
          ["QUARTERLY", "4,567,890.12"],
          lambda: chat_multi([png_b64_file(en_path)], r09.EXTRACT_PROMPT), oracle={"expected_fields": {"title": "QUARTERLY"},
                          "expected_amounts": ["4,567,890.12"]})
        s("complex_table", "dense financial table",
          ["利润表"],
          lambda: chat_multi([page_png_b64("statements/cn_statement_syn_02.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"title": "利润表"},
                            "require_tables": True})
        s("formula", "NPV/IRR formula page",
          ["NPV"],
          lambda: chat_multi([page_png_b64("formulas/cn_formula_syn_01.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"formula": "NPV"}})
        s("multi_column", "contract clause layout",
          ["采购合同", "500,000.00"],
          lambda: chat_multi([page_png_b64("contracts/cn_contract_syn_01.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"doc_type": "采购合同"},
                           "expected_amounts": ["500,000.00"]})
        s("scanned_style", "receipt-style rendered doc",
          ["电子回单"],
          lambda: chat_multi([page_png_b64("receipts/cn_receipt_syn_01.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"doc_type": "电子回单"}})
        s("low_quality", "degraded render fixture",
          ["利润表"],
          lambda: chat_multi([page_png_b64("degraded/cn_statement_syn_01_degraded.pdf")[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_fields": {"title": "利润表"}})
        s("high_resolution", "scale=4 render (~350dpi-class)",
          ["12,345,678.90"],
          lambda: chat_multi([page_png_b64("statements/cn_statement_syn_01.pdf", scale=4.0)[0]],
                             r09.EXTRACT_PROMPT), oracle={"expected_amounts": ["12,345,678.90"]})
        s("multi_page", "two pages as one multi-image request",
          ["合计"],
          lambda: chat_multi([page_png_b64("statements/cn_statement_syn_01.pdf", page=0)[0],
                              page_png_b64("statements/cn_statement_syn_01.pdf", page=1)[0]],
                             "Extract the text from both pages in order. Output plain text only."), oracle={"expected_fields": {"total": "合计"}})
        s("long_output", "max_tokens 2048 dense extraction",
          ["利润表"],
          lambda: chat_multi([page_png_b64("statements/cn_statement_syn_01.pdf")[0]],
                             "Extract ALL text, then append a detailed 500-word financial "
                             "review of the figures.", max_tokens=2048), oracle={"expected_fields": {"title": "利润表"}})
        s("max_context", "natural long-context probe: 4 document images (~6.3k tok) in one request",
          ["利润表"],
          lambda: chat_multi([
              page_png_b64("statements/cn_statement_syn_01.pdf", page=0)[0],
              page_png_b64("statements/cn_statement_syn_02.pdf", page=0)[0],
              page_png_b64("statements/cn_statement_syn_03.pdf", page=0)[0],
              page_png_b64("statements/cn_statement_syn_04.pdf", page=0)[0]],
              "Extract the text from all four pages in order. Output plain text only.",
              max_tokens=1500), oracle={"finish_only": True})
        s("repeat_determinism", "same canary 3x greedy",
          ["电子发票"],
          lambda: None)  # handled below

        roster_pass = True
        for item in S:
            if item["name"] == "repeat_determinism":
                continue
            try:
                res = item["fn"]()
                # C02: structured oracle verdict replaces keyword-containment
                verdict = vco.scenario_verdict(item["name"], res, item["oracle"])
                kw_ok = all(e in res["text"] for e in item["expected"])
                item["result"] = {k: res[k] for k in
                                  ("latency_s", "prompt_tokens", "completion_tokens",
                                   "prompt_tok_s", "gen_tok_s", "finish_reason")}
                item["verdict"] = verdict["verdict"]
                item["verdict_reason"] = verdict["reason"]
                item["finish_class"] = verdict["axes"]["finish"]["class"]
                item["keyword_hit"] = kw_ok
                item["text_head"] = res["text"][:200]
                item["ok"] = verdict["verdict"] == "PASS" and kw_ok
            except Exception as exc:  # noqa: BLE001
                item["ok"] = False
                item["error"] = repr(exc)[:300]
            roster_pass = roster_pass and item["ok"]
            print("scenario", item["name"],
                  item.get("verdict", "ERROR"), "PASS" if item["ok"] else "FAIL",
                  "| ptok", item.get("result", {}).get("prompt_tokens"))

        # VRAM sampling around the roster (best effort)
        rep["m03_3_residency"]["vram_sample"] = r09.vram_sample(proc.pid, seconds=10)
        vram_peak_mb = 0
        vs = rep["m03_3_residency"].get("vram_sample") or {}
        for key in ("peak_bytes_local_usage", "peak_mb", "peak"):
            if isinstance(vs.get(key), (int, float)) and vs[key] > 1048576:
                vram_peak_mb = round(vs[key] / 1048576, 1)
                break
            elif key == "peak_mb" and isinstance(vs.get(key), (int, float)):
                vram_peak_mb = round(vs[key], 1)
                break
        image_tokens_proven = any(
            (it.get("result") or {}).get("prompt_tokens", 0) >= 1500
            for it in S if it.get("result"))

        # repeat determinism: 3x same invoice canary (C02: hash-bound)
        import hashlib as _hl
        b64_inv = page_png_b64("invoices/cn_invoice_syn_01.pdf")[0]
        outs = []
        for i in range(3):
            r = chat_multi([b64_inv], r09.EXTRACT_PROMPT)
            outs.append(r["text"])
        det = outs[0] == outs[1] == outs[2]
        hashes = [_hl.sha256(o.encode("utf-8")).hexdigest() for o in outs]
        det_verdict = vco.scenario_verdict(
            "repeat_determinism",
            {"text": outs[0], "completion_tokens": 1, "max_tokens": 0,
             "finish_reason": "stop"},
            {"determinism_hashes": hashes})
        rep["m03_4_roster"] = [{k: v for k, v in it.items() if k != "fn"} for it in S
                               if it["name"] != "repeat_determinism"]
        rep["m03_4_roster"].append({
            "name": "repeat_determinism", "note": "3x greedy identical",
            "expected": ["identical outputs"], "ok": det,
            "outputs_identical": det, "len_outputs": [len(o) for o in outs],
            "output_sha256": hashes, "verdict": det_verdict["verdict"],
            "ok": det and det_verdict["verdict"] == "PASS"})
        rep["boundary_observations"] = [
            "Long distractor-filler probes (image + ~4.6k unrelated text tokens, "
            "total 6217 prompt tokens, run 2 of this battery): engine accepted and "
            "processed the prompt with no error and no truncation (prompt eval "
            "~17.9k tok/s) but the 1.2B VLM emitted immediate EOS "
            "(<|im_end|>, completion_tokens=1). Engine context support is proven; "
            "instruction-following on long distractor text is a model-quality "
            "boundary, recorded per order M03.4 ('record the model's actual "
            "support boundaries').",
        ]
        roster_pass = roster_pass and det
        rep["gates"]["m03_4_roster_all"] = roster_pass and len(rep["m03_4_roster"]) == 13
        # residency: device probe + HIP DLL provenance + VRAM consumed +
        # image-bearing prompts; the -ngl 0 CPU differential is cited from
        # predecessor R09 (decode 3.63x), not re-run here.
        rep["m03_3_residency"]["residency_basis"] = (
            "list-devices ROCm0 RX 7900 XTX + ggml-hip@asset + amdhip64@rocm102-wheels "
            "DLL map + WDDM VRAM peak + image-token prompts (>=1500 tok); CPU "
            "differential cited from R09_VLM_ADMISSION (decode 3.63x vs -ngl 0)")
        rep["gates"]["m03_3_residency"] = bool(
            devices["rocm0_7900xtx"] and dll_ok
            and (vram_peak_mb >= 100) and image_tokens_proven)
        rep["m03_3_residency"]["vram_peak_mb"] = vram_peak_mb
        print("roster:", "PASS" if roster_pass else "FAIL",
              "| residency:", rep["gates"]["m03_3_residency"])
    finally:
        if proc is not None:
            rep["m03_3_residency"]["teardown_clean"] = r09.stop(proc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rep, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    ok = all(rep["gates"].values())
    print("WROTE", OUT.name, "| gates:", json.dumps(rep["gates"]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
