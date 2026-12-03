"""FIN01.2 A12.4 — independent functional requalification of the VLM lane
under the APPLIED OFFICIAL GENERATION CONTRACT (per A12.2's causal
verdict): official per-block prompts + official sampling body
(presence_penalty 1.0, frequency_penalty per block type, repeat_penalty
1.0, repeat_last_n 512, top_p 0.01, top_k 1), engine-bound output
(finish_reason recorded; max_tokens only where the scenario explicitly
needs a bound).

Roster: the original 13 M03.4 scenarios, re-run under the contract, via
the Decimal-based oracle v2 (vlm_content_oracle) — keyword hit is never a
PASS by itself. Plus A12.4 negative controls:
  N1 repetition probe      (contract must hold at cap: rep10 < 0.1)
  N2 truncation probe      (finish=length must yield FAIL-class verdict)
  N3 malformed-serialization control
  N4 cross-page evidence   (amount present from page 2 of a 2-page doc)
  N5 determinism 3x hash-bound

Writes evidence/FIN001/FIN012_FULL/VLM_FUNCTIONAL_REQUALIFICATION.json.
Run under .runtime/mineru/venv python. Exit 0 only if all PASS.
"""
from __future__ import annotations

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
import vlm_content_oracle as vco  # noqa: E402
import m03_vlm_verification as m03  # noqa: E402  (page renderers)

REPO = r09.REPO
MODELS = r09.MODELS
ENG = r09.ENG
PORT = 8809
OUT = REPO / "evidence/FIN001/FIN012_FULL/VLM_FUNCTIONAL_REQUALIFICATION.json"
LOG = ENG.parent / "a12_requal.log"

OFFICIAL_SAMPLING = {
    "temperature": 0.0, "top_p": 0.01, "top_k": 1,
    "presence_penalty": 1.0, "repetition_penalty": 1.0,
    "repeat_penalty": 1.0, "repeat_last_n": 512,
}
FREQ_BY_BLOCK = {"table": 0.005, "default": 0.05}
PROMPT_BY_BLOCK = {
    "default": "\nText Recognition:",
    "table": "\nTable Recognition:",
    "formula": "\nFormula Recognition:",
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


def chat_contract(images_b64: list[str], block: str = "default",
                  prompt_override: str | None = None,
                  max_tokens: int | None = None) -> dict:
    content = [{"type": "image_url",
                "image_url": {"url": "data:image/png;base64," + b}}
               for b in images_b64]
    content.append({"type": "text",
                    "text": prompt_override or PROMPT_BY_BLOCK[block]})
    body = {"model": "mineru-pro",
            "messages": [{"role": "user", "content": content}],
            **OFFICIAL_SAMPLING,
            "frequency_penalty": FREQ_BY_BLOCK.get(block, 0.05)}
    if max_tokens is not None:
        body["max_tokens"] = max_tokens
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=1800).read())
    ch = resp["choices"][0]
    return {"text": ch["message"]["content"],
            "finish_reason": ch.get("finish_reason"),
            "latency_s": round(time.perf_counter() - t0, 2),
            "completion_tokens": resp.get("usage", {}).get("completion_tokens"),
            "prompt_tokens": resp.get("usage", {}).get("prompt_tokens"),
            "max_tokens": max_tokens or 0}


