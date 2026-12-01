# FIN01-02 Privacy Review

Status: `DRAFT_READY` — independent data reviewer **NOT ASSIGNED**.

## Method

For each of the 20 discovered datasets the review asked four separate questions, because
they are separately owned rights: (1) code licence, (2) annotation licence, (3) rights in
the underlying source documents, (4) the dataset's own terms page. A "permissive repo
LICENSE" was never read as permission for the data.

## Findings

| Risk | Datasets | Basis |
| --- | --- | --- |
| HIGH | none admitted | no dataset admitted to a use that republishes source documents |
| MEDIUM | SCID, FATURA, CORD, SROIE, XFUND, FUNSD, OmniDocBench, DocVQA, CDLA | invoice/receipt/form images carry personal names, addresses, bank and taxpayer identifiers |
| LOW | FinQA, TAT-QA, FinanceBench, FinEval, CFinBench, CFBenchmark, FinBen, CUAD, ContractNLI, SEC EDGAR, CNINFO | text/QA or public filings; CUAD and ContractNLI are commercial contracts |

## Controls applied

- Raw documents stay under `.runtime/fin001/raw`, outside git. Only manifests and derived
  aggregate statistics may be committed.
- No verbatim reproduction of personal fields in any report or evidence file.
- `scripts/tools/scan_sensitive.py` reports **0 findings** over the tracked tree after the
  evidence redaction pass (user paths and host name removed from HW00/HW01).
- CUAD and FinQA are pinned by digest; both are admitted for internal research,
  commercial-oriented evaluation, SFT and adapter work **with attribution**, but not for
  raw redistribution.

## Explicitly unresolved

- SCID's non-commercial clause plus share-link access: quarantined, never downloaded.
- FinEval has a **licence conflict** (GitHub Apache-2.0 vs HuggingFace CC-BY-NC-SA-4.0).
  The stricter reading is applied, so it is quarantined.
- OmniDocBench: repository Apache-2.0 covers code only; the README states research-only,
  not for commercial use. Quarantined.
- Seven datasets have no verifiable licence at source. Unknown permission is not approval.

No determination in this document was made by a privacy professional.
