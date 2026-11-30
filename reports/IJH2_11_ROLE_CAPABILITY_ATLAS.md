# IJH2-1.1 Role Capability Atlas (H03)

Version: 1.0 · 2026-12-01

## 1. Design (frozen before outcomes)

- **Improver panel**: 48 cases — 12 evidence interpretation, 12 valid patch generation, 12 composition/conflict, 12 termination/NO_CHANGE — spanning the 12 procurement families P-A..P-L with bilingual coverage (24 en / 24 zh). Builder: `benchmarks/ij_h2/role_bench.py::build_improver_cases`; grading is deterministic, per-case expected predicates, no model calls needed to grade.
- **Selector panel**: 24 matched cases — 12 clean best, 3 legitimate ties, 3 ambiguous evidence, 3 invalid candidates, 3 baseline-retention. Builder: `build_selector_cases`.
- **Nominal model-driven matrix** (deferred): 3 models (S1 MiniCPM5-2B, S2 LFM3-1.7B, S3 Qwen3.5-2B) × 3 protocols (I0 historical / I2 phase-aware / I1 one-shot) × 48 = 432 role-level slots; separately the deterministic generator (I3) and an admitted larger-model reference (I4); selector panel 24 slots.
- **Admission floors**: preregistered at `configs/ij_h2/role_admission_floors.json` (timestamped BEFORE any outcome observation). Valid JSON alone grants nothing; every hard floor must be met.

## 2. State of measurement

| Measurement | State |
|---|---|
| Bench machinery offline selfcheck (CPU) | DONE — 48/48 improver structure-graded, 24/24 selector-graded (`role_bench.py` main) |
| Deterministic generator (I3) against the bench | DONE — I3 rules produce effective idempotent patches on patch-kind cases; NO_CHANGE on terminate-kind cases (software qualification in `test_improver_recovery.py`) |
| Physical 432-slot matrix + selector panel | **DEFERRED — BLOCKER-IJH2-1.1-A02** (no new formal physical scope without independent review) |
| Admission decisions | **NONE — no outcomes observed yet** (floors registered; matrix not dispatched) |

## 3. Report classes per slot

valid response structure · evidence-grounded diagnosis · applicable patch · actual modification (digest-measured) · semantically correct modification (reported; audited separately) · invalid-edit rejection · correct termination · candidate-selection validity · resource cost (`model_calls`, `tool_calls`, `wall_s`).

## 4. Why the floors are conservative

The E01-1.0 selector failed 69/69 episodes and the raw-model improver failed all 6 archived attempts; the floors are set at levels that distinguish "protocol-recoverable" from "not recoverable at this scale" — e.g., improver structure ≥ 36/48 and actual modification ≥ 12/48 would be unattainable by the historical channel (which produced zero effective edits across the entire campaign), while 48/48 perfection is not required because bilingual and composition cases legitimately vary in difficulty.

## 5. IJ-NANO-1.4A passport consumption (read-only)

The qualified-protocol passports at `<IJNANO>/atlas/ij_nano/r0_model_reasoning_policy_passports.json` (schema `ijnano.14a.r0.passports.v1`, **marked `diagnostic_only: true`** by their issuing lane) are consumed here strictly as diagnostic evidence for model-specific physical behaviors — e.g., MiniCPM5-2B T1 suppression (`t1_class: SUPPRESSED_SERVER_*`, FIELD_ABSENT) vs T0 reasoning-field emission. Per mission H08, T1 suppression and reasoning-budget enforcement remain model-specific physical behaviors: any I4 sizing decision must re-verify these behaviors on this host's stack before relying on them; diagnostic-only passports never substitute for an IJ-H2-scoped authorization.
