# FIN01.1 C00 — Reproduce-first Validator Audit Report

- Mission: FIN01.1 (spec v0.4.0, MinerU Agent-first Edition)
- Entry point audited: `fin01.cli.run_validation` = jsonschema layer (`contracts/FIN001/schemas/`) + invariant layer (`src/fin01/invariants.py`)
- Evidence: `evidence/FIN001/FIN011/C00_VALIDATOR_AUDIT.json` (merged), `C00_PRE_FIX.json` (validator at commit `93c0ffdd`), `C00_POST_FIX.json` (corrected engine)
- Harness: `scripts/fin001/c00_validator_audit.py` (regenerable, refuses to overwrite evidence)

## Method

For each of the twelve suspected bypasses, the smallest negative fixture was
constructed and executed against the actual validation chain. A suspicion is
"confirmed" only when the chain **accepts** the attack fixture. Suspicions the
original chain already rejected are preserved as negative results.

**Supersession note.** Harness v1 (commit `93c0ffdd`) had a write-back defect:
mutated fixtures were never persisted into the validation tree, so its
"accepted" rows actually validated the pristine baseline. Its output was
discarded; the pre-fix phase reported here was regenerated with the corrected
harness inside a worktree pinned at `93c0ffdd`, i.e. the true pre-correction
validator state. The v1 bytes remain in git history.

## Results

| Case | Suspected defect | Pre-fix chain | Post-fix chain | Status |
|---|---|---|---|---|
| C00-V01 | Combined GO without required component records | ACCEPTED | rejected `FIN01-HW-018/014` | repaired |
| C00-V02 | Summary PASS while a required component is BLOCKED | ACCEPTED | rejected `FIN01-HW-018/014` | repaired |
| C00-V03 | Duplicate or conflicting component identities | ACCEPTED | rejected `FIN01-HW-016/014` | repaired |
| C00-V04 | Negative controls present by ID but not passing | ACCEPTED | rejected `FIN01-HW-017` | repaired |
| C00-V05 | GPU witness unrelated to the claimed model run | ACCEPTED | rejected `FIN01-HW-021/014` | repaired |
| C00-V06 | Missing output-schema validation (absence passes) | ACCEPTED | rejected `FIN01-HW-012/014` | repaired |
| C00-V07 | Missing required locator validation | ACCEPTED | rejected `FIN01-HW-020/014` | repaired |
| C00-V08 | Missing required learned-model components | ACCEPTED | rejected `FIN01-HW-018/014` | repaired |
| C00-V09 | Driver compliance blocked but full qualification claimed | ACCEPTED | rejected `FIN01-HW-022/014` | repaired |
| C00-V10 | Data-use authorization inferred from draft license fields | ACCEPTED | accepted (documented) | deferred → A01 + C02 |
| C00-V11 | Manifest digests never verified against bytes on disk | ACCEPTED | accepted (documented) | deferred → C02 |
| C00-V12 | Substituted evidence artifacts undetectable | ACCEPTED | accepted (documented) | deferred → C01 |

Pre-fix: 12/12 confirmed (the chain accepted every attack). Post-fix: 9
repaired, 3 consciously deferred with named owning workstreams.

## Corrections applied (minimal, fail-closed)

1. `FIN01-HW-016` duplicate `component_id` rejected.
2. `FIN01-HW-017` a negative control must actually pass (`verdict == PASS`,
   and an "expected rejection / observed accepted" control is an error).
3. `FIN01-HW-018` every summary verdict key claiming PASS must be derived
   from component records of its family: no records → error; a BLOCKED/FAIL
   family member contradicting a claimed PASS → error.
4. `FIN01-HW-012` strengthened: PASS requires `output_schema_valid is True`
   (absence is no longer accepted).
5. `FIN01-HW-020` document-pipeline PASS requires `locator_valid is True`.
6. `FIN01-HW-021` learned-model PASS components' GPU witnesses must carry
   `run_id` equal to the evidence `run_id` (a witness from another run is not
   evidence here).
7. `FIN01-HW-022` a combined GO requires declared official driver compliance
   (`host.driver_compliance.matches_official_requirement === true` with named
   required Adrenalin release).
8. Schema additions are strictly optional fields (`witness.run_id`,
   `host.driver_compliance`), so preserved historical evidence remains
   schema-valid.
9. The GO test fixture itself was rebuilt: the old baseline claimed a
   dual-engine GO from a single torch sanity component — it encoded exactly
   defect V01 and was one of the reproduced attacks.

## Regression evidence

- `tests/fin01/test_c00_regressions.py`: 13 tests, one per repaired defect
  plus witness-wrong-run and driver-noncompliance variants, plus a guard that
  the preserved HW08-style honest BLOCKED record stays valid.
- Full suite: `python -m unittest discover -s tests/fin01` → 104 tests OK
  (91 pre-existing + 13 new).
- Real repository tree: `python -m fin01.cli validate` → PASS, schema layer
  RUN, 0 errors — the strengthened engine does not retro-invalidate the
  preserved historical evidence (HW08 combined verdict is BLOCKED; the new
  GO-only gates do not apply to it).

## Residual risk (explicit)

- C00-V10/V11/V12 remain exploitable **by design until their owning
  workstreams land**: A01 effective-use authorization consumed by loaders,
  C02 physical-vs-metadata digest verification, C01 run-bound backend-aware
  admission receipts binding digests to registered manifests.
- `FIN01-HW-021` binds a witness to a run id string; cryptographic binding of
  receipts (device identity, provider kernel execution) is C01 scope.
- Validator changes are enforced at admission-validation time only; they do
  not by themselves prevent a rogue producer from writing a fabricated
  evidence file — that is what C01's receipt binding and independent review
  are for.
