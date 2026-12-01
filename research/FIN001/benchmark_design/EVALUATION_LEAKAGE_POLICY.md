# FIN01-10 Evaluation Leakage Policy

## Splits

Data is split by **company, transaction graph, template family, accounting period and
generator family** — not by row. Near-duplicate documents, fragments of the same scan and
re-renders of the same transaction graph never straddle a split.

## Zones

| Zone | Who may see it | Used for |
| --- | --- | --- |
| public diagnostic | everyone | capability passports, regression |
| train | adapter training only | weight-space fitting |
| dev | candidate selection, Harness² search | tuning |
| research holdout | evaluation only, not selection | FIN07-R |
| independent qualification | independent custodian only | release decision |

## Rules

- Qualification data is excluded from training, Harness² search and candidate selection.
- No post-hoc arm selection on qualification results.
- Public diagnostics are reported separately and never pooled with synthetic or enterprise results.
- Contamination risk is recorded per dataset; benchmark datasets with public leaderboards are
  marked HIGH because their content may already be in a base model.

## Known violation risk in FIN01

Nothing was trained or selected, so no leakage occurred. The risk that exists is **future**:
FinQA, TAT-QA, FinanceBench, FinEval, CFinBench and FinBen are all public and plausibly
memorised; they can support diagnosis but never a clean capability claim.
