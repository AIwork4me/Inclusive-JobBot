# IJ-NANO-14A Output Protocol & Final-answer Extraction Contract v1

Order §15–§17 deliverable (P5). Preregistered BEFORE any treatment
outcome is observed. Every parser contract here requires independent
EAE qualification (request R-3) before physical dispatch.

## Treatments (order §15)

| Arm | Definition | Model-visible task information |
|---|---|---|
| O0 | Native unconstrained chat — exactly the sealed 48H/T0 protocol | public payload only (anchor; no new information) |
| O1 | Chat with qualified JSON schema — `response_format: {"type":"json_schema", …}` carrying the case's declared output schema | payload + the SCHEMA ITSELF (a format declaration, never content clues) |
| O2 | Completion with qualified grammar — `/completion` with a GBNF derived from the same schema | payload + instruction restated for completion form; grammar constrains surface only |
| O3 | Compact structured action representation — frozen compact DSL (one line per answer unit, machine-checkable vocabulary) | payload + DSL grammar block |

Parity rules: the semantic task content is byte-identical across arms
for a given case; only the surface/declaration differs. No arm
receives answers, examples of expected values, or extra clues. Where a
schema genuinely changes the task definition, a separate estimand is
declared in the analysis (order §15) — constrained-surface success is
never reported as unconstrained semantic correctness.

## Schema source (E-class repair, evidence-backed)

P1 (`reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md`) established that
690 trials lost complete answers to structural rejection, dominated by
UNDECLARED output contracts (C22/C23/C24/C04/C17/C19/C15 declare no
model-facing format; C02's flag-shape is ambiguous). O1–O3 therefore
declare, per case family, exactly the surface the production parser
already enforces — the schema is derived FROM the frozen parser
contracts, not invented. A schema whose enforcement differs from the
production parser is a defect and blocks dispatch of that family.

## Strict final-answer extraction (order §16)

The trusted parser (`benchmarks/ij_nano/14A/`, implementation next)
recognizes independently specified final-answer boundaries per
representation and is the ONLY extraction path for scored output.

Rejection classes (each its own parse class, never silently repaired):

1. MULTIPLE_ANSWERS — competing final answers (two JSON objects, two
   DSL lines where one is required, conflicting final markers).
2. AMBIGUOUS_BOUNDARY — boundary markers absent/unbalanced where the
   representation declares them; prose interleaved with the answer
   object such that the boundary is not uniquely determined.
3. TRUNCATED_AS_COMPLETE — output missing a required terminator
   (unbalanced braces/brackets/quotes, absent end marker) presented as
   an answer; `finish_reason=length` alone is not evidence of
   truncation, structure is.
4. DUPLICATE_KEYS — any duplicate object key at any depth.
5. UNKNOWN_FIELD / MISSING_FIELD — against the declared schema.
6. INVALID_IDENTIFIER — ids violating the declared vocabulary
   (embedded whitespace, markdown decoration, unknown enum values).
7. NON_FINITE — NaN/Inf or non-numeric values in numeric fields.
8. UNSUPPORTED_REPRESENTATION — content not in the declared
   representation class for the arm.
9. REASONING_FRAGMENT — extraction from `reasoning_content` or
   pre-boundary reasoning text is structurally impossible in this
   parser (the boundary rules never accept it); such content never
   counts as a first-pass answer.

No semantic repair: wrong values are reported as parsed (evaluator's
job), never substituted. Structural repair through a NEW model call is
permitted only as a separately recorded RECOVERY attempt; it never
counts as first-pass correctness and is analyzed in the
recovered-vs-first-pass accounting (order §16, §35).

Raw responses (including reasoning artifacts) are always preserved in
full; the parser never mutates stored evidence.

## Status

- Contract: FROZEN 2026-11-30 (this document).
- Parser implementation + witness tests: next AUTH-0 step.
- EAE qualification (R-3): BLOCKED (14A-B-001).
