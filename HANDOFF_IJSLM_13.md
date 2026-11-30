# IJ-SLM-1.3 handoff

Continue PR #9 in its existing IJ-SLM worktree. Verify the branch and exact remote head before each push. Use the [mission order](docs/IJSLM_13_MISSION_ORDER.md), [mission state](MISSION_STATE_IJSLM_13.json), [ledger](TASK_LEDGER_IJSLM_13.md) and [blockers](BLOCKERS_IJSLM_13.md). The archived software and diagnostic entry points remain in the [IJ-SLM-1.2 handoff](HANDOFF_IJSLM_RUNTIME_CLOSURE.md).

The archived panels replay offline with `python -m benchmarks.slm10.residual_atlas --check` and `PYTHONPATH=src;.`. The [Off diagnostic roster](evidence/IJSLM/13/off-target-roster.json) freezes the witness and controls. Use the pinned Python environment and `python -m benchmarks.slm10.off_residual --runtime r0 --assets ASSET_ROOT --output PRIVATE_RUN` from the research worktree. R1-strict and CPU use distinct `--runtime` values and output directories.

Replay `python scripts/tools/verify_ijslm13.py`, `python -m benchmarks.slm10.residual_atlas --check` and `python -m benchmarks.slm10.semantic_panel_13 --check`. The portable inputs and replay workflow are in the [W7900 handoff](portability/w7900/ijslm13/README.md). The [IJEVAL scope proposal](evidence/IJSLM/13/eae-engineering-request.json) carries exact startup policy and dispatch ceilings.
