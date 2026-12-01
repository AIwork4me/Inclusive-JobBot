# FIN01-03 Download Report

Status: PARTIAL. Acquisition is real and reproducible but deliberately bounded; every gap is
recorded rather than hidden.

## Executed and verified

| Dataset | URL | Bytes | sha256 (first 16) | Split | State |
| --- | --- | --- | --- | --- | --- |
| CUAD | https://github.com/TheAtticusProject/cuad/raw/main/data.zip | 18,309,308 | f8161d18bea4e9c0 | full | VERIFIED |
| FinQA | https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json | 10,954,658 | a847fb7e0d61a312 | dev | VERIFIED |
| FinQA | .../dataset/test.json | 14,395,143 | 831dbfb2e785dbc2 | test | VERIFIED |
| FinQA | .../dataset/private_test.json | 5,597,114 | 94dfd3f82aeeb918 | private_test | VERIFIED |
| FinQA | .../dataset/train.json | 78,216,616 | 49f237eb9779b569 | train | VERIFIED |

Total acquired: **5 artifacts, 127,472,839 bytes**, all with independently observed sizes that
match the pinned expectations exactly. The CUAD byte count reproduces the listing size observed
during discovery (18,309,308 B), which is an independent cross-check on the research.

Run: ACQ-20261201T* via scripts/fin001/acquire_datasets.py.

## Properties implemented and exercised

- idempotent re-run: a complete file with the expected size is hashed, not re-fetched;
- byte-range resume of a partial .part file (used by the deferred FATURA transfer);
- sha256 verification written into the manifest;
- safe zip extraction rejecting absolute paths, .. traversal and escaping members;
- duplicate-digest detection across datasets;
- original archive separated from the extracted tree;
- per-entry timeouts so a slow mirror cannot hang the roster;
- failure and gap reporting inside the manifest.

## Deferred

| Dataset | Reason | State |
| --- | --- | --- |
| FATURA | Zenodo transfer observed at about 12 MB of 363,504,027 B after several minutes; too slow for the authorised window | DEFERRED; .part retained for byte-range resume; no digest claimed |

## Not acquired, with the reason

| Dataset | Reason |
| --- | --- |
| TAT-QA | dataset directory listing could not be read from this host; no file URL could be pinned |
| SCID | non-commercial licence plus access code |
| OmniDocBench | research-only terms |
| DocVQA, SROIE | registration-gated |
| 11 further datasets | licence unverified or restricted |

## Impact

FIN01-04 now covers two admitted document-bearing datasets (contracts and financial QA) plus the
official Chinese source material. It still contains **no Chinese invoice, receipt or electronic
voucher corpus**, because every such public source found is either non-commercial (SCID) or
research-only (OmniDocBench). No category-level claim for invoices, receipts, contracts or
financial tables may be made from the acquired data alone.

The 60-case HW07 paired roster remains blocked for an independent reason: both document engines
are blocked (see HW08_ADMISSION_VERDICT.json).
