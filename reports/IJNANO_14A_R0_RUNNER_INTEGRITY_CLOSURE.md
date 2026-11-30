# IJ-NANO-14A — R-0 Runner Integrity Closure (S0)

Order: `docs/IJNANO_14A_R0_MISSION_ORDER.md` (sha256 `ae7d0431…`,
sections 3–11). Audited revision: `87c3057` (red). Repair commit:
`732244b` (green). Experiment:
`N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1` (AUTH-1, checksum `452cf6b3…`,
roster digest `0ad89739…`, EAE pin `1bff10d`, registry generation 6,
max_trials 48).

## 1. Method

Every defect was reproduced or refuted at the audited revision with
CPU-only tests **before** any repair, per order section 3. The red
suite is `tests/ij_nano/test_n14a_r0_runner_integrity.py`: at
`87c3057` it ran 33 tests with **27 red** (8 failures, 19 errors); no
physical request, server or GPU was involved at any point. Repairs
then landed and the suite — extended to 34 tests with tightened
exception-specific negative controls — runs **34/34 green** at
`732244b`. Historical compatibility is proven by unchanged suites:
reasoning-capture 10/10, n03h bootstrap 15/15 (legacy cross-product
plan and legacy-pin subprocess bootstraps unchanged), n03_runner
24/24, and full `tests/ij_nano` discovery **348/348 OK**.

Red-to-green evidence: `evidence/IJNANO/14A/R0_RUNNER_INTEGRITY/
red_green_evidence.json`.

## 2. Defect verdicts

| ID | Verdict at audit | Repair (732244b) |
|----|------------------|------------------|
| R0-D01 roster preservation | CONFIRMED — `execution_plan()` collapsed the 48-slot released roster to 6 reconstructed rows (case × model cross-product), dropping policy, slot and repeat identity | slot-direct plan: released slots ARE the execution rows; `plan_integrity_report` enforces exact equality (slot ids, per-model × per-policy counts) and refuses divergence; legacy single-policy scopes keep the balanced rotation path (bootstrap test unchanged) |
| R0-D02 policy binding | CONFIRMED — campaign-global `reasoning_policy`, transports keyed by model only | `runtime_identity_digest()` over model, weights, adapter, engine binary, backend, template, reasoning mode/budget, generation budget, context, sampling, protocol, renderer; transport registry keyed by the FULL identity; `_bind_transport` refuses any mismatch **before** dispatch; per-config server directories and ports; `--reasoning-policy` CLI demoted to legacy-scopes-only fallback that refuses to contradict a slot-direct roster |
| R0-D03 trial identity | CONFIRMED — `case\|model\|protocol` gave 48 slots 6 unique keys | versioned identity contract: v2 scopes use `case\|model\|protocol\|slotN` plus a canonical `trial_identity_digest` over 21 identity-bearing parameters (roster digest, repeat index, seed, capture id, evaluator id, weight/runtime hashes, sampling …); `SlotAwareDualPathSession` mirrors the identity in the dual-path store; duplicate rejection still applies within a slot; legacy key retained for historical scopes |
| R0-D04 wire evidence | CONFIRMED — `message.get("reasoning_content") or ""` collapsed absent/null/empty; raw envelope discarded | `wire.py`: FIELD_ABSENT / FIELD_NULL / FIELD_EMPTY_STRING / FIELD_NONEMPTY / FIELD_INVALID_TYPE for BOTH `content` and `reasoning_content`; RESPONSE_MISSING / RESPONSE_TRUNCATED; the complete raw request and complete raw response are persisted content-addressed (`artifacts_wire/`) and stripped from result rows; `capture_implement_id = n14a-r0-wire-capture-v1` recorded per trial; missing telemetry is never replaced by zero |
| R0-D05 dispatch accounting | CONFIRMED — up to 3 physical POSTs counted as 1 attempt; no pre-send persistence | `dispatch.py` DispatchLedger: unique intent persisted **before** the send (crash boundary), atomic budget reservation, the 49th dispatch refused under max_trials 48, UNCERTAIN never reclassified as never-executed, R-0 retry allowance = 0 ("a retry is not free"); the retry-undercounting `_submit_with_retry` is removed |
| R0-D06 resume correctness | CONFIRMED — no dispatch-ledger state machine | slot state machine (PLANNED → AUTHORIZED → RESERVED → DISPATCHED → RESPONSE_RECEIVED → EVALUATED, plus FAILED/QUARANTINED/UNCERTAIN/BLOCKED/VOID); `resume_integrity_check` refuses roster-digest, experiment-id or capture-identity drift, reconciles the ledger-authoritative attempt counter, marks dispatched-without-response intents UNCERTAIN, voids provably-unsent reservations (budget restored), and refuses any UNCERTAIN slot credited as completed |
| R0-D07 EAE integration | PARTIAL — real pin + checksum gate already present at `87c3057`; consumer `recheck()` consulted only a local set; `admission()` verified the wrong pin revision | `provider.recheck()` now delegates to the pinned durable `recheck_execution_authorization` (verified present in all six pins): revocation after issuance refuses dispatch even with an empty local set — demonstrated in a real bootstrap subprocess at the audited HEAD (ACCEPTED_AFTER_REVOCATION, exit 3) and refused at `732244b`; `admission()` verifies the **scope** pin `1bff10d` (204/204 files) instead of the module default `a50c3c5` and records the roster digest |

