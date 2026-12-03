"""FIN01.2 W02 attempt 3 — per-page protocols for a single-page-per-turn
model (follows FINDING_SINGLE_PAGE_PER_TURN.md).

Protocols compared on the full W02 workload:
  C2  continuation-turns — pages of a segment issued as consecutive turns
      of ONE conversation (shared history; budget-capped segment), texts
      stitched deterministically
  C3  independent-pages   — one request per page, deterministic stitch
      outside the engine (O(n) prefill, no cross-page context)

Probe first (order: no blind full runs): continuation 2-turn conversation
must transcribe page 2 (P002 present); control = independent requests.

Arms A/B (unsplit / fixed chunks) stand from attempt 2: they are measured
real behaviors (first-page-only coverage).

Run under .runtime/mineru/venv python.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r09_vlm_admission as r09  # noqa: E402
import m03_vlm_verification as m03  # noqa: E402
import w02_segmentation_campaign as camp  # noqa: E402
from w02_segmentation_campaign import (  # noqa: E402
    CONTEXT_WINDOW, SAFETY_RESERVE, HARD_OUTPUT_CAP, assess,
    load_page_images, plan_segments, OUT_DIR)

PORT = 8813
camp.PORT = PORT          # boot/probes honour the patched port
MANIFEST_P = (r09.REPO / "datasets/FIN001/fin012/"
              "W02_WORKLOAD_MANIFEST.json")
W02_ROOT = r09.DOC_ROOT / "w02"
OUT3 = OUT_DIR / "attempt3"
RESULTS3 = OUT3 / "RESULTS_ATTEMPT3.jsonl"

FIRST_PROMPT = "Extract the text from this page. Output plain text only."
NEXT_PROMPT = ("Continue with the next page. Extract its text. "
               "Output plain text only.")

OFFICIAL_SAMPLING = {
    "temperature": 0.0, "top_p": 0.01, "top_k": 1,
    "presence_penalty": 1.0, "repetition_penalty": 1.0,
    "repeat_penalty": 1.0, "repeat_last_n": 512,
}


def chat_raw(messages: list[dict], max_tokens: int | None,
             port: int = PORT, timeout: int = 1800) -> dict:
    body = {"model": "mineru-pro", "messages": messages,
            **OFFICIAL_SAMPLING, "frequency_penalty": 0.05}
    if max_tokens is not None:
        body["max_tokens"] = max_tokens
    import urllib.request
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)[:300],
                "latency_s": round(time.perf_counter() - t0, 2)}
    ch = resp["choices"][0]
    return {"text": ch["message"]["content"],
            "finish_reason": ch.get("finish_reason"),
            "latency_s": round(time.perf_counter() - t0, 2),
            "completion_tokens": resp.get("usage", {}).get("completion_tokens"),
            "prompt_tokens": resp.get("usage", {}).get("prompt_tokens")}


def img_content(b64: str, prompt: str) -> list[dict]:
    return [{"type": "image_url",
             "image_url": {"url": "data:image/png;base64," + b64}},
            {"type": "text", "text": prompt}]


def per_turn_budget() -> int:
    """Per-page output budget: sized for ONE page, not the segment
    (attempt-3 defect fix: span segments can have tiny aggregate
    available_output; per-page turns must never inherit it)."""
    return min(HARD_OUTPUT_CAP,
               CONTEXT_WINDOW - 1600 - 40 - SAFETY_RESERVE)


def run_c2_segment(pages: list[dict], max_tokens: int) -> tuple[list, list]:
    """Continuation-turn conversation over the segment's pages."""
    max_tokens = max(512, min(per_turn_budget(), max_tokens))
    messages: list[dict] = []
    texts, metas = [], []
    for i, p in enumerate(pages):
        messages.append({"role": "user",
                         "content": img_content(p["b64"], FIRST_PROMPT
                                                if i == 0 else NEXT_PROMPT)})
        r = chat_raw(messages, max_tokens)
        if "error" in r:
            metas.append({"page": p["page"], "error": r["error"]})
            break
        texts.append(r["text"])
        metas.append({"page": p["page"], "finish": r["finish_reason"],
                      "ct": r["completion_tokens"],
                      "pt": r["prompt_tokens"], "lat": r["latency_s"]})
        messages.append({"role": "assistant", "content": r["text"]})
    return texts, metas


