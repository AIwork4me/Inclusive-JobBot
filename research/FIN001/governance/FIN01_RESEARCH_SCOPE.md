# FIN01-00 — Research Governance & Scope Admission

- Status: `DRAFT_READY` / review pending. **Not** an independent research freeze.
- Specification under admission: `docs/jobs/FIN-001_JOB_SPECIFICATION.md` v0.3.0,
  merged by PR #33 (`b3ba47ca31156fd7dd0340dc9389eefc636eff06`).
- Author: FIN01 execution agent (lead).
- Independent reviewer: **NOT ASSIGNED**. FIN00-R R01/R03/R05 remain `DRAFT_READY; review pending`.

This document is the FIN01 reference-scope freeze *package*. It is prepared for an
independent research reviewer. It does not approve itself, and nothing in it grants
physical-execution, data-admission or qualification authority.

## 1. Strategy under admission

Public Data -> Scientific Evidence -> Product Demonstration -> Enterprise Partnership ->
Commercial Qualification.

Stage A (FIN00-R, FIN01-FIN07-R) uses admitted public data, official source material and
clearly labelled synthetic scenarios. FIN00-B, enterprise interviews, private enterprise
data and external finance-expert confirmation are deferred until after the FIN07-R
public-data evaluation. They are **not** FIN01 blockers and were not treated as such.

## 2. Scope confirmed against v0.3.0

| Item | Admitted for FIN01 research | Evidence |
| --- | --- | --- |
| Job tasks | JT01-JT08 as specified in v0.3.0 section 2 | spec lines 32-46; `contracts/FIN001/benchmark_coverage/BENCHMARK_COVERAGE_MATRIX.json` |
| Metric families | M01-M13 | spec FIN00.4; `knowledge/FIN001/ontology/FINANCE_METRIC_DICTIONARY.json` |
| Reference profile | one simulated mainland-China B2B trading entity, CNY, general VAT taxpayer, monthly period | spec section 1 |
| Reference accounting period | 2026-01-01 .. 2026-12-31 (research fixture), subject to source verification | `knowledge/FIN001/policy/FINANCE_REFERENCE_POLICY_PACK.json` |
| Capability taxonomy | FC01-FC12 (FIN01-05 extension of the FIN00 competency list) | `contracts/FIN001/benchmark_coverage/CAPABILITY_TAXONOMY.json` |
| Evaluation layers | L1-L5, Path A (gold input) and Path B (raw documents) | `contracts/FIN001/benchmark_coverage/EXPERIMENT_PREREGISTRATION_BLUEPRINT.json` |

## 3. Explicit exclusions

Inherited from v0.3.0 and binding on FIN01:

- Multi-entity consolidation, cross-border tax, foreign currency, specialised industries.
- Long-term service performance obligations, payroll computation, asset valuation,
  complex financing, discretionary accounting judgement.
- Autonomous postings, payments, tax filings, external disclosure, transaction execution.
- Cloud document processing or remote model fallback in production.
- Any claim of statutory compliance, accountant-approved policy or enterprise performance.
- Real enterprise data of any kind in Stage A.

## 4. Data boundary

- Public, openly licensed data: admitted per `DATASET_ADMISSION_REGISTRY.json`.
- Unknown or non-commercial permission: quarantined, never silently admitted.
- Synthetic data: permitted, must be visibly labelled synthetic and must not be usable as a
  real tax instrument.
- No raw sensitive documents, model weights or unrestricted caches in tracked Git.
- Absence of a licence is not permission. See `research/FIN001/license_review/PRIVACY_REVIEW.md`.

## 5. Independent evaluation roles (required, not yet filled)

| Role | Responsibility | State |
| --- | --- | --- |
| Independent research reviewer | approve scope, policy assumptions, admission decisions | **NOT ASSIGNED** |
| Independent IJEVAL custodian | hold qualification data, oracle and scoring | **NOT ASSIGNED** |
| Data reviewer | verify licence and privacy determinations | **NOT ASSIGNED** |
| Machine owner | authorize driver/system changes and physical dispatch | owner of this workstation (authorization recorded per run, see `FIN01_AUTHORIZATION_BOUNDARY.json`) |

The authoring agent performed an adversarial self-audit (FIN01-11). Self-audit is not
independent approval and is labelled as such everywhere it appears.

## 6. Hardware authorization constraints

Inherited unchanged from AGENTS.md. FIN01 may not, on its own: update the AMD driver,
install system-wide software, change Windows security settings, disable the network,
force-push or rewrite history. Application-local, reversible alternatives are used first.
The concrete consequence discovered during this mission is recorded as blocker B-010
(AMD Adrenalin driver 26.11.2 is the officially required Windows driver for ROCm 10.2.0;
this host runs 32.0.21030.2001). See `BLOCKERS.md`.

## 7. Verdict requested from the independent reviewer

Requested disposition: `FIN01_RESEARCH_SCOPE_CONDITIONALLY_ACCEPTED` for the DRAFT_READY
package, with the explicit understanding that:

- no dataset is admitted to commercial/SFT use without a data reviewer;
- no reference policy assumption is treated as statutory truth;
- no physical ROCm verdict is implied by this document;
- FIN00-R R02/R04/R06 remain `NOT_RUN`.

Until that review happens, this package is `REVIEW_PENDING` and no FIN01 GO verdict is claimed.
