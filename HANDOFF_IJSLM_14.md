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

While waiting for IJEVAL: P0 is complete (gate + 11 controls, candidate identity verified with
a 480/480 independent recomputation, gate
`IJSLM14_RUNTIME_AND_EXECUTION_INTEGRITY_GO` = PASS with stated limits). The C4 engineering
campaign runner is built and CPU-controlled but dispatches nothing: it refuses without a
verifying release record. When IJEVAL releases a scope: reconcile the actual released record
format to the gate (`benchmarks/slm10/eae_gate.py`, strict `eae.release/1` contract), then run
`python -m benchmarks.slm10.c4_engineering execute --assets ASSET_ROOT
--engine R1_STRICT_ENGINE_DIR --release RELEASE.json --runtime-manifest RUNTIME.json
--weights-manifest WEIGHTS.json --ledger LEDGER.jsonl --revocation REVOCATION.json
--output PRIVATE_RUN` from the worktree with the pinned Python and `PYTHONPATH=src;.`. The
runner meters every provider request through the gate, captures boot-log coopmat evidence,
samples health, runs numerical probes every 10 episodes, checks the unauthorized-execution
canary per episode, and reports PARTIAL with actual workload time if ceilings are consumed
before 3,600 s. Continue the nonblocking Vulkan source track without unauthorized GPU
dispatch. Historical IJ-SLM-1.3 verdicts are immutable; the ordinary Off FAIL stands; the
R1-strict Off scalar candidate remains DIAGNOSTIC_ONLY.

Replay checks: `python scripts/tools/verify_ijslm13.py`,
`python -m benchmarks.slm10.residual_atlas --check`,
`python -m benchmarks.slm10.semantic_panel_13 --check` with `PYTHONPATH=src;.` and the pinned
Python environment from the research worktree.
