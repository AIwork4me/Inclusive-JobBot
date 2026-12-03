# FIN-001 Integration Demo (synthetic evidence chain)

Generated 2026-12-03T14:48:19Z — rule fin001-demo-rule-v1

| Step | Result |
|---|---|
| parse contract+supplemental | OK (0.2s) |
| parse invoice | OK (0.1s) |
| parse invoice_altered_duplicate | OK (0.1s) |
| parse financial_statement | OK (0.1s) |
| parse bank_flow_crosspage | OK (0.1s) |
| contract_clause_amount | 0 hit(s), 0 located+read (0.191s) |
| supplemental_clause | 0 hit(s), 0 located+read (0.16s) |
| invoice_total | 1 hit(s), 0 located+read (0.245s) |
| statement_key_total | 0 hit(s), 0 located+read (0.141s) |
| crosspage_bank_row | 0 hit(s), 0 located+read (0.137s) |
| crosspage_bank_row_late | 0 hit(s), 0 located+read (0.159s) |

- all required evidence located with valid in-scope locators: **False**
- scope violations (cross-doc contamination): **0**
- conflicts detected: **1**
  - same_invoice_altered_total: 16675.72 vs 1918.45 -> CONFLICT

*Synthetic inputs; not a business-accuracy claim.*