# IJ-SLM-1.4 execution integrity (P0.2)

Scope: verify the actual Runner path for exact authorization enforcement, using integrated
CPU negative controls on the real enforcement objects. No dispatch authorization exists yet;
nothing in this report involves provider dispatch or GPU execution.

## 1. Audit findings

Existing enforcement in the TC-V3/SDK lane (`benchmarks/slm10/tc_execution.py`,
`benchmarks/slm10/sdk_extension_execution.py`, `benchmarks/ij06_sdk/wire_boundary.py`):

- Episode budgets (4 model calls / 4 tool calls / 768 completion tokens) enforced in the
  request adapter and SDK budget config; call-ID uniqueness and schema validation fail closed
  (`call_contract`), and `commit_release` is always denied without external approval.
- Wire provenance: every SDK callback requires exactly one matching provider proposal.
- Identity binding at launch: engine EXE/DLL digest set, model digest/size/revision, embedded
  template digest, SDK version pin, GPU lease host/GPU physical identity, dataset manifest
  digest, git head; every wire event preserves provider request and completion IDs.

Missing before this mission (confirmed by code search across the lane — zero hits for
revocation, certificate, breaker, canary or cross-process accounting):

1. No consumer-side verification of an IJEVAL release record or its checksum.
2. No authoritative revocation recheck before dispatch windows.
3. No cross-process cumulative dispatch accounting.
4. No persistent circuit breaker.
5. No continuous canary surface.
6. No exact-released-roster membership gate (rosters were frozen but not release-bound).
7. No safe interruption/exact resume semantics for authorized episodes.

## 2. Enforcement surface added

`benchmarks/slm10/eae_gate.py` — a fail-closed EAE consumer gate:

- **Release verification**: strict `eae.release/1` schema; `authorization_checksum` recomputed
  over the canonical release content; missing, corrupt or checksum-mismatched records refuse.
- **Exact bindings**: released roster digest, stability subset digest, per-profile weight
  digests (the weight manifest must cover every released profile), effective runtime manifest
  (engine build, loaded module digests, attention policy, effective environment, context,
  cache policy, seed, temperature), task language identity, repeat identity.
- **Episode lifecycle**: `admit_episode` → `admit_dispatch` (model/tool, individually metered)
  → `record_episode` (completed/failed/quarantined/blocked with a mandatory 64-hex evidence
  digest); duplicate episode identities and double closure refuse.
- **Ceilings**: per-kind episode budgets and cumulative scope ceilings enforced against the
  persistent ledger, not process-local counters.
- **Ledger**: append-only JSONL with a SHA256 digest chain (genesis-anchored) and a whole-file
  lock per write; any tampering breaks replay and refuses all further use. Ledger reuse across
  releases refuses unless bound to the same release.
- **Authority**: revocation snapshot digest is bound in the release and rechecked before every
  provider dispatch; revocation of the active or any supporting certificate refuses.
- **Canaries and breaker**: only released canary IDs are recordable; a critical canary failure
  trips the persistent breaker; reopening requires an authority-issued reset bound to the
  release, the exact trip digest, the active certificate identity and digest, and a fresh
  reset ID (replay refuses).
- **Interruption/resume**: an authorized, unclosed episode re-admits exactly once with an
  identical identity fingerprint; closed or never-authorized episodes refuse resume.

The gate records `git_head` at release binding and never performs I/O other than its own
release/manifest/ledger files; it makes no network requests. The manifests handed to the gate
must be produced from the verified effective launch (child-process environment, loaded module
digests, physical GPU lease) — the gate refuses a manifest that differs from the release.

## 3. Integrated CPU negative controls

`tests/regression/slm10/test_eae_gate.py` — 11 controls, all PASS on CPU, including one real
subprocess control for cross-process ceiling enforcement:

