# IJ-NANO-14A — R-0 Physical Wire Verification (S1)

Date: 2026-11-30 (sealed 14:48:09Z). Experiment:
`N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1` (AUTH-1, diagnostic only).
Order: `docs/IJNANO_14A_R0_MISSION_ORDER.md` §12–18. Runner at
`4f089f4` (S0 closure + live fault-recovery repair). Gate status:
`IJNANO_14A_R0_DIAGNOSTIC_EXECUTION_COMPLETE` = **PASS** (this
report); `IJNANO_14A_R0_BEHAVIOR_ACCEPTANCE` = REQUESTED from IJEVAL
(never self-signed).

## 1. Execution accounting (order §8/§53/§56 — exact)

| Measure | Value | Evidence |
|---|---:|---|
| Released dispatch limit | 48 | release.json `dispatch_limits.max_trials` |
| Physical attempts (ledger intents) | **48** | `evidence/IJNANO/14A/R0/dispatch_ledger.json` |
| Completed logical slots | **48/48** | seal.json `trials=48`, all dispositions `EVALUATED` |
| Uncertain / failed dispatches | 0 / 0 | ledger states: 48 × `RESPONSE_RECEIVED` |
| Offline recoveries (order §60) | 1 | slot 1: crash-after-response-receipt fault; completed from the preserved wire artifact with **zero** new dispatches (`recovered_from_wire_artifact: true`, original intent `66d5eb77ed944588`) |
| Integrity problems at seal | 0 | seal.json `integrity_problems: []` |
| Results digest | `95d2c4d92710c5f9…` | seal.json |

The released limit was consumed **exactly** — a retry is not free,
and none was taken. The single recovery consumed no additional
allowance.

## 2. T1 thinking-disabled (order §14) — per model

**Wire fact (all 3 models × both probes):** `--reasoning off`
removes the reasoning channel at the SERVER level: every T1 slot
shows `reasoning_content = FIELD_ABSENT` while the answer channel is
still produced (MiniCPM ctok 58–117 finish=stop; Qwen 158–181
finish=stop; LFM3 206–1024). No think-tag reasoning was found inside
any T1 `message.content` (rule HIDDEN_BY_EXTRACTION never fired).

| Class | n/9 | Meaning |
|---|---:|---|
| `SUPPRESSED_SERVER_LEVEL_TOKEN_TELEMETRY_UNAVAILABLE` | 9 | suppression operative on the wire; token-grade "zero reasoning tokens generated" is **NOT_ESTABLISHED** — the pinned b12359 usage block carries no reasoning-token counters (limitation recorded; never assumed zero) |

Per §14: A is *partially* established (channel absent on the wire,
extraction ruled out via raw-response inspection); the D-class
"unsupported" is REFUTED (the flag is accepted and effective). The
token-level corroboration requires either an exposed counter or a
targeted follow-up diagnostic — recorded as a remaining uncertainty,
not silently closed.

## 3. T2-N reasoning budgets 64/128/256/512 (order §15)

**Observed (all bounded slots):** reasoning content is present and
its length scales monotonically with N per model — MiniCPM ≈ 245–288
chars @64 → 441–554 @128 → 839–1055 @256 → 1281–2053 @512; LFM3 and
Qwen show the same ladder. The **matched-T0 baseline** (unrestricted)
produced 1775–4234 chars on the same probes — far beyond every
bounded cap — so the boundary is *exercised* in the bounded slots.

Token-grade classification: **NOT_ESTABLISHED** (`TOKEN_TELEMETRY_
UNAVAILABLE`, 30/30 slots) — the runtime exposes no per-channel token
counters, and retokenized estimates are never substituted (order §7).
Secondary **char-provenance layer** (explicitly labelled: chars are
not tokens; ~4 chars/token upper bound):

