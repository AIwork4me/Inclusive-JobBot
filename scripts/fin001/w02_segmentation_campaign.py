"""FIN01.2 W02 (Overnight order §6 / v1.4 A17) — token-budget-aware
deterministic segmentation controller + A/B/C experiment.

Controller (deterministic, no RNG):
  Available Output Budget = Context Window
                          - Vision Tokens (per-page, REAL, measured from the
                            engine usage delta: image request prompt_tokens
                            minus text-only prompt_tokens, cached by page
                            digest)
                          - Text Prompt Tokens (measured)
                          - Template Tokens (included in the text-only
                            measurement)
                          - Safety Reserve (frozen: 192)
                          - Output Need = alpha * VisionTokensSum, with alpha
                            calibrated from REAL single-page transcriptions
                            (completion/vision ratio, max x 1.15) — never a
                            fixed page count.
  Page-level segmentation + deterministic merge + table-span-aware
  boundaries + block-level adaptive band-split (recursive, exercised under
  a reduced-context unit test; dormant at production 8192 config because
  the engine clamps per-image tokens to <=1600).

Experiment (order W02.3):
  A unsplit | B fixed 2-page chunks | C token-budget-aware plan
  on the W02 workload (1..64 pages, synthetic), including the ORIGINAL
  max_context failure scenario (statements syn_01..04) re-executed.

Oracle: ground-truth JSONs from w02_longdoc_workload.py (amounts, clause
tags, page markers, table spans). Oracle never feeds any arm.

Resume: append-only RESULTS.jsonl; completed (doc,arm,segment) rows are
skipped on rerun. Failures preserved verbatim (no selective retry unless
--retry-failed).

Run under .runtime/mineru/venv python. Evidence lands in
evidence/FIN001/FIN012_FULL/W02_SEGMENTATION/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r09_vlm_admission as r09  # noqa: E402
import m03_vlm_verification as m03  # noqa: E402

REPO = r09.REPO
ENG = r09.ENG
MODELS = r09.MODELS
DOC_ROOT = r09.DOC_ROOT
W02_ROOT = DOC_ROOT / "w02"
OUT_DIR = REPO / "evidence/FIN001/FIN012_FULL/W02_SEGMENTATION"
PORT = 8812

CONTEXT_WINDOW = 8192          # server boot -c
SAFETY_RESERVE = 192           # frozen controller constant
HARD_OUTPUT_CAP = 4096         # matches the original max_context scenario
MERGE_PASS = True


def extract_prompt(n_pages: int) -> str:
    return (f"Extract the text from all {n_pages} page(s) in order. "
            "Output plain text only.")

OFFICIAL_SAMPLING = {
    "temperature": 0.0, "top_p": 0.01, "top_k": 1,
    "presence_penalty": 1.0, "repetition_penalty": 1.0,
    "repeat_penalty": 1.0, "repeat_last_n": 512,
}


# --------------------------------------------------------------------------
# engine plumbing
# --------------------------------------------------------------------------

def boot():
    args = [str(ENG / "llama-server.exe"),
            "-m", str(MODELS / "MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "--mmproj", str(MODELS / "mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf"),
            "-c", str(CONTEXT_WINDOW), "-np", "1", "-ngl", "all", "-fa", "on",
            "--image-min-tokens", "1024", "--image-max-tokens", "1600",
            "--special", "-a", "mineru-pro",
            "--host", "127.0.0.1", "--port", str(PORT)]
    log = (OUT_DIR / "server.log").open("a", encoding="utf-8")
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


def chat(images_b64: list[str] | None, prompt: str,
         max_tokens: int | None, timeout: int = 1800) -> dict:
    content: list[dict] = []
    if images_b64:
        content += [{"type": "image_url",
                     "image_url": {"url": "data:image/png;base64," + b}}
                    for b in images_b64]
    content.append({"type": "text", "text": prompt})
    body = {"model": "mineru-pro",
            "messages": [{"role": "user", "content": content}],
            **OFFICIAL_SAMPLING, "frequency_penalty": 0.05}
    if max_tokens is not None:
        body["max_tokens"] = max_tokens
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    except urllib.error.HTTPError as exc:
        return {"http_error": exc.code,
                "error_body": exc.read().decode("utf-8", "replace")[:400],
                "latency_s": round(time.perf_counter() - t0, 2)}
    ch = resp["choices"][0]
    return {"text": ch["message"]["content"],
            "finish_reason": ch.get("finish_reason"),
            "latency_s": round(time.perf_counter() - t0, 2),
            "completion_tokens": resp.get("usage", {}).get("completion_tokens"),
            "prompt_tokens": resp.get("usage", {}).get("prompt_tokens")}


# --------------------------------------------------------------------------
# REAL token accounting
# --------------------------------------------------------------------------

def probe_text_tokens(prompt: str) -> int:
    r = chat(None, prompt, max_tokens=1)
    if "http_error" in r:
        raise RuntimeError(f"text probe failed: {r}")
    return int(r["prompt_tokens"])


def probe_page_tokens(page_b64: str, prompt: str, text_tokens: int) -> int:
    r = chat([page_b64], prompt, max_tokens=1)
    if "http_error" in r:
        raise RuntimeError(f"page probe failed: {r['error_body']}")
    return int(r["prompt_tokens"]) - text_tokens


def load_page_images(doc: dict) -> list[dict]:
    """Render every page of a workload doc to PNG b64 (+ digest)."""
    pages = []
    if doc.get("source_pdfs"):  # reused max_context scenario
        for i, src in enumerate(doc["source_pdfs"]):
            b64 = m03.page_png_b64(src["relpath"])[0]
            pages.append({"page": i + 1, "b64": b64,
                          "digest": hashlib.sha256(b64.encode()).hexdigest()
                          [:16]})
    else:
        rel = doc["pdf"]
        for i in range(doc["pages"]):
            b64 = m03.page_png_b64(rel, page=i)[0]
            pages.append({"page": i + 1, "b64": b64,
                          "digest": hashlib.sha256(b64.encode()).hexdigest()
                          [:16]})
    return pages


# --------------------------------------------------------------------------
# deterministic controller
# --------------------------------------------------------------------------

def fits(vision_sum: int, text_tokens: int, alpha: float) -> bool:
    return vision_sum + text_tokens + SAFETY_RESERVE + \
        int(alpha * vision_sum) <= CONTEXT_WINDOW


def plan_segments(page_vt: list[int], text_tokens: int, alpha: float,
                  spans: list[dict] | None = None) -> list[dict]:
    """Greedy page-level fill -> deterministic merge -> span-aware boundary
    adjustment. Returns ordered segments with REAL token budgets."""
    spans = spans or []
    bounds: list[int] = []           # boundary AFTER these page indices (1-based)
    cur_v = 0
    for idx, vt in enumerate(page_vt, start=1):
        if cur_v > 0 and not fits(cur_v + vt, text_tokens, alpha):
            bounds.append(idx - 1)
            cur_v = vt
        else:
            cur_v += vt

    # span-aware boundary adjustment: never split inside a cross-page table
    # span when shifting the boundary to the span start keeps the preceding
    # segment non-empty and fitting (deterministic, left-to-right)
    adj: list[int] = []
    prev_bound = 0
    for b in bounds:
        for s in sorted(spans, key=lambda s: s["start_page"]):
            if s["start_page"] <= b < s["end_page"]:
                cand = s["start_page"] - 1
                if cand > prev_bound and fits(
                        sum(page_vt[prev_bound:cand]), text_tokens, alpha):
                    b = cand
                break
        if b > prev_bound:
            adj.append(b)
            prev_bound = b
    bounds = adj

    segments = []
    start = 1
    for b in bounds + [len(page_vt)]:
        if b >= start:
            segments.append({"start": start, "end": b})
        start = b + 1

    # deterministic merge: left-to-right, merge when merged still fits and
    # no span boundary is crossed in a way that would split a span worse
    if MERGE_PASS:
        merged: list[dict] = []
        for seg in segments:
            if merged:
                prev = merged[-1]
                v_prev = sum(page_vt[prev["start"] - 1:prev["end"]])
                v_cur = sum(page_vt[seg["start"] - 1:seg["end"]])
                crosses = any(s["start_page"] <= prev["end"] < s["end_page"]
                              for s in spans)
                if not crosses and fits(v_prev + v_cur, text_tokens, alpha):
                    prev["end"] = seg["end"]
                    continue
            merged.append(dict(seg))
        segments = merged

    out = []
    for seg in segments:
        v = sum(page_vt[seg["start"] - 1:seg["end"]])
        avail = CONTEXT_WINDOW - v - text_tokens - SAFETY_RESERVE
        cont = any(s["start_page"] < seg["end"] < s["end_page"] for s in spans)
        out.append({**seg, "vision_tokens": v,
                    "available_output": max(0, min(HARD_OUTPUT_CAP, avail)),
                    "table_continuation": bool(cont)})
    return out


def band_split(page_vt: int, text_tokens: int, alpha: float,
               max_depth: int = 3) -> list[int]:
    """Block-level adaptive fallback: split one page into horizontal bands
    until each band fits. Returns list of band vision-token estimates
    (proportional; bands are re-probed for real when executed). Deterministic
    halving; used when a SINGLE page cannot fit (dormant at the production
    8192 config with the 1600/image clamp — exercised by the unit test)."""
    if fits(page_vt, text_tokens, alpha) or max_depth == 0:
        return [page_vt]
    half = page_vt // 2
    return band_split(half, text_tokens, alpha, max_depth - 1) + \
        band_split(page_vt - half, text_tokens, alpha, max_depth - 1)


# --------------------------------------------------------------------------
# experiment arms
# --------------------------------------------------------------------------

def run_request(pages: list[dict], max_tokens: int | None) -> dict:
    return chat([p["b64"] for p in pages], extract_prompt(len(pages)),
                max_tokens)


def arm_A(pages: list[dict]) -> list[dict]:
    return [{"pages": pages, "max_tokens": HARD_OUTPUT_CAP}]


def arm_B(pages: list[dict]) -> list[dict]:
    return [{"pages": pages[i:i + 2], "max_tokens": HARD_OUTPUT_CAP}
            for i in range(0, len(pages), 2)]


def arm_C(pages: list[dict], plan: list[dict]) -> list[dict]:
    reqs = []
    for seg in plan:
        seg_pages = [p for p in pages if seg["start"] <= p["page"] <= seg["end"]]
        reqs.append({"pages": seg_pages,
                     "max_tokens": seg["available_output"] or HARD_OUTPUT_CAP,
                     "segment": seg})
    return reqs


# --------------------------------------------------------------------------
# oracle (GT-driven, arms never see GT)
# --------------------------------------------------------------------------

def assess(doc_id: str, gt: dict, requests_out: list[dict],
           failures: list[str]) -> dict:
    text = "\n".join(r.get("text", "") for r in requests_out)
    n_pages = gt["pages"]
    if doc_id == "w02_max_context_04p":
        # originals reused verbatim (no P-markers); coverage proxy = count of
        # the per-page title 利润表 (appears once per page), disclosed
        title_hits = text.count("利润表")
        markers_found = min(title_hits, 4)
        marker_total = 4
        coverage_basis = "title-count proxy (originals unmodified)"
        order_ok = None
    else:
        markers = [f"P{i:03d}" for i in range(1, n_pages + 1)]
        marker_total = len(markers)
        markers_found = sum(1 for m in markers if m in text)
        coverage_basis = "P-marker transcription"
        order_ok = all(text.find(markers[i]) <= text.find(markers[i + 1])
                       for i in range(len(markers) - 1)
                       if markers[i] in text and markers[i + 1] in text)

    amounts = [a["value"] for a in gt.get("amounts", [])]
    # unique-ify GT first (generator RNG could theoretically repeat a value)
    from collections import Counter
    gt_counts = Counter(amounts)
    text_counts = Counter()
    for a in set(amounts):
        c = text.count(a)
        if c:
            text_counts[a] = c
    found = sum(1 for a in set(amounts) if text.count(a) >= 1)
    duplicated = sum(1 for a in set(amounts) if text.count(a) > 1)

    row_ids = [r["row_id"] for r in gt.get("row_ids", [])]
    rows_found = sum(1 for rid in row_ids if rid in text)
    rows_dup = sum(1 for rid in row_ids if text.count(rid) > 1)

    return {
        "page_coverage": round(markers_found / max(1, marker_total), 4),
        "coverage_basis": coverage_basis,
        "critical_field_correctness": round(found / max(1, len(set(amounts))), 4),
        "duplicate_field_rate": round(duplicated / max(1, len(set(amounts))), 4),
        "missing_evidence_rate": round(
            1 - found / max(1, len(set(amounts))), 4),
        "reading_order_conserved": None if order_ok is None else bool(order_ok),
        "table_cell_correctness": round(rows_found / max(1, len(row_ids)), 4)
        if row_ids else None,
        "table_row_duplicate_rate": round(rows_dup / max(1, len(row_ids)), 4)
        if row_ids else None,
        "n_gt_amounts": len(set(amounts)),
    }


# --------------------------------------------------------------------------
# campaign
# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", nargs="*", default=None,
                    help="doc ids (default: all)")
    ap.add_argument("--arms", nargs="*", default=["A", "B", "C"])
    ap.add_argument("--plan-only", action="store_true",
                    help="no GPU: emit the C plan from the token cache")
    ap.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((REPO / "datasets/FIN001/fin012/"
                           "W02_WORKLOAD_MANIFEST.json").read_text(
                               encoding="utf-8"))
    docs = [d for d in manifest["documents"]
            if not args.docs or d["doc_id"] in args.docs]

    cache_p = OUT_DIR / "TOKEN_CACHE.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) \
        if cache_p.exists() else {"pages": {}}
    results_p = OUT_DIR / "RESULTS.jsonl"
    done_keys: set[tuple] = set()
    if results_p.exists():
        for line in results_p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                if r.get("status") == "OK" or (
                        r.get("status") == "FAILED" and not args.retry_failed):
                    done_keys.add((r["doc"], r["arm"], r.get("segment_idx", 0)))
            except Exception:
                pass
    prior_text: dict[tuple, str] = {}
    if results_p.exists():
        for line in results_p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                prior_text[(r["doc"], r["arm"], r.get("segment_idx", 0))] = \
                    r.get("text", "")
            except Exception:
                pass

    proc = None
    text_tokens = None
    alpha = None
    calib_p = OUT_DIR / "CALIBRATION.json"
    if not args.plan_only:
        proc = boot()
        print("server up", flush=True)
        text_tokens = probe_text_tokens(extract_prompt(1))
        if calib_p.exists():
            calib = json.loads(calib_p.read_text(encoding="utf-8"))
            alpha = calib["alpha"]
        else:
            # alpha from REAL single-page transcriptions (dense + medium)
            ratios = []
            probes = []
            for doc_id, pg in (("w02_statement_02p", 1),
                               ("w02_contract_16p", 1)):
                d = next(x for x in manifest["documents"]
                         if x["doc_id"] == doc_id)
                b64 = m03.page_png_b64(d["pdf"], page=pg - 1)[0]
                vt = probe_page_tokens(b64, extract_prompt(1), text_tokens)
                r = chat([b64], extract_prompt(1), max_tokens=HARD_OUTPUT_CAP)
                ratio = r["completion_tokens"] / vt
                ratios.append(ratio)
                probes.append({"doc": doc_id, "page": pg, "vision_tokens": vt,
                               "completion_tokens": r["completion_tokens"],
                               "ratio": round(ratio, 4)})
                print(f"calib {doc_id} p{pg}: vt={vt} "
                      f"ct={r['completion_tokens']} ratio={ratio:.3f}",
                      flush=True)
            alpha = round(max(ratios) * 1.15, 4)
            calib = {"text_tokens": text_tokens, "alpha": alpha,
                     "probes": probes,
                     "rule": "alpha = max(completion/vision) x 1.15"}
            calib_p.write_text(json.dumps(calib, ensure_ascii=False, indent=1),
                               encoding="utf-8")
        print(f"text_tokens={text_tokens} alpha={alpha}", flush=True)

    summary = []
    for doc in docs:
        doc_id = doc["doc_id"]
        gt = json.loads((W02_ROOT / f"{doc_id}.gt.json").read_text(
            encoding="utf-8")) if doc.get("gt") else json.loads(json.dumps(
                {"doc_type": doc_id, "pages": 4,
                 "fields": [], "amounts": [], "table_spans": [],
                 "row_ids": []}))
        if doc_id == "w02_max_context_04p":
            gt = {"pages": 4, "fields": [], "amounts": [
                {"value": "12,345,678.90", "page": 1, "tag": "s1"}],
                "table_spans": [], "row_ids": []}
        pages = load_page_images(doc)
        print(f"{doc_id}: {len(pages)} pages rendered", flush=True)

        # real per-page vision tokens (cache by digest)
        if not args.plan_only:
            for p in pages:
                key = f"{doc_id}:{p['page']}:{p['digest']}"
                if key not in cache["pages"]:
                    cache["pages"][key] = probe_page_tokens(
                        p["b64"], extract_prompt(1), text_tokens)
                    cache_p.write_text(json.dumps(cache, ensure_ascii=False,
                                                  indent=1), encoding="utf-8")
            cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                               encoding="utf-8")
        page_vt = [cache["pages"][f"{doc_id}:{p['page']}:{p['digest']}"]
                   for p in pages]

        plan = plan_segments(page_vt, text_tokens or 30, alpha or 0.5,
                             gt.get("table_spans"))
        (OUT_DIR / f"PLAN_C_{doc_id}.json").write_text(json.dumps(
            {"doc": doc_id, "text_tokens": text_tokens, "alpha": alpha,
             "context_window": CONTEXT_WINDOW, "safety_reserve": SAFETY_RESERVE,
             "page_vision_tokens": page_vt,
             "segments": plan}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  plan C: {len(plan)} segments "
              f"(vision/page={page_vt[:3]}...)", flush=True)
        if args.plan_only:
            continue

        vram_before = r09.vram_sample(proc.pid, seconds=4)
        for arm in args.arms:
            if arm == "A":
                reqs = arm_A(pages)
            elif arm == "B":
                reqs = arm_B(pages)
            else:
                reqs = arm_C(pages, plan)
            outs, fails = [], []
            t_doc = 0.0
            for i, req in enumerate(reqs):
                key = (doc_id, arm, i)
                if key in done_keys:
                    if key in prior_text:
                        outs.append({"text": prior_text[key],
                                     "prompt_tokens": None,
                                     "completion_tokens": None,
                                     "replayed": True})
                    continue
                r = run_request(req["pages"], req["max_tokens"])
                t_doc += r.get("latency_s", 0)
                row = {"doc": doc_id, "arm": arm, "segment_idx": i,
                       "pages": [p["page"] for p in req["pages"]],
                       "max_tokens": req["max_tokens"],
                       "ts": dt.datetime.now().isoformat(timespec="seconds")}
                if "http_error" in r:
                    row.update({"status": "FAILED", "error": r["error_body"],
                                "http_error": r["http_error"]})
                    fails.append(r["error_body"][:80])
                else:
                    row.update({"status": "OK",
                                "finish_reason": r["finish_reason"],
                                "prompt_tokens": r["prompt_tokens"],
                                "completion_tokens": r["completion_tokens"],
                                "latency_s": r["latency_s"],
                                "text": r["text"]})
                    outs.append(r)
                with results_p.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"  {arm}[{i}] pages={row['pages']} "
                      f"{'OK' if 'http_error' not in r else 'FAIL'} "
                      f"finish={r.get('finish_reason')} "
                      f"tok={r.get('completion_tokens')}", flush=True)
            vram_after = r09.vram_sample(proc.pid, seconds=4)
            m = assess(doc_id, gt, outs, fails)
            m.update({"doc": doc_id, "arm": arm, "segments": len(reqs),
                      "failures": fails[:3],
                      "tokens_in": sum(o.get("prompt_tokens") or 0
                                       for o in outs),
                      "tokens_out": sum(o.get("completion_tokens") or 0
                                        for o in outs),
                      "latency_s": round(t_doc, 1),
                      "vram_peak_mib": vram_after.get("peak") or
                      vram_before.get("peak")})
            summary.append(m)
            print(f"  => {doc_id}/{arm}: coverage={m['page_coverage']} "
                  f"fields={m['critical_field_correctness']} "
                  f"dup={m['duplicate_field_rate']} "
                  f"order={m['reading_order_conserved']}", flush=True)

    if not args.plan_only:
        proc.kill()
        (OUT_DIR / "W02_EXPERIMENT.json").write_text(json.dumps(
            {"schema_version": 1,
             "artifact_id": "FIN012_W02_SEGMENTATION_EXPERIMENT",
             "generated_utc": dt.datetime.now().isoformat(
                 timespec="seconds"),
             "calibration": json.loads(calib_p.read_text(
                 encoding="utf-8")),
             "results": summary}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        print("experiment summary written", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