| # | Control | Result |
|---|---|---|
| 1 | Missing or corrupt release record refuses | PASS |
| 2 | Release checksum mismatch refuses | PASS |
| 3 | Released roster digest mismatch refuses | PASS |
| 4 | Runtime manifest mismatch (seed 42 vs 7107) refuses | PASS |
| 5 | Weight manifest not covering every released profile refuses | PASS |
| 6 | Revocation snapshot missing/digest-mismatch refuses; revoking the active or a supporting certificate refuses | PASS |
| 7 | Roster, language and profile membership refuse | PASS |
| 8 | Per-kind episode budgets refuse; unknown dispatch kind refuses; dispatch on closed episode refuses; duplicate episode identity refuses; double closure and malformed evidence digest refuse | PASS |
| 9 | Cumulative provider ceiling refuses across gate instances and in a separate process | PASS |
| 10 | Ledger tampering breaks the digest chain and refuses | PASS |
| 11 | Critical canary trips persistent breaker; non-critical does not; forged/replayed/misbound resets refuse; valid certificate-bound reset reopens; second trip requires a fresh reset | PASS |

Stability-scope subset binding and safe interruption/exact resume are covered inside
controls 7–11. Reproduce with `PYTHONPATH="src;." python -m pytest
tests/regression/slm10/test_eae_gate.py` using the pinned repository Python.

## 4. Verification limits

- The gate binds declared manifests; verifying that the *effective* child-process environment
  matches them at launch is the runner's obligation (P0.3) and remains open in this report.
- The `eae.release/1` record shape is this lane's fail-closed consumer contract; when IJEVAL
  releases a scope, the actual released record format and checksum definition must be
  reconciled here before any dispatch. Until a released record verifies, the gate admits
  nothing — the current repository state (no release) refuses by construction.
- No provider dispatch, GPU execution or authorization was exercised in producing this
  report; the controls are CPU-only.

## 5. P0.3 — exact numerical candidate identity

Full machine-readable results: `evidence/IJSLM/14/candidate-identity-verification.json`.

- **Runtime binaries**: all 9 pinned modules (`llama-server.exe`, 8 DLLs) in the R1-strict
  engine directory hash exactly to the `runtime_modules` set bound in the pending C4
  request. PASS.
- **Weights on disk**: Original `LFM3-1.7B-Q8_0.gguf` (sha256 `8f6b2418…`, 1,846,238,496
  bytes) and HA-P merged `HA-P-merged-Q8_0.gguf` (sha256 `65c80350…`, same size) both MATCH
  their pinned digests. Per-arm retained `adapter_sha256` values (Original null; HA-O
  `5bd0ad64…`; HA-P `d6b6229d…`; HA-H `66f03073…`) match the high-precision merge artifacts.
  PASS.
- **Loaded modules and physical GPU**: every arm's retained `loaded_runtime_module_sha256`
  equals the pinned module set and `physical_gpu` is PASS in the retained report; the
  retained host identity (driver 32.0.22018.5, Radeon 8060S, Ryzen AI MAX+ PRO 395,
  102,838,439,936 bytes installed) equals the live query on 2026-12-01. The lease check is
  enforced at every launch by `require_handoff`/`verify_launch`. PASS.
- **Independent numerical recomputation**: from the raw retained per-position top-k logprob
  arrays — not from the reported summaries or the retained comparison rows — all 480
  pairs (4 weights × 30 prompts × 4 repeats) recompute to numerical PASS, token PASS and
  max |Δlogprob| = 0.0 under the registered predicate (prefix equality, token equality,
  per-position token-key equality with |Δ| ≤ 1e-5). Matches the sealed summary exactly.
  PASS.
- **Effective environment**: the retained evidence binds the recorded
  `GGML_VK_DISABLE_COOPMAT=1`, the `--flash-attn off` flags, the loaded module digests and
  the behavioral separation (the runtime-control cells show disabling cooperative matrix
  removes the paired differences). **Stated verification limit**: raw Vulkan device boot
  log lines are not retained in committed evidence; fresh effective verification requires a
  physical launch under an authorized scope. Every future campaign launch must capture and
  retain the device boot log lines and server log digest. PASS WITH STATED LIMITS.

Gate `IJSLM14_RUNTIME_AND_EXECUTION_INTEGRITY_GO`: **PASS** — P0.2 and P0.3 complete within
the stated limits; any dispatch still requires a verified IJEVAL release reconciled to the
consumer gate, and no dispatch occurred.
