# DATA-USE AUTHORIZATION REVIEW PACKAGE — OmniDocBench v1.6 (FIN01.2)

Prepared 2026-12-03 per FIN01.2 Continuation Amendment v1.2 §A04.
For: independent data reviewer (role: `contracts/FIN001/authorization/
DATA_USE_AUTHORIZATION_REGISTRY.json` → decisions[OmniDocBench-v1.6].reviewer).
Request: confirm or revoke the EFFECTIVE_SCOPE_LIMITED decision, and — if
confirming formal evaluation use — advance it to APPROVED under your
identity. The fail-closed gate (`src/fin01/authorization.py::evaluate_use`)
stays in force either way; nothing in this package bypasses it.

## 1. What is being requested

| Axis | Value |
|---|---|
| Dataset | OmniDocBench v1.6 (opendatalab), full 1651-page roster |
| Revision | HF dataset commit `d386947f7fc3bafdcd756c8485845a2f43a19875` (official "add v1.6" commit; historical runs' `2b161d0` matches no dataset-repo commit — trail kept in DATASET_IDENTITY) |
| Artifacts | GT `OmniDocBench.json` sha256 `a45cd84b04ad8b793e775089640e6b681209abea33ead54c1828ddca35fae496` (42,208,096 B, 1651 pages) + per-page sha256 ×1651 frozen in MinerU-ROCm `missions/FIN012/evidence/m05/DATASET_IDENTITY.json` (its own sha256 is digest-bound in the registry record) |
| Purpose | `internal_research_evaluation` — M05 formal quality arms (Q1–Q4) + small-sample development debugging |
| Use basis | FIN01.2 mission order (machine-owner directive) mandates v1.6 FULL as the sole general-document benchmark |
| Scope limits | evaluation-only at the pinned revision; NO redistribution of GT or page images; predictions/eval outputs stay in the two mission repos; no dataset artifact leaves the host |

## 2. License posture (disclosed, not inferred)

- Code repo (github opendatalab/OmniDocBench): Apache-2.0 (API-verified 2026-12-03).
- HF dataset card: **no explicit license tag** — recorded, not papered over.
- Apache-2.0 on code does NOT automatically license the data artifacts; the
  evaluation-only scope therefore rests on (a) the owner directive, (b) the
  dataset's publication as a public evaluation benchmark, (c) no-redistribution
  handling. This is exactly the judgment the reviewer is asked to make.
- Underlying content: pages from published documents (books/papers/news/etc.);
  copyright remains with original publishers; outputs derived for evaluation
  (predictions, metrics) only.

## 3. Current gate behavior (verified by real-loader test)

`scripts/fin001/auth/c04_effective_scope_loader_test.py` (evidence
`evidence/FIN001/FIN012/C04_AUTH_LOADER_EFFECTIVE_SCOPE_TEST.json`):
- Case A — registry as-is: **DENIED** (fail-closed: registry DRAFT_READY,
  decision EFFECTIVE_SCOPE_LIMITED ≠ APPROVED, reviewer NOT_ASSIGNED). Correct.
- Case C — in-memory simulation of review completion (APPROVED + independent
  reviewer + canonical purpose): **ALLOWED** with the GT digest bound. The
  record is structurally consumable; only the review is missing.

## 4. What the reviewer's approval would unlock (and what it would not)

- Unlocks: M05 formal evaluation predictions on the frozen roster under the
  mission's preregistered arms; nothing else.
- Does not unlock: redistribution, model training/SFT on the data, publication
  of GT content beyond metric aggregates, or use of any other revision.

## 5. Reviewer checklist (suggested)

1. Confirm revision + digests (re-derive sha256 of `OmniDocBench.json`).
2. Judge the license posture in §2 (confirm or narrow scope).
3. Check privacy assessment (public benchmark pages; no personal-data collection).
4. Record decision: `decision_status: APPROVED`, `reviewer.identity`,
   `independent_of_author: true`, registry `review_status:
   INDEPENDENTLY_REVIEWED` — or revoke with reasons.

## 6. Until then

All independent engineering continues on synthetic/licensed documents
(m03 roster fixtures are mission-synthesized; M06 evidence tasks are
BY_CONSTRUCTION synthetic per the registry).