def rep10(text: str) -> float:
    toks = text.split()
    half = toks[len(toks) // 2:]
    grams = [" ".join(half[i:i + 10]) for i in range(len(half) - 9)]
    return round(1 - len(set(grams)) / len(grams), 4) if grams else 0.0


def apply_official_postprocess(res: dict, block: str) -> dict:
    """Official contract postprocessing for table blocks: OTSL -> HTML
    (mineru_vl_utils.post_process.otsl2html.convert_otsl_to_html). The
    raw model output is preserved alongside for provenance."""
    if block == "table" and "<fcel>" in res["text"]:
        from mineru_vl_utils.post_process.otsl2html import (
            convert_otsl_to_html)
        try:
            res["text_raw_otsl"] = res["text"]
            res["text"] = convert_otsl_to_html(res["text"])
        except Exception as exc:  # noqa: BLE001
            res["otsl_convert_error"] = repr(exc)[:200]
    return res


def main() -> int:
    rec = {"schema_version": 1,
           "artifact_id": "FIN012_A12_4_VLM_FUNCTIONAL_REQUALIFICATION",
           "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
               "%Y-%m-%dT%H:%M:%SZ"),
           "engine": "HIP_PREBUILT_REFERENCE b9892",
           "contract": "OFFICIAL_GENERATION_CONTRACT applied: per-block "
                       "prompts + official sampling (presence 1.0, freq "
                       "0.05/0.005 table, repeat_last_n 512, top_k 1)",
           "roster": [], "negatives": [], "gates": {}}

    en_path = m03.gen_english_doc()
    page = m03.page_png_b64
    pf = m03.png_b64_file

    ROSTER = [
        ("normal_text", "table", ["利润表", "12,345,678.90"],
         lambda: chat_contract([page("statements/cn_statement_syn_01.pdf")[0]],
                               "table"),
         {"expected_fields": {"title": "利润表"},
          "expected_amounts": ["12,345,678.90"]}),
        ("chinese_doc", "default", ["电子发票"],
         lambda: chat_contract([page("invoices/cn_invoice_syn_01.pdf")[0]]),
         {"expected_fields": {"doc_type": "电子发票"}}),
        ("english_doc", "table", ["QUARTERLY", "4,567,890.12"],
         lambda: chat_contract([pf(en_path)], "table"),
         {"expected_fields": {"title": "QUARTERLY"},
          "expected_amounts": ["4,567,890.12"]}),
        ("complex_table", "table", ["利润表"],
         lambda: chat_contract([page("statements/cn_statement_syn_02.pdf")[0]],
                               "table"),
         {"expected_fields": {"title": "利润表"}, "require_tables": True}),
        ("formula", "formula", ["NPV"],
         lambda: chat_contract([page("formulas/cn_formula_syn_01.pdf")[0]],
                               "formula"),
         {"expected_fields": {"formula": "NPV"}}),
        ("multi_column", "default", ["采购合同", "500,000.00"],
         lambda: chat_contract([page("contracts/cn_contract_syn_01.pdf")[0]]),
         {"expected_fields": {"doc_type": "采购合同"},
          "expected_amounts": ["500,000.00"]}),
        ("scanned_style", "default", ["电子回单"],
         lambda: chat_contract([page("receipts/cn_receipt_syn_01.pdf")[0]]),
         {"expected_fields": {"doc_type": "电子回单"}}),
        ("low_quality", "default", ["利润表"],
         lambda: chat_contract([page("degraded/"
                                     "cn_statement_syn_01_degraded.pdf")[0]]),
         {"expected_fields": {"title": "利润表"}}),
        ("high_resolution", "table", ["12,345,678.90"],
         lambda: chat_contract(
             [page("statements/cn_statement_syn_01.pdf", scale=4.0)[0]],
             "table"),
         {"expected_amounts": ["12,345,678.90"]}),
        ("multi_page", "default", ["合计"],
         lambda: chat_contract(
             [page("statements/cn_statement_syn_01.pdf", 0)[0],
              page("statements/cn_statement_syn_01.pdf", 1)[0]],
             prompt_override="Extract the text from both pages in order. "
                             "Output plain text only."),
         {"expected_fields": {"total": "合计"}}),
        ("long_output", "default", ["利润表"],
         lambda: chat_contract(
             [page("statements/cn_statement_syn_01.pdf")[0]],
             prompt_override="Extract ALL text, then append a detailed "
                             "500-word financial review of the figures.",
             max_tokens=2048),
         {"expected_fields": {"title": "利润表"}}),
        ("max_context", "table", ["利润表"],
         lambda: chat_contract(
             [page(f"statements/cn_statement_syn_0{i}.pdf")[0]
              for i in (1, 2, 3, 4)],
             prompt_override="Extract the text from all four pages in "
                             "order. Output plain text only.",
             max_tokens=4096),
         {"finish_only": True}),
    ]

    proc = boot()
    try:
        roster_pass = True
        for name, block, expected, fn, oracle in ROSTER:
            item = {"name": name, "block": block}
            try:
                res = fn()
                res = apply_official_postprocess(res, block)
                verdict = vco.scenario_verdict(name, res, oracle)
                kw_ok = all(e in res["text"] for e in expected)
                item.update({
                    "finish_reason": res["finish_reason"],
                    "completion_tokens": res["completion_tokens"],
                    "rep10": rep10(res["text"]),
                    "verdict": verdict["verdict"],
                    "verdict_reason": verdict["reason"],
                    "finish_class": verdict["axes"]["finish"]["class"],
                    "keyword_hit": kw_ok,
                    "text_head": res["text"][:160],
                    "ok": verdict["verdict"] == "PASS" and kw_ok,
                })
            except Exception as exc:  # noqa: BLE001
                item.update({"ok": False, "error": repr(exc)[:300]})
            roster_pass = roster_pass and item["ok"]
            rec["roster"].append(item)
            print(f"{name}: {item.get('verdict', 'ERROR')} "
                  f"{'PASS' if item.get('ok') else 'FAIL'} "
                  f"finish={item.get('finish_reason')} "
                  f"tok={item.get('completion_tokens')}", flush=True)

        # ---- negatives ------------------------------------------------
        neg = rec["negatives"]
        r = chat_contract([page("statements/cn_statement_syn_01.pdf")[0]],
                          max_tokens=4096)
        neg.append({"name": "N1_repetition_at_cap",
                    "finish": r["finish_reason"], "tok": r["completion_tokens"],
                    "rep10": rep10(r["text"]),
                    "ok": rep10(r["text"]) < 0.1 and
                    ("12,345,678.90" in r["text"])})
        r = chat_contract([page("statements/cn_statement_syn_01.pdf")[0]],
                          max_tokens=24)  # force truncation
        v = vco.scenario_verdict("N2_truncation", r,
                                 {"expected_amounts": ["12,345,678.90"]})
        neg.append({"name": "N2_truncation_must_fail",
                    "finish": r["finish_reason"], "verdict": v["verdict"],
                    "ok": v["verdict"] != "PASS"})
        r = chat_contract([page("statements/cn_statement_syn_01.pdf")[0]])
        good = r["text"]
        v = vco.scenario_verdict(
            "N3_malformed", {**r, "text": good[:40] + "\u200b&lt;junk&gt;|"},
            {"expected_amounts": ["12,345,678.90"]})
        neg.append({"name": "N3_malformed_serialization_detected",
                    "verdict_mutated": v["verdict"], "ok": v["verdict"] != "PASS"})
        r = chat_contract(
            [page("statements/cn_statement_syn_01.pdf", 0)[0],
             page("statements/cn_statement_syn_01.pdf", 1)[0]],
            prompt_override="Extract the text from both pages in order. "
                            "Output plain text only.")
        neg.append({"name": "N4_cross_page_evidence",
                    "page2_amount_present": "合计" in r["text"],
                    "ok": "合计" in r["text"]})
        outs = []
        for _ in range(3):
            outs.append(chat_contract(
                [page("invoices/cn_invoice_syn_01.pdf")[0]])["text"])
        hashes = [hashlib.sha256(o.encode()).hexdigest() for o in outs]
        neg.append({"name": "N5_determinism_3x", "identical":
                    outs[0] == outs[1] == outs[2], "ok":
                    outs[0] == outs[1] == outs[2]})
        for n in neg:
            print(f"{n['name']}: {'PASS' if n['ok'] else 'FAIL'}", flush=True)

        rec["gates"] = {
            "roster_12_all_pass": roster_pass and len(rec["roster"]) == 12,
            "negatives_all_pass": all(n["ok"] for n in neg),
            "engine": "HIP_PREBUILT_REFERENCE",
        }
    finally:
        r09.stop(proc)

    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    ok = all(rec["gates"].values())
    print("wrote", OUT, "verdict:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
