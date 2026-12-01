# FIN01-03 Download Report

Status: `PARTIAL`. Acquisition is real but deliberately small, and the gaps are recorded
rather than hidden.

## Executed

| Dataset | URL | Bytes | sha256 (first 16) | Files after safe extraction | State |
| --- | --- | --- | --- | --- | --- |
| CUAD | https://github.com/TheAtticusProject/cuad/raw/main/data.zip | 18,309,308 | `f8161d18bea4e9c0` | see `DATASET_MANIFEST.json` inventory | VERIFIED |

Run: `ACQ-20261201T*` via `scripts/fin001/acquire_datasets.py`. The byte count matches the
independently observed listing size exactly, which is a useful cross-check on the report.

## Properties actually implemented and exercised

- idempotent re-run (an already-complete file with the expected size is hashed, not re-fetched);
- byte-range resume of a partial `.part` file;
- sha256 verification written into the manifest;
- safe zip extraction that rejects absolute paths, `..` traversal and escaping members;
- duplicate-digest detection across datasets;
- original archive separated from the extracted tree;
- failure and gap reporting inside the manifest.

## Gaps and why

| Dataset | Reason | Consequence |
| --- | --- | --- |
| TAT-QA, FinQA | raw archive paths unresolved: the GitHub REST tree API returned empty entry lists from this host and guessed paths 404'd | not acquired; no FINQA/TAT-QA numbers may be cited as downloaded |
| FATURA | Zenodo record API returned no file list from this host | not acquired |
| SCID | non-commercial licence + access code | quarantined, intentionally not downloaded |
| OmniDocBench | research-only terms | quarantined |
| DocVQA, SROIE | registration-gated | not acquired |
| 11 others | licence unverified or restricted | quarantined |

## Impact

FIN01-04 (document corpus) therefore covers **one** admitted document-bearing dataset plus
the official Chinese source material. No category-level claim for invoices, receipts,
contracts or financial tables can be made from acquired data alone. This is the single
largest research gap in FIN01 and it is carried into `COVERAGE_GAPS.md`.

The 60-case HW07 paired roster could not be built for a second, independent reason: both
document engines are blocked (see `HW08_ADMISSION_VERDICT.json`).
