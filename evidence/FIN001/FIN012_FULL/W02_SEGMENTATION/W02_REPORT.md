# W02 — Deterministic Token-budget Segmentation (v1.4 A17)

Overnight mission 2026-12-03/04. Synthetic workload only (order W02.2). Engine: prebuilt b9892 win-hip, MODEL_LOCK model, frozen generation contract, ctx 8192.

Calibration: text_tokens=37, alpha=0.608 (alpha = max(completion/vision) x 1.15).

**Material finding** — the contract model transcribes ONE page per turn (`<|txt_contd_src|>` then EOS): multi-image requests return only image 1. Arms A/B measure that boundary as-is; the controller therefore executes per-page turns inside budgeted segments (attempt 3, protocols C2 continuation / C3 independent). See FINDING_SINGLE_PAGE_PER_TURN.md.

Continuation-turn probe: **CONTINUATION_TRANSCRIBES_PAGE2** (P002 via continuation: True; via independent: True)

| doc | pages | A cov | A fields | B cov | B fields | C-batched cov | C2 per-page-cont | C3 per-page-ind |
|---|---|---|---|---|---|---|---|---|
| w02_bankflow_32p | 32 | 0.000 | 0.000 | 0.500 | 0.500 | 0.344 | 0.688 | 1.000 |
| w02_contract_16p | 16 | 0.000 | 0.000 | 0.500 | 0.500 | 0.375 | 0.812 | 1.000 |
| w02_contract_64p | 64 | 0.000 | 0.000 | 0.500 | 0.500 | 0.344 | 0.781 | 1.000 |
| w02_crosstab_08p | 8 | 0.125 | 0.014 | 0.500 | 0.491 | 0.375 | 0.375 | 1.000 |
| w02_invoice_01p | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| w02_max_context_04p | 4 | 0.250 | 1.000 | 0.500 | 1.000 | 0.500 | 0.500 | 1.000 |
| w02_statement_02p | 2 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | 1.000 | 1.000 |
| w02_statement_08p | 8 | 0.125 | 0.071 | 0.500 | 0.500 | 0.375 | 0.750 | 1.000 |

Coverage basis: P-marker transcription (page markers embedded in the synthetic pages); the reused max_context scenario uses a disclosed title-count proxy (originals unmodified).

A/B arms are the honest measured cost of unsplit and naive fixed-chunk strategies under a single-page-per-turn model: roughly first-page-only coverage, plus arm A hard-failing at 64 pages (HTTP context rejection) and degenerating at 4 dense pages (finish=length / early-EOS classes).

Controller guarantees (unit-tested): determinism, exact page coverage (no overlap/no gap), reading-order conservation, span-aware boundaries (cross-page tables kept whole when they fit; continuation records otherwise — structural stitching only, NO amount inference), duplicate detection, per-segment resume ledger.