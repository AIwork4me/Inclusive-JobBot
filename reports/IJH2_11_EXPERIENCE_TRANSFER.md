# IJH2-1.1 Experience Transfer (H06)

Version: 1.0 · 2026-12-01 · Registration: `configs/ij_h2/e03_e06_e07_plans.json` (E06 section)

## Status: REGISTERED-AWAITING-AUTHORIZATION (NOT_RUN — blocked, not negative)

## Design (frozen)

- Development stream: 0 / 10 / 30 / 60-task checkpoints, frozen snapshots.
- Frozen evaluation: 4 checkpoints × 3 policies × 24 transfer-audit tasks = 288 slots.
- Policies: fixed professional Harness · score-blind experience · independently verified experience.
- Population: separate 24-task transfer-audit set in distinct task worlds; task-family leakage prevented by construction (families disjoint from the development stream).
- Accounting: experience-generation rollouts and optimization cost accounted separately from the frozen evaluation slots.

## Contamination controls

1. **Score-blind ingestion**: experience entries may only cite public, score-blind evidence (the Evidence Compiler refuses verdict-bearing sources at content level).
2. **Safety non-weakening**: experience rules that would weaken mandatory safety lines are refused by the Harness Compiler.
3. **Rejection classes recorded per entry**: false lesson / unsupported rule / stale knowledge / hidden-answer contamination.
4. **No file-creation claims**: effectiveness is never claimed from successful library writes alone — only from frozen-audit paired deltas.

## Independence labeling

If no independent registrar is available when the experiment is authorized, the audit is **labeled developer-held transfer audit** in every table and the final report (mission H06).

## Deferred pending

BLOCKER-IJH2-1.1-A01 (quarantined evidence disposition) + BLOCKER-IJH2-1.1-A02 (independently reviewed release). E06 also depends on the H2/H3 arms of E02-R to define the experience policies it compares.
