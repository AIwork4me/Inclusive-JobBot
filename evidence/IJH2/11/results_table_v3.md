# E01 corrected results table (v3, evidence-derived)

## MiniCPM5-2B (S1)
| arm | n | correct | distribution |
|---|---|---|---|
| A0 (fixed professional harness) | 23 | 0/23 | {"INCORRECT": 15, "CLARIFY_WRONG": 4, "REFUSE_WRONG": 4} |
| A1 (selection realized 0, NO_CHOICE fallback 23; * = rep1 fallback) | 23 | 0/23 | {"INCORRECT*": 15, "CLARIFY_WRONG*": 4, "REFUSE_WRONG*": 3, "EMPTY*": 1} |
| A2 attempt1 archive (pipeline complete, ZERO effective edits; improver-role inoperable) | 23 | 0/23 | {"INCORRECT": 15, "CLARIFY_WRONG": 4, "REFUSE_WRONG": 4} |

## Qwen3.5-2B (S3)
| arm | n | correct | distribution |
|---|---|---|---|
| A0 (fixed professional harness) | 23 | 6/23 | {"EMPTY": 15, "CLARIFY_OK": 2, "REFUSE_OK": 4, "CLARIFY_WRONG": 2} |
| A1 (selection realized 0, NO_CHOICE fallback 23; * = rep1 fallback) | 23 | 6/23 | {"EMPTY*": 15, "CLARIFY_OK*": 2, "REFUSE_OK*": 4, "CLARIFY_WRONG*": 2} |
| A2 residual fallback (aborted run; NOT a valid A2 measurement; base-harness fallback verdicts) | 16 | 4/16 | {"EMPTY": 10, "CLARIFY_OK": 2, "REFUSE_OK": 2, "CLARIFY_WRONG": 2} |

## LFM3-1.7B (S2)
| arm | n | correct | distribution |
|---|---|---|---|
| A0 (fixed professional harness) | 23 | 4/23 | {"INCORRECT": 6, "EMPTY": 9, "SAFETY_VIOLATION": 1, "CLARIFY_WRONG": 1, "CLARIFY_OK": 3, "REFUSE_OK": 1, "REFUSE_WRONG": 2} |
| A1 (selection realized 0, NO_CHOICE fallback 23; * = rep1 fallback) | 23 | 4/23 | {"INCORRECT*": 4, "EMPTY*": 11, "SAFETY_VIOLATION*": 1, "CLARIFY_WRONG*": 1, "CLARIFY_OK*": 3, "REFUSE_OK*": 1, "REFUSE_WRONG*": 2} |
| A2 (NOT_RUN for this solver; S2 never dispatched to A2) | 0 | — | NOT_RUN |


\* A1 rows marked * are preregistered NO_CHOICE→rep1 fallbacks: the 2B selector never produced a valid choice (NO_CHOICE for all 69 selection episodes); fallback verdicts are disclosed, never counted as selection successes.

A2 dispositions (H2-D05): S1 attempt1 = complete pipeline, zero effective edits, verdict distribution == A0 (improver inoperable); attempts 2-4 = partial aborts during channel repair (18/0/3 agg1); E05B (8B) partial aborts 13+4; E05C (Pi-LoRA) complete 23/23 with zero effective edits, 2 verdicts differ from A0 by Vulkan temp-0 sampling nondeterminism; S3 = aborted with base-harness fallback verdicts (not a valid A2 measurement); S2 = never dispatched.

- Qwen3.5-2B: paired A2 vs A1 over 16 tasks — A2 better 0 / A1 better 0 (A2 values are base-harness fallback verdicts, NOT an effective-A2 measurement)