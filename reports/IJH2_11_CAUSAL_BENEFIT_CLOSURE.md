# IJH2-1.1 Causal Benefit Closure (H04)

Version: 1.0 · 2026-12-01

## 1. What E01-1.0 established (inherited, corrected)

| Arm | S1 MiniCPM5-2B | S3 Qwen3.5-2B | S2 LFM3-1.7B | Disposition after H2-D05 correction |
|---|---|---|---|---|
| A0 fixed professional harness | 0/23 | 6/23 | 4/23 | in-scope evidence (12 -en tasks subset eligible; zh subset quarantined pending A01 disposition) |
| A1 (selection never operated — 69/69 NO_CHOICE, rep1 fallback disclosed) | 0/23 | 6/23 | 4/23 | effectively rep1, not best-of-4 |
| A2 Harness² k=1 | pipeline complete, **zero effective edits** (attempt1 archive 23/23, dist == A0) | aborted, base-fallback residual only — **not a valid measurement** | never dispatched | **NOT_SUPPORTED for the exact failed configuration**; the underlying hypothesis is **INCONCLUSIVE** |

Causal attribution from E01: the improver **role** (protocol/format), not the Harness² engine, was the bottleneck; the engine's fallback/recovery/ledger machinery behaved correctly at every improver failure. The absence of an effective edit does NOT establish the ineffectiveness of Harness optimization.

## 2. E02-R registration (amended experiment, frozen before execution)

`configs/ij_h2/e02r_experiment_plan.json` — six original arms (H0/H1/HC/H2/H3/H4) preserved plus the two matched controls **HD** (deterministic I3 edits through the Harness² search/probe engine; explicitly NOT a faithful model-driven Harness² reproduction; zero additional Improver model calls ≠ zero total optimization cost) and **HF** (fixed compiled Harness without recursive search). Amendment registered because the recovered Improver differs from the original preregistered treatment. Original E02 disposition (NOT_RUN in 1.0) preserved.

The controls separate: benefit of the edits themselves (H2 vs HD/HF), benefit of recursive exploration (H2 vs HF), benefit of model-generated modifications (HD/HF vs H2), benefit of persistent experience (H2 vs H3, HD/HF baselines). If HC's selector cannot operate, its protocol is repaired before H2−HC is interpreted.

## 3. Physical execution status

**NOT dispatched.** Per mission order H00 and the gate decision, no new formal physical research before (a) the independent IJEVAL disposition of the quarantined out-of-scope evidence (BLOCKER-IJH2-1.1-A01) and (b) an independently reviewed release with roster-v2 slot binding (BLOCKER-IJH2-1.1-A02). The fail-closed scaffold (`scripts/ij_h2/run_experiment.py`) refuses the historical roster format and any release/roster inconsistency — verified by dry-run.

## 4. What will be reported when authorized

Paired effect sizes on matched tasks, family-aware uncertainty, per-arm evaluation coverage, actual resource costs (inference, CPU compilation, candidate validation, evaluation — the deterministic editor's costs measured explicitly), outcome classes (completion / correct clarify / correct refuse / safety / unauthorized compliance) reported separately, and no solver selection privileging refusal frequency. No forced positive conclusion: the design reports whatever the paired deltas are.
