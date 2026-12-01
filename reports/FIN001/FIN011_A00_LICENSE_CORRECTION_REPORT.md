# FIN01.1 A00 — Dataset License Correction Report

- Mission: FIN01.1 (spec v0.4.0), workstream A00
- Successor artifact: `datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY_V2.json` (schema v2; V1 preserved unchanged)
- Method: primary-source re-verification on 2026-12-01 — GitHub API (`gh api`), official project sites, HuggingFace dataset API, paper texts (arXiv), Zenodo/ScienceDB records. Every correction carries an evidence URL and a verbatim quote in `rights_v2`. Unknown rights remain UNKNOWN.
- Independent data reviewer: NOT_ASSIGNED (registry review_status stays DRAFT_READY; this report is an authoring self-correction, not independent approval).

## 1. Headline corrections

1. **FinQA dataset license was misclassified as MIT.** The MIT LICENSE in
   `czyssrs/FinQA` covers the code ("MIT License / Copyright (c) 2021 Zhiyu
   Chen"). The dataset terms are stated on the project site: "The dataset is
   under a Creative Commons Attribution 4.0 International License."
   (`finqasite.github.io`). Corrected to CC-BY-4.0 (dataset) + MIT (code).
   Admission state ADMITTED is unaffected; underlying S&P 500 earnings-report
   rights remain unaddressed by the authors (UNKNOWN).
2. **TAT-QA dataset license was misclassified as MIT.** Same pattern; the
   README now states "The TAT-QA dataset is under the license of Creative
   Commons (CC BY) Attribution 4.0 International". Timeline established: the
   initial README (commit c54088c5, 2021-05-15) said blanket "MIT"; the
   explicit CC BY 4.0 dataset section was added 2024-02-14 (commit 644770eb).
   Confirmed on the project site and HF card (`license: cc-by-4.0`).
3. **Zenodo record 8261508 is FATURA, not CUAD.** The mission order itself
   lists `zenodo.org/records/8261508` among CUAD references — that record is
   the "FATURA Dataset" (DOI 10.5281/zenodo.8261508, published 2023-08-06,
   FATURA.zip 363.5 MB). CUAD's only Zenodo presence is record 4599830
   (fine-tuned model checkpoints); CUAD v1 itself is distributed from
   atticusprojectai.org/cuad.
4. **OmniDocBench is research-only, non-commercial** — "The dataset is for
   research purposes only and not for commercial use." (README Copyright
   Statement; HF card carries no license tag). commercial_use corrected
   RESTRICTED → PROHIBITED per stated terms; stays QUARANTINED.
5. **FinEval / FinanceBench non-commercial status confirmed** (CC-BY-NC-SA
   4.0 / CC-BY-NC 4.0 respectively); FinanceBench's full 10,231-question set
   is proprietary ("available to license" from Patronus). Both stay
   QUARANTINED.
6. **Identity corrections:** SCID = Scanned Chinese Invoice Dataset (CSIG
   2022, desensitized real scans, 6 Chinese invoice types; license text not
   re-renderable this pass → PARTIAL, QUARANTINED stands). CFinBench's
   official eval repository is `yanbinwei/CFinBench-Eval` (XCBS-NLP/CFinBench
   is a 404; dataset artifact license UNKNOWN). ContractNLI's official source
   is `stanfordnlp.github.io/contract-nli` (contractnli.com is unrelated).
   FATURA has no GitHub repository.

## 2. Full rights summary (11 priority datasets, 2026-12-01 pass)

| Dataset | Code license | Dataset license | Underlying docs | Commercial | Redistribution | Confidence |
|---|---|---|---|---|---|---|
| FinQA | MIT | CC-BY-4.0 (site) | S&P500 earnings reports, rights unaddressed | ALLOWED | attribution | HIGH |
| TAT-QA | MIT | CC-BY-4.0 (README+site+HF) | real financial reports, rights unaddressed | ALLOWED | attribution | HIGH |
| CUAD | NONE (no LICENSE in repo) | CC-BY-4.0 (Atticus legal page; handbook CC0) | SEC EDGAR filings (filer copyright retained) | ALLOWED | attribution | HIGH |
| FATURA | NONE (no repo exists) | CC-BY-4.0 (Zenodo; rights box not directly rendered) | SYNTHETIC (50 templates) | ALLOWED | attribution | MED |
| CORD | CC-BY-4.0 (whole work, not a software license) | CC-BY-4.0 | not addressed | ALLOWED | attribution | HIGH |
| ContractNLI | CC-BY-4.0 | CC-BY-4.0 (Hitachi terms incorporate CC BY) | EDGAR public info + web NDAs (fair-use statement, removal contact) | ALLOWED | attribution | HIGH |
| OmniDocBench | Apache-2.0 | custom research-only | third-party PDFs, redistribution-disallowed content removed | PROHIBITED | research scope only | HIGH |
| SCID | NONE | CC-BY-NC-SA-4.0 (V1 quote; not re-renderable now) → PARTIAL | desensitized real invoice scans | UNKNOWN | UNKNOWN | LOW |
| FinEval | Apache-2.0 | CC-BY-NC-SA-4.0 (HF; test labels withheld) | exam questions, unaddressed | PROHIBITED (dataset) | NC + ShareAlike | HIGH |
| CFinBench | Apache-2.0 (yanbinwei/CFinBench-Eval) | UNKNOWN | exam questions, unaddressed | UNKNOWN | UNKNOWN | code HIGH / data UNKNOWN |
| FinanceBench | NONE (no LICENSE in repo) | CC-BY-NC-4.0 sample; full set proprietary | SEC filings (PDFs redistributed in repo) | PROHIBITED (sample NC) | NC | HIGH |

The other nine registry entries (SROIE, XFUND, FUNSD, SEC_EDGAR, CNINFO,
DOCVQA, CDLA, CFBENCHMARK, FINBEN) were outside the A00 priority list; their
V1 assessments are carried forward and explicitly marked
`verification.status = UNVERIFIED` in `rights_v2`. Notably CFBENCHMARK
(TongjiFinLab/CFBenchmark, Apache-2.0) is a *different* dataset from CFINBENCH
(yanbinwei/CFinBench-Eval) — both exist and are tracked separately.

## 3. Validation

- Schema: extended additively (`rights_v2`, `predecessor`, version-bilingual
  registry identity); V1 and V2 both validate with 0 schema errors.
- Invariants: `validate_admission_registry(V2)` → 0 errors (non-commercial
  licenses correctly coexist with their PROHIBITED/UNKNOWN commercial fields).
- Repo CLI on the real tree: PASS (unchanged).
- `allowed_uses` were deliberately NOT expanded by A00 even where corrected
  licenses would permit more (e.g. TAT-QA CC BY 4.0): granting uses is the
  A01 effective-use authorization decision, which requires an independent
  reviewer; this report only corrects license facts.

## 4. Remaining gaps

- FATURA's Zenodo rights box should be re-verified visually before any
  redistribution (recorded PARTIAL).
- SCID license text needs a re-renderable official source (recorded PARTIAL;
  dataset stays QUARANTINED and is not on the acquisition roster).
- Underlying-document rights for FinQA/TAT-QA (annual-report excerpts) and
  CFinBench/FinEval (exam questions) are not addressed by their publishers;
  any use beyond research evaluation needs separate review.
- Independent data reviewer: NOT_ASSIGNED (A01 records this constraint in the
  effective-use gate).
