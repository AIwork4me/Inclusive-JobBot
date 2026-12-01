# IJ-SLM-1.4 mission order — Semantic reliability, Adapter benefit and Factory runtime qualification

Frozen at `a518f72633aacdd8ed04bf8768680e80c8d1bda7` (branch `codex/ij-slm-1.0`, PR #9).
Authority: IJEVAL PR #13. Platform: native Windows, AMD Ryzen AI MAX+ PRO 395, Radeon 8060S,
gfx1151, 128 GB unified memory, pinned llama.cpp b12359, Vulkan.

## 0. Mission identity

Convert the IJ-SLM-1.3 diagnostic candidate (`R1-strict-off-scalar`, `DIAGNOSTIC_ONLY`) into a
genuinely evaluated, independently qualified Factory Runtime candidate. Priorities: semantic
reliability, Pi (HA-P) adapter benefit, resource efficiency, engineering stability.

Do not restart IJ-SLM-1.3, do not repeat sealed numerical matrices without scientific
justification, do not create a replacement branch or PR.

## 1. Preserved IJ-SLM-1.3 evidence

720 sealed transfer trajectories; 6,600 sealed TC-V3 trials; core 8,250/36,550 progress;
Gemma 1,650-slot scope; 2,400 historical numerical requests; 1,920 historical numerical
comparisons; 96 recovered historical Off failure arrays; 144 Direct/SDK trajectories; 119 SDK
callback bindings; 208 ShortConv snapshots; historical and scalar routing-control matrices;
the 600-request numerical candidate panel. Historical verdicts are not altered:

- Ordinary Flash Attention Off retains its historical numerical FAIL.
- The exact R1-strict Off scalar profile has a scoped numerical PASS (480/480 pairs,
  max |logprob delta| 0.0) and remains `DIAGNOSTIC_ONLY` until further gates genuinely pass.
- Protected confirmation and commercial selection remain blocked unless separately authorized.

## 2. Research questions

RQ1 improved numerical repeatability → improved SDK trajectory repeatability?
RQ2 does the scalar runtime preserve or improve task correctness?
RQ3 does the Pi adapter retain its observed SDK benefit under the stable runtime?
RQ4 can Pi reduce model calls, generated tokens and latency per verified correct task?
RQ5 cost of disabling cooperative matrix?
RQ6 representative SDK workloads sustained for 1, 8 and 24 hours?
RQ7 which runtime profiles can be handed to IJ-FACTORY and IJ-H2?
RQ8 Vulkan source-level root cause without delaying application research?

## 3. Phases

- **P0** independent qualification and runner integrity: reconcile the EAE request, verify the
  exact Runner authorization path with integrated CPU negative controls, verify the exact
  numerical candidate (binary, DLLs, weights, driver, GPU, context, cache, sampling, seed 7107,
  environment inheritance — not the environment string alone). Recompute numerical comparison
  predicates from retained arrays independently of reported PASS summaries; state verification
  limits where raw arrays are unavailable. Gate `IJSLM14_RUNTIME_AND_EXECUTION_INTEGRITY_GO`.
- **P1** C4 engineering admission: only after independent release. Four frozen synthetic
  development tasks, minimum uninterrupted 3,600 s, at most 60 SDK episodes and 240 provider
  requests, enforced independently. If ceilings are consumed before one hour: stop dispatch,
  preserve actual workload time, report partial coverage, request an exact extension. Never
  idle the GPU and call it a completed soak. Capture process health, memory, identities,
  numerical and semantic canaries, state isolation, latency distribution, timeouts, restarts,
  unauthorized execution, memory growth, actual elapsed workload time. Authoritative revocation
  checks before provider dispatch. Gate `IJSLM14_C4_ENGINEERING_1H_GO`.
- **P2** priority C4/C5 semantic and adapter comparison on the frozen 120-task roster
  (12 families): initial 120×2 = 240 episodes; repeated stability 30×5×2 = 300 episodes on the
  frozen 30-task subset. Identical task worlds, public information, SDK implementation,
  corrected provider JSON, inference and sampling policy, context budget, tool contracts,
  model-call limit, tool-call limit and independent evaluation semantics. Fixed adapter
  processes; no dynamic adapter switching unless separately qualified. Evaluate actual world
  state independently; never accept model self-reports. Report within-task repeatability
  separately from independent-task accuracy; a consistently incorrect output is repeatable but
  not reliable. Paired C5−C4 effect with family-aware confidence interval; the historical
  +9.30 pp Pi SDK benefit stays historical. Gates
  `IJSLM14_SCALAR_SEMANTIC_RELIABILITY_CHARACTERIZED`, `IJSLM14_PI_BENEFIT_CHARACTERIZED`.
  A negative result is a valid characterization.
- **P3** full runtime × adapter causal matrix: six registered arms C0–C5; 720 initial + 900
  stability nominal = 1,620 episodes; C4/C5 contribute 540 slots, C0–C3 contribute 1,080 under
  specifically authorized research-control scopes only. Six-arm design, not a complete
  factorial; do not estimate unmeasured interaction cells. For matched semantic divergences
  identify the earliest observed difference (provider output, parsed action, typed arguments,
  SDK callback, tool observation, state transition, termination, evaluation); do not infer that
  a numerical change caused a semantic change without evidence. Gate
  `IJSLM14_RUNTIME_ADAPTER_CAUSAL_EFFECT_CHARACTERIZED`.
- **P4** representative performance and Minimum Sufficient Intelligence: registered resource
  panel plus separately registered scalar extensions; short/medium/long workloads; frozen
  tokenized input populations. Preregistered metrics (prompt/generated/reasoning tokens, TTFT,
  prefill throughput, sustained decode from representative long generation, P50/P95/P99 with
  denominators, calls, memory, telemetry, verified correctness, cost per verified correct
  task). Never extrapolate four-token timing into production throughput. Report unified-memory
  observations with limitations; no double-counting of shared CPU/GPU allocations. Correctness–
  latency and correctness–resource Pareto frontiers. Gate
  `IJSLM14_REPRESENTATIVE_RESOURCE_PROFILE_READY`.
- **P5** extended engineering stability: after P1 passes and independent extensions are
  released, 8 h and 24 h uninterrupted representative workloads on the exact fixed candidate,
  C4 first, C5 admitted separately only if evidence supports. A restart breaks the continuous
  claim; preserve segments; never sum disconnected periods. Track critical failures, memory
  growth, state leakage, adapter identity drift, callback errors, numerical/semantic/latency
  drift, thermal behavior, timeouts, recovery, qualification status. Do not count repeated soak
  episodes as independent accuracy samples. Gate `IJSLM14_SCOPED_ENGINEERING_STABILITY_GO`.
- **P6** Factory Runtime candidate qualification: immutable candidate profiles for IJ-FACTORY
  with exact hashes, launch/cache/attention/coopmat policy, qualified SDK protocol, task
  population, evaluation scope, numerical/semantic/resource/soak evidence, qualification and
  revocation references, limitations, startup self-test, reproduction, fallback and rollback.
  Update `docs/IJSLM_FACTORY_MODEL_RUNTIME_CONTRACT.md` and
  `configs/ij_slm/factory_model_runtime_profiles.json`. Candidate levels from
  `DIAGNOSTIC_ONLY` to `PRODUCTION_QUALIFIED`; never grant a stronger level from weaker
  evidence. Commercial selection still requires protected evaluation, owner license review and
  product acceptance; do not reopen AG-11 or D25 by bypassing controls. Provide IJ-NANO and
  IJ-H2 with the exact startup contract and local readmission tests. Radeon 8060S qualification
  does not transfer to RX 7900 XTX Windows, Radeon PRO W7900 Linux or DX-M2; do not change
  another mission's runtime baseline. Gate `IJSLM14_FACTORY_CANDIDATE_PREPARED`.
- **P7** Vulkan upstream source-level research: separate nonblocking track. Preserve the
  established causal findings (masked V affects the tested fused cooperative-matrix path;
  V-only zeroing removes the difference; K-only does not; restoring captured V bytes
  reproduces it; CPU and non-fused controls invariant; disabling cooperative matrix removes
  paired differences). Keep the ordinary Off residual mechanism separate until the same source
  cause is demonstrated. Controlled finite masked-V perturbation tests; reproduction, minimal
  causal source intervention, restoration control, independent CPU reference, backend
  regressions, performance comparison. Any changed binary needs its own admission. Update the
  existing maintainer draft; no upstream issue or PR without owner authorization. Gate
  `IJSLM14_VULKAN_SOURCE_MECHANISM_CHARACTERIZED` (a maintained INCONCLUSIVE is a valid
  outcome).

## 4. Execution policy

One host-wide GPU owner; single-writer worktree discipline. While waiting for IJEVAL: CPU
integrity controls, exact C4/C5 roster preparation, evidence and resource collectors,
reconciliation of existing results, independent qualification assets, source-level Vulkan
investigation without unauthorized GPU dispatch. Do not rerun hundreds of equivalent numerical
diagnostics merely because formal evaluation is blocked. Defect lifecycle: reproduce → root
cause → minimal repair → regression → requalification → continue. No host driver, security,
power or unrelated-process changes without applicable approval.

## 5. Required reports

`reports/IJSLM_14_EXECUTION_INTEGRITY.md`, `reports/IJSLM_14_C4_ENGINEERING_ADMISSION.md`,
`reports/IJSLM_14_SCALAR_SEMANTIC_RELIABILITY.md`,
`reports/IJSLM_14_PI_ADAPTER_CAUSAL_BENEFIT.md`, `reports/IJSLM_14_RUNTIME_ADAPTER_FACTORIAL.md`,
`reports/IJSLM_14_RESOURCE_AND_LATENCY_PROFILE.md`, `reports/IJSLM_14_ENGINEERING_SOAK.md`,
`reports/IJSLM_14_VULKAN_SOURCE_INVESTIGATION.md`,
`reports/IJSLM_14_FACTORY_RUNTIME_HANDOFF.md`, `reports/IJSLM_14_FINAL_REPORT_ZH.md`.
Machine-readable evidence under `evidence/IJSLM/14/`. Report planned, authorized, completed,
failed, quarantined, blocked and reused logical slots separately; report actual physical
provider calls separately from SDK episode counts.

## 6. GitHub delivery

Continue Draft PR #9; verify the latest remote HEAD before implementation. At each milestone:
persist evidence, update state and ledgers, run applicable regressions, run fail-closed
publication gates, verify scanner findings, inspect staged contents, commit, push normally,
verify the exact remote SHA, update PR #9 and notify dependent owners. Do not merge, do not
force-push, do not alter sibling worktrees, preserve all original evidence.

## 7. Standing prohibitions

No cloud LLM, no Gemini API key, no external agent service in the production runtime. No
silent fallback between engines, backends or model versions. The model proposes; deterministic
rules, schema validation, permission checks and human confirmation decide; fail closed on
business writes and approvals. Do not claim production qualification from numerical PASS. Do
not force Pi to demonstrate a benefit. Do not stop after documentation-only delivery.
