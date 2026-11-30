# IJH2-1.1 Improver Protocol Recovery (H01)

Version: 1.0 · 2026-12-01 · Branch HEAD: `63dffb1` + H01/H02/H03 milestone

## 1. Objective

Mission order H01: test whether existing model capabilities are sufficient under a better role-specific protocol before any model-size increase. The E01-1.0 negative verdict was precise attribution, not a hypothesis test: the improver **role** was inoperable under the historical file-operation protocol (zero-edit loops, read-only loops, context overflow — 6 archived attempts). This work recovers the role with a structured protocol and measures everything the historical channel hid.

## 2. What was built

| Component | Module | Property |
|---|---|---|
| Evidence Compiler | `benchmarks/ij_h2/evidence_compiler.py` | deterministic; token-aware bounded packet (public brief → harness → tool contracts → permitted observations → failure symptoms → editable inventory → remaining budget); provenance digest binds every observation (source, path, turn); **refuses verdict-bearing trajectory files at content level** (H2-D02 lesson); mandatory business constraints never truncated; observation window bounded with explicit truncation records |
| Structured Patch contract | `benchmarks/ij_h2/harness_patch.py` | typed schema (component/operation/target/evidence_refs/failure_mechanism/proposed_modification/applicability/preconditions/expected_effect/potential_regression + explicit NO_CHANGE); strict validation (unknown fields, enums, bounds, forbidden components); small validated patches, never whole-file emission unless requested |
| Trusted editor | `harness_patch.TrustedPatchEditor` | the only writer of the declarative surface; byte-exact digests (source/destination), effective-edit measured by content change (syntactic validity ≠ usefulness), rollback, idempotence (duplicate section → refuse) |
| I0 | `improver_configs.improve_I0` | historical file-operation agent (baseline treatment, kept for comparison) |
| I1 | `improve_I1` | evidence-preloaded one-shot: packet → ONE call → structured patch or explicit NO_CHANGE |
| I2 | `improve_I2` | phase-aware bounded Patch Agent: OBSERVE→PROPOSE→VALIDATE→SUBMIT→TERMINATE with a **state machine** enforcing the whitelist (≤3 reads; propose exactly once; one validator-feedback turn; SUBMIT expects finish) — indefinite re-reads are structurally impossible |
| I3 | `improve_I3` | deterministic rule-based generator: zero model calls, symptom→rule mapping, idempotent on rerun |
| I4 | `improve_I4` | stronger pinned asset under the SAME protocol; sequential loading recorded via `sequential_load_cost` — incapability is never inferred from residency alone |

## 3. Software qualification (CPU, no GPU)

`tests/ij_h2/test_improver_recovery.py` — 22 PASS:

- Compiler: determinism, provenance binding, mandatory-brief non-truncation, token budgeting, **verdict-bearing file refusal**, symptom extraction, bounded observation window.
- Patch contract: valid patch accepted; unknown/forbidden components rejected; missing evidence_refs rejected; unknown fields rejected; NO_CHANGE requires justification; missing/null/empty reply classification; ambiguity (two patch objects) rejected.
- Trusted editor: effective-edit measurement, rollback to previous bytes, idempotence (second apply refused, bytes unchanged), NO_CHANGE passthrough non-effective, **syntactically valid patch proposing existing content = NOT effective**.
- I3: deterministic, zero model calls, effective on first run, no_change on rerun (idempotent).
- I2 phase machine: OBSERVE whitelist enforced (finish blocked while observing), valid patch applied and measured, read budget enforced at 3, invalid patch consumes the single validator-feedback turn then terminates **invalid** (never applied, script component never created).
- I1: valid one-shot patch applied and measured; garbage reply → invalid, zero edits.

Role-level physical characterization (3 models × 3 protocols × 48 cases) is **deferred behind BLOCKER-IJH2-1.1-A02** — no new formal physical scope without independent review. The machinery is self-checked CPU-only (`role_bench.py` offline selfcheck: 48/48 structure-graded, 24/24 selector-graded).

## 4. Protocol properties vs the E01-1.0 failures

| E01-1.0 failure | Recovery mechanism |
|---|---|
| zero-edit loop (native XML misread as finish) | patch contract parsed strictly; ambiguity rejected; finish without text ≠ valid |
| read-without-write loops | I2 read budget (3) + state machine; I1 removes the tool loop entirely |
| context overflow (HTTP 500) | Evidence Compiler bounds the packet token-wise with truncation records |
| misleading ok-status / silent base fallback | classification is explicit (no_change/proposal/invalid); effective edits measured by digests; upstream fallback can no longer be mistaken for a successful proposal |
| empty writes / empty finishes | missing/null/empty distinguished at the tool boundary and in finish_kind |
| "model writes scripts" | model never writes at all (I1/I2/I4); I0 remains for comparison only; editor refuses forbidden components |

## 5. Pre-registration link

Admission floors for the role-level matrix are preregistered at `configs/ij_h2/role_admission_floors.json` (registered before any outcome observation; see `reports/IJH2_11_ROLE_CAPABILITY_ATLAS.md`).

## 6. Cost accounting requirements carried into E02-R

A deterministic editor has zero additional Improver model calls, **not** zero total optimization cost: I3's cost is CPU compilation + candidate validation + evaluation; model-driven configs record `model_calls`, `tool_calls`, `wall_s` per outcome. All are journaled through the durable cross-process accounting repaired in H00.
