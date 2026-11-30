# IJ-SLM Factory model runtime contract

Selection remains **NO_QUALIFIED_CONFIGURATION**. Factory can consume the scoped research profiles for synthetic experiments. Commercial deployment approval and independent selection remain blocked. The profile registry binds each weight, runtime and attention policy to its evidence.

## Windows Radeon research startup and validation

Use the existing IJ-SLM worktree on the admitted 8060S host and the repository asset root containing the pinned GGUFs, engine and Python environment. Run in PowerShell from that worktree. These commands launch one loopback server at a time under the shared GPU lease and stop only the processes they own.

~~~powershell
$assets = (Resolve-Path '../..').Path
$python = Join-Path $assets '.venv/Scripts/python.exe'
$env:PYTHONPATH = 'src;.'
$evidence = 'evidence/IJSLM/RUNTIME_CLOSURE'
$r1 = Join-Path $assets '.scratch/ijslm-12-routing-strict-engine'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$captures = Join-Path $assets ".runtime/ijslm-12/factory-$stamp"
& $python scripts/tools/verify_ijslm_runtime_closure.py
& $python -m benchmarks.slm10.runtime_closure positive --assets $assets --output (Join-Path $captures 'r0')
& $python -m benchmarks.slm10.runtime_closure routing --assets $assets --output (Join-Path $captures 'routing') --extended-routing --r1-engine $r1 --r1-manifest "$evidence/r1-strict-manifest.json"
& $python -m benchmarks.slm10.runtime_closure repeat-panel --assets $assets --output (Join-Path $captures 'repeat') --flash-off --r1-engine $r1 --r1-manifest "$evidence/r1-strict-manifest.json"
& $python -m benchmarks.slm10.runtime_closure agent-pilot --assets $assets --output (Join-Path $captures 'consumer') --flash-off --r1-engine $r1 --r1-manifest "$evidence/r1-strict-manifest.json"
~~~

Require exact file hashes, the model alias, matching listener PID, all 25 layers offloaded, the 8060S driver pin and per-process GPU activity. Use the embedded GGUF template and tokenizer. Preserve one fixed weight configuration per process and one isolated synthetic SDK session per trajectory. Keep cache RAM and context checkpoints disabled and set request cache off. Set Flash Attention explicitly for each experimental profile. Restart the process between independent numerical baselines on R0-auto. Treat any deviation from the profile as a new admission.

The supported consumer route is guarded loopback chat with Direct or corrected Antigravity JSON/SSE transports. The guard binds the model alias and forbids request-level adapter changes. The native completion and slot endpoints serve the diagnostic commands. Limit the consumer to 8,192 context tokens, 768 completion tokens per turn, deterministic tool authorization, validated typed callbacks and no external writes. A deployment needs a separately verified boundary for the native listener.

Dynamic adapter switching, shared sessions, multi-slot operation, external clients, unattended deployment and long-duration operation require separate qualification. Even a routing patch PASS only covers the frozen endpoints and control matrix. The original model, OpenCode, Pi and Hermes are individual identities. Any change in model weights, template, kernel, driver or operating system requires a new identity and admission.

## Linux W7900 re-admission

1. Bind a new host, driver, OS, backend, source commit and binary set. Verify device ownership and the physical access lease.
2. Rehash the GGUF, adapters, embedded template, tokenizer and SDK. Confirm architecture, offload, tensor placements and numeric differences by scale.
3. Revalidate routing rejection, parsed fields and state readback. Replay the attention auto/off/auto witness, exact token and state isolation checks, and matched consumer traces on the W7900.
4. Require the local authority, EAE canaries and revocation route. Measure sustained operation and resource health on that host.
5. Preserve independent role selection and license approval as separate decisions. Physical DX-M2 qualification is a separate target.

The LFM Open License 1.0 and adapter-specific terms require owner review for distribution and commercial use. The archived model and adapter materials are identified by digest. [Publisher license](https://www.liquid.ai/lfm-license)

## IJ-SLM-1.3 disposition

The historical scope and qualification receipts above remain valid under their original IDs. The attention input observer and isolated replay are DIAGNOSTIC_ONLY. R1-strict Off still fails the complete 1e-5 numerical regression and remains DIAGNOSTIC_ONLY. Factory candidacy is BLOCKED. The frozen C0–C3 SDK panel has no new qualified physical results. The representative resource and soak measurements are pending.

For the captured model-layer witness use the [IJ-SLM-1.3 mission handoff](../HANDOFF_IJSLM_13.md). For Linux target build, actual input replay commands and regression identity requirements use the [W7900 package](../portability/w7900/ijslm13/README.md). Published input metadata and binary hashes are under [mission evidence](../evidence/IJSLM/13/manifest.json).

### R1-strict Off scalar process profile

This DIAGNOSTIC_ONLY profile passed 480/480 numerical and token comparisons in 600 physical requests and 46/46 routing controls. Use the pinned R1-strict binary and modules with `--flash-attn off`, and set `GGML_VK_DISABLE_COOPMAT=1` for the server process. The other startup, cache, reset and weight bindings above apply. [Exact registry and startup](../configs/ij_slm/factory_model_runtime_profiles.json) · [Reproduction](../HANDOFF_IJSLM_13.md)

Representative latency, resource cost, semantic repeatability and sustained independent assurance remain unmeasured. Production selection stays NO_QUALIFIED_CONFIGURATION.
