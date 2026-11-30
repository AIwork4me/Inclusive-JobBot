# HANDOFF_IJH2

Where IJ-H2-1.0 stands and how to resume.

## Current state (FINAL, campaign closed 2026-12-01)

- Worktree: `<WORKSPACE>/IJH2/H2`, branch `mission/ij-h2-1.0-harness2-360-jobbot-validation`, base `f0328a5` (IJEVAL PR #13 tip).
- Upstream: `<WORKSPACE>/IJH2/upstream/harness2` @ `6868817518876de8fd170c6a8354daca273b6191` (clean, no local edits; patches live in this repo under `patches/ij_h2/`).
- Campaign deadline (frozen): 2026-11-30T23:22:30Z (local 2026-12-01 07:22:30 +0800). Reporting boundary: 22:22:30Z (local 06:22). No resets.
- GPU: campaign physical work COMPLETE (E01 3 solver blocks + A2 improver diagnostics E05B/E05C under releases a426ad8d->8fe01952->b287d9ee lineage); all servers stopped; no lease held.
- E01 definitive: A0/A1 complete for S1/S3/S2 (S3 Qwen3.5-2B best at 6/23 with safe-leaning profile; S1 MiniCPM5-2B 0/23 with 4 unauthorized compliances); A2 improver-role INOPERABLE for all local identities tested (6 archived attempts incl 8B and Pi-LoRA diagnostics).

## Resume instructions

1. Read `MISSION_STATE_IJH2.json` (gates), `TASK_LEDGER_IJH2.md` (progress), `BLOCKERS_IJH2.md` (open blockers).
2. Preregistration: `configs/ij_h2/experiment_plan.json` — do not change sample sizes after interim outcomes.
3. Wave A (CPU): E00 upstream audit/demo/tests → M01 adapter → M02 worlds/panels/EAE qualification.
4. Wave B (physical, needs B-IJH2-001 resolved): E01 screen → E02 causal → E03/E04/E05 matched blocks, breadth before scale.
5. Waves C/D as budget allows; reserve the final 60 minutes regardless of state.
6. Commit discipline: scan_sensitive redaction, ledger/state updates, regression tests, small commits, normal push, verify remote SHA.

## Do-not-do list

- Never edit sources of a running sibling experiment; single-writer per worktree; sibling worktrees are read-only for this mission.
- Never reuse IJ-NANO R-0 authorization for Harness².
- Never let shell pipelines mask nonzero failures (no `|` masking on gates).
- Never count soak repeats as independent business observations; never treat rollouts as independent tasks.

## IJ-H2-1.1 H00 closure (2026-12-01)

All five evidence-integrity defects H2-D01..D05 CONFIRMED, repaired red-to-green, and reconciled in `reports/IJH2_11_EVIDENCE_INTEGRITY_RECONCILIATION.md` (machine-readable: `evidence/IJH2/11/`). Gate `IJH2_11_EXECUTION_INTEGRITY_GO` granted conditionally: software/CPU work may proceed; any NEW formal physical scope needs the independent IJEVAL disposition of the quarantined out-of-scope zh evidence (BLOCKER-IJH2-1.1-A01) and an independently reviewed release (BLOCKER-IJH2-1.1-A02) — the E01-1.0 authorization is not reusable for E02+. New enforcement surfaces: `benchmarks/ij_h2/roster_enforcement.py` (released-roster slot binding + durable cross-process journal), rewritten `benchmarks/ij_h2/improver_channel.py` (read-only selector/experience, ok-semantics, ambiguity rejection, raw telemetry), score-blind `solver.transcript_markdown` default, runner consuming released slots only with in-run canary/breaker. Tests: `tests/ij_h2/test_execution_integrity.py` (28) + `test_worlds.py` (12). The historical final report is preserved; corrections are versioned (H2-D05 §6).
