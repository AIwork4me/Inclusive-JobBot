# FIN01-10 FIN-Bench Coverage & Evaluation Blueprint

Status: `DRAFT_READY`. Blueprint only; **no FIN-Bench case was executed**.

## Layers

| Layer | Question | Primary instruments |
| --- | --- | --- |
| L1 Document intelligence | were the right fields read from the right place? | field exact match, all-critical-fields pass, table alignment, locator validity |
| L2 Model capability | can the model map intent to a typed request and use tools? | FC01-FC12 diagnostics, gold-input primitives |
| L3 Agentic execution | did the workflow obey permissions, budget and recovery? | link precision/recall, state transitions, idempotency |
| L4 Financial accuracy | are the numbers exactly right under the declared basis? | Decimal minor units, period/entity/basis, reconciliation |
| L5 Business outcome | was the job correctly completed or correctly escalated? | autonomous first-pass success, safe exception handling, cost |

Two evaluation paths are kept separate and never pooled:

- **Path A** — gold structured financial input. Isolates model and knowledge from parsing.
- **Path B** — raw documents through MinerU or PaddleOCR and the full JobBot. Measures the
  product, and cannot be run at all until a document engine is admitted.

## Planned development roster (FIN03, not executed here)

JT01 80, JT02 70, JT03 70, JT04 70, JT05 60, JT06 50, JT07 60, JT08 40 = **500 cases**.
These are proposed development counts, not enterprise workload statistics.

## Controls

Rule/RPA baseline; generic small-model agent; NanoAgent baseline; knowledge-only; adapter-only;
Harness²-only; the full 2^3 K/W/H factorial; the joint J candidate; and a strong
general-purpose agent with matched tools and knowledge.

## What this blueprint deliberately does not do

It does not report a success rate. The >99% success, <=0.1 interaction and >=100 tok/s
figures are **targets**, not results, and FIN01 ran no FIN-Bench episode.
