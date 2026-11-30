# IJ-SLM-1.2 handoff

Resume Draft PR #9 in the existing research worktree. Use the approved asset root and its pinned Python environment. Run from the worktree with PYTHONPATH set to `src;.`. The baseline and candidate have distinct binary manifests. Use a fresh private output directory per attempt.

```powershell
python scripts/tools/verify_lfm3_ha11_manifest.py
python -m benchmarks.slm10.runtime_closure routing --assets ASSET_ROOT --output PRIVATE_R0
python -m benchmarks.slm10.runtime_closure routing --assets ASSET_ROOT --output PRIVATE_R1 --r1-engine R1_ENGINE --r1-manifest evidence/IJSLM/RUNTIME_CLOSURE/r1-manifest.json
python -m benchmarks.slm10.runtime_closure shortconv --assets ASSET_ROOT --output PRIVATE_SHORTCONV
python -m benchmarks.slm10.runtime_closure positive --assets ASSET_ROOT --output PRIVATE_POSITIVE
```

[Mission order](docs/IJSLM_RUNTIME_CLOSURE_MISSION_ORDER.md) · [Gates](MISSION_STATE_IJSLM_RUNTIME_CLOSURE.json) · [Blockers](BLOCKERS_IJSLM_RUNTIME_CLOSURE.md)
