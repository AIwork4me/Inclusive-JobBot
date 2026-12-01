# FIN01-05 Coverage Gaps

These gaps are the honest limit of a public-data-first FIN01.

## 1. No public source provides transaction-level accounting truth

The decisive gap. SCID is non-commercial and annotation-only for KIE; CDLA is layout-only;
FinEval/CFinBench are exam multiple-choice; CNINFO is raw announcements. Nothing public maps
invoices to a ledger with balanced, reviewable accounting expectations.

**Consequence:** JT01-JT08 expected values can only come from the ledger-first synthetic Data
Factory (FIN03), with Oracle A/B independence. Public corpora can test L1 parsing and L2
extraction, but they cannot qualify M01-M13 end to end.

## 2. Capability coverage

| Capability | Public support | Gap |
| --- | --- | --- |
| FC01-FC04 | good (FinQA, TAT-QA, CORD, XFUND, OmniDocBench) | Chinese table/text joint cases thin |
| FC05 | CUAD, ContractNLI — English, US-style | no Chinese contract corpus with amendment chains |
| FC06 | good | evidence locators only exist inside document datasets |
| FC07 | FIN01-06 sources provide the rules | no dataset tests rule applicability under a Chinese policy |
| FC08 | good for forms | no Chinese VAT invoice schema-valid extraction set |
| FC09 | FATURA, SCID partially | no duplicate/red-invoice ground truth |
| FC10 | **none** | abstention is not annotated anywhere public |
| FC11-FC12 | **none** | tool selection and bounded planning require job-native generated cases |

FC10, FC11 and FC12 must be generated in FIN03; they cannot be sourced.

## 3. Language and format

- Chinese receipts and invoices: only SCID (quarantined) and FATURA (mixed).
- OFD format: no public dataset; only the MOF electronic voucher standards describe it.
- XBRL: SEC EDGAR for US filings; the MOF einv-20231231 taxonomy for booked Chinese
  electronic invoices, but no public instance documents.

## 4. Hardware

Both document engines are blocked, so no L1 number in this repository was produced by a
document model. Path B of FIN-Bench is unmeasurable until HW03/HW05 unblock.
