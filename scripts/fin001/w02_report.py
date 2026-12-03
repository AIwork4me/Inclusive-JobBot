"""FIN01.2 W02 report generator — assembles the segmentation deliverable
from attempt-2 (A/B arms + batched-C) and attempt-3 (per-page protocols)
ledgers + calibration + the single-page-per-turn finding.

Output: evidence/FIN001/FIN012_FULL/W02_SEGMENTATION/W02_REPORT.md
        evidence/FIN001/FIN012_FULL/W02_SEGMENTATION/W02_SEGMENTATION_RESULT.json
Run under any python (no deps beyond stdlib).
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
D = REPO / "evidence/FIN001/FIN012_FULL/W02_SEGMENTATION"
A3 = D / "attempt3"


def load_attempts() -> dict:
    """attempt2 summaries come from W02_EXPERIMENT.json (the ledger holds
    per-segment rows); attempt3 rows from its ledger (they ARE summaries,
    appended per doc/arm, last row wins)."""
    out: dict = {"attempt2": {}, "attempt3": {}}
    exp = D / "W02_EXPERIMENT.json"
    if exp.exists():
        for r in json.loads(exp.read_text(encoding="utf-8")).get("results",
                                                                 []):
            out["attempt2"][(r["doc"], r["arm"])] = [r]
    p3 = A3 / "RESULTS_ATTEMPT3.jsonl"
    if p3.exists():
        for line in p3.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            out["attempt3"].setdefault((r["doc"], r["arm"]), []).append(r)
    return out


def summarize(rows: list[dict]) -> dict:
    # rows: per (doc, arm) summary objects (campaign writes one per doc/arm)
    return rows[-1] if rows else {}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    att = load_attempts()
    calib = json.loads((D / "CALIBRATION.json").read_text(
        encoding="utf-8")) if (D / "CALIBRATION.json").exists() else {}
    probe = json.loads((A3 / "PROBE_CONTINUATION_TURN.json").read_text(
        encoding="utf-8")) if (A3 / "PROBE_CONTINUATION_TURN.json").exists() \
        else {}

    man = {}
    manp = REPO / "datasets/FIN001/fin012/W02_WORKLOAD_MANIFEST.json"
    if manp.exists():
        for d in json.loads(manp.read_text(encoding="utf-8"))["documents"]:
            man[d["doc_id"]] = d["pages"]
    docs = sorted({d for (d, _) in att.get("attempt2", {})} |
                  {d for (d, _) in att.get("attempt3", {})})
    md = ["# W02 — Deterministic Token-budget Segmentation (v1.4 A17)",
          "",
          "Overnight mission 2026-12-03/04. Synthetic workload only (order "
          "W02.2). Engine: prebuilt b9892 win-hip, MODEL_LOCK model, frozen "
          "generation contract, ctx 8192.",
          "",
          f"Calibration: text_tokens={calib.get('text_tokens')}, "
          f"alpha={calib.get('alpha')} "
          f"({calib.get('rule', '')}).",
          "",
          "**Material finding** — the contract model transcribes ONE page "
          "per turn (`<|txt_contd_src|>` then EOS): multi-image requests "
          "return only image 1. Arms A/B measure that boundary as-is; the "
          "controller therefore executes per-page turns inside budgeted "
          "segments (attempt 3, protocols C2 continuation / C3 "
          "independent). See FINDING_SINGLE_PAGE_PER_TURN.md.",
          ""]
    if probe:
        md += [f"Continuation-turn probe: **{probe.get('verdict')}** "
               f"(P002 via continuation: "
               f"{probe['c2_continuation']['P002']}; via independent: "
               f"{probe['c3_independent']['P002']})", ""]

    hdr = ("| doc | pages | A cov | A fields | B cov | B fields | "
           "C-batched cov | C2 per-page-cont | C3 per-page-ind |")
    md += [hdr, "|---|---|---|---|---|---|---|---|---|"]
    result_rows = []
    for doc in docs:
        npages = None
        def g(arm, tag, key):
            rows = att.get(tag, {}).get((doc, arm))
            s = summarize(rows) if rows else {}
            return s.get(key), s

        a_cov, a_s = g("A", "attempt2", "page_coverage")
        b_cov, b_s = g("B", "attempt2", "page_coverage")
        c_cov, c_s = g("C", "attempt2", "page_coverage")
        c2_cov, c2_s = g("C2", "attempt3", "page_coverage")
        c3_cov, c3_s = g("C3", "attempt3", "page_coverage")
        npages = (a_s or b_s or c_s or {}).get("doc_pages") or \
            (a_s or {}).get("n_pages")
        # pages from any row's plan; fall back to manifest later
        result_rows.append({
            "doc": doc, "A": a_s, "B": b_s, "C_batched": c_s,
            "C2_per_page_continuation": c2_s, "C3_per_page_independent": c3_s})
        def f(x):
            return "—" if x is None else f"{x:.3f}"
        md.append(f"| {doc} | {man.get(doc, '?')} | {f(a_cov)} | "
                  f"{f((a_s or {}).get('critical_field_correctness'))} "
                  f"| {f(b_cov)} | "
                  f"{f((b_s or {}).get('critical_field_correctness'))} "
                  f"| {f(c_cov)} | {f(c2_cov)} | {f(c3_cov)} |")

    md += ["",
           "Coverage basis: P-marker transcription (page markers embedded in "
           "the synthetic pages); the reused max_context scenario uses a "
           "disclosed title-count proxy (originals unmodified).",
           "",
           "A/B arms are the honest measured cost of unsplit and naive "
           "fixed-chunk strategies under a single-page-per-turn model: "
           "roughly first-page-only coverage, plus arm A hard-failing at "
           "64 pages (HTTP context rejection) and degenerating at 4 dense "
           "pages (finish=length / early-EOS classes).",
           "",
           "Controller guarantees (unit-tested): determinism, exact page "
           "coverage (no overlap/no gap), reading-order conservation, "
           "span-aware boundaries (cross-page tables kept whole when they "
           "fit; continuation records otherwise — structural stitching "
           "only, NO amount inference), duplicate detection, per-segment "
           "resume ledger."]

    (D / "W02_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    (D / "W02_SEGMENTATION_RESULT.json").write_text(json.dumps({
        "schema_version": 1,
        "artifact_id": "FIN012_W02_SEGMENTATION_RESULT",
        "calibration": calib, "probe": probe, "rows": result_rows},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print("report + result written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
