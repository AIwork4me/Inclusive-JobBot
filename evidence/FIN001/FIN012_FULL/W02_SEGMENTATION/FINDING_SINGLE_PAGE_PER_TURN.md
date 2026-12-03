# W02 Finding: single-page-per-turn transcription boundary (2026-12-03/04 overnight)

## Observation (real, reproducible in RESULTS.jsonl attempt 2)

Every multi-image request under the frozen OFFICIAL_GENERATION_CONTRACT
transcribes exactly the FIRST image and ends the turn with the MinerU
cross-page continuation marker `<|txt_contd_src|>`:

- w02_statement_02p A/B/C: identical 1060-char outputs, P001 present, P002
  absent, tail `…第1页关键合计: ¥87,696,005.35<|txt_contd_src|></p><|im_end|>`
- finish_reason=stop (natural EOS after the marker) — NOT truncation.
- w02_max_context_04p arm A: finish=length at 4096 tokens (context-pressure
  degeneration class, consistent with A12's NOT_ASSESSABLE verdict).

## A12 roster reclassification (honest disclosure)

A12 `multi_page` PASS (tok=182) is reclassified **AMBIGUOUS_PAGE1_ONLY**: the
oracle keyword 合计 was satisfiable from page-1 content; page-2 transcription
was never demonstrated. The 11/12 roster claim stands with this scope note:
multi-page-in-one-request concatenation is NOT a capability of this
model+contract.

## Root cause class

MinerU2.5-Pro inference architecture: per-page generation with
post-processing stitch; `<|txt_contd_src|>` is the trained signal that source
text continues on the next page. The chat model ends its turn there.

## Consequence for the W02 controller (v1.4 A17 design update)

Token-budget segmentation remains the governing policy, but its execution
protocol for THIS engine is:

1. plan segments by REAL token budget (unchanged math);
2. within a segment, issue PER-PAGE continuation turns (page image + minimal
   instruction; shared conversation context) — bounded by the same budget;
3. deterministic stitch in reading order, continuation-marker handling,
   duplicate prevention, cross-page table reconciliation (no amount
   inference);
4. arms A (unsplit single request) and B (fixed 2-page chunks) are measured
   as-is and FAIL with page-1-only coverage — that is the honest baseline
   cost of "full-context" and naive fixed splitting under this model.

Probe required before attempt 3: 2-turn continuation conversation must
transcribe page 2 (P002 present) — recorded in PROBE_CONTINUATION_TURN.json.
