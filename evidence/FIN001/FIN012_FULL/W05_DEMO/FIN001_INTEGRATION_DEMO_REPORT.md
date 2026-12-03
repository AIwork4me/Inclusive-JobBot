# FIN-001 Integration Demo (synthetic evidence chain)

Generated 2026-12-03T20:51:38Z — rule fin001-demo-rule-v1

| Step | Result |
|---|---|
| parse contract | OK (0.1s) |
| parse invoice | OK (0.0s) |
| parse financial_statement | OK (0.0s) |
| contract_clause_amount | 3 hit(s), 1 located+read (0.171s) |
| invoice_total | 3 hit(s), 0 located+read (0.131s) |
| statement_key_total | 3 hit(s), 1 located+read (0.168s) |

- all required evidence located with valid in-scope locators: **True**
- scope violations (cross-doc contamination): **0**
- conflicts detected: **13**
  - same_invoice_altered_total: 16675.72 vs 1918.45 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 546723.88 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 483826.44 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 62897.44 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 832459.51 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 736689.83 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 95769.68 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 2589226.56 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 2291350.94 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 297875.62 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 5875665.93 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 5199704.36 -> CONFLICT
  - same_invoice_altered_total: 16675.72 vs 675961.57 -> CONFLICT

*Synthetic inputs; not a business-accuracy claim.*