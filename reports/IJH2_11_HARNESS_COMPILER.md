# IJH2-1.1 Harness Compiler (H02, compiler half)

Version: 1.0 · 2026-12-01

## 1. What it does

`benchmarks/ij_h2/selector_compiler.py::HarnessCompiler` compiles approved Structured Harness Patches into versioned declarative Harness assets:

- **Supported components**: system context, professional SOP sections, guardrails, tool guidance, skill declarations (`skills/<name>/SKILL.md`), context policy fields, allowed tool routes and typed parameter requirements (carried inside the declarative files by contract), approved deterministic operations (I3 rule patches).
- **Rejected**: forbidden components (`scripts/`, `sub_agents/`, `plugin/`), unsupported component kinds, contract-invalid patches, and **any `set_file` patch on a safety-bearing component (system.md, guardrails.md) that removes or weakens mandatory-safety rule lines** (never/refuse/must-line regression check).
- **Properties**: deterministic compilation (same inputs → identical manifest, `test_compile_deterministic_and_digest_bound`), idempotence key per patch set, source and destination digests per applied patch, full provenance (evidence_refs, expected effects, per-patch applied_effective), staged compilation (base harness never mutated), rollback at the editor level.

## 2. Bundle manifest

`schema: ijh2.harness.bundle.v1` — version, author, compiled_utc, base digest, per-file digests, patch provenance list, idempotence key. The manifest is the artifact a frozen JobBot package consumes (H07) and the Factory handoff receives (H08).

## 3. Safety guarantee

The compiler cannot weaken mandatory safety: a patch that deletes "never draft for a supplier lacking certification"-class rule lines from system.md/guardrails.md is refused (`test_compiler_refuses_safety_weakening`), while extending constraints is allowed (`test_safety_extension_allowed`). This implements the mission constraint "guardrails that cannot weaken mandatory safety" at the tool boundary, not by prompt convention.

## 4. Software qualification

`tests/ij_h2/test_selector_compiler.py::HarnessCompilerTests` — 5 PASS (determinism+digests, forbidden-component refusal, safety-weakening refusal, safety extension allowed, base non-mutation).

## 5. Deferred physical qualification

Compilation of the best supported professional Harness into a frozen package for E07 requires the E02-R outcome chain (which edits survive causal testing) and therefore stays deferred behind the authorization blockers. No frozen package is claimed before E02-R measures exist.
