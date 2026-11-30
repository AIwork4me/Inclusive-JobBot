# IJ-SLM-1.4 handoff

Continue PR #9 in the existing IJ-SLM worktree (`.scratch/ij-slm-1.0`, branch
`codex/ij-slm-1.0`). Verify the branch and exact remote head before each push. Use the
[mission order](docs/IJSLM_14_MISSION_ORDER.md), [mission state](MISSION_STATE_IJSLM_14.json),
[ledger](TASK_LEDGER_IJSLM_14.md) and [blockers](BLOCKERS_IJSLM_14.md).

The [progressive EAE release request](docs/IJSLM_14_EAE_PROGRESSIVE_RELEASE_REQUEST.md) covers
S1–S6 with machine-readable bindings in
[evidence/IJSLM/14/eae-progressive-release-request.json](evidence/IJSLM/14/eae-progressive-release-request.json).
S1 (C4 one-hour engineering) was additionally requested standalone on 2026-11-30
(PR #13 comment 7280581858). All dispatches remain blocked until IJEVAL releases a scope and
the live authority certificate verifies.

While waiting for IJEVAL: finish P0.2 Runner integrity (integrated CPU negative controls,
actual Runner path — not mocked authorization objects), finish P0.3 candidate verification
(effective environment inheritance, recomputed predicates from retained arrays), prepare the
C4/C5 execution assets, and continue the nonblocking Vulkan source track without unauthorized
GPU dispatch. Historical IJ-SLM-1.3 verdicts are immutable; the ordinary Off FAIL stands; the
R1-strict Off scalar candidate remains DIAGNOSTIC_ONLY.

Replay checks: `python scripts/tools/verify_ijslm13.py`,
`python -m benchmarks.slm10.residual_atlas --check`,
`python -m benchmarks.slm10.semantic_panel_13 --check` with `PYTHONPATH=src;.` and the pinned
Python environment from the research worktree.
