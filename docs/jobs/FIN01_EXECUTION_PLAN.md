# FIN01 Execution Plan

Baseline: FIN-001 v0.3.0, merged by PR #33 at `b3ba47ca31156fd7dd0340dc9389eefc636eff06`,
which is the default branch of `AIwork4me/Inclusive-JobBot` at the start of this mission.

## Delivery lanes

| Lane | Branch | Contents |
| --- | --- | --- |
| Research | `mission/fin01-public-data-knowledge-foundation` | governance, data discovery/admission/acquisition, knowledge engineering |
| Stable engineering | `engineering/fin01-data-knowledge-contracts` | typed contracts, validator, tests, coverage matrix |
| Hardware | `mission/fin01-rocm102-document-admission` | ROCm 10.2.0 provenance, physical sanity, engine admission evidence |
| Closure | `mission/fin01-closure-and-audit` | self-audit, release manifest, final report |

No PR is merged or approved by its author.

## Order of work and why

1. Governance first (FIN01-00): scope must be frozen before intake.
2. Discovery before admission: you cannot admit what you have not found.
3. Admission before acquisition: rights before bytes.
4. Acquisition before corpus: the corpus must be reproducible.
5. Knowledge before skills: skills cite rules, rules cite sources.
6. Hardware independent of all of the above, because it was blocked at engine level and
   must not contaminate the research lane's claims.

## Gates and current state

G01 DRAFT_READY · G02 PASS_SELF_AUDITED · G03 DRAFT_READY · G04 PARTIAL (2 of 20 acquired and pinned: CUAD, FinQA) ·
G05 PARTIAL (verified for the two admitted datasets) · G06 DRAFT_READY · G07 PASS_SELF_AUDITED · G08 DRAFT_READY · G09 DRAFT_READY ·
G10 DRAFT_READY (blueprint plus 10 executed synthetic smoke fixtures) · G11 DRAFT_READY · G12 REVIEW_PENDING ·
H01 PASS · H02 PASS · H03 PASS · H04 BLOCKED · H05 BLOCKED · H06 BLOCKED · H07 NOT_RUN ·
H08 PASS (no fallback observed) · H09 PARTIAL · H10 PASS (simulated controls) + REVIEW_PENDING.

## Reproduction

```powershell
python scripts\fin001\fetch_rocm_provenance.py --repo-root .
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\install_rocm102_windows.ps1
.venv-rocm\Scripts\python.exe scripts\fin001\hw\run_hw01_sanity.py --repo-root .
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\collect_hw00_host.ps1
python scripts\fin001\acquire_datasets.py --root .
python scripts\fin001\build_contracts.py --root . --check
$env:PYTHONPATH='src'; python -m fin01.cli validate --root .
python -m unittest discover -s tests\fin01 -t tests\fin01
```