| Char-layer class | n/30 |
|---|---:|
| `BOUNDING_CHAR_PROVENANCE` (trace ≤ 4·N while matched T0 > 4·N) | 15 |
| `OVERRUN_CHAR_PROVENANCE` (trace > 4·N — heuristic edge cases, e.g. 2053 vs 2048 chars at N=512: within the estimator's error, NOT a demonstrated budget violation) | 7 |
| `TOTAL_BUDGET_BOUND_FIRST` (finish=length @1024 before the reasoning cap engages) | 2 |
| `NOT_ESTABLISHED_CHARS` (boundary never exercised — T0 also fits) | 6 |

Honest summary per §15: budget bounding is **OBSERVED at char
granularity with exercised boundaries**; the HARD vs SOFT distinction
is **NOT_ESTABLISHED** until token-grade telemetry exists. No model
is claimed to hard-enforce.

## 4. T0 default thinking — the A1 mechanism reproduced live (order §16)

LFM3-1.7B and Qwen3.5-2B default-thinking traces **exhaust the
1,024-token total budget** on these probes (reasoning 4234 / 3810
chars, finish=length, final content EMPTY — 2 of 3 T0 slots each);
MiniCPM5-2B completes within the budget (finish=stop, 405–761
tokens). This is the 48H A1 budget-exhaustion mechanism reproduced
live under the new lossless capture — with the reasoning channel now
preserved (`artifacts_reasoning/`, digests on every row), exactly the
evidence the sealed campaign lacked. Budget-exhaustion transition
behavior: empty final answer (A1 shape); no partial-answer corruption
observed. **Diagnostic probes only — no accuracy ranking is drawn
from R-0 (order §16).**

## 5. T1 interaction with exhaustion

T1 removes the exhaustion for MiniCPM and Qwen (short content,
finish=stop) and for LFM3 shifts the bound to the content itself (1
of 3 T1 slots still finish=length with content present — the answer
alone fills the budget on that probe).

## 6. Repeat stability (preregistered repeats)

All **12 released repeat pairs** (T2-256/C02, T2-512/C04, T0/C02,
T1/C04 × 3 models) produced **byte-identical responses** (reasoning
content, final content, finish reason, completion tokens) — temp 0 /
seed 42 determinism at the wire level.
`evidence/IJNANO/14A/R0/manifest.json → repeat_stability`.

## 7. Per-model protocol passports

`atlas/ij_nano/r0_model_reasoning_policy_passports.json` — per model:
policy → observed field states, reasoning lengths, completion tokens,
finish reasons, classification layers. Missing values are explicit
(`null`); nothing is visualized or recorded as zero where evidence is
absent (order §67).

## 8. Remaining uncertainties (handed to IJEVAL verbatim)

1. Token-grade reasoning counters absent on this runtime → the
   token-level claims (T1 zero-token suppression; T2 hard-vs-soft)
   are NOT_ESTABLISHED. A targeted follow-up diagnostic (e.g.,
   streaming token accounting or template-level instrumentation)
   would close this — separately requested, NOT part of R-0.
2. Char-layer OVERRUN cases (7) are estimator-edge artifacts, not
   demonstrated violations.
3. Two probes × three models: no capability ranking, no formal
   cognitive claims (order §16).

## 9. Evidence index

- `evidence/IJNANO/14A/R0/manifest.json` — run manifest, accounting,
  repeat stability, telemetry limitation
- `evidence/IJNANO/14A/R0/dispatch_ledger.json` — 48 intents,
  pre-send persisted, exact budget consumption
- `evidence/IJNANO/14A/R0/slot_classification.json` — per-slot wire
  facts + both classification layers
- `evidence/IJNANO/14A/R0/behavior_acceptance_request.json` — the
  IJEVAL acceptance request
- run workdir `runs/n03h/N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1/` —
  `results.jsonl` (48 rows), `artifacts_wire/` (48 raw
  request+response artifacts), `artifacts_reasoning/`, `seal.json`,
  `admission.json`, server witnesses (`server/<model>-<policy>/
  session.json` with actual launch flags), `campaign_state.json`,
  `slot_states.json`
- admission: RX 7900 XTX (driver 32.0.21030.2001), pin `1bff10d`
  verified 204/204 files, engine/weight digests recorded

Gate: `IJNANO_14A_R0_DIAGNOSTIC_EXECUTION_COMPLETE` = **PASS** ·
`IJNANO_14A_R0_BEHAVIOR_ACCEPTANCE` = **REQUESTED (IJEVAL)** ·
`IJNANO_14A_R1_FORMAL_AUTHORIZATION` = **REQUESTED (IJEVAL)**.
