# FIN01.2 F04 — Layout / MFR / SLANet EP-side root-cause report

All results this session, AMDGPU EP MSIX 2.2611.67.0 (DLL SHA256
7045ac18dd26... - byte-identical to the FIN01.1 B03 run, verified), ORT
1.24.4 (mineru venv), gfx1100, driver 32.0.21030.2001 (B-010 gap
disclosed). Fresh subprocess per probe; node attribution via ORT profiling
(B03 method).

## F04-A — PP-DocLayoutV2 (3753 nodes, 55 op types)

1. Historical AV reproduces on demand (original B03 child probe, and the
   differential probe): rc 0xC0000005 native access violation.
2. Causal map (F04_LAYOUT_OPT_SEED_MAP.json):
   - input std=1 (raw standard_normal): crashes at EVERY tested seed
     (20261201, 4, 7, 42, 20261202) with optimization ALL and BASIC;
   - the SAME input and seed completes with ORT graph optimizations
     DISABLE_ALL - but node attribution shows that "completion" is 100%
     CPU execution (F04_LAYOUT_DISABLE_ALL_ATTRIBUTION.json): silent
     fallback, not a mitigation;
   - mild inputs (0.45+/-0.1) complete EVEN with optimizations enabled -
     the crash is input-distribution dependent.
3. Mechanism conclusions:
   - the crashing kernel exists only in ORT-optimized subgraphs handed to
     MIGraphX (>= BASIC optimizations);
   - the corruption is data-dependent (activation-magnitude dependent);
     real documents hit the crashing regime (FIN01.1 B03 crashed with real
     pipeline inputs);
   - graph serialization sensitivity: a re-serialized full-prefix copy with
     extra promoted outputs does NOT crash (output-buffer/layout dependent
     - consistent with the MIGraphX "output buffer doesn't match
     gpu::precompile_op" warning family);
   - hypothesis (not further minimized - the minimizer's re-serialization
     itself changes the outcome): data-derived sampling coordinates
     (GridSample x18 / deformable attention patterns) reaching an
     insufficiently bounds-checked kernel path.
4. Local repair: NOT AVAILABLE within authorized scope. Upstream
   reproducer is precisely specified:
   "PP-DocLayoutV2 inference.onnx on AMDGPUExecutionProvider (direct
   registration), ANY seed of standard_normal((1,3,800,800)) inputs with
   im_shape=[[800,800]], scale_factor=[[1,1]], ORT graph optimizations >=
   BASIC -> native 0xC0000005; ORT_DISABLE_ALL -> no EP execution".
   Issue/patch submission requires authorization (AGENTS.md); package is
   ready.
5. Operational finding: after an abnormal EP termination (native crash or
   force-kill), the NEXT EP session creation can hang indefinitely until
   the wedged process is reaped. Process hygiene: one component per
   subprocess; reap wedged children before new sessions.

## F04-B — PP-FormulaNet-plus-M (mfr)

- Reproduced TODAY with node attribution (F04_MFR_SLANET_REPRO.json):
  session created, providers list [AMDGPU, CPU], first run "completes" -
  with 100% of 920,340 node events on CPUExecutionProvider: the EP node
  fails at runtime and ORT silently falls back ("EP_FAIL ... Falling back
  to CPUExecutionProvider").
- Historical underlying error text ("Shapes are not in standard layout",
  MIGraphX check_shapes) is the EP-side cause inside that fallback flow.
- Verdict: EP-BLOCKED, unchanged from FIN01.1. No authorized-scope local
  repair identified; upstream reproducer: the B03 child command itself.

## F04-C — slanet-plus

- Same class: 1,662/4,092 node events (per input mode), ALL on CPU;
  silent fallback. Underlying cause per history: PARSE_TILE dynamic shape
  (MIGraphX) - the graph's dynamic machinery is Loop + Shape/Squeeze/
  ConstantOfShape (there is NO static ONNX Tile node; PARSE_TILE is a
  MIGraphX internal pass name), so static-shape specialization would have
  to pin the Loop-carried dimensions - a semantics-affecting rewrite that
  requires its own equivalence evidence chain (mission F04-D) and is NOT
  attempted.
- Verdict: EP-BLOCKED, unchanged from FIN01.1.

## Method lesson (recorded for the mission record)

"Completed rc=0" from an ORT session with providers [AMDGPU, CPU] is NOT
evidence of EP execution: ORT falls back per-node silently. Node-attributed
accounting (profiling) is mandatory for any FULL_GPU claim - exactly the
standard the mission sets ("provider lists are supplementary configuration
evidence, not proof of actual node execution"). An earlier draft of this
report's repro recorded mfr/slanet as "completed" without attribution; that
false negative is retracted here and in the artifact history.

## Effect on the mission gates

- T-G02 (BASIC full-GPU) remains BLOCKED on layout/mfr/slanet EP-side
  causes - now with precise, reproducible root-cause characterization and
  ready upstream reproducer packages (submission pending authorization).
- det/rec/table-cls/unet EP execution (F03) is unaffected and carries node
  attribution in its own evidence where applicable.
