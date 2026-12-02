# FIN01.2 F03 — OCR/Seal Detection dynamic-shape closure: findings

Status: engineering record (physical evidence cited inline). Box-level
agreement (F03.4) is executing; this file is finalized only after its
verdict lands — no claim below depends on the pending run.

## 1. Reproduced behavior (mission F03 "first reproduce")

- Per-NEW-shape first inference through the AMDGPU EP: **81–88 s** for
  ocr_det (ch_PP-OCRv6_tiny_det), up to ~85 s for seal_det
  (seal_PP-OCRv4_det); warm in-process inference **2–9 ms**.
  (F03_EPCACHE_COLD_ocr_det.json / F03_EPCACHE_COLD_seal_det.json)
- One real synthetic invoice (basic tier) presented **6 distinct det
  shapes** in a single document parse (F03_PIPELINE_INTEGRATION*.json).
- Session lifecycle is single-session-per-model per process (verified in
  source: mineru/model/runtime/onnx.py ort_session + HybridLocalModelContext
  singleton) — session churn was NOT the cause; per-shape kernel compile is.

## 2. Root intervention: persistent MIGraphX compile cache (priority 3 in the mission list)

- The EP DLL parses provider options and contains `cache_dir`/`mxr_cache`/
  MIGraphX strings. Passing `{"cache_dir": <dir>}` through the SAME
  registration route the FIN01.1 hook used
  (`SessionOptions.add_provider_for_devices([dev], options)`) creates a
  persistent kernel cache (`.mxr` files appear; cache survives processes).
- Measured (fresh process, warm cache): ocr_det 6-shape first-inference total
  **488.7 s → 2.76 s (177×)**; seal_det **442.4 s → 3.4 s (130×)**.
  (F03_EPCACHE_WARM_*.json)
- Verification caveat (mission: "do not assume caching is supported until
  verified"): the EP silently accepts UNKNOWN options too (bogus-option
  probe ACCEPTED, F03_EPCACHE_VALIDATE_ocr_det.json). Qualifying evidence is
  therefore the behavioral cold/warm delta plus `.mxr` artifacts — not option
  echo.
- Priority items 1–2 (session reuse, persistent lifecycle) were already
  satisfied upstream; item 4–5 (shape bucketing / equivalent padding):
  - padding-and-slice equivalence **REJECTED empirically**
    (F03_DET_AGREEMENT.json): padded-bucket output sliced to the true region
    diverges up to **9.9e-1** max abs from the CPU reference — the det graph
    (strided pooling/upsampling) is not shift-invariant under bottom/right
    padding. Padded execution is FORBIDDEN for det in this mission.
  - shape bucketing via resize-target snapping (upstream semantics, ladder
    /32 → /128 round-up in the tracked hook) remains valid: it changes the
    resize target the way upstream's own rounding does, and DB postprocess
    geometry is proportional via shape_list. Quality impact measured by
    F03.4 (box agreement; pending).

## 3. Numeric/task verification

- Direct same-input EP-vs-CPU mask agreement: **max abs ≤ 2.3e-5, mean ≤
  3.7e-8** across 8 diverse synthetic shapes (tolerances preregistered at
  2e-3 / 5e-4) — WITHIN tolerance. (F03_DET_AGREEMENT.json)
- Pipeline-level: real basic-tier parse of a synthetic invoice with the
  FIN01.2 hook: ocr_det AND ocr_rec execute on AMDGPU EP (route log
  recorded in-artifact), layout CPU-explicit with recorded reason,
  identical functional outcome (pages/status) vs the CPU route.
  (F03_PIPELINE_INTEGRATION.json)

## 4. Performance against the historical workload (honest accounting)

- Cold pipeline parse (kernel compile into persistent cache): 642.76 s —
  ONE-TIME per new shape vocabulary; the cache persists across processes
  and runs.
- Warm fresh-process parse: **10.85 s (EP det+rec) vs 3.96 s (CPU det)**
  on a single-document basic parse. The EP route pays session init plus
  ~0.4–0.5 s per distinct shape first-hit in each fresh process; steady
  per-crop inference is 2–9 ms. The EP advantage regime is the
  persistent-worker / multi-crop / batch architecture (F08 scope), not
  single-document cold processes. No performance overclaim is made.
- Historical per-crop 36–63 s compile pathology: eliminated by the
  persistent cache (compile once per shape per model per machine).

## 5. Deliverable assets

- Tracked hook source + installer + rollback:
  src/fin01/mineru_hooks/fin012_amdgpu_hook.py,
  scripts/fin001/install_fin012_hook.py (byte-identical venv copy; env-gated
  FIN012_AMDGPU_ROUTE=1; fail-closed).
- One-time vocabulary pre-warm: scripts/fin001/hw/f03_cache_prewarm.py.
- Experiments: f03_ep_cache_probe.py (cold/warm/validate),
  f03_det_agreement.py (mask + padding), f03_box_agreement.py (snap quality),
  f03_pipeline_integration.py (route OFF/ON).

## 6. Exit-target assessment (mission F03)

"The exit target is actual OCR and Seal Detection execution through AMDGPU
EP in the applicable full MinerU pipeline without a learned CPU route."

- ocr_det: **ACHIEVED in the real basic pipeline** (integration evidence;
  no CPU learned route for det/rec on the ON route; layout/mfr/slanet
  remain CPU-explicit BLOCKED with recorded reasons — F04 scope, disclosed,
  not silent).
- seal_det: component-level PROVEN on EP with cache (cold/warm evidence);
  pipeline-level seal invocation occurs on seal-bearing documents — to be
  exercised in the F07 evaluation roster (seal documents required).
- Full-GPU BASIC verdict remains gated on F04 (layout/mfr/slanet) — no
  overclaim.

## 7. F03.4 box agreement verdict and the snap decision

Real-text fixtures (PIL + system font, deterministic), AMDGPU EP, /32 vs
/128-snap in one process (F03_BOX_AGREEMENT.json):

- detection COUNTS identical on every seed (11/11, 13/13, 34/34, 12/12,
  16/16, 15/15) — no lost detections;
- matched boxes (greedy IoU>=0.90): 70% overall; center shift <= 2.92 px
  (gate 4 px); wide-layout images drift most;
- preregistered gate (match ratio >= 90% at IoU 0.90): **FAIL**.

Decision per the mission rule "preserve original OCR geometry" and the
no-predicate-weakening discipline: the hook DEFAULTS to upstream /32 resize
semantics; the /128 snap is demoted to an explicitly enabled, disclosed
throughput option (FIN012_DET_SNAP_128=1). The persistent cache remains the
sole default intervention: compile cost is one-time per shape per machine,
bounded further by optional ladder pre-warm (f03_cache_prewarm.py) on the
OBSERVED shape distribution rather than by changing resize semantics.

## 8. Residual limitations

- Compile cache validity is per model+device(+driver) identity; driver or
  model changes require re-warm (a driver change invalidates the
  environment lock and all physical checks with it).
- The EP accepts unknown options silently: any future option must be
  qualified behaviorally, as done here.
- Warm fresh-process single-doc parses remain CPU-favoured (session init +
  per-shape first-hit); the EP det/rec advantage materializes under
  persistent workers / batched crops (F08 architecture).
- Box-agreement v0 (pseudo-text fixtures) produced almost no detections and
  is superseded by the real-text v1 run recorded in the same artifact
  history; the verdict cites v1 only.
