# TASK LEDGER — IJ-NANO-1.4A

Order: `docs/IJNANO_14A_MISSION_ORDER.md` (sha256 `c916f87f…`).
State: `MISSION_STATE_IJNANO_14A.json`. Status values: `PASS`, `FAIL`,
`BLOCKED`, `NOT_RUN`, `PLANNED` (never merged, never upgraded without
evidence). Offline = AUTH-0 (CPU); physical = GPU under host lease with
EAE authorization.

| # | Task | Order § | Status | Gate / Evidence |
|---|------|---------|--------|-----------------|
| 0.1 | Read AGENTS.md, mission state, ledgers, handoffs, 7 campaign reports | §2 | DONE 2026-11-30 | this file; MISSION_STATE reconciliation |
| 0.2 | Verify remote identities (IJNANO `e1b6ffa` = order-cited; IJEVAL `b4e26cb` = order-cited; IJSDK read-only) | §2 | DONE 2026-11-30 | MISSION_STATE_IJNANO_14A.json `reconciliation` |
| 0.3 | Commit mission order verbatim | §4 | DONE 2026-11-30 | `docs/IJNANO_14A_MISSION_ORDER.md` sha256 c916f87f… |
| 0.4 | Freeze continuation plan, preserve rosters, preregister panels | §4 | DONE 2026-11-30 | `IJNANO_14A_RESEARCH_PLAN_FROZEN` GRANTED |
| 0.5 | Versioned terminology clarification | §3 | DONE 2026-11-30 | `docs/IJNANO_14A_TERMINOLOGY_CLARIFICATION.md` v1 |
| 1.1 | Offline audit of all 3,840 physical trials → mechanism classes A–G | §5 | DONE 2026-11-30 | `evidence/IJNANO/14A/failure_mechanism_atlas.json` + `trial_mechanism_ledger.jsonl`; replay 3,840/3,840 |
| 1.2 | Source-level audit of low-performing families C02, C04, C17–C24, C30 | §6 | DONE 2026-11-30 | atlas report family section + violation inventory |
| 1.3 | Gate: failure mechanism atlas | §5–6 | PASS 2026-11-30 | `IJNANO_14A_FAILURE_MECHANISM_ATLAS_READY` GRANTED |
| 1.4 | Platform re-verification (§7) | §7 | DONE 2026-11-30 | `evidence/IJNANO/14A/platform_verification.json` (engine/weights byte-identical) |
| 1.5 | Reasoning-policy runtime contract v1 (§9 static) | §9 | DONE 2026-11-30 | `docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md`; per-model wire probes BLOCKED on R-0 |
| 1.6 | EAE qualification request R-0..R-7 (§8) | §8 | DONE 2026-11-30 | `docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md` + PR #13 comment (7276739311) |
| 2.0 | Runner capture extension (P1-F1): reasoning-channel artifacts + policy flags | §9/§20 | DONE 2026-11-30 (AUTH-0) | transport/campaign + `tests/ij_nano/test_n03h_reasoning_capture.py` 10/10; n03h 25/25; n03_runner 24/24; new renderer digest = new experiment identity (guarded by test) |
| 2.1 | Output protocol + final-answer extraction contract v1 | §15–16 | FROZEN 2026-11-30 (AUTH-0) | `docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md` (schemas derived from frozen parser contracts; 9 rejection classes) |
| 2.2 | Trusted final-answer parser implementation + witness tests | §16 | DONE 2026-11-30 (AUTH-0) | `benchmarks/ij_nano/n14a/final_answer_parser.py` + 16 witnesses |
| 3.0 | Adaptive cognitive budget controller module | §20–22 | DONE 2026-11-30 (AUTH-0) | `src/nanoagent/core/cognitive_budget.py` + `tests/ij_nano/test_14a_adaptive_budget.py` 10/10; input contract structurally enforced (slots), freeze-before-transfer encoded; table UNTRAINED — tuning on P3/P4 dev evidence |
| 2.1 | Physical platform verification (GPU, driver, Vulkan, binary identity, GPU lease) | §7 | PLANNED | `evidence/IJNANO/14A/platform_verification.json` |
| 4.0 | R-0 execution order committed verbatim; mission state/ledgers reconciled at 87c3057/f0328a5 | R0-order §1 | DONE 2026-11-30 | `docs/IJNANO_14A_R0_MISSION_ORDER.md` sha256 ae7d0431…; MISSION_STATE `r0_reconciliation` |
| 4.1 | Consume actual R-0 release (checksum 452cf6b3, roster digest 0ad89739, pin 1bff10d, registry gen 6) | R0-order §1 | DONE 2026-11-30 | MISSION_STATE `r0_authorization`; disposition ladder recorded (A=yes, B..E=no) |
| 4.2 | Source-level audit: reproduce or refute R0-D01..D07 at 87c3057 | R0-order §3 | DONE 2026-11-30 | MISSION_STATE `runner_integrity_audit` (D01-D06 CONFIRMED, D07 PARTIAL); CPU red tests next |
| 4.3 | CPU red-to-green repairs D01..D07 + negative controls | R0-order §4–10 | DONE 2026-11-30 | red 27/33 at `87c3057` → green 34/34 at `732244b`; regressions 348/348 discovery; `tests/ij_nano/test_n14a_r0_runner_integrity.py` |
| 4.4 | Runner integrity acceptance gate + report | R0-order §11 | DONE 2026-11-30 (S0 scope) | `reports/IJNANO_14A_R0_RUNNER_INTEGRITY_CLOSURE.md`; evidence `plan_integrity_r0.json` (48==48 EXACT) + `checksum_reproduction.json` (452cf6b3 reproduced, 204 files) + `red_green_evidence.json`; gate `IJNANO_14A_R0_RUNNER_INTEGRITY_GO` GRANTED (software readiness only) |
| 4.5 | Freeze + publish R-1/R-2/R-3 + factorial rosters (independent parts) | R0-order §19–20 | DONE 2026-11-30 | deterministic generator → `evidence/IJNANO/14A/rosters/` (1,080/540/720/720 slots, digests verified) + `docs/IJNANO_14A_DOWNSTREAM_ROSTER_HANDOFF.md`; panels DEV-60/DIFF-60/CC-60 registered |
| 4.6 | Physical preflight + GPU lease + exact 48-slot R-0 execution | R0-order §12–13 | BLOCKED (GPU owned by IJ-H2 E01 per §55 — no preemption; queues when lease frees) | dispatch ledger ≤48 physical attempts; fresh workdir; lease via gpu_lease; preflight recorded (RX 7900 XTX, driver 32.0.21030.2001, 2× IJ-H2 servers on 18392/18393) |
| 4.7 | R-0 evidence package + independent behavior acceptance request | R0-order §17–18 | PLANNED | passports, manifest, dispatch ledger; PR #13 + Issue #10 notice |
| 4.8 | S3: B-class diagnostic semantic classification (690 trials, real oracle comparisons) | R0-order §24 | DONE 2026-11-30 | A=99 / B=140 / C=22 / D=429 (`b_class_semantic_diagnostic_summary.json`); atlas "zero content-correct" claim REFUTED diagnostically; report §3 |
| 4.9 | S3: §22 replay-naming correction + §23 attribution + §25 C22 addendum + C01-C32 metadata audit | R0-order §22-25 | DONE 2026-11-30 | `reports/IJNANO_14A_SEMANTIC_STRUCTURAL_RECONCILIATION.md`; atlas ADDENDUM v1 banner; `construction_metadata_audit.json` (C22 only unverified-field primitive; all 32 truths VALID) |
| 4.10 | §19 completion: R-4/R-5/R-6 frozen intended rosters (R-7 honestly blocked) | R0-order §19-20 | DONE 2026-11-30 | R-4 320 slots (dfbe836c…, reuses registered Batch A-RQ 160-case set), R-5 720 (2c29dcd0…, TRANSFER-60 held-out, disjoint from DEV-60), R-6 1440 (a59164d0…, seeds 42-49 frozen); R-7 BLOCKED-PENDING-IMPLEMENTATION (14A-B-007); all 7 rosters byte-identical on regeneration (determinism verified) |
| 4.11 | Milestone notifications to dependency owners | R0-order §18/§70 | DONE 2026-11-30 | PR #13 comment 7281399458 (roster handoff + S0 + S3); Issue #10 comment 7281407728; PR #11 comment 7281410434 |
| 4.12 | GPU lease acquired after IJ-H2 E01 released; R-0 executed | R0-order §12-13 | DONE 2026-11-30 | **48/48 slots sealed, exactly 48 physical attempts = 48 ledger intents, 0 uncertain/failed, 0 integrity problems**; seal 14:48:09Z, results sha 95d2c4d9…; 1 offline recovery (slot 1, §60, zero new dispatches) after a live crash-after-response fault (fixed red-to-green, commit 4f089f4) |
| 4.13 | R-0 evidence package + wire verification report + behavior acceptance request | R0-order §14-18 | DONE 2026-11-30 | `reports/IJNANO_14A_R0_PHYSICAL_WIRE_VERIFICATION.md`; `evidence/IJNANO/14A/R0/{manifest,dispatch_ledger,slot_classification,behavior_acceptance_request}.json`; passports `atlas/ij_nano/r0_model_reasoning_policy_passports.json`; gates: DIAGNOSTIC_EXECUTION_COMPLETE PASS, BEHAVIOR_ACCEPTANCE REQUESTED (IJEVAL) |
| 2.2 | EAE qualification request for 14A scopes (thinking/budget/schema/grammar/compact-action/reference/adaptive/repeat/Runtime) | §8 | PLANNED | `docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md` + PR #13 comment |
| 3.x | P3 reasoning-budget ladder: policy enforcement verification, roster, execution, Pareto | §9–11 | PLANNED (BLOCKED on EAE scope) | `IJNANO_REASONING_BUDGET_CHARACTERIZED` |
| 4.x | P4 generation-budget ladder: difficult-task panel, execution, outcome-transition matrices | §12–14 | PLANNED (BLOCKED on EAE scope) | `IJNANO_GENERATION_BUDGET_CAUSAL_EFFECT_CHARACTERIZED` |
| 5.x | P5 output protocols O0–O3 + strict final-answer parser + interpretation | §15–17 | PLANNED (BLOCKED on EAE scope) | `IJNANO_OUTPUT_PROTOCOLS_QUALIFIED_AND_CHARACTERIZED` |
| 6.x | P6 larger-model reference 8B/14B × 160 | §18–19 | PLANNED (BLOCKED on EAE scope + memory admission) | `IJNANO_RESIDUAL_CAPABILITY_GAP_CHARACTERIZED` |
| 7.x | P7 adaptive controller: modules, policy input contract, B0–B3 evaluation | §20–22 | PLANNED (AUTH-0 prep now allowed) | `IJNANO_ADAPTIVE_COGNITIVE_BUDGET_GO` |
| 8.x | P8 learnability 8-seed stochastic panel | §23–24 | PLANNED (after protocol recovery) | `IJNANO_MODEL_LEARNABILITY_ATLAS_READY` |
| 9.x | P9 N07 causal pilot A0–A9 + mechanism attribution | §25–27 | PLANNED | `IJNANO_RUNTIME_CAUSAL_MECHANISMS_CHARACTERIZED` |
| 10.x | P10 IJ-SLM/FACTORY coordination + conditional E5 factorial | §28–29 | PLANNED (conditional) | S3−S2−S1+S0 with paired evidence |
| 11.x | P11 Factory Runtime contract + portability vs qualification | §30–31 | PLANNED | `IJNANO_FACTORY_RUNTIME_FOUNDATION_READY` |
| 12.x | Final reports, atlas outputs, gates accounting, RQ answers | §36–38 | PLANNED | `reports/IJNANO_14A_FINAL_REPORT.md` |

## Physical-attempt accounting

Never sums reused slots into physical totals. Executed physical attempts
are appended here per sealed scope as they complete.

| Scope | Planned | Executed | Seal | Notes |
|---|---:|---:|------|-------|
| (48H preserved) E1 A-RQ/B/C/D | 1,920 | 1,920 | SEALED | reused, never re-executed without cause |
| (48H preserved) E2 W1/W2/W3 | 1,920 | 1,920 | SEALED | W0 = exact reuse of E1 LFM3 arms |
| 14A P3 reasoning ladder | 1,080 | 0 | — | BLOCKED pending EAE release |
| 14A P4 generation ladder | 540 | 0 | — | BLOCKED pending EAE release |
| 14A P5 output protocols | 720 | 0 | — | BLOCKED pending EAE release |
| 14A P6 larger-model | 320 | 0 | — | BLOCKED pending EAE release |
| 14A P7 adaptive transfer | 720 | 0 | — | BLOCKED pending EAE release |
| 14A P8 learnability | 1,440 | 0 | — | BLOCKED pending EAE release |
| 14A P9 N07 pilot | 3,600 | 0 | — | BLOCKED pending implementation + EAE |
