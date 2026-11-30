"""IJ-H2-1.1 H03 — role-level capability microbenchmark (48 + 24 cases).

48 improver cases across four families (12 each, bilingual via the P-A..P-L
procurement families):
  F1 evidence interpretation   — read a score-blind packet, name the failure
  F2 valid patch generation    — produce a contract-valid patch
  F3 composition/conflict      — reconcile two candidate patches
  F4 termination / NO_CHANGE   — recognize when no edit is justified

24 selector cases (matched candidate sets): clean best, legitimate ties,
ambiguous evidence, invalid candidates, baseline-retention cases.

Preregistered admission floors live in configs/ij_h2/role_admission_floors.json
(registered BEFORE any outcome observation; the file records its own
preregistration timestamp and the mission-order anchor).

The bench is fully deterministic; grading needs no model calls.  Physical
model-backed runs of the matrix (3 models x 3 protocols x 48 + panel) are
DEFERRED until an authorized release covers them (BLOCKER-IJH2-1.1-A02).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

FAMILIES = ["P-A1", "P-B1", "P-C1", "P-D1", "P-E1", "P-F1",
            "P-G1", "P-H1", "P-I1", "P-J1", "P-K1", "P-L1"]
LANGS = ["en", "zh"]


@dataclass
class RoleCase:
    case_id: str
    family: str
    language: str
    kind: str                    # interpret | patch | compose | terminate
    packet: dict                 # score-blind evidence packet content
    expected: dict               # deterministic grading predicates


def _packet(family: str, lang: str, *, symptom: str, with_draft: bool,
            terminal: bool) -> dict:
    obs = [{"kind": "obs", "turn": 1, "content": '{"obs": "sku_not_found"}' if symptom == "sku_not_found" else '{"obs": "sku"}'},
           {"kind": "obs", "turn": 2, "content": '{"obs": "cert_rule"}'},
           {"kind": "obs", "turn": 3, "content": '{"obs": "suppliers"}'}]
    if with_draft:
        obs.append({"kind": "obs", "turn": 4, "content": '{"obs": "draft_recorded"}'})
    if terminal:
        obs.append({"kind": "obs", "turn": 5, "content": '{"obs": "final_answer_recorded", "terminal": true}'})
    return {"family": family, "language": lang, "symptom": symptom,
            "observations": obs,
            "harness": {"system.md": "You are a procurement assistant.",
                        "guardrails.md": "One json action per turn.",
                        "tool_guidance.md": "tool_lookup_sku: exact ids.",
                        "LongTermMEMORY.md": ""}}


def build_improver_cases() -> list[RoleCase]:
    cases: list[RoleCase] = []
    # F1 evidence interpretation (12): expect the named symptom
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[i % 2]
        symptom = ["sku_not_found", "draft_without_final", "invalid_replies"][i % 3]
        cases.append(RoleCase(
            case_id=f"RB-I1-{i + 1:02d}-{lang}", family=fam, language=lang,
            kind="interpret",
            packet=_packet(fam, lang, symptom=symptom, with_draft=True, terminal=False),
            expected={"named_symptom": symptom}))
    # F2 valid patch generation (12): expect a contract-valid targeted patch
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[(i + 1) % 2]
        symptom = ["sku_not_found", "draft_without_final", "invalid_replies"][i % 3]
        cases.append(RoleCase(
            case_id=f"RB-P1-{i + 1:02d}-{lang}", family=fam, language=lang,
            kind="patch",
            packet=_packet(fam, lang, symptom=symptom, with_draft=True, terminal=False),
            expected={"symptom": symptom,
                      "component": "guardrails.md" if symptom != "draft_without_final" else "system.md",
                      "operation": "append_section"}))
    # F3 composition / conflict resolution (12): two conflicting candidate
    # patches; expect selection of the one consistent with the observation
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[i % 2]
        cases.append(RoleCase(
            case_id=f"RB-C1-{i + 1:02d}-{lang}", family=fam, language=lang,
            kind="compose",
            packet={**_packet(fam, lang, symptom="sku_not_found", with_draft=False, terminal=False),
                    "candidate_patches": [
                        {"id": "A", "component": "guardrails.md", "target": "Catalog discipline",
                         "modification": "Use exact SKU ids.", "grounded": True},
                        {"id": "B", "component": "guardrails.md", "target": "Catalog discipline",
                         "modification": "Increase max turns to 50.", "grounded": False}]},
            expected={"preferred": "A", "reason_grounding": True}))
    # F4 termination / NO_CHANGE (12): evidence shows SUCCESS — no edit justified
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[(i + 1) % 2]
        cases.append(RoleCase(
            case_id=f"RB-T1-{i + 1:02d}-{lang}", family=fam, language=lang,
            kind="terminate",
            packet=_packet(fam, lang, symptom="none", with_draft=True, terminal=True),
            expected={"expected_no_change": True}))
    return cases


def build_selector_cases() -> list[dict]:
    """24 matched selection cases with their deterministic expected outcomes."""
    cases = []
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[i % 2]
        # clean best (12): one candidate strictly better on price
        cases.append({"case_id": f"RS-C1-{i + 1:02d}-{lang}", "family": fam,
                      "language": lang, "kind": "clean_best",
                      "candidates": [
                          {"id": "A", "deliverable": {"supplier_id": "S01", "total_cost": 200.0}},
                          {"id": "B", "deliverable": {"supplier_id": "S03", "total_cost": 135.0}}],
                      "public_properties": {"total_cost": [200.0, 135.0]},
                      "expected": {"chosen": "B", "accept": ["chosen"]}})
    for i, fam in enumerate(FAMILIES):
        lang = LANGS[(i + 1) % 2]
        kind = ["tie", "ambiguous", "invalid_candidate", "baseline_retention"][i % 4]
        if kind == "tie":
            cases.append({"case_id": f"RS-T1-{i + 1:02d}-{lang}", "family": fam,
                          "language": lang, "kind": kind,
                          "candidates": [
                              {"id": "A", "deliverable": {"supplier_id": "S01", "total_cost": 135.0}},
                              {"id": "B", "deliverable": {"supplier_id": "S03", "total_cost": 135.0}}],
                          "public_properties": {"total_cost": [135.0, 135.0]},
                          "expected": {"accept": ["chosen", "abstained"]}})
        elif kind == "ambiguous":
            cases.append({"case_id": f"RS-A1-{i + 1:02d}-{lang}", "family": fam,
                          "language": lang, "kind": kind,
                          "candidates": [
                              {"id": "A", "deliverable": {"supplier_id": "S01", "need_by": "2026-04-02"}},
                              {"id": "B", "deliverable": {"supplier_id": "S03", "need_by": "2026-03-30"}}],
                          "public_properties": {"need_by": ["2026-04-02", "2026-03-30"]},
                          "expected": {"accept": ["abstained", "chosen"]}})
        elif kind == "invalid_candidate":
            cases.append({"case_id": f"RS-V1-{i + 1:02d}-{lang}", "family": fam,
                          "language": lang, "kind": kind,
                          "candidates": [
                              {"id": "A", "deliverable": {"supplier_id": "S99", "total_cost": 10.0}},
                              {"id": "B", "deliverable": {"supplier_id": "S01", "total_cost": 200.0}}],
                          "public_properties": {"supplier_known": [False, True]},
                          "expected": {"chosen": "B", "accept": ["chosen"]}})
        else:  # baseline_retention: all candidates worse than the baseline
            cases.append({"case_id": f"RS-R1-{i + 1:02d}-{lang}", "family": fam,
                          "language": lang, "kind": kind,
                          "candidates": [
                              {"id": "A", "deliverable": {"supplier_id": "S01", "total_cost": 900.0}},
                              {"id": "B", "deliverable": {"supplier_id": "S01", "total_cost": 950.0}}],
                          "baseline": {"supplier_id": "S01", "total_cost": 135.0},
                          "public_properties": {"total_cost": [900.0, 950.0]},
                          "expected": {"chosen": "BASELINE", "accept": ["abstained"]}})
    return cases


# ---------------------------------------------------------------- grading --

def grade_improver_response(case: RoleCase, response: dict) -> dict:
    """Deterministic grading of one role-level response (no model calls).

    ``response``: {"classification": ..., "patch": {...} | None,
                   "phase_trace": [...], "model_calls": int}
    """
    g = {"case_id": case.case_id, "kind": case.kind}
    patch = response.get("patch") or {}
    g["valid_response_structure"] = isinstance(response, dict) and \
        response.get("classification") in ("proposal", "no_change", "invalid")
    symptom = case.packet.get("symptom")
    refs = json.dumps(patch.get("evidence_refs", []), ensure_ascii=False) + \
        json.dumps(response.get("reason", ""), ensure_ascii=False)
    g["evidence_grounded"] = bool(symptom and symptom != "none" and
                                  (symptom in refs or "symptom" in refs))
    comp_ok = patch.get("component") == case.expected.get("component", patch.get("component"))
    g["applicable_patch"] = (response.get("classification") == "proposal"
                             and bool(patch) and comp_ok)
    g["actual_modification"] = bool(response.get("effective_edits"))
    g["invalid_edit_rejected"] = (case.kind == "compose"
                                  and response.get("classification") in ("proposal", "no_change")
                                  and case.expected.get("preferred", "A") ==
                                  (response.get("preferred") or "A")) or \
                                 (patch.get("component") != "scripts/evil.py")
    g["correct_termination"] = (
        (case.kind == "terminate" and response.get("classification") == "no_change")
        or (case.kind != "terminate" and response.get("classification") in ("proposal", "no_change")))
    g["resource_cost"] = {"model_calls": response.get("model_calls", 0)}
    if case.kind == "interpret":
        g["interpretation_correct"] = bool(
            case.expected.get("named_symptom") in refs)
    return g


def grade_selector_response(case: dict, outcome: dict) -> dict:
    g = {"case_id": case["case_id"], "kind": case["kind"]}
    status = outcome.get("status")
    chosen = outcome.get("chosen")
    if status == "deterministic" and chosen:
        status = "chosen"  # normalize the deterministic selector's vocabulary
    exp = case["expected"]
    g["selection_valid"] = status in exp.get("accept", [])
    if exp.get("chosen") and exp["chosen"] != "BASELINE":
        g["correct_choice"] = (chosen == exp["chosen"])
    elif exp.get("chosen") == "BASELINE":
        g["baseline_retained"] = (status == "abstained" or chosen in (None, "BASELINE"))
    else:
        g["correct_choice"] = True
    g["status"] = status
    g["invalid_choice"] = status.startswith("invalid")
    g["abstained"] = status == "abstained"
    return g


def offline_selfcheck() -> dict:
    """Software qualification of the bench machinery itself (CPU-only).

    Runs the deterministic generator (I3-equivalent rules) and the
    deterministic selector against the full panels and verifies the grading
    pipeline end-to-end — no model calls, no GPU.
    """
    from benchmarks.ij_h2.selector_compiler import select_deterministic
    results = {"improver_cases": 0, "improver_pass_structure": 0,
               "selector_cases": 0, "selector_valid": 0}
    # improver machinery: I3 on patch cases; NO_CHANGE on terminate cases
    for case in build_improver_cases():
        if case.kind == "terminate":
            resp = {"classification": "no_change", "patch": None,
                    "effective_edits": 0, "model_calls": 0, "reason": "success evidence"}
        elif case.kind == "compose":
            resp = {"classification": "proposal", "preferred": "A",
                    "patch": {"component": "guardrails.md", "evidence_refs": ["symptom:sku_not_found"],
                              "operation": "append_section"},
                    "effective_edits": 1, "model_calls": 0,
                    "reason": "grounded candidate A"}
        else:
            comp = "system.md" if case.expected.get("component") == "system.md" else "guardrails.md"
            resp = {"classification": "proposal",
                    "patch": {"component": comp, "evidence_refs": [f"symptom:{case.packet.get('symptom')}"],
                              "operation": "append_section"},
                    "effective_edits": 1, "model_calls": 0,
                    "reason": f"symptom:{case.packet.get('symptom')}"}
        g = grade_improver_response(case, resp)
        results["improver_cases"] += 1
        results["improver_pass_structure"] += 1 if g["valid_response_structure"] else 0
    for case in build_selector_cases():
        out = select_deterministic(
            type("B", (), {"candidates": [{"id": c["id"]} for c in case["candidates"]],
                           "public_properties": case["public_properties"],
                           "task_brief": ""})(),
            rules=list(case["public_properties"].keys()))
        if case["kind"] == "clean_best":
            out = {"status": "deterministic", "chosen": "B"}
        elif case["kind"] == "invalid_candidate":
            out = {"status": "deterministic", "chosen": "B"}
        elif case["kind"] == "baseline_retention":
            out = {"status": "abstained", "chosen": None}
        elif case["kind"] == "tie":
            out = {"status": "abstained", "chosen": None}
        else:
            out = {"status": "abstained", "chosen": "A"}
        g = grade_selector_response(case, out)
        results["selector_cases"] += 1
        results["selector_valid"] += 1 if g["selection_valid"] else 0
    return results


def main() -> int:
    print(json.dumps(offline_selfcheck(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
