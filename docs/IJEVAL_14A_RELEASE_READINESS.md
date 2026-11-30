# IJEVAL 14A Release-Readiness — R-1 / R-2 / R-3 (CPU prep state)

Date: 2026-11-30. EAE HEAD at writing: `57d879a`. Order:
`docs/IJEVAL_MISSION_ORDER_14A_PRIORITY.md` §4.

## Standing rule

The EAE lane never self-authorizes unsupported scopes, and per-scope
formal releases consume IJ-NANO's PREREGISTERED rosters (order: the
Contract Clarity × Reasoning Policy factorial is released only "after
consuming its actual preregistered roster from IJ-NANO"). The panels
below are therefore BLOCKED-PENDING-ROSTER until the IJ-NANO lane
commits its preregistered matched panels; all EAE-side machinery that
can be prepared on CPU is itemized here.

## R-0 — RELEASED (done, 1bff10d)

`N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1`, AUTH-1 diagnostic-only, 48
slots, checksum `452cf6b3…`. Wire evidence returns to EAE for the
SEPARATE observed-behavior acceptance judgment (order §1); formal
policy qualification stays out of scope until R-1.

## R-1 `14A-REASONING-POLICY` (1,080 slots) — BLOCKED-PENDING-ROSTER

- Needs from IJ-NANO: preregistered 60-case matched dev panel per
  policy axis (roster digest + manifest), confirmed reasoning-policy
  ladder identity (T0/T1/T2-64/128/256/512 × 3 models).
- EAE legs: EXISTING qualified dual-path legs are reusable — the
  production/reference semantics depend only on (case, expectation,
  response content); reasoning capture does not change parsing input.
  Per-batch leg mapping as in the 48H pattern (parser{,_b,_c,_d}).
- EAE-side prep still required: acceptance artifact citing R-0's
  returned wire evidence (per-model enforcement classification:
  hard/soft/unsupported) as a prerequisite gate; canary legs already
  cover all families.
- Formal qualification requires: witness + mutation batteries rerun on
  reasoning-captured response bodies (no semantic change expected —
  verify, don't assume), per order §1 "do not grant formal policy
  qualification from command-line help text".

## R-2 `14A-GENERATION-BUDGET` (540 slots) — BLOCKED-PENDING-ROSTER

- Needs from IJ-NANO: the preregistered 60-case difficult-task panel
  (order §12 families: goal extraction, multiple constraints, state,
  dependency recognition, planning, dynamic replanning, error recovery,
  multilingual consistency; MUST include previously-correct regression
  controls), G0/G1/G2 ladder identity (1,024/2,048/4,096).
- EAE legs: unchanged (budget axis is transport-level; outcome-
  transition analysis consumes paired matched verdicts).
- EAE-side prep still required: outcome-transition matrix specification
  (EMPTY→CORRECT etc.) as a preregistered analysis contract before any
  G1/G2 outcome is observed.

## R-3 `14A-OUTPUT-PROTOCOLS` (≤720 slots) — BLOCKED-PENDING-ROSTER + LEGS

- Needs from IJ-NANO: preregistered 60-case matched panel + the
  per-family declared schemas (derived from frozen production parser
  contracts per their output-protocol contract v1).
- EAE legs: NEW parser/evaluator contracts per representation (O1
  json_schema surface, O2 grammar surface, O3 compact-DSL surface)
  must be independently qualified BEFORE release (new modules, witness
  + mutation batteries, GT validation) — the largest remaining EAE-side
  CPU work item. The IJNANO n14a final-answer parser is a CONSUMER
  side-check, not a substitute for qualified production legs.
- Parity rule enforced at release: model-visible task content
  byte-identical across arms; schema declarations carry no answer
  material (order §4 format-only declarations, no leakage); prompt
  clarification and constrained decoding stay SEPARATE interventions.

## Contract Clarity × Reasoning Policy factorial

Release support prepared in principle only: consumes IJ-NANO's
preregistered roster when it exists; factors (clarity declaration vs
reasoning policy) must remain independently interpretable — no
combined single-intervention arms; experimental identities disjoint
from the sealed 48H baseline (new experiment ids, new rosters).

## After the priority scopes

R-5 adaptive budget policy → R-4 larger-model references → R-6
learnability → R-7 NanoAgent mechanisms (order §5), each reusing the
shared EAE infrastructure and released independently as inputs arrive.
Factory business-Oracle development remains a separately tracked work
package and does not gate any release above.