def run_c3_pages(pages: list[dict], max_tokens: int) -> tuple[list, list]:
    max_tokens = per_turn_budget()
    texts, metas = [], []
    for p in pages:
        r = chat_raw([{"role": "user",
                       "content": img_content(p["b64"], FIRST_PROMPT)}],
                     max_tokens)
        if "error" in r:
            metas.append({"page": p["page"], "error": r["error"]})
            continue
        texts.append(r["text"])
        metas.append({"page": p["page"], "finish": r["finish_reason"],
                      "ct": r["completion_tokens"],
                      "pt": r["prompt_tokens"], "lat": r["latency_s"]})
    return texts, metas


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", nargs="*", default=None)
    args = ap.parse_args()
    OUT3.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_P.read_text(encoding="utf-8"))
    proc = camp.boot()
    print("server up", flush=True)

    # ---------------- probe: continuation vs independent on 2-page doc ----
    text_tokens = camp.probe_text_tokens(FIRST_PROMPT)
    probe_doc = next(d for d in manifest["documents"]
                     if d["doc_id"] == "w02_statement_02p")
    pages = load_page_images(probe_doc)
    c2_texts, c2_meta = run_c2_segment(pages, HARD_OUTPUT_CAP)
    c3_texts, c3_meta = run_c3_pages(pages, HARD_OUTPUT_CAP)
    probe = {
        "doc": "w02_statement_02p",
        "c2_continuation": {
            "P001": any("P001" in t for t in c2_texts),
            "P002": any("P002" in t for t in c2_texts),
            "chars_per_turn": [len(t) for t in c2_texts],
            "meta": c2_meta},
        "c3_independent": {
            "P001": any("P001" in t for t in c3_texts),
            "P002": any("P002" in t for t in c3_texts),
            "chars_per_page": [len(t) for t in c3_texts],
            "meta": c3_meta},
        "verdict": "CONTINUATION_TRANSCRIBES_PAGE2" if any(
            "P002" in t for t in c2_texts) else "CONTINUATION_FAILS_USE_C3",
    }
    (OUT3 / "PROBE_CONTINUATION_TURN.json").write_text(json.dumps(
        probe, ensure_ascii=False, indent=1), encoding="utf-8")
    print("probe:", probe["verdict"], flush=True)

    # ---------------- full run: both protocols on all docs ----------------
    calib = json.loads((OUT_DIR / "CALIBRATION.json").read_text(
        encoding="utf-8"))
    alpha = calib["alpha"]
    for doc in manifest["documents"]:
        doc_id = doc["doc_id"]
        if args.docs and doc_id not in args.docs:
            continue
        pages = load_page_images(doc)
        page_vt = []
        for p in pages:
            page_vt.append(camp.probe_page_tokens(
                p["b64"], FIRST_PROMPT, text_tokens))
        plan = plan_segments(page_vt, text_tokens, alpha,
                             None)  # spans re-derived below where GT exists
        try:
            gt = json.loads((W02_ROOT / f"{doc_id}.gt.json").read_text(
                encoding="utf-8"))
            spans = gt.get("table_spans")
        except FileNotFoundError:
            gt = {"pages": doc["pages"], "amounts": [
                {"value": "12,345,678.90", "page": 1}], "row_ids": []}
            spans = None
        plan = plan_segments(page_vt, text_tokens, alpha, spans)
        (OUT3 / f"PLAN_{doc_id}.json").write_text(json.dumps(
            plan, ensure_ascii=False, indent=1), encoding="utf-8")

        for arm, runner in (("C2", run_c2_segment), ("C3", run_c3_pages)):
            texts, metas, t0 = [], [], time.perf_counter()
            for seg in plan:
                seg_pages = [p for p in pages
                             if seg["start"] <= p["page"] <= seg["end"]]
                st, sm = runner(seg_pages, seg["available_output"]
                                or HARD_OUTPUT_CAP)
                texts += st
                metas += sm
            m = assess(doc_id, gt, [{"text": t} for t in texts], [])
            m.update({"doc": doc_id, "arm": arm, "segments": len(plan),
                      "latency_s": round(time.perf_counter() - t0, 1),
                      "tokens_out": sum(x.get("ct") or 0 for x in metas),
                      "turn_meta": metas[:6]})
            with RESULTS3.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(m, ensure_ascii=False) + "\n")
            print(f"{doc_id}/{arm}: coverage={m['page_coverage']} "
                  f"fields={m['critical_field_correctness']} "
                  f"dup={m['duplicate_field_rate']} "
                  f"order={m['reading_order_conserved']}", flush=True)

    proc.kill()
    print("attempt 3 complete", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
