# IJ-NANO-14A — Semantic/Structural Reconciliation (S3, order §22–25)

Date: 2026-11-30. Status: DIAGNOSTIC layer only — every historical
formal verdict is preserved untouched; nothing here enters formal
benchmark statistics. Order:
`docs/IJNANO_14A_R0_MISSION_ORDER.md` (sha256 `ae7d0431…`).
Inputs: sealed 3,840-trial ledger
(`evidence/IJNANO/14A/trial_mechanism_ledger.jsonl`), the IJEVAL
independent audit
(`evidence/IJEVAL/N14A_DIAGNOSTIC/{ref_incorrect_paths,
c22_field_contract_audit}.json` at IJEVAL `f0328a5`), the real pinned
reference oracles (byte-identical across all six pins — oracle
`7cf463ce…`, oracle_b `31b4989d…`, oracle_c `0a49f26e…`,
oracle_d `6b76e196…`, matching the released certificate digests).

## 1. §22 — What the production-parser replay actually verified

The P1 offline audit's replay through the per-scope pinned production
parsers agreed with the sealed verdicts on **3,840/3,840** trials.
Accurate description (order §22): this is **parser-classification
replay agreement** — it independently re-verified that the production
parsers classify the sealed outputs the same way at replay time. It
did NOT independently recompute full semantic correctness through the
reference oracle comparison. The original qualified dual-path verdicts
(production + reference legs) remain the formal verdicts; this audit
has a narrower scope and does not invalidate them.

## 2. §23 — Corrected reasoning-budget attribution (A1 = 1,300)

Established fact: the 1,300 A1 trials have empty final-answer content
and hit total generation-budget exhaustion (finish=length at exactly
1,024 completion tokens). The historical transport did not capture the
reasoning channel, therefore the actual historical reasoning content
and any latent semantic correctness of those trials are **unknown** —

- it is NOT established that all 1,300 cases would have been solved
  with more tokens;
- absence of a final answer is NOT evidence that the model lacks the
  underlying capability.

Actual recovery is measured only by the new physical experiments:
R-0 (wire behavior), R-1 (reasoning-policy ladder),
R-2 (generation-budget ladder; EMPTY→CORRECT transitions), with the
preregistered rosters published in
`docs/IJNANO_14A_DOWNSTREAM_ROSTER_HANDOFF.md`.

## 3. §24 — Diagnostic semantic classification of the 690 B-class trials

Background: all 690 B_PARSE_LOST_COMPLETE trials carry formal
INCORRECT verdicts produced by the parse-class gate — IJEVAL
independently reproduced that the reference oracle returns INCORRECT
on `parse_class != "OK"` **without running the semantic comparison**.
The P1 atlas consequently claimed "zero content-correct answers were
masked by parsing" based on those reference verdicts. That claim was
NOT established by a semantic comparison — and this diagnostic layer
now provides one, over the sealed raw artifacts, through the REAL
pinned oracle comparisons.

Method (`scripts/ij_nano/14A/classify_b_class_semantics.py`):
structure-tolerant surface read of the MODEL'S OWN TEXT ONLY
(STRICT_JSON → FENCED_JSON → EMBEDDED_JSON → KV_LINES, generic type
coercion, never repaired from the expectation) → qualified ground
truth re-established via the real pinned oracle (`validate_ground_
truth`, refused unless VALID) → REAL oracle semantic comparison on
the tolerated payload. Class B uses a presence heuristic only
(≥ 1 expected scalar leaf value appears verbatim in the raw model
text; counts recorded, values never persisted). No slot filling, no
expected-answer substring "repair".

### Result (690 trials)

| Class | n | share | Reading |
|---|---:|---:|---|
| A — fully semantically correct, structurally invalid | **99** | 14.3% | the semantic comparison PASSES once the structural gate is bypassed |
| B — partially semantically correct | **140** | 20.3% | comparison fails; ≥ 1 expected value present in the model text |
| C — semantically incorrect (extractable content) | **22** | 3.2% | content extractable and wrong |
| D — NOT_EVALUABLE | **429** | 62.2% | no tolerated structure (417) or interpreter limitation (12) |

Per-primitive headline: **C23 = 76/91 fully correct** (fenced/
embedded JSON rejected by the strict surface parser);
C24 = 52 partial; C22 = 10 partial + 5 incorrect (prose answers carry
correct values under renamed labels — mapping "Error: Yes" to the
contract key `is_error` would be expectation-derived inference and is
deliberately NOT done; the Contract Clarity factorial's explicit-
contract arm is the principled intervention to test); C17 = 16
partial; C02/C04 = 2/8 partial, rest unstructured.

**Corrected headline:** the atlas claim "zero content-correct answers
were masked by parsing" is REFUTED at the diagnostic layer — at least
99 of the 690 formal-INCORRECT trials are fully semantically correct,
and 140 more carry verifiable partial content. Representation repair
(protocol-level) has measurably more recovery potential than the P1
atlas concluded. This remains a DIAGNOSTIC estimate: formal first-pass
correctness is unchanged, and recovery will be claimed only from the
preregistered R-3/Contract Clarity experiments, never retroactively.

Evidence: `evidence/IJNANO/14A/b_class_semantic_diagnostic.jsonl`
(per trial), `b_class_semantic_diagnostic_summary.json` (counts,
method, per-primitive).

## 4. §25 — C22 construction-metadata addendum + C01–C32 audit

IJEVAL independently verified (oracle-source reading + live probes):
the C22 semantic comparison requires ONLY `is_error` and `code`;
`construction.wrapper` is builder metadata stored in the expectation
but excluded from ground truth (`unverified_fields`); omitting it does
not itself make an answer incorrect.

**Versioned addendum to the P1 atlas:** the historical attribution
that C22 failures were "wrong-by-incompleteness under the declared
record" because of missing `construction.wrapper` is WITHDRAWN. The
C22 public output contract is corrected to exactly
`{is_error, code}`; `construction.wrapper` must never appear in any
model-facing schema, prompt, or example.

**Analogous audit across C01–C32**
(`evidence/IJNANO/14A/construction_metadata_audit.json`): the pinned
oracle ground-truth derivations were enumerated for every primitive
(all 32 truths VALID): **C22 is the ONLY primitive carrying an
unverified builder-metadata field.** Every other primitive's stored
expectation fields are verified comparison fields — no analogous
metadata-attribution defects exist. Public output contracts elsewhere
are unaffected.

## 5. Disposition

- Gate impact: none self-granted. This layer is diagnostic
  (order §24: "The result must remain a separate diagnostic
  interpretation layer"). It feeds the R-3 / Contract Clarity
  preregistration logic (where parse-loss recovery is measured
  physically) and the Harness² handoff (contract-clarity targets).
- No historical verdict, seal, or artifact was modified.
- Task families the interpreter could not safely evaluate remain
  NOT_EVALUABLE (no forced verdicts).
