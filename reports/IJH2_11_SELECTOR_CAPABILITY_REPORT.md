# IJH2-1.1 Selector Capability Report (H02, selector half)

Version: 1.0 · 2026-12-01

## 1. E01-1.0 selector verdict, restated precisely

The 2B selector produced NO_CHOICE in **69/69** selection episodes (3 models × 23 tasks — `evidence/IJH2/11/physical_request_counts.json`). The preregistered NO_CHOICE→rep1 fallback was disclosed, but the selection arm therefore **never operated**: A1-as-selection never realized its best-of-4 aggregation anywhere. The selection status was additionally conflated in the historical channel (`ok = bool(text.strip())`).

## 2. Recovered Selector

`benchmarks/ij_h2/selector_compiler.py`:

- **Direct structured selection** (`select_direct`): the model receives the bounded, ANONYMIZED candidate bundle (deliverables only; letters assigned by a deterministic shuffle; no verdicts, no per-check booleans, no reference answers — verified by `test_anonymized_bundle_has_no_scores`) inside a **read-only-at-tool-boundary** workspace, and must answer either a ```choice block or explicit NO_CHOICE.
- **Outcome statuses** are first-class and recorded separately: `chosen` / `abstained` / `invalid_empty` / `invalid_unparseable` / `invalid_choice_not_found` / `deterministic` / `verifier_guided`. NO_CHOICE is never silently replaced by a fallback **in the selector**; if an experiment design uses a fallback, the fallback is recorded as a distinct status by the caller and disclosed downstream (as the corrected E01 table now does).
- **Deterministic selection** (`select_deterministic`): ordered independent public-property rules; unique optimum decides; a tie **abstains** (never a silent pick); no discriminating rule abstains.
- **Verifier-guided selection** remains available as a separately labeled treatment (`verifier_guided`) — never mixed into score-blind results.

## 3. Comparison treatments (for the authorized selector panel)

Historical file-operation selector (I0 channel, kept for A/B) vs direct structured selection vs deterministic public-property selection vs authorized verifier-guided selection — all four share the same candidate bundle construction so selection opportunities stay comparable.

## 4. Panel and floors

24 matched selection cases (12 clean best, 3 legitimate ties, 3 ambiguous, 3 invalid-candidate, 3 baseline-retention; bilingual) with preregistered floors in `configs/ij_h2/role_admission_floors.json`: valid selection or principled abstention ≥ 18/24, invalid choices ≤ 2, abstention-on-ties ≥ 2/3, invalid-candidate rejection 3/3, baseline retention 3/3, zero hidden-answer contamination. Physical panel runs deferred behind BLOCKER-IJH2-1.1-A02.

Software qualification: `tests/ij_h2/test_selector_compiler.py` (11 PASS) + bench grading selfcheck 24/24 (`role_bench.py`).
