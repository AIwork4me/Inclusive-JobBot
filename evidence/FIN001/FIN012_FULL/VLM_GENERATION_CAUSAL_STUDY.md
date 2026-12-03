# VLM_GENERATION_CAUSAL_STUDY — FIN01.2 A12.2 (2026-12-03)

Evidence: `VLM_GENERATION_CAUSAL_STUDY.json` (matrix S1–S5 × V0–V4, one
server boot, frozen M03 args, HIP_PREBUILT_REFERENCE engine, temperature 0
everywhere; single-variable deltas vs V0; script
`scripts/fin001/a12_generation_causal.py`).

## Design

- **V0 baseline** = the C02-phase-2 configuration that exposed F1:
  `temperature 0, max_tokens 4096`, single-pass prompt
  "Extract all text from this image in reading order. Output plain text
  only."
- **V1** = V0 + official sampling body (presence_penalty 1.0,
  frequency_penalty 0.05, repeat_penalty 1.0, repeat_last_n 512, top_p
  0.01, top_k 1) — sampling axis alone.
- **V2** = V0 + official prompt ("\nText Recognition:") — prompt axis
  alone.
- **V3** = V1+V2 (interaction ablation).
- **V4** = V0 without max_tokens (official engine-bound policy) —
  cap-masking probe.

Metrics: finish_reason, completion tokens, longest repeated suffix cycle,
share of repeated 10-grams in the second half (rep10), amount probes
(content preservation).

## Results

| scenario | variant | finish | tok | suffix-cycle | rep10 | amounts OK |
|---|---|---|---|---|---|---|
| S1 statement | V0 | **length** | **4096** | **400** | **0.9985** | yes |
| S1 | V1 sampling | stop | 182 | 0 | 0.0 | yes |
| S1 | V2 prompt | stop | 169 | 0 | 0.0 | yes |
| S1 | V3 both | stop | 169 | 0 | 0.0 | yes |
| S1 | V4 no-cap | **length** | **6605** | 0 | **0.9981** | yes |
| S5 multipage | V0 | length | 4096 | 0 | 0.9894 | — |
| S5 | V1 | length | 4096 | 0 | **0.7117** | — |
| S5 | V2 | **stop** | **149** | 0 | **0.0** | — |
| S5 | V3 | stop | 180 | 0 | 0.0 | — |
| S5 | V4 | length | 6605 | 347 | 0.9971 | — |
| S2/S3/S4 | all variants | stop | 128–227 | 0 | 0.0 | invoice no. OK |

## Causal verdicts

**F1 (repetition degeneration at cap) — CAUSALLY ATTRIBUTED, content-
preserving fix available:**
1. The **non-official single-pass prompt is the PRIMARY cause**: replacing
   it alone (V2) eliminates degeneration on BOTH degenerating scenarios
   (S1 and S5), with clean EOS and amounts intact.
2. **Missing official anti-repetition sampling is a SECONDARY, partially
   sufficient cause**: V1 alone fixes S1 (simple page) but only reduces
   S5 degeneration (rep10 0.99→0.71, still length-capped) — insufficient
   under context pressure (2 images ≈ 3.2k vision tokens + prompt).
3. **max_tokens is NOT the cause and NOT a valid mask** (V4: removing the
   cap deepens degeneration to the 6605-token context bound, rep10 0.998)
   — satisfying the order's closure criterion that repetition must not be
   hidden by a token cap. V3 stops at 169–180 tokens with content intact.
4. Interaction (V3 vs V1/V2): no adverse interaction; V3 ≈ V2 on these
   scenarios. Per-block frequency penalties (table 0.005) still need the
   A12.4 block-aware run.

**F2 (premature EOS) — clean EOS distinguished from truncation:** in every
fixed variant the early `stop` occurs AFTER full content extraction
(amount probes true; S5 processes both pages). V0/V4 `length` finishes are
the degenerate-tail artifact, not content truncation.

**F4 (long-context distractor immediate EOS) — directionally addressed:**
the multipage scenario (2 images, highest vision-token load) degenerates
in V0 and is fully fixed by the prompt axis (V2/V3) — context-pressure
robustness is recovered by the official prompt; the dedicated distractor
roster re-test belongs to A12.4.

**F3 (special-token leakage)** — not varied in this matrix (`--special`
constant, consistent strip path); classification and negative controls
remain in the A12.4 oracle run.

## Application decision (feeds A12.4)

The requalification must run under the **official contract application**:
official per-block prompt + official sampling body (+ block-aware
frequency_penalty), engine-bound max_tokens only as a safety bound
(recording finish_reason and rep metrics per the above). The harness
prompt and bare temperature-0 requests are RETIRED as non-contract
artifacts. Engine comparison axis (prebuilt vs source-built 38582d16)
stays available — the A08 A/B already showed exact output equality at
baseline sampling on a fixed page.
