# IJ-NANO-14A Downstream Roster Handoff v1 (order §19-20)

To: IJEVAL lane (PR #13 — evaluation qualification authority).
From: IJ-NANO-1.4A (PR #11). Date: 2026-11-30.
Purpose: eliminate the qualification waiting cycle — the executable
slot-level rosters for the downstream scopes are frozen and published
NOW, before R-0 physical execution, so IJEVAL can independently verify
membership and issue exact scope-bound releases without waiting.

Machine rosters (canonical JSON, `roster_sha256` over the `slots`
array, generator `scripts/ij_nano/14A/generate_downstream_rosters.py`,
deterministic — re-running reproduces byte-identical digests):

| Scope | Experiment ID | File | Slots | roster_sha256 |
|---|---|---|---:|---|
| R-1 reasoning policy | `N14A-R1-REASONING-POLICY-v1` | `evidence/IJNANO/14A/rosters/r1_reasoning_policy_roster.json` | 1,080 | `1502bb902cc94dcb…` |
| R-2 generation budget | `N14A-R2-GENERATION-BUDGET-v1` | `evidence/IJNANO/14A/rosters/r2_generation_budget_roster.json` | 540 | `3d346494985fd3b9…` |
| R-3 output protocols | `N14A-R3-OUTPUT-PROTOCOLS-v1` | `evidence/IJNANO/14A/rosters/r3_output_protocol_roster.json` | 720 | `7c7491d4de9de587…` |
| Contract Clarity factorial | `N14A-CC-CONTRACT-CLARITY-FACTORIAL-v1` | `evidence/IJNANO/14A/rosters/contract_clarity_factorial_roster.json` | 720 | `6da7039957beb708…` |
| R-4 larger-model reference | `N14A-R4-LARGER-MODEL-REFERENCE-v1` | `evidence/IJNANO/14A/rosters/r4_larger_model_reference_roster.json` | 320 | `dfbe836c2ff0848a…` |
| R-5 adaptive transfer | `N14A-R5-ADAPTIVE-POLICY-TRANSFER-v1` | `evidence/IJNANO/14A/rosters/r5_adaptive_policy_transfer_roster.json` | 720 | `2c29dcd07e932659…` |
| R-6 learnability | `N14A-R6-LEARNABILITY-ATLAS-v1` | `evidence/IJNANO/14A/rosters/r6_learnability_atlas_roster.json` | 1,440 | `a59164d067c30666…` |

R-7 (`N14A-R7-N07-RUNTIME-MECHANISMS`, nominal 3,600) is NOT frozen
here: its arm definitions must be verified from the registered N07
contract after the N06B/C runtime-mechanism implementation (order
§44-45) — publishing a slot roster before those contracts exist would
be an aggregate-count submission without executable membership, which
§20 forbids. BLOCKED-PENDING-IMPLEMENTATION, recorded in
`BLOCKERS_IJNANO_14A.md`.

(Full digests are in each file's `roster_sha256` field; verify with
`sha256(canonical JSON of "slots")` per the generator.)

## Panels (registered HERE for the first time)

No earlier 60-case panel file existed; the nominal populations of
`MISSION_STATE_IJNANO_14A.json` are respected exactly.

- **DEV-60** (R-1, R-3): 12 P1-priority primitives (C02, C04, C15,
  C17-C24, C30) × {en, zh} × pinned-canonical file-order indices
  0+1 (48) + six Batch-A anchors (C01, C03, C05-C08) × {en, zh} ×
  index 0 (12). The first C02-en case is `n03-C02-project-d00` — the
  same case as the released R-0 probe (canonical-order continuity).
- **DIFF-60** (R-2): the 48 DEV-60 priority cases + one sealed-
  difficulty case per priority primitive (lowest canonical en index
  ≥ 2 failing for ≥ 2 of 3 sealed original-model trials; all 12
  resolved at index 2: `*-d04`). Difficult panel ≠ random sample of
  the 3,840 population; never extrapolated without a sampling design.
- **CC-60** (factorial): 8 order-named priority primitives (C02,
  C04, C15, C17, C19, C22, C23, C24) × {en, zh} × indices 0+1+2
  (48) + six anchors × {en, zh} × index 0 (12).

## Frozen facts common to all four rosters

- Dataset: `pinned_full @ eae pin 1bff10d`
  (`dataset_sha256` in each file). Sealed-verdict join: OUR OWN E1
  48H classifications, used ONLY for regression-control annotation
  (`regression_control: true` = all three sealed models CORRECT —
  162/1,080 R-1 slots) and R-2 difficulty selection. No hidden
  answers are exposed anywhere.
- Sampling: temperature 0, seed 42 (frozen); generation budget per
  slot; reasoning policy per slot; protocol per slot.
- Execution limits: dispatch budget = slot count, retry allowance 0
  (a retry is not free — order §8).
- Evaluation: independently qualified dual-path legs per
  representation; reasoning fragments never count as answers; no
  semantic repair; raw evidence = lossless wire capture
  (`n14a-r0-wire-capture-v1` or successor).
- Applicability discipline: every released identity field is
  preserved per slot; inapplicable combinations are RETAINED and
  marked (`applicability` field), never silently removed (order
  §19). R-1 slots are `APPLICABLE_PENDING_R0_WIRE`; R-3 slots are
  `APPLICABLE_PENDING_CONTRACT_QUALIFICATION`; factorial D2/D3 arms
  carry `EFFICIENT_POLICY_FROZEN_AT_R1_CLOSE` — the efficient policy
  will be selected from R-1 development evidence and frozen BEFORE
  any factorial treatment outcome is examined.

## Dependencies (order §21 priority)

1. R-0 behavior acceptance (IJEVAL judgment on the 48-slot wire
   diagnostic) — per-model policy applicability for all rosters.
2. R-1 release (this roster) — also freezes the factorial's D2/D3
   policy after development analysis.
3. R-2 release (this roster; G0 arm pairs with R-1's T0/1024 rows
   for the causal contrast — exact matched reuse, never re-run and
   never double-counted).
4. R-3 release (this roster; comparator slots for constrained-
   decoding attribution are preregistered as O1c/O2c FOLLOW-ON slots
   requiring explicit EAE qualification — never silently added).
5. Contract Clarity factorial release (this roster).

Requested next step for IJEVAL: verify roster membership + digests,
then issue the exact scope-bound release for R-1 (checksum + pin per
the standing rules) so execution can start immediately after R-0
behavior acceptance.
