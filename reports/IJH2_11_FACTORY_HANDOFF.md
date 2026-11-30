# IJH2-1.1 Factory Handoff (H08)

Version: 1.0 · 2026-12-01

## What IJ-FACTORY may adopt now (software-qualified, CPU-verified)

| # | Deliverable | Location | Qualification |
|---|---|---|---|
| 1 | Corrected score-blind evidence pipeline | `benchmarks/ij_h2/solver.py` (score-blind default), `adapter.py` private store split | sentinel-proven (`ScoreBlindEvidenceTests`); H2-D02 closed |
| 2 | Typed Harness Patch schema | `benchmarks/ij_h2/harness_patch.py` | strict contract, 6 tests |
| 3 | Trusted editor | `harness_patch.TrustedPatchEditor` | digest-measured effective edits, rollback, idempotence |
| 4 | Role-level protocol passports | `configs/ij_h2/role_admission_floors.json` + `reports/IJH2_11_ROLE_CAPABILITY_ATLAS.md` | preregistered before outcomes; physical matrix deferred (A02) |
| 5 | Selector (score-blind, status-separated) | `benchmarks/ij_h2/selector_compiler.py` | 6 tests + 24-case grading selfcheck; NO_CHOICE never silently replaced |
| 6 | Harness Compiler | `selector_compiler.HarnessCompiler` | deterministic, digest-bound, safety-non-weakening, 5 tests |
| 7 | Qualified optimization profiles | I0–I4 in `benchmarks/ij_h2/improver_configs.py` | I3 deterministic qualified on the bench; model-driven profiles await physical admission |
| 8 | Component causal-effect evidence | E01 corrected table + E02-R registration | inheritance from corrected E01; E02-R pending |
| 9 | Versioned experience-library contract | E06 registration + contamination controls | registered; NOT_RUN |
| 10 | Frozen Job Harness package format | `ijh2.harness.bundle.v1` manifest schema | compiler-qualified; package deferred until E02-R outcomes |
| 11 | Known unsupported behaviors | `reports/IJH2_11_*` + BLOCKERS_IJH2.md | no-OS-sandbox constraint; raw 1.7B/2B/8B improvers inoperable under free-form tool-loop protocol (6 archived attempts); 2B selector NO_CHOICE 69/69 under the historical protocol |
| 12 | Cross-host readmission checklist | this report §3 | see below |

## 1. Architectural recommendations to the Factory owner

1. **Adopt the gate stack as-is**: released-roster slot binding → durable cross-process journal → EAE per-dispatch recheck → in-run canary + restart-safe breaker. The E01-1.0 losses (overwritten per-process ledgers, unledgered diagnostic runs, out-of-scope bilingual execution) are each closed by one of these layers; removing any layer re-opens a known defect class.
2. **Score-blindness at the source, not by exclusion**: public evidence must be verdict-free by construction (content-level refusal), because filename-based exclusion demonstrably failed (804/804 leaked contexts).
3. **The improver role needs a structured protocol**: free-form file-operation loops fail on small local models; the structured Patch contract + phase machine + deterministic editor are the recovery path. Model-size increases (I4) are a *later* variable, evaluated only after protocol-level admission (H03 floors).
4. **Selection is a real role, not a fallback sink**: statuses (chosen/abstained/invalid/…) must be first-class; preregistered fallbacks are disclosed and never counted as selections.

## 2. What the Factory must NOT adopt

- The historical per-invocation `dispatch_ledger.json` overwrite pattern (evidence loss by construction).
- `Reply.ok = bool(text.strip())` or unconditional-ok transports.
- Roster schemas without per-slot identity binding (the v1 schema that allowed 23 executed vs 12 released tasks).
- Any claim of W7900 Linux qualification from RX 7900 XTX Windows results — different silicon, different OS; no such claim exists in this repo.

## 3. Cross-host readmission checklist

1. Verify pinned identities: llama.cpp b12359 binary SHA256, model manifests, adapter digests.
2. Re-run the witness suite + mutation battery + GT validation (canary) against the NEW host's leg digests; require all-detected + VALID before any dispatch.
3. Re-run `tests/ij_h2/` (77 tests) — CPU-only, host-independent.
4. Re-qualify Windows/Vulkan-specific physical findings that do not transfer: FA-off requirement, tok/s, temp-0 sampling nondeterminism profile, VRAM co-residency limits (re-measure per host).
5. Request an independent EAE release scoped to the new host + experiment; never reuse a prior host's authorization.
6. Confirm the out-of-scope evidence dispositions (BLOCKER-IJH2-1.1-A01) are recorded before inheriting any E01 subsets.

## 4. Known unsupported behaviors (carried to the Factory)

- Arbitrary generated scripts/plugins: no real OS sandbox on the Windows host — declarative surface only (B-IJH2-003, permanent unless isolation is independently established).
- Raw local models as free-form file-operation improvers: inoperable (6-attempt chain, `evidence/IJH2/runs/e01_S1/ATTEMPT_NOTE.md`).
- 2B selector under the historical protocol: NO_CHOICE 69/69; the structured direct-selection protocol with explicit statuses is the recovery path, physical admission pending.
- Vulkan temp-0 verdict reproducibility: NOT bitwise/verdict-stable — designs must not rely on seed-equality implying outcome-equality.
