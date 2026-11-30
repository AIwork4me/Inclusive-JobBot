# IJ-NANO-14A EAE Qualification Request v1

To: IJEVAL lane (PR #13 — evaluation qualification authority).
From: IJ-NANO-1.4A (PR #11). Date: 2026-11-30.
Rules honored: single EAE authority; EAE shared infrastructure reused;
no new evaluator authority; no authorization for new protocols inferred
from the old 1,024-token chat certificates; per-scope released
checksums under per-scope pins; authoritative revocation rechecked
before every affected dispatch.

Context: `reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md` (P1, PASS)
establishes the failure mechanisms the requested scopes will measure.
Runtime contract: `docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md` (the
pinned-runtime policy surface the scopes must qualify). Platform:
`evidence/IJNANO/14A/platform_verification.json`.

## R-0 (AUTH-1, gating): reasoning-policy wire-verification diagnostic

Small diagnostic panel (48-slot scale is sufficient) verifying, per
model (MiniCPM5-2B, LFM3-1.7B, Qwen3.5-2B): T1 thinking suppression,
T2-N reasoning-budget enforcement and its interaction with the total
`max_tokens` cap, `finish_reason` accounting, `reasoning_content`
extraction with the extended capture. Purpose: runtime-contract
verification (order §9), not benchmark trials. Gates every P3/P4
dispatch. Consumes the runner capture extension (new transport
identity — the contract document binds it).

## R-1 `14A-REASONING-POLICY` (AUTH-2, P3)

Thinking-disabled chat (T1), bounded-thinking chat (T2-64/128/256/512),
default-thinking anchor (T0) × 3 models × 60 matched development cases
= 1,080 slots. Requirements: production parser/evaluator legs must
score final-answer-only semantics under reasoning capture (reasoning
fragments never count as answers); dual-path legs qualified for
reasoning-captured response bodies; matched-case roster preregistration
before outcomes.

## R-2 `14A-GENERATION-BUDGET` (AUTH-2, P4)

Total-generation-budget variants (1,024 / 2,048 / 4,096) × 3 models ×
60-case preregistered difficult-task panel (goal extraction, multiple
constraints, state, dependencies, planning, replanning, error recovery,
multilingual consistency; includes previously-correct regression
controls) = 540 slots. Outcome-transition matrix analysis is in scope
(EMPTY→CORRECT etc.); budget-exhaustion remains the immediate-cause
classification, never evidence of latent correctness.

## R-3 `14A-OUTPUT-PROTOCOLS` (AUTH-2, P5)

Schema-constrained decoding (O1), grammar-constrained completion (O2),
compact structured action output (O3) vs native chat (O0) × 3 models ×
60 matched cases ≤ 720 slots. Each new parser contract (JSON-schema
surface, GBNF surface, compact-action DSL) needs independently
qualified production legs + strict final-answer extraction (reject
multiple competing answers, duplicate keys, truncated-as-complete,
unknown fields, non-finite values; no silent semantic repair).
Where an output schema genuinely changes the task definition, a
separate estimand is declared (order §15). Motivating evidence: P1
established 690 parse-loss trials concentrated on undeclared output
contracts (category E) — the O-ladder measures whether DECLARED
contracts recover them, without granting any treatment hidden clues.

## R-4 `14A-LARGER-MODEL-REFERENCE` (AUTH-2, P6)

Reference evaluation of the pinned 8B (Qwen3-8B-Q8_0) and 14B
(Qwen3-14B-Q8_0) models over the previously registered 160 matched
development cases = 320 slots. Admission battery (identity, context
capacity, memory, actual offload) precedes dispatch; the actually
admitted configuration is reported per model; no full-GPU-residency
claim without evidence. Reference models are benchmark subjects, not
ground-truth authorities.

## R-5 `14A-ADAPTIVE-POLICY` (AUTH-2, P7)

Adaptive budget policy evaluation (B0 fixed default / B1 fixed
thinking-disabled / B2 best frozen bounded / B3 capability-aware
adaptive) × 3 models × 60-case transfer-audit population = 720 slots.
The adaptive policy is tuned on development evidence and frozen BEFORE
the transfer audit; the policy input contract (inference-time
observables only — model identity, public task category, output
representation, input length, visible constraint count, tool count,
observable dependency depth, permitted prior state, resource
availability) is enforced by construction; the transfer population is
never used for post-hoc policy selection.

## R-6 `14A-LEARNABILITY` (AUTH-2, P8)

Repeated stochastic learnability: 3 models × 60 development cases × 8
independently seeded attempts = 1,440 slots with qualified sampling
configurations (actual seeds/temperatures recorded). Executes only
after applicable protocol recovery (P3–P5). 8/8, 1–7/8, 0/8
classification with protocol/runtime-addressable failure separation;
GRPO-candidate verification per order §24; no weight modification.

## R-7 `14A-N07-RUNTIME-MECHANISMS` (AUTH-2, P9)

NanoAgent Runtime causal pilot (arms A0–A8 + A9 where genuinely
applicable; nominal 3 models × 10 × 120 = 3,600 slots before
applicability exclusions and exact reuse). Requires qualification of
the Runtime mechanism contracts (dependency-aware tool router,
state-dependent grammar, provenance-aware slot binder, typed state,
bounded recovery, conditional action graph, deterministic goal
predicate) as evaluation-affecting components with independent
semantic verification per mechanism — new task environments, per the
standing IJEVAL note that these scopes need the campaign-side runtime
contracts first; this document plus the 14A runtime modules are those
contracts. Arm definitions verified from the latest registered N07
contract before release; nothing silently redefined.

## Standing requests

- Per-scope released checksums (one pin per scope; a scope is
  consumable only where its checksum reproduces).
- Continuous full-family canary integration per checkpoint policy.
- AUTH-3 remains blocked by design; the 960-slot confirmation
  population stays closed.
- Coordination boundary: this lane treats IJEVAL as read-only; all
  requests and responses go through GitHub (PR #13 / Issue #10) and
  immutable committed handoffs.

Priority order if releases are staged: R-0 → R-1 → R-2 → R-3 → R-5 →
R-4 → R-6 → R-7 (order §32).
