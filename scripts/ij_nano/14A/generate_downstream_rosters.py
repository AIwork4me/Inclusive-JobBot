"""IJ-NANO-14A downstream roster generator (order sections 19-20).

Freezes the independently definable parts of the downstream IJEVAL
qualification scopes as executable slot-level rosters BEFORE any of
their outcomes exist, so IJEVAL can qualify them without waiting for
R-0 completion:

- R-1  14A-REASONING-POLICY      3 models x 6 policies  x DEV-60  = 1,080
- R-2  14A-GENERATION-BUDGET     3 models x 3 budgets   x DIFF-60 =   540
- R-3  14A-OUTPUT-PROTOCOLS      3 models x 4 represent. x DEV-60  =   720
- CC   Contract Clarity factorial 3 models x 4 arms      x CC-60   =   720

Rules:
- Deterministic: pure functions of the pinned_full dataset at the
  released pin + the frozen selection rules below + OUR OWN sealed
  48H verdicts (never hidden answers; verdicts are this campaign's
  own prior evidence).
- Panels are registered HERE for the first time (no earlier 60-case
  panel file exists); the nominal populations of
  MISSION_STATE_IJNANO_14A.json are respected exactly.
- Rows are never removed for feared inapplicability: unsupported
  combinations keep their slot with applicability marked (order
  section 19: "Do not remove unsupported rows silently").
- Reused evidence is never summed; these are planned logical slots.

Usage:  python -I scripts/ij_nano/14A/generate_downstream_rosters.py
        (writes evidence/IJNANO/14A/rosters/*.json)
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

PIN_REV = "1bff10d"
DATASET = (ROOT / "runtime" / "eae_pin" / PIN_REV / "evidence" /
           "IJEVAL" / "EA03_N03" / "pinned_full" / "n03_cases.public.jsonl")
SEALED_LEDGER = ROOT / "evidence" / "IJNANO" / "14A" / \
    "trial_mechanism_ledger.jsonl"
OUT_DIR = ROOT / "evidence" / "IJNANO" / "14A" / "rosters"

MODELS = ["MiniCPM5-2B", "LFM3-1.7B", "Qwen3.5-2B"]
POLICIES = ["T0", "T1", "T2-64", "T2-128", "T2-256", "T2-512"]
BUDGETS = {"G0": 1024, "G1": 2048, "G2": 4096}
#: primary causal contrast for R-2 fixes the reasoning policy (order
#: section 28: never change policy and budget simultaneously)
R2_FIXED_POLICY = "T0"
R3_FIXED_POLICY = "T0"
SAMPLING = {"temperature": 0, "seed": 42}

#: P1 difficulty priority primitives (order sections 26/28/30)
PRIORITY_12 = ["C02", "C04", "C15", "C17", "C18", "C19", "C20", "C21",
               "C22", "C23", "C24", "C30"]
CC_PRIORITY_8 = ["C02", "C04", "C15", "C17", "C19", "C22", "C23", "C24"]
ANCHORS_6 = ["C01", "C03", "C05", "C06", "C07", "C08"]

CASE_RE = re.compile(r"^n03-(C\d{2})-([a-z]+)-[dc](\d{2})$")


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_cases() -> dict[tuple, list[dict]]:
    """(primitive, language) -> [case, ...] in PINNED CANONICAL (file)
    order — the same canonical order the released R-0 roster's
    selection rule used (its first C02 en case is n03-C02-project-d00,
    matching the released probe task)."""
    out: dict[tuple, list[dict]] = {}
    for line in DATASET.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        assert CASE_RE.match(c["case_id"]), c["case_id"]
        out.setdefault((c["primitive"], c["language"]), []).append(c)
    return out


def load_sealed() -> dict[str, dict[str, str]]:
    """case_id -> {model: classification} from OUR OWN sealed E1 lane."""
    out: dict[str, dict[str, str]] = {}
    if not SEALED_LEDGER.is_file():
        return out
    for line in SEALED_LEDGER.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("lane") != "E1":
            continue
        out.setdefault(r["case_id"], {})[r["model"]] = \
            r["classification"]
    return out


def pick(cases, prim: str, lang: str, idx: int) -> dict | None:
    """Canonical file-order selection: idx-th case of the (primitive,
    language) cell; each cell holds 15 cases."""
    cell = cases.get((prim, lang), [])
    return cell[idx] if idx < len(cell) else None


def sealed_annotation(case_id: str, sealed) -> dict:
    v = sealed.get(case_id, {})
    return {"sealed_48h_class_by_model":
            {m: v.get(m, "NOT_RUN_48H") for m in MODELS},
            "regression_control":
            all(v.get(m) == "CORRECT" for m in MODELS) and bool(v)}


def build_dev60(cases, sealed) -> list[dict]:
    """Broad matched development panel: all 12 P1-priority primitives
    x both languages x canonical indices 0+1 (48) + six Batch-A anchor
    primitives x both languages x index 0 (12) = 60."""
    sel = []
    for prim in PRIORITY_12:
        for lang in ("en", "zh"):
            for idx in (0, 1):
                sel.append(pick(cases, prim, lang, idx))
    for prim in ANCHORS_6:
        for lang in ("en", "zh"):
            sel.append(pick(cases, prim, lang, 0))
    assert len(sel) == 60 and all(sel), "DEV-60 selection incomplete"
    return sel


def build_diff60(cases, sealed) -> list[dict]:
    """Difficult-task panel for the generation-budget ladder: the 48
    priority DEV cases plus, per priority primitive, the lowest
    canonical (en) index >= 2 that at least 2 of the 3 sealed
    original-model trials failed to solve (fallbacks: >= 1 model,
    then index 2)."""
    sel = []
    for prim in PRIORITY_12:
        for lang in ("en", "zh"):
            for idx in (0, 1):
                sel.append(pick(cases, prim, lang, idx))
    for prim in PRIORITY_12:
        chosen = None
        for rule_models in (2, 1):
            for idx in range(2, 15):
                c = pick(cases, prim, "en", idx)
                if c is None:
                    break
                v = sealed.get(c["case_id"], {})
                fails = sum(1 for m in MODELS
                            if v.get(m, "NOT_RUN_48H") != "CORRECT")
                if len(v) == 3 and fails >= rule_models:
                    chosen = c
                    break
            if chosen:
                break
        if chosen is None:               # everything sealed-correct:
            chosen = pick(cases, prim, "en", 2)
        sel.append(chosen)
    assert len(sel) == 60 and all(sel), "DIFF-60 selection incomplete"
    return sel


def build_cc60(cases, sealed) -> list[dict]:
    """Contract Clarity factorial panel: the 8 order-named priority
    primitives x both languages x canonical indices 0+1+2 (48) + six
    anchors x both languages x index 0 (12) = 60."""
    sel = []
    for prim in CC_PRIORITY_8:
        for lang in ("en", "zh"):
            for idx in (0, 1, 2):
                sel.append(pick(cases, prim, lang, idx))
    for prim in ANCHORS_6:
        for lang in ("en", "zh"):
            sel.append(pick(cases, prim, lang, 0))
    assert len(sel) == 60 and all(sel), "CC-60 selection incomplete"
    return sel


def roster_digest(slots: list[dict]) -> str:
    blob = json.dumps(slots, sort_keys=True, ensure_ascii=False,
                      default=str).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def base_meta(experiment_id: str, request: str, auth: str,
              hypothesis: str, panel: dict, rule: str,
              depends: list[str], extra: dict | None = None) -> dict:
    meta = {
        "schema": "ijnano.14a.roster.v1",
        "experiment_id": experiment_id,
        "qualification_request": request,
        "requested_auth_level": auth,
        "scientific_hypothesis": hypothesis,
        "status": "FROZEN_INTENDED (executable roster published; "
                  "physical dispatch requires the matching EAE release; "
                  "policy applicability per model pending R-0 behavior "
                  "acceptance - inapplicable rows are RETAINED and "
                  "marked, never removed)",
        "depends_on": depends,
        "dataset": {
            "source": f"pinned_full @ eae pin {PIN_REV}",
            "dataset_sha256": hashlib.sha256(
                DATASET.read_bytes()).hexdigest(),
            "sealed_verdict_join": "our own E1-lane 48H classifications "
                                   "(regression-control annotation only)",
        },
        "frozen_sampling": SAMPLING,
        "selection_rule": rule,
        "panel": panel,
        "generator": "scripts/ij_nano/14A/generate_downstream_rosters.py",
        "frozen_utc": utc(),
        "execution_limits": {
            "dispatch_budget": panel["slots"],
            "retry_allowance": 0,
            "note": "a retry is not free; additional dispatches require "
                    "a separately authorized recovery scope",
        },
        "evaluation_requirements": {
            "legs": "independently qualified production + reference "
                    "dual-path legs for every representation/parser "
                    "involved; reasoning fragments never count as "
                    "answers; no semantic repair; recovered output "
                    "recorded separately from first-pass correctness",
            "raw_evidence": "lossless wire capture "
                            "(n14a-r0-wire-capture-v1 or successor: "
                            "raw request + raw response + explicit "
                            "field states + dispatch ledger)",
            "canaries": "full-family witnesses before execution, every "
                        "25 trials or 5 minutes, after resume, before "
                        "seal, before publication",
        },
        "safety_conditions": [
            "no hidden construction metadata in any model-facing "
            "surface (public output contracts only)",
            "no expected-answer material in examples or schemas",
            "authoritative revocation rechecked before every dispatch",
            "host-wide GPU lease; never concurrent owners",
        ],
    }
    if extra:
        meta.update(extra)
    return meta


def emit(name: str, meta: dict, slots: list[dict]) -> pathlib.Path:
    """Idempotent freeze: if the file already exists with the SAME
    slot digest, the original frozen metadata (incl. frozen_utc) is
    PRESERVED and the file is left untouched — regeneration must
    never silently re-stamp a frozen roster. A digest change is a
    legitimate re-freeze and gets a new timestamp."""
    meta["roster_sha256"] = roster_digest(slots)
    meta["slot_count"] = len(slots)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / name
    if p.is_file():
        try:
            old = json.loads(p.read_text(encoding="utf-8"))
            if old.get("roster_sha256") == meta["roster_sha256"]:
                return p
        except Exception:                # noqa: BLE001
            pass
    p.write_text(json.dumps({**meta, "slots": slots}, indent=1,
                            ensure_ascii=False), encoding="utf-8")
    return p


def main() -> int:
    cases = load_cases()
    sealed = load_sealed()

    # ---------------- R-1 reasoning-policy ladder --------------------
    dev = build_dev60(cases, sealed)
    slots = []
    for c in dev:
        for m in MODELS:
            for pol in POLICIES:
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "reasoning_policy": pol, "protocol": "chat",
                    "generation_budget": 1024, "sampling": SAMPLING,
                    "seed": 42, "output_contract_id": None,
                    "applicability": "APPLICABLE_PENDING_R0_WIRE",
                    "requested_auth_level": "AUTH-2",
                    **sealed_annotation(c["case_id"], sealed)})
    r1_meta = base_meta(
        "N14A-R1-REASONING-POLICY-v1",
        "R-1 14A-REASONING-POLICY (AUTH-2, P3)", "AUTH-2",
        "Reasoning-budget policy causally changes (a) empty-output "
        "rates, (b) structural validity and (c) semantic correctness "
        "per model and cognitive family, with task-family-specific "
        "directions and worst-family regressions identified through "
        "matched paired comparison at constant total generation "
        "budget.",
        {"cases": 60, "models": 3, "policies": 6, "slots": 1080},
        "DEV-60: 12 P1-priority primitives (C02, C04, C15, C17-C24, "
        "C30) x {en, zh} x pinned-canonical file-order indices 0+1 "
        "(48) + 6 Batch-A anchors (C01, C03, C05, C06, C07, C08) x "
        "{en, zh} x index 0 (12); canonical (case, model, policy) "
        "slot order",
        ["R-0 behavior acceptance (IJNANO_14A_R0_BEHAVIOR_ACCEPTANCE) "
         "for per-model policy applicability"],
        {"hold_constant": "total generation budget 1024 tokens; model "
         "weights; sampling (temperature 0, seed 42); context "
         "configuration; runtime identity; evaluation semantics"})
    p1 = emit("r1_reasoning_policy_roster.json", r1_meta, slots)

    # ---------------- R-2 generation-budget ladder -------------------
    diff = build_diff60(cases, sealed)
    slots = []
    for c in diff:
        for m in MODELS:
            for gname, gtok in BUDGETS.items():
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "reasoning_policy": R2_FIXED_POLICY,
                    "budget_arm": gname, "protocol": "chat",
                    "generation_budget": gtok, "sampling": SAMPLING,
                    "seed": 42, "output_contract_id": None,
                    "applicability": "APPLICABLE",
                    "requested_auth_level": "AUTH-2",
                    **sealed_annotation(c["case_id"], sealed)})
    r2_meta = base_meta(
        "N14A-R2-GENERATION-BUDGET-v1",
        "R-2 14A-GENERATION-BUDGET (AUTH-2, P4)", "AUTH-2",
        "Raising the TOTAL generation budget causally recovers a "
        "measurable fraction of budget-exhausted empty outputs into "
        "final answers and, separately, into verified correct answers; "
        "the outcome-transition matrix (EMPTY->CORRECT etc.) is "
        "estimated per model with regressions and token/latency costs "
        "reported; budget exhaustion remains an immediate-cause "
        "classification, never evidence of latent correctness.",
        {"cases": 60, "models": 3, "budget_arms": 3, "slots": 540},
        "DIFF-60: the 48 DEV-60 priority cases plus one sealed-"
        "difficulty case per priority primitive (lowest pinned-"
        "canonical en index >= 2 failing for >= 2 of 3 sealed "
        "original-model trials; fallbacks >= 1 model, then index 2); "
        "canonical (case, model, budget) slot order",
        ["R-0 behavior acceptance; R-1 execution provides the paired "
         "G0 baseline at 1024"],
        {"hold_constant": f"reasoning policy {R2_FIXED_POLICY} across "
         "ALL arms (primary causal contrast: budget only); sampling; "
         "context; runtime identity; evaluation semantics",
         "note": "G0 (1024) slots reproduce the sealed-48H "
                 "configuration under the new capture identity; the "
                 "difficult panel is NOT a random sample of the 3,840 "
                 "population and never extrapolates to it without a "
                 "sampling design"})
    p2 = emit("r2_generation_budget_roster.json", r2_meta, slots)

    # ---------------- R-3 output-representation matrix ---------------
    dev = build_dev60(cases, sealed)
    reps = [("O0", "chat", None, "native unconstrained chat (sealed "
             "48H/T0 protocol; anchor)"),
            ("O1", "chat", "json_schema:<primitive>",
             "chat with the declared output JSON schema "
             "(response_format json_schema; schema derived from the "
             "frozen production parser contracts; format declaration "
             "only, never content clues)"),
            ("O2", "completion", "gbnf_grammar:<primitive>",
             "completion with a GBNF grammar derived from the same "
             "schema (surface constraint only)"),
            ("O3", "chat", "compact_dsl:<primitive>",
             "frozen compact structured action DSL (one line per "
             "answer unit; machine-checkable vocabulary)")]
    slots = []
    for c in dev:
        for m in MODELS:
            for rname, proto, contract, rdesc in reps:
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "reasoning_policy": R3_FIXED_POLICY,
                    "protocol": proto,
                    "representation": rname,
                    "representation_desc": rdesc,
                    "generation_budget": 1024, "sampling": SAMPLING,
                    "seed": 42, "output_contract_id": contract,
                    "applicability": "APPLICABLE_PENDING_CONTRACT_"
                                     "QUALIFICATION",
                    "requested_auth_level": "AUTH-2",
                    **sealed_annotation(c["case_id"], sealed)})
    r3_meta = base_meta(
        "N14A-R3-OUTPUT-PROTOCOLS-v1",
        "R-3 14A-OUTPUT-PROTOCOLS (AUTH-2, P5)", "AUTH-2",
        "DECLARED output contracts (schema, grammar, compact DSL) "
        "recover a measurable fraction of the 690 parse-loss "
        "failure class without granting any treatment hidden clues; "
        "an exactly matched explicit-contract/unconstrained-chat "
        "comparator separates contract-clarity effects from "
        "constrained-decoding effects and chat-vs-completion effects.",
        {"cases": 60, "models": 3, "representations": 4, "slots": 720},
        "DEV-60 (same panel as R-1 for cross-scope matched analysis); "
        "canonical (case, model, representation) slot order",
        ["independent qualification of representation-specific "
         "production and reference evaluation legs (parser contracts "
         "frozen in docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md + "
         "benchmarks/ij_nano/n14a/final_answer_parser.py)",
         "exactly matched comparator slots for the constrained-"
         "decoding attribution (order section 34) are preregistered "
         "as O1c/O2c follow-on slots ONLY with explicit EAE "
         "qualification - never silently added"],
        {"hold_constant": f"reasoning policy {R3_FIXED_POLICY}; "
         "generation budget 1024; sampling; evaluation semantics "
         "(identical semantic contract across arms; any unavoidable "
         "difference is registered, never assumed away)",
         "note": "task-definition-changing schemas declare a separate "
                 "estimand (order section 15)"})
    p3 = emit("r3_output_protocol_roster.json", r3_meta, slots)

    # ---------------- Contract Clarity factorial ---------------------
    cc = build_cc60(cases, sealed)
    arms = [("D0", "T0", None, "original default thinking + original "
             "task description"),
            ("D1", "T0", "explicit_contract:<primitive>",
             "original default thinking + explicit output contract"),
            ("D2", "EFFICIENT_POLICY_FROZEN_AT_R1_CLOSE", None,
             "qualified efficient reasoning policy + original task "
             "description"),
            ("D3", "EFFICIENT_POLICY_FROZEN_AT_R1_CLOSE",
             "explicit_contract:<primitive>",
             "qualified efficient reasoning policy + explicit output "
             "contract")]
    slots = []
    for c in cc:
        for m in MODELS:
            for arm, pol, contract, adesc in arms:
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "factorial_arm": arm, "reasoning_policy": pol,
                    "protocol": "chat",
                    "output_contract_id": contract,
                    "generation_budget": 1024, "sampling": SAMPLING,
                    "seed": 42,
                    "applicability": "APPLICABLE_PENDING_R1_POLICY_"
                                     "FREEZE",
                    "requested_auth_level": "AUTH-2",
                    **sealed_annotation(c["case_id"], sealed)})
    cc_meta = base_meta(
        "N14A-CC-CONTRACT-CLARITY-FACTORIAL-v1",
        "Contract Clarity x Reasoning Policy factorial (AUTH-2, "
        "order sections 30-32)", "AUTH-2",
        "2x2 factorial: explicit output contracts (D1-D0) and an "
        "efficient reasoning policy (D2-D0) each improve correct "
        "first-pass output, with the interaction (D3-D2-D1+D0) "
        "estimated on paired task-level data; establishes whether "
        "task-contract improvement is a high-value Harness "
        "optimization target for IJ-H2/IJ-FACTORY.",
        {"cases": 60, "models": 3, "arms": 4, "slots": 720},
        "CC-60: 8 order-named priority primitives (C02, C04, C15, "
        "C17, C19, C22, C23, C24) x {en, zh} x pinned-canonical "
        "file-order indices 0+1+2 (48) + 6 Batch-A anchors x {en, "
        "zh} x index 0 (12); canonical (case, model, arm) slot order",
        ["R-1 execution completes -> the efficient policy is selected "
         "on separate development evidence and FROZEN before any "
         "factorial treatment outcome is examined",
         "explicit-contract text finalized with independent review "
         "(never exposes hidden construction metadata; answer-neutral "
         "structural examples only)"],
        {"hold_constant": "model weights; public semantic facts; "
         "generation budget 1024; sampling; context; runtime identity; "
         "evaluation semantics; NO constrained decoding in this "
         "factorial (only the format declaration differs)",
         "estimands": {"contract_effect_default": "D1 - D0",
                       "reasoning_effect_original": "D2 - D0",
                       "joint_effect": "D3 - D0",
                       "interaction": "D3 - D2 - D1 + D0",
                       "conditional": ["contract effect under "
                                       "efficient reasoning",
                                       "reasoning effect under "
                                       "explicit contract"]}})
    p4 = emit("contract_clarity_factorial_roster.json", cc_meta, slots)

    # ---------------- R-4 larger-model reference ---------------------
    # "previously registered 160 matched development cases": the Batch
    # A-RQ development roster's exact case identities (preregistered,
    # digest-bound) — reused, never duplicated (order section 53).
    arq = json.loads((ROOT / "runtime" / "eae_pin" / PIN_REV /
                      "evidence" / "IJEVAL" / "AUTH2A_RQ" /
                      "development_roster_480.json").read_text(
                          encoding="utf-8"))
    r4_cases: dict[str, dict] = {}
    for s in arq["slots"]:
        cid = s["case_id"]
        if cid not in r4_cases:
            r4_cases[cid] = s
    assert len(r4_cases) == 160, len(r4_cases)
    ref_models = ["Qwen3-8B-Q8_0", "Qwen3-14B-Q8_0"]
    slots = []
    for cid in sorted(r4_cases):
        s = r4_cases[cid]
        for m in ref_models:
            slots.append({
                "slot": len(slots) + 1, "case_id": cid,
                "primitive": s["primitive"], "family": s["family"],
                "language": s["language"], "model": m,
                "reasoning_policy": "T0", "protocol": "chat",
                "generation_budget": 1024, "sampling": SAMPLING,
                "seed": 42, "output_contract_id": None,
                "applicability": "APPLICABLE_PENDING_MEMORY_ADMISSION",
                "requested_auth_level": "AUTH-2"})
    r4_meta = base_meta(
        "N14A-R4-LARGER-MODEL-REFERENCE-v1",
        "R-4 14A-LARGER-MODEL-REFERENCE (AUTH-2, P6)", "AUTH-2",
        "Two-distinct-comparison reference: which ~2B cognitive "
        "limitations persist after protocol/output-contract recovery "
        "is measured against pinned 8B/14B subjects under (A) "
        "matched-resource inference and (B) qualified model-specific "
        "efficient inference; reference models are benchmark "
        "SUBJECTS, never ground-truth authorities.",
        {"cases": 160, "models": 2, "slots": 320},
        "the previously registered Batch A-RQ development roster's "
        "160 exact case identities (digest-bound; reused, never "
        "duplicated); canonical (case, model) slot order",
        ["per-model memory admission battery (identity, context "
         "capacity, actual offload; CPU offload reported, never "
         "hidden)"],
        {"hold_constant": "evaluation semantics; sampling; the "
         "matched-resource arm fixes the inference configuration "
         "across model sizes",
         "note": "no throughput/latency claims transfer across hosts; "
                 "the admitted configuration is reported per model"})

    p5 = emit("r4_larger_model_reference_roster.json", r4_meta, slots)

    # ---------------- R-5 adaptive transfer-audit --------------------
    transfer = []
    for prim in PRIORITY_12:
        for lang in ("en", "zh"):
            for idx in (3, 4):
                c = pick(cases, prim, lang, idx)
                if c is not None:
                    transfer.append(c)
    for prim in ANCHORS_6:
        for lang in ("en", "zh"):
            c = pick(cases, prim, lang, 1)
            if c is not None:
                transfer.append(c)
    assert len(transfer) == 60, len(transfer)
    dev_ids = {c["case_id"] for c in dev}
    assert not ({c["case_id"] for c in transfer} & dev_ids), \
        "transfer population must be disjoint from DEV-60"
    slots = []
    for c in transfer:
        for m in MODELS:
            for arm, pol in (("B0", "T0"), ("B1", "T1"),
                             ("B2", "B2_FROZEN_AT_R1R2_CLOSE"),
                             ("B3", "B3_ADAPTIVE_FROZEN_TABLE")):
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "policy_arm": arm, "reasoning_policy": pol,
                    "protocol": "chat", "generation_budget": 1024,
                    "sampling": SAMPLING, "seed": 42,
                    "applicability": "APPLICABLE_PENDING_R1R2_EVIDENCE_"
                                     "AND_R5_RELEASE",
                    "requested_auth_level": "AUTH-2"})
    r5_meta = base_meta(
        "N14A-R5-ADAPTIVE-POLICY-TRANSFER-v1",
        "R-5 14A-ADAPTIVE-POLICY (AUTH-2, P7)", "AUTH-2",
        "A capability-aware adaptive inference policy (B3) matches or "
        "exceeds the best fixed policy (B2) on held-out transfer "
        "tasks at lower mean generated-token cost, with worst-family "
        "degradation bounded; tune ONLY on development evidence; the "
        "policy table and classifier configuration are frozen BEFORE "
        "the transfer audit; transfer outcomes never select the "
        "winner (order sections 37-39).",
        {"cases": 60, "models": 3, "policy_arms": 4, "slots": 720},
        "TRANSFER-60: 12 P1-priority primitives x {en, zh} x "
        "canonical indices 3+4 (48) + 6 Batch-A anchors x {en, zh} x "
        "index 1 (12); DISJOINT from DEV-60 by construction; "
        "canonical (case, model, arm) slot order",
        ["R-1/R-2 execution (policy construction evidence)",
         "policy table + classifier freeze with recorded freeze "
         "digest BEFORE transfer dispatch",
         "protected confirmation remains AUTH-3 (out of scope here)"],
        {"controller_inputs": "inference-time observables only "
         "(structurally enforced in "
         "src/nanoagent/core/cognitive_budget.py)",
         "note": "do not use transfer-audit outcomes to select the "
                 "winning policy and then claim independent "
                 "confirmation"})
    p6 = emit("r5_adaptive_policy_transfer_roster.json", r5_meta, slots)

    # ---------------- R-6 learnability atlas ------------------------
    seeds = [42, 43, 44, 45, 46, 47, 48, 49]
    slots = []
    for c in dev:
        for m in MODELS:
            for k, seed in enumerate(seeds):
                slots.append({
                    "slot": len(slots) + 1, "case_id": c["case_id"],
                    "primitive": c["primitive"], "family": c["family"],
                    "language": c["language"], "model": m,
                    "attempt_index": k + 1, "seed": seed,
                    "reasoning_policy": "POST_RECOVERY_QUALIFIED",
                    "protocol": "chat", "generation_budget": 1024,
                    "sampling": {"temperature": 0.7, "seed": seed},
                    "applicability": "APPLICABLE_AFTER_PROTOCOL_"
                                     "RECOVERY_P3_P5",
                    "requested_auth_level": "AUTH-2"})
    r6_meta = base_meta(
        "N14A-R6-LEARNABILITY-ATLAS-v1",
        "R-6 14A-LEARNABILITY (AUTH-2, P8)", "AUTH-2",
        "Eight independently seeded stochastic attempts per case "
        "separate CONSISTENT_SUCCESS (8/8) from MIXED_SUCCESS (1-7/8) "
        "and NO_OBSERVED_SUCCESS (0/8), classifying tasks as "
        "protocol/runtime/harness-addressable or post-training "
        "candidates (GRPO reward-variation identification); 0/8 is "
        "never proof of unlearnability (order sections 23-24).",
        {"cases": 60, "models": 3, "attempts": 8, "slots": 1440},
        "DEV-60 (same panel as R-1 for cross-scope comparability); "
        "frozen seeds 42-49; canonical (case, model, attempt) slot "
        "order; sampling temperature 0.7 (stochastic per attempt "
        "seed), recorded per slot",
        ["applicable protocol recovery (P3-P5) first; qualified "
         "sampling settings from the recovered scope",
         "no protected confirmation tasks (AUTH-3 population stays "
         "closed)"],
        {"note": "no model training in this mission; the atlas only "
                 "identifies reward-variation candidates"})
    p7 = emit("r6_learnability_atlas_roster.json", r6_meta, slots)

    for p in (p1, p2, p3, p4, p5, p6, p7):
        d = json.loads(p.read_text(encoding="utf-8"))
        print(f"{p.name}: {d['slot_count']} slots, roster_sha256="
              f"{d['roster_sha256'][:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
