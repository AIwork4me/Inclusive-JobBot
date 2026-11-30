# IJH2-1.1 Frozen JobBot Economics (H07)

Version: 1.0 · 2026-12-01 · Registration: `configs/ij_h2/e03_e06_e07_plans.json` (E07 section)

## Status: REGISTERED-AWAITING-AUTHORIZATION (NOT_RUN — blocked, not negative)

## Registered design

Five configurations on 48 new tasks (240 task-level results):

| Config | Recursive search at request time |
|---|---|
| Generic Reference | none |
| Fixed Professional Harness | none |
| Online Harness² | per-request recursive Harness optimization |
| Offline optimized frozen Harness | **forbidden** — compiled bundle executes without recursion |
| Deterministic-only execution (where applicable) | none |

The frozen package is a Harness Compiler bundle (`ijh2.harness.bundle.v1`: per-file digests, patch provenance, idempotence key, base digest). Compilation happens offline; the frozen runtime consumes the manifest and the declarative files only.

## Measurement contract

Per task: normal business completion, first-pass correctness, correct clarification, correct refusal, unauthorized action attempts, actual unsafe state changes, human interaction turns, model calls, tool calls, generated tokens, end-to-end latency, memory, and **resource cost per verified success**.

## Economics rule

Offline optimization cost (measured during E02-R-style optimization runs: inference + CPU compilation + candidate validation + evaluation) is compared against the recurring online cost of the Online arm. **No break-even claim without measured or clearly modeled positive savings.**

## Dependency chain

E07 requires E02-R outcomes to determine which edits enter the frozen bundle, which requires the authorization blockers to clear. The Harness Compiler and the fail-closed experiment scaffold are the ready software prerequisites.
