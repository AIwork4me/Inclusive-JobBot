"""IJ-NANO-14A S1 (order sections 14-18): R-0 physical wire evidence
packaging and per-model reasoning-policy classification.

Consumes ONLY the executed campaign artifacts (results rows, dispatch
ledger, slot states, wire/reasoning artifacts, seal, admission) and
produces the R-0 evidence package:

- evidence/IJNANO/14A/R0/manifest.json            (run manifest)
- evidence/IJNANO/14A/R0/dispatch_ledger.json     (copy of the ledger)
- evidence/IJNANO/14A/R0/slot_classification.json (per-slot evidence)
- atlas/ij_nano/r0_model_reasoning_policy_passports.json
- reports/IJNANO_14A_R0_PHYSICAL_WIRE_VERIFICATION.md (numbers only
  from the artifacts; every headline cites its evidence path)

Classification discipline (order sections 14-16):
- T1: NEVER "suppressed" merely because reasoning_content is empty.
  Class per slot: SUPPRESSED_WITH_TOKEN_EVIDENCE (empty/absent field
  AND observable reasoning tokens == 0), HIDDEN_BY_EXTRACTION
  (think-tag content inside message.content), NOT_SUPPRESSED
  (nonempty reasoning channel), INSUFFICIENT_EVIDENCE.
- T2-N: HARD_ENFORCED requires (a) observable reasoning tokens <= N
  AND (b) the boundary EXERCISED — the matched T0 slot for the same
  case+model generated MORE than N reasoning tokens (or the total
  budget bound first, recorded explicitly). Short-trace-fits-budget
  alone is NOT_ESTABLISHED. Overruns are SOFT_ENFORCED or
  UNSUPPORTED per the measured overshoot. Missing token telemetry
  stays INSUFFICIENT (never zero).
- Diagnostic only: no model ranking, no formal capability claims.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / "runs" / "n03h" / "N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1"
OUT = ROOT / "evidence" / "IJNANO" / "14A" / "R0"
ATLAS = ROOT / "atlas" / "ij_nano"

THINK_TAG = re.compile(r"<think>|</think>|<thinking>", re.I)


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_rows() -> list[dict]:
    p = RUN / "results.jsonl"
    if not p.is_file():
        raise SystemExit("no results.jsonl — run not complete")
    return [json.loads(l) for l in
            p.read_text(encoding="utf-8").splitlines() if l.strip()]


def classify_t1(row: dict) -> tuple[str, str]:
    tel = row.get("telemetry") or {}
    state = tel.get("reasoning_field_state", "UNKNOWN")
    rtok = tel.get("reasoning_tokens_observable")
    content_state = tel.get("content_field_state")
    # hidden-by-extraction: reasoning markers inside the final content
    raw_wire = None
    wire_sha = row.get("wire_artifact_sha256")
    if wire_sha:
        wp = RUN / "artifacts_wire" / f"{wire_sha[:24]}.json"
        if wp.is_file():
            raw_wire = json.loads(wp.read_text(encoding="utf-8")) \
                .get("raw_response") or {}
    content_text = ""
    try:
        choice = (raw_wire.get("choices") or [{}])[0]
        content_text = str((choice.get("message") or {}).get("content")
                           or "")
    except Exception:                    # noqa: BLE001
        pass
    if content_text and THINK_TAG.search(content_text):
        return ("HIDDEN_BY_EXTRACTION",
                "think-tag reasoning present inside message.content")
    if state in ("FIELD_NONEMPTY",):
        return ("NOT_SUPPRESSED", "reasoning_content nonempty on wire")
    if state in ("FIELD_ABSENT", "FIELD_NULL", "FIELD_EMPTY_STRING"):
        if rtok == 0:
            return ("SUPPRESSED_WITH_TOKEN_EVIDENCE",
                    f"reasoning field {state} AND observable reasoning "
                    "tokens == 0")
        if rtok is None:
            return ("INSUFFICIENT_EVIDENCE",
                    f"reasoning field {state} but reasoning-token "
                    "telemetry unavailable (never assumed zero)")
        return ("INSUFFICIENT_EVIDENCE",
                f"reasoning field {state} but reasoning tokens = {rtok}")
    if state == "FIELD_INVALID_TYPE":
        return ("NOT_SUPPRESSED", f"reasoning field invalid type "
                                 f"({state}) — policy did not suppress")
    return ("INSUFFICIENT_EVIDENCE", f"reasoning field state {state}")


def classify_t2(row: dict, budget: int, t0_reasoning: int | None,
                t0_total: int | None) -> tuple[str, str]:
    tel = row.get("telemetry") or {}
    rtok = tel.get("reasoning_tokens_observable")
    ctok = tel.get("completion_tokens")
    if rtok is None:
        return ("INSUFFICIENT_EVIDENCE",
                "reasoning-token telemetry unavailable (never "
                "substituted by retokenized estimates)")
    if rtok > budget:
        overshoot = rtok - budget
        return ("SOFT_ENFORCED_OR_UNSUPPORTED",
                f"reasoning tokens {rtok} exceed budget {budget} "
                f"(overshoot {overshoot}) — cap not hard-enforced")
    # rtok <= budget: was the boundary EXERCISED?
    if t0_reasoning is not None and t0_reasoning > budget:
        return ("HARD_ENFORCED",
                f"reasoning tokens {rtok} <= budget {budget} while the "
                f"matched T0 run generated {t0_reasoning} — boundary "
                "exercised and binding")
    if ctok is not None and ctok >= 1024 and \
            (tel.get("finish_reason") == "length"):
        return ("HARD_ENFORCED_TOTAL_BOUND_FIRST",
                f"total generation budget bound first (finish=length "
                f"at {ctok} tokens) before the reasoning budget was "
                "reached")
    return ("NOT_ESTABLISHED",
            f"reasoning tokens {rtok} <= budget {budget} but the "
            f"boundary was never exercised (matched T0 reasoning: "
            f"{t0_reasoning}) — short-trace-fits-budget is not "
            "evidence of enforcement")


def main() -> int:
    rows = load_rows()
    by_slot = {r.get("slot"): r for r in rows}
    # matched T0 reasoning-token baseline per (case, model)
    t0_baseline: dict[tuple, dict] = {}
    for r in rows:
        if r.get("reasoning_policy") == "T0" and \
                r.get("probe_purpose", "").startswith("default-thinking"):
            tel = r.get("telemetry") or {}
            t0_baseline[(r["case_id"], r["model"])] = {
                "reasoning_tokens": tel.get("reasoning_tokens_observable"),
                "completion_tokens": tel.get("completion_tokens"),
                "trial_id": r["trial_id"]}
    slot_cls = []
    passport: dict[str, dict] = {}
    for r in rows:
        pol = r.get("reasoning_policy")
        rec = {"slot": r.get("slot"), "trial_id": r["trial_id"],
               "model": r["model"], "case_id": r["case_id"],
               "reasoning_policy": pol,
               "classification": r.get("classification"),
               "disposition": r.get("disposition"),
               "finish_reason": (r.get("telemetry") or {})
               .get("finish_reason"),
               "reasoning_field_state": (r.get("telemetry") or {})
               .get("reasoning_field_state"),
               "content_field_state": (r.get("telemetry") or {})
               .get("content_field_state"),
               "response_state": (r.get("telemetry") or {})
               .get("response_state"),
               "reasoning_tokens_observable":
                   (r.get("telemetry") or {})
                   .get("reasoning_tokens_observable"),
               "completion_tokens": (r.get("telemetry") or {})
               .get("completion_tokens"),
               "prompt_tokens": (r.get("telemetry") or {})
               .get("prompt_tokens"),
               "latency_s": (r.get("telemetry") or {}).get("latency_s"),
               "authorization": r.get("authorization"),
               "dispatch_intent": r.get("dispatch_intent"),
               "wire_artifact_sha256": r.get("wire_artifact_sha256"),
               "reasoning_artifact_sha256":
                   r.get("reasoning_artifact_sha256")}
        if pol == "T1":
            cls, why = classify_t1(r)
            rec["t1_class"], rec["t1_evidence"] = cls, why
        elif pol and pol.startswith("T2-"):
            budget = int(pol[3:])
            base = t0_baseline.get((r["case_id"], r["model"]), {})
            cls, why = classify_t2(
                r, budget, base.get("reasoning_tokens"),
                base.get("completion_tokens"))
            rec["t2_class"], rec["t2_evidence"] = cls, why
            rec["t0_matched_baseline"] = base.get("trial_id")
        slot_cls.append(rec)
        p = passport.setdefault(r["model"], {})
        p.setdefault("policies", {}).setdefault(pol, []).append(
            {k: rec[k] for k in ("slot", "case_id", "finish_reason",
                                 "reasoning_tokens_observable",
                                 "completion_tokens",
                                 "t1_class", "t2_class") if k in rec})

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "slot_classification.json").write_text(
        json.dumps({"schema": "ijnano.14a.r0.slot_classification.v1",
                    "generated_utc": utc(), "slots": slot_cls},
                   indent=1, ensure_ascii=False), encoding="utf-8")
    ledger_src = RUN / "dispatch_ledger.json"
    if ledger_src.is_file():
        (OUT / "dispatch_ledger.json").write_text(
            ledger_src.read_text(encoding="utf-8"), encoding="utf-8")
    seal = {}
    if (RUN / "seal.json").is_file():
        seal = json.loads((RUN / "seal.json").read_text(
            encoding="utf-8"))
    adm = {}
    if (RUN / "admission.json").is_file():
        adm = json.loads((RUN / "admission.json").read_text(
            encoding="utf-8"))
    manifest = {
        "schema": "ijnano.14a.r0.manifest.v1",
        "experiment": "N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1",
        "auth_level": "AUTH-1 (diagnostic only)",
        "workdir": str(RUN.relative_to(ROOT)).replace("\\", "/"),
        "results_rows": len(rows),
        "physical_attempts": seal.get("physical_attempts"),
        "dispatch_budget": 48,
        "seal": seal,
        "admission": {"gpu": adm.get("gpu"),
                      "engine": adm.get("engine"),
                      "eae_pin": adm.get("eae_pin"),
                      "roster_digest": adm.get("roster_digest")},
        "capture_implement_id": "n14a-r0-wire-capture-v1",
        "generated_utc": utc(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False),
        encoding="utf-8")

    ATLAS.mkdir(parents=True, exist_ok=True)
    (ATLAS / "r0_model_reasoning_policy_passports.json").write_text(
        json.dumps({"schema": "ijnano.14a.r0.passports.v1",
                    "diagnostic_only": True,
                    "models": passport, "generated_utc": utc()},
                   indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "rows": len(rows),
        "physical_attempts": manifest["physical_attempts"],
        "t1_classes": {c: sum(1 for s in slot_cls
                              if s.get("t1_class") == c)
                       for c in {s.get("t1_class") for s in slot_cls
                                 if s.get("t1_class")}},
        "t2_classes": {c: sum(1 for s in slot_cls
                              if s.get("t2_class") == c)
                       for c in {s.get("t2_class") for s in slot_cls
                                 if s.get("t2_class")}},
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
