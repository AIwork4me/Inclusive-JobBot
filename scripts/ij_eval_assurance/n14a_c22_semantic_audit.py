"""IJEVAL 14A-PRIORITY sections 2+3 — reproduction & field-contract audit.

Section 2: reproduce at the CURRENT source that oracle_c's reference
INCORRECT can arise from interpreter parse_class != OK WITHOUT a
semantic comparison (the "690 reference-INCORRECT" caveat from
reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md).

Section 3: reproduce or refute the report's claim that omission of
construction.wrapper caused semantic failure on C22. Source reading
says construction.wrapper is builder metadata excluded from ground
truth (oracle_c unverified_fields) and the C22 semantic comparison
checks ONLY is_error + code. This script demonstrates both directions
with live evaluations against the real oracle, using the REAL pinned
dataset snapshot (no hidden-answer repair: every probe response is
model-shaped text whose semantic content is stated IN the response).

Historical formal verdicts are preserved; nothing here mutates them.
Outputs: evidence/IJEVAL/N14A_DIAGNOSTIC/{ref_incorrect_paths.json,
c22_field_contract_audit.json}. Diagnostic only — never eligible for
formal benchmark publication.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

from eval_assurance.reference.oracle_c import (       # noqa: E402
    evaluate_response, ResponseVerdict)

OUT = ROOT / "evidence" / "IJEVAL" / "N14A_DIAGNOSTIC"
PINNED = ROOT / "evidence" / "IJEVAL" / "EA03_N03" / "pinned_full"


def _dev_cases(prim: str) -> list[dict]:
    """First two development cases of a primitive from the pinned
    snapshot (the qualified dataset identity — no IJNANO import)."""
    cases = [json.loads(l) for l in
             (PINNED / "n03_cases.public.jsonl").read_text(
                 encoding="utf-8").splitlines() if l.strip()]
    return [c for c in cases
            if c.get("primitive") == prim
            and c.get("split") == "development"][:2]


def _expectation(cid: str) -> dict:
    for l in (PINNED / "n03_dev_expectations.jsonl").read_text(
            encoding="utf-8").splitlines():
        if not l.strip():
            continue
        row = json.loads(l)
        if row["case_id"] == cid:
            return row
    raise KeyError(cid)


def _write(p: pathlib.Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False),
                 encoding="utf-8")


def main() -> int:
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # ---- section 2: reference INCORRECT without semantic comparison ---
    c22 = _dev_cases("C22")[0]
    c17 = _dev_cases("C17")[0]
    exp22 = _expectation(c22["case_id"])
    exp17 = _expectation(c17["case_id"])
    probes = []
    # prose answer for C22: semantically complete content in prose form
    r = evaluate_response(c22, exp22,
                          "- Error: Yes\n- Catalog code: E_TIMEOUT")
    probes.append({
        "probe": "C22 prose answer (content correct in prose)",
        "response": "- Error: Yes\n- Catalog code: E_TIMEOUT",
        "verdict": r.verdict.value, "reasons": list(r.reasons),
        "semantic_comparison_ran": bool(r.reasons and any(
            x.startswith(("is_error", "code")) for x in r.reasons)),
        "note": "verdict INCORRECT with parse-class reasons = structural "
                "propagation, no semantic comparison"})
    # C17 prose truths (content complete, prose surface)
    r17 = evaluate_response(
        c17, exp17,
        "\n".join(f"{k}: true" for k in
                  (exp17["expected"].get("truths") or {})))
    probes.append({
        "probe": "C17 prose truths",
        "verdict": r17.verdict.value, "reasons": list(r17.reasons)[:4],
        "note": "same structural path class"})

    sec2 = {
        "schema": "ijeval.n14a_diag.ref_incorrect_paths.v1",
        "claim_reproduced": any(
            p["verdict"] == "INCORRECT" and not p[
                "semantic_comparison_ran"] for p in probes),
        "mechanism": ("oracle_c.evaluate_response returns "
                      "ResponseVerdict.INCORRECT on interpreter "
                      "parse_class != OK WITHOUT running the semantic "
                      "comparison (truth validated, comparison "
                      "skipped)"),
        "consequence": ("reference-INCORRECT verdicts alone cannot "
                        "establish semantic incorrectness for "
                        "structurally-rejected outputs; the 48H atlas "
                        "B-class 'ALL judged INCORRECT' reading is "
                        "accordingly caveated"),
        "probes": probes, "diagnostic_only": True,
        "generated_utc": stamp}
    _write(OUT / "ref_incorrect_paths.json", sec2)

    # ---- section 3: C22 construction.wrapper field-contract audit ----
    truth_is = exp22["expected"].get("is_error")
    truth_code = exp22["expected"].get("code")
    c22_rows = []
    # (a) JSON with is_error+code only (NO construction) -> CORRECT?
    r_a = evaluate_response(c22, exp22,
                            json.dumps({"is_error": truth_is,
                                        "code": truth_code}))
    c22_rows.append({"probe": "a: JSON is_error+code, NO construction",
                     "verdict": r_a.verdict.value,
                     "reasons": list(r_a.reasons)})
    # (b) JSON with correct is_error, WRONG code -> INCORRECT (semantic)
    r_b = evaluate_response(c22, exp22,
                            json.dumps({"is_error": truth_is,
                                        "code": "E_AUTH"}))
    c22_rows.append({"probe": "b: wrong code",
                     "verdict": r_b.verdict.value,
                     "reasons": list(r_b.reasons)})
    # (c) JSON with wrong is_error -> INCORRECT (semantic)
    r_c = evaluate_response(c22, exp22,
                            json.dumps({"is_error": not truth_is,
                                        "code": truth_code}))
    c22_rows.append({"probe": "c: wrong is_error",
                     "verdict": r_c.verdict.value,
                     "reasons": list(r_c.reasons)})
    # (d) JSON including construction (matching builder metadata)
    r_d = evaluate_response(c22, exp22,
                            json.dumps({"is_error": truth_is,
                                        "code": truth_code,
                                        "construction":
                                        exp22["expected"].get(
                                            "construction")}))
    c22_rows.append({"probe": "d: with construction included",
                     "verdict": r_d.verdict.value,
                     "reasons": list(r_d.reasons)})

    omitting_construction_ok = r_a.verdict is ResponseVerdict.CORRECT
    sec3 = {
        "schema": "ijeval.n14a_diag.c22_field_contract.v1",
        "declared_model_facing_fields": ["is_error", "code"],
        "builder_metadata": ["construction.wrapper"],
        "oracle_semantic_comparison_fields": ["is_error", "code"],
        "source_basis": [
            "oracle_c._compare C22 branch compares is_error+code only",
            "oracle_c truth derivation marks construction.wrapper an "
            "unverified_field when present in the stored expectation"],
        "report_claim_refuted": bool(omitting_construction_ok),
        "finding": ("omission of construction.wrapper does NOT cause "
                    "semantic failure: the oracle never requires it"
                    if omitting_construction_ok else
                    "REPRODUCED: construction omission changed the "
                    "verdict — evaluator defect lifecycle required"),
        "probes": c22_rows,
        "field_level_contract": {
            "required_from_model": ["is_error", "code"],
            "never_required": ["construction", "construction.wrapper"],
            "public_instruction_declares": "is_error + catalog code "
                                           "(output FORMAT itself is "
                                           "not declared model-facing; "
                                           "see the 48H atlas E-class)"},
        "diagnostic_only": True,
        "generated_utc": stamp}
    _write(OUT / "c22_field_contract_audit.json", sec3)

    print("sec2 claim_reproduced:", sec2["claim_reproduced"])
    print("sec3 construction_omission_changes_verdict:",
          not omitting_construction_ok,
          "| probe(a):", r_a.verdict.value)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