## 3. Acceptance gate evidence (order section 11)

| # | Requirement | Evidence |
|---|-------------|----------|
| 1 | Exact authoritative roster preservation | `plan_integrity_r0.json`: equality EXACT, 48 == 48, per-model-policy counts = released |
| 2 | Exact 48-slot logical membership | same artifact (`released_slots == planned_rows == 48`) |
| 3 | Unique complete slot identities | 34/34 suite incl. all-48-keys-unique + identity-digest parametrized movement |
| 4 | Per-slot reasoning-policy binding | D02 tests: construction uses the slot policy; mismatch refusal pre-dispatch |
| 5 | Actual effective configuration verification | transport identity computed from recorded launch config; actual flags recorded per trial (`launch_flags` in telemetry + `session.json` witness); physical confirmation remains S1's wire gate |
| 6 | Lossless wire evidence preservation | raw request + raw response persisted content-addressed; round-trip fields tested |
| 7 | Missing vs null vs empty distinction | field-state tests across all five states, both channels |
| 8 | Accurate physical attempt accounting | ledger counts every attempt; 48-limit refusal; retry-not-free |
| 9 | Atomic dispatch-limit enforcement | `DispatchBudgetExhausted` on 49th; reservation persisted atomically |
| 10 | Safe interruption and resume | VOID/UNCERTAIN reconciliation tests; drift refusal tests; contamination guard |
| 11 | Real EAE authorization integration | `checksum_reproduction.json`: fresh issuance at pin `1bff10d` reproduces `452cf6b3…` exactly (204 files verified, cert `bd41edfb6fd7c004`) |
| 12 | Authoritative revocation enforcement | subprocess negative control: durable recheck refuses a revoked certificate post-issuance; `512efb617a9cb4c8` stays revoked (registry gen 6) |
| 13 | N03/N03H regression compatibility | 10/10 + 15/15 + 24/24; discovery 348/348 |
| 14 | Fail-closed publication behavior | scan_sensitive + publish_check PASS (0 findings) before each commit |

## 4. Gate

`IJNANO_14A_R0_RUNNER_INTEGRITY_GO` = **GRANTED (2026-11-30, S0
scope)** — CPU controls establish software readiness only. Per the
order: actual physical behavior (reasoning suppression, budget
enforcement, template behavior) remains the NEXT independent gate —
S1 wire verification against the released 48-slot roster, ≤ 48
physical dispatches, no retry allowance.

Evidence: `evidence/IJNANO/14A/R0_RUNNER_INTEGRITY/`
(`plan_integrity_r0.json`, `checksum_reproduction.json`,
`red_green_evidence.json`).
