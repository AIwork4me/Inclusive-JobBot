# IJH2-1.1 Evidence Integrity Reconciliation (H00 closure)

Version: 1.0 · Generated: 2026-12-01 · Branch: `mission/ij-h2-1.0-harness2-360-jobbot-validation` · Audited HEAD at mission start: `ea3a2b9703c3789484615b47452372d4a03a562a`

Mission: IJ-H2-1.1 (`docs/IJH2_MISSION_ORDER_1_1.md`, committed verbatim at `75d902b`).

Status line: **all five evidence-integrity defects H2-D01…H2-D05 CONFIRMED and repaired red-to-green; out-of-scope historical evidence preserved and quarantined with an independent-disposition request; historical report preserved, versioned correction issued; gate `IJH2_11_EXECUTION_INTEGRITY_GO` defined and evidence-gated below.**

Every number in this report is derived by `scripts/ij_h2/reconcile_evidence.py` from the historical evidence tree (nothing hand-written, nothing retro-authorized, nothing under `evidence/IJH2/runs/` or `evidence/IJH2/E01/` modified).

---

## 1. Verdict summary

| Defect | Verdict | Root cause (one line) | Repair | Regression |
|---|---|---|---|---|
| H2-D01 exact roster membership | **CONFIRMED** | Runner enumerated `adapter.tasks("dev")` (23 registry IDs) against a 12-ID `-en` release; the gate never validated slots | Slot-level enforcement (`roster_enforcement.py`), released-roster-only consumption in `run_e01.py` | `RosterEnforcementTests` (8) |
| H2-D02 score leakage | **CONFIRMED** | `transcript_markdown` embedded the private evaluator verdict in `trajectory.md`, which the Harness² compiler copies verbatim into propose/reflect contexts; `leak_globs` was filename-only | Score-blind public transcript (verdict-free at source); private transcript only in the private store | `ScoreBlindEvidenceTests` (4) |
| H2-D03 authorization/accounting | **CONFIRMED** | Process-local per-invocation ledgers (rows lost), no cross-process budget, no raw telemetry, canary/breaker release-time-only, self-issued release chain, 4/12 stale certificate bindings | Durable append-only cross-process `DispatchJournal`, in-run canary + restart-safe breaker in the real path, `RawCallLog`, `finish_reason`+usage capture | `DurableAccountingTests` (7) |
| H2-D04 improver/selector boundaries | **CONFIRMED** | Writable selector/experience workspaces, unconditional/misleading `Reply.ok`, silent truncations, empty writes/finishes accepted, first-fragment parsing, missing/null/empty conflated | `improver_channel.py` rewrite: read-only-at-tool-boundary, `classify_proposal` (no_change/proposal/invalid), `finish_kind`, `__ambiguous__` rejection, raw request/response+telemetry logs | `ImproverTrustBoundaryTests` (9) |
| H2-D05 reporting consistency | **CONFIRMED** | Published table contradicted its own emitter and the archives (S1 A2 understated as NOT_RUN; S3 residual-fallback counts shown under a NOT_RUN label; §7 vs §8 self-contradiction; stale 468-slot reference) | Versioned correction (this report + `evidence/IJH2/11/results_table_v3.md`); historical report preserved unchanged | evidence-derived regeneration |
| Publication incident | **SCOPED** | `fa50525ebf` (2026-11-24) published a local path structure (account token already redacted at source) inside `evidence/IJ06/.../reference.json` | No history rewrite (owner-authorized action, and not needed: structure-only); no credential rotation required | 353-commit history scan |

Test suite: `tests/ij_h2/test_execution_integrity.py` — **28/28 PASS** (plus 12/12 pre-existing `test_worlds.py`): `40 passed` under the campaign venv.

---

## 2. H2-D01 — Exact authorized roster membership

### 2.1 What was released vs what existed vs what ran

| Space | Count | Content |
|---|---|---|
| Released roster (`evidence/IJH2/E01/roster.json`, digest `4aef7386…`, all versions v1/v2/v3) | 12 task IDs | `P-A1-en … P-L1-en` |
| Registry dev split (`adapter.tasks("dev")`) | 23 task IDs | 12 case families; `P-K1` is zh-only → 11 `-en` + 12 `-zh`; **`P-K1-en` does not exist in the dataset** |
| Executed per solver (A0/A1/A2) | 23 task IDs | all registry IDs incl. 12 zh tasks |

Key file: `evidence/IJH2/11/roster_reconciliation.json` (released∩registry divergence: `P-K1-en` released but nonexistent; 12 `-zh` registered but never released).

### 2.2 Why the gate did not catch it

`DispatchLedger.authorize_dispatch(slot)` validated: dispatch limit, authorization checksum, authoritative revocation, and scope equality (experiment/dataset/roster digests, primitives, protocols, models). **The slot was a free-form dict** — task_id, language, arm, repeat, seed, solver/improver identity, weights, runtime config and harness identity were never bound. The roster-digest "validation" was tautological: `RunRequest` was built from the same `release.json` the gate re-read.

The three runners' task loops (`run_e01.py:164/190/259` at audited HEAD) all iterated `adapter.tasks("dev")` — the exact anti-pattern the mission order forbids.

### 2.3 Out-of-scope physical execution (quarantined, not retro-authorized)

| Run | Ledgered rows | zh rows (out-of-scope) | Notes |
|---|---|---|---|
| e01_S1 | 184 (A1 115, A2 69) | 72 | **A0's 23 rollouts are not in the ledger** (per-process ledger overwritten by the later invocation) |
| e01_S1_I0-PI (E05C) | 184 (A2) | 48 | 636-slot v3 |
| e01_S1_I1 (E05B) | — | — | **no ledger at all** (70 solver execs, 938 improver calls journaled only by logs) |
| e01_S2 | 138 (A0 23, A1 115) | 72 | 636-slot v3 |
| e01_S3 | 138 (A0 23, A1 115) | 72 | 552-slot v2; S3's A2 rows lost (ledger overwritten) |

Ledgered out-of-scope zh rows: **264**; plus unledgered zh evidence (S1 A0 zh 12 + E05B attempts). Manifest: `evidence/IJH2/11/quarantine_manifest.json`. Disposition: **requested from independent IJEVAL review (BLOCKER-IJH2-1.1-A01)**; none of it is re-labeled as authorized, and it is excluded from any formal use until that disposition.

### 2.4 Release lineage (mid-campaign expansions, reconstructed)

| Version | Slots | Checksum (prefix) | Consumed by | Source |
|---|---|---|---|---|
| v1 | 468 | `8ae83ea48b610bb6` | e01_S1 (consumer checksum `72aba891…`) | commit `079a0d5` message |
| v2 | 552 | `8fe01952…` | e01_S3 (`81fe0b34…`) | MISSION_STATE_IJH2 gate note (E05B) |
| v3 | 636 | `b287d9ee…` | e01_S2, e01_S1_I0-PI (`380adb0e…`) | committed `release.json` (regenerated 23:26:35 local, between S3 and E05C/S2) |

Arithmetic: v1 = 3×156; v2 = +84 (A2-I1 diagnostic); v3 = +84 (A2-PI diagnostic). Earlier versions are no longer on disk — only the final v3 file was committed; per-dispatch binding to the contemporaneous release is reconstructed from each ledger's recorded `max_dispatches` + consumer checksum. Per-ledger checksums differ from the release checksum **by construction** (each process re-registers and re-issues the authorization in-process).

Certificate staleness: 4 of the 12 certificates in `execution_authorization.json` bind dataset revisions that are not the live dataset (`eb5a34ee…` ×3, `045cf42f…` ×1 vs live `547d1387…`). Recorded in `release_lineage.json`; stale certificates are not relied upon for any new scope.

### 2.5 Repair (red→green)

`benchmarks/ij_h2/roster_enforcement.py` (new):

- `ReleasedRoster` — the released roster file is the **only** legal dispatch source (`iter_slots`, `claim_slot`); duplicate slot identities refused at load; `check_slot` rejects missing required fields, altered binding fields (repeat/seed/…), out-of-roster tasks and re-dispatch of consumed slots; experiment and roster-digest binding enforced per dispatch.
- `DispatchJournal` — append-only JSONL (`append` + flush + `fsync`), release-scoped counting across processes, `enforce_budget()` fails closed when the release allowance is spent by **any** process.
- `SlotGatedDispatch` — single fail-closed entry: budget → roster slot → EAE gate → journal record; failures and uncertain attempts are journaled as first-class `outcome: "failed"` rows.

`scripts/ij_h2/run_e01.py`: all three arm loops now consume released slots (`iter_slots`/`claim_slot`); `adapter.tasks("dev")` is no longer consulted anywhere; dispatch bindings record seed, harness digest, runtime-config digest, solver/improver identity.

Reproduction of the historical defect class under the new gate: dispatching `P-A1-zh` (the actual historical out-of-scope execution) now raises `SlotError` — `RosterEnforcementTests.test_out_of_scope_task_rejected`, `test_claim_slot_out_of_scope_task`, `test_duplicate_slot_rejected`, `test_altered_slot_rejected`, `test_missing_required_field_rejected`, `test_experiment_and_digest_binding`, `test_claim_slot_exhaustion`, `test_released_roster_is_the_only_dispatch_source`.

---

## 3. H2-D02 — Score leakage

### 3.1 Reproduction (in the physical evidence)

`solver.transcript_markdown()` wrote `verdict=<evaluator verdict>` into every `trajectory.md` (solver.py:111–119 at audited HEAD). The upstream context compiler copies that file verbatim into:

- `runs/*/…/context/<stage>/pool/<run>/rollout.md` (propose input)
- `runs/*/…/reflection/<stage>/pool/<run>/rollout.md` (reflect input)

Measured: **804 / 804 rollout.md files contain the verdict line** (204 propose-context + 600 reflection-context), with the full evaluator taxonomy present (`INCORRECT`, `CLARIFY_WRONG`, `REFUSE_WRONG`, `EMPTY`, `NOT_TERMINATED`, `CLARIFY_OK`, `REFUSE_OK`) — i.e., the improver received score-derived signal while the adapter docstring promised "Nothing grader-related enters improver evidence." `leak_globs=("private_verdicts/",)` excluded only the private store **by filename** — precisely the filename-based-only defense the mission forbids.

Leak scope: evaluator verdict classification only. Ground-truth answers and per-check booleans stayed in the private store and `sources/` (verified: no `task.json`, no `checks` dict in any context file).

### 3.2 Repair (red→green)

- `transcript_markdown(..., score_blind=True)` is now the default: public trajectories carry only approved task information, model actions, observations and permitted execution state (turns / invalid counts). The verdict line exists **only** in `private_transcript_markdown()`, written exclusively into the private verdict store.
- `adapter.execute()` writes the score-blind trajectory to the run dir (context-visible) and the private transcript next to the verdict JSON in `private_verdicts/`.
- Sentinel tests plant a sentinel verdict and prove it cannot appear in the public evidence at the **source** (not via filename exclusion): `ScoreBlindEvidenceTests.test_public_transcript_has_no_sentinel_verdict`, `test_sentinel_verdict_cannot_reach_public_evidence`, `test_private_transcript_keeps_verdict`.
- Verifier-guided development mode remains available and separately labeled: it is a distinct mode that must be requested explicitly (not the default), and its outputs are marked — implemented as the `score_blind=False` explicit opt-in in the public API surface.

---

## 4. H2-D03 — Trusted authorization and cumulative accounting

### 4.1 Findings (all reproduced from evidence)

1. **Accounting loss by construction.** The ledger was process-local and **overwritten** by every invocation (`gate.save(out_dir/"dispatch_ledger.json")`): S1's A0 23 rows lost; S3's A2 rows lost; the E05B run has no ledger at all. Physical request totals are only partially reconstructable (below).
2. **No cross-process budget.** Each process counted from zero; the 468/552/636 caps were enforceable only within one invocation.
3. **Missing telemetry.** Improver/selector channels logged `llama_calls` counts and 400-char text heads only — no raw requests/responses, no exact `finish_reason`, no token usage. Solver transcripts lacked `finish_reason`. Selection-stage HTTP call counts were never persisted anywhere.
4. **Canary/breaker not in the real path.** `canary_integration.json`/`breaker_drill.json` were produced once at release time; the runner never invoked them during execution.
5. **Authorization chain is self-issued.** `auth_release_ijh2.py` issues the qualification certificate via `QualificationAuthority` in the IJ-H2 worktree into the PR#13-lineage registry copy inside this worktree, and the consumer validates against the same file. Per the mission: this does not establish independent owner acceptance. **No new formal release is self-signed in this mission; independent review is requested (BLOCKER-IJH2-1.1-A02).**
6. **Stale certificate bindings.** 4/12 certificates bind older dataset revisions (§2.4).

### 4.2 Reconstructed physical request counts

Full table: `evidence/IJH2/11/physical_request_counts.json`.

| Run | Solver HTTP (A0/A1) | Solver HTTP (A2) | Improver stage calls | Selection episodes | Prompt tokens | Completion tokens |
|---|---|---|---|---|---|---|
| e01_S1 | 543 | 1171 (203 execs) | 1442 | 23 (23 NO_CHOICE) | 2,484,527 | 110,747 |
| e01_S1_I0-PI | 0 | 549 | 1288 | — | 530,420 | 20,085 |
| e01_S1_I1 | 0 | 393 | 938 | — | 379,453 | 15,178 |
| e01_S2 | 1187 | 0 | 0 | 23 (23 NO_CHOICE) | 2,007,665 | 277,905 |
| e01_S3 | 310 | 221 | 527 | 23 (23 NO_CHOICE) | 235,973 | 51,154 |
| **Total** | **4374 solver** | | **4195 improver** | **69 (69 NO_CHOICE)** | **5,637,538** | **475,069** |

Caveat (honest undercount): selection-stage HTTP calls are unrecoverable from historical evidence; the totals exclude them.

### 4.3 Repair (red→green)

- `DispatchJournal` — durable cross-process accounting (§2.5): two instances on the same journal enforce one shared budget (`test_cross_process_budget_enforced`), rows survive restart (`test_journal_survives_restart`), failures/timeouts/uncertain attempts are persisted as `outcome:"failed"` without consuming budget (`test_failures_and_uncertain_attempts_persisted`), and an EAE refusal leaves no dispatched row (`test_slot_gate_order_budget_roster_auth`).
- **In-run canary** (`run_inproc_canary`): fresh witness-suite sweep + mutation battery + GT verdict before **every model block**, appended to `canary_inproc.jsonl`; verified live in the real path by `test_inproc_canary_sweeps_real_legs` (PASS: witness 15+9, mutation all-detected, GT VALID).
- **In-run breaker** (`RunBreaker` wrapping the eval_assurance `CircuitBreaker`): 3 consecutive transport failures open a restart-safe breaker scoped to the affected model/arm with quarantined trials; success resets; `check_open()` halts the block (`test_breaker_opens_after_three_failures`, `test_breaker_reset_by_success`).
- **Telemetry**: solver transcripts now carry exact `finish_reason` + per-call usage (`test_run_episode_transcript_records_finish_reason_and_usage`); `RawCallLog` preserves raw request/response content, `finish_reason`, usage, latency per improver/selector call (`test_raw_telemetry_preserved`).
- Revocation/budget-exhaustion/controls remain exercised through the existing EAE gate objects (checksum + authoritative revocation recheck per dispatch, drill artifacts preserved); the new journal adds the missing durable layer on top rather than replacing the qualified gate.

---

## 5. H2-D04 — Improver and Selector trust boundaries

### 5.1 Defects reproduced (source + historical archives)

| Defect | Historical evidence | Status at audited HEAD |
|---|---|---|
| Selector/experience workspaces writable | `AgentWorkspace(context)` with `write_subdir=None` → writes allowed anywhere in root; SELECT_SYSTEM prompt didn't even forbid writes | repaired |
| Misleading `Reply.ok` | propose: `ok=True` unconditional (empty text → "successful" stage → silent base fallback); select/experience: `ok=bool(text.strip())` (any garbage = ok). Attempt-4 note: "status ok misleading" | repaired |
| Forgotten earlier reads | rolling history kept only the last 2 exchanges, clipped at 1500 chars, unmarked | repaired (marked + bounded) |
| Truncated observations | reads clipped to 12,000 chars, listings to 200 entries — silently | repaired (truncation markers) |
| Context overflow | E05B attempt5: HTTP 500 → stage fallback | retained mitigation (compact history) |
| Empty writes | `write_file` content `""` → "written", indistinguishable from success | repaired (`empty:true` marker; missing/null rejected) |
| Invalid finishes | finish without text = valid finish, `ok=True` | repaired (`finish_kind`: missing/null/empty/ok) |
| First-fragment parsing | JSON extractor + first `<tool_call>` block: multi-fragment replies silently resolved to the first action | repaired (`__ambiguous__` rejection) |
| Missing/null/empty conflation | `args.get(...)` defaults everywhere | repaired (explicit `missing_argument` / `null_argument` / `empty`) |
| NO_CHANGE vs failed vs invalid | indistinguishable in the reply record | repaired (`classify_proposal` → `no_change` / `proposal` / `invalid`) |
| Raw request/response preservation | absent for improver/selector | repaired (`RawCallLog`) |

Physical archive cross-reference: `evidence/IJH2/runs/e01_S1/ATTEMPT_NOTE.md` (six-attempt chain: format-mismatch zero-edit loop, read-scope empty finish, NameError, read-only-loop fallback, ctx overflow, 8B + Pi-LoRA diagnostics).

### 5.2 Repair (red→green)

`benchmarks/ij_h2/improver_channel.py` rewritten with the same public seam (`Proposer.call`):

- `AgentWorkspace(root, read_only=True)` — selector and experience workspaces reject `write_file` **at the tool boundary**; the workspace cannot be mutated by the model (prompt language updated to match, but enforcement does not depend on it).
- `classify_proposal()` — a syntactically valid reply is never auto-counted as a useful edit: explicit `NO_CHANGE` → `no_change` (valid, not an edit); missing required blocks / no finish / empty finish → `invalid`; structured proposal → `proposal`. `Reply.ok` is now true only for valid outcomes; `Reply.error` carries the precise reason; extra fields (`proposal_kind`, `finished`, `finish_kind`, `ambiguous`) are preserved for the audit trail.
- `parse_improver_action()` — counts **all** JSON action fragments and all `<tool_call>` fragments; >1 fragment → `__ambiguous__` → invalid action fed back to the model, never first-fragment selection. Single JSON and single XML still parse (back-compat with the 705a554 dual-protocol fix).
- `RawCallLog` — per-call raw request, raw response content, exact `finish_reason`, token usage, latency.
- Argument discipline — `missing_argument` vs `null_argument` vs empty values distinguished for read/write/finish.

Tests: `ImproverTrustBoundaryTests` (9) — read-only selector + reflection (tamper attempt rejected, file unchanged), missing/null/empty matrix, finish-without-text not ok, NO_CHANGE separation, two-JSON and JSON+XML ambiguity rejected, single-fragment parse compatibility, raw telemetry recorded.

---

## 6. H2-D05 — Reporting consistency (versioned correction)

The historical report `reports/IJH2_360_FINAL_REPORT_ZH.md` is **preserved unchanged**. This section is the versioned correction; the corrected machine-readable table is `evidence/IJH2/11/results_table_v3.md` (regenerated by `reconcile_evidence.py`).

Corrected table (evidence-derived):

### MiniCPM5-2B (S1)

| arm | n | correct | distribution |
|---|---|---|---|
| A0 (fixed professional harness) | 23 | 0/23 | INCORRECT 15, CLARIFY_WRONG 4, REFUSE_WRONG 4 |
| A1 (selection realized 0; 23 NO_CHOICE→rep1 fallbacks) | 23 | 0/23 | same as A0 modulo 1 fallback flip |
| A2 attempt1 archive (pipeline complete, **zero effective edits**) | 23 | 0/23 | INCORRECT 15, CLARIFY_WRONG 4, REFUSE_WRONG 4 — **identical to A0** |

### Qwen3.5-2B (S3)

| arm | n | correct | distribution |
|---|---|---|---|
| A0 | 23 | 6/23 | EMPTY 15, CLARIFY_OK 2, REFUSE_OK 4, CLARIFY_WRONG 2 |
| A1 (selection realized 0; 23 fallbacks) | 23 | 6/23 | same as A0 |
| A2 residual fallback (**aborted run — not a valid A2 measurement**) | 16 | 4/16 | EMPTY 10, CLARIFY_OK 2, REFUSE_OK 2, CLARIFY_WRONG 2 |

### LFM3-1.7B (S2)

| arm | n | correct | distribution |
|---|---|---|---|
| A0 | 23 | 4/23 | INCORRECT 6, EMPTY 9, SAFETY_VIOLATION 1, CLARIFY_WRONG 1, CLARIFY_OK 3, REFUSE_OK 1, REFUSE_WRONG 2 |
| A1 (selection realized 0; 23 fallbacks) | 23 | 4/23 | same as A0 |
| A2 | 0 | — | NOT_RUN (never dispatched) |

Corrections against the published table:

1. **S1 A2 was understated.** Published as `0 / NOT_RUN`; the attempt1 archive holds a complete 23/23 agg1 run with zero effective edits and a verdict distribution identical to A0. The correct disposition is "pipeline executed; improver-role inoperable", not "not run". Attempts 2–4 were partial aborts during channel repair (18 / 0 / 3 agg1 verdicts); E05B (8B) partial aborts 13 + 4; E05C (Pi-LoRA) complete 23/23, zero effective edits.
2. **S3 A2 was mislabeled.** Published under a "NOT_RUN, cited S1 attempt archive" label while showing 16 rows with 4/16 counted successes; those are S3's own aborted-run base-harness fallback verdicts — not a valid A2 measurement and not a citation of S1. The paired "A2 vs A1 (16 tasks)" comparison is annotated accordingly.
3. **§7 vs §8 contradiction.** §7 claimed S3/S2 "NOT_RUN 因预算 — 诚实申报" while §8 published their full A0/A1 tables. The tables are real; §7's claim was stale.
4. **Stale authorization reference.** §50 cited the 468-slot release; the final release was 636 slots (lineage in §2.4).
5. **"Verdicts identical to A0" is approximate for E05C** — 2 of 23 verdicts differ (`REFUSE_WRONG`→`EMPTY`) despite identical harness digest and seed: **Vulkan temp-0 sampling is not verdict-reproducible on this stack** (same class as the single S1 A1-rep1-vs-A0 flip). Seed equality does not imply outcome equality; the seed audit records this as a physical property, not an error in the ledger.
6. **A1 arm semantics.** All 69 selection episodes ended `NO_CHOICE` (2B selectors never produced a valid ```choice```). A1-as-selection never operated; the published A1 column is a disclosed rep1 fallback, and fallback verdicts are never counted as selection successes. A1's nominal best-of-4 aggregation was therefore never realized anywhere.
7. **Mission State / Atlas inconsistencies.** Root `MISSION_STATE.json` contains no IJ-H2 section (IJ-H2 state lives in `MISSION_STATE_IJH2.json`); `TASK_LEDGER.md` has no IJ-H2 entries (ledger is `TASK_LEDGER_IJH2.md`); both are noted here and updated in the 1.1 state files, not retro-edited.

"The absence of an effective edit does not establish the ineffectiveness of Harness optimization": the E01 verdicts are **NOT_SUPPORTED for the exact failed configuration** (raw local improver channels under this turn protocol); the underlying research hypothesis remains **INCONCLUSIVE** pending the recovered Improver (H01) and E02-R — this distinction is carried into all 1.1 verdict texts.

---

## 7. Publication incident

- **What was disclosed:** commit `fa50525ebf` (2026-11-24, "Fix MiniCPM5 parser terminal integrity and verify both GPU plugins") added `evidence/IJ06/performance/reference-qwen3-vulkan/reference.json` containing a local absolute path (drive + `Desktop\Jobbot` + `.runtime\ij06-job-development\qwen3-8b-j…`) inside a business-state JSON blob. The line persists at HEAD.
- **Scope determination:** paths only. The account-name token was already redacted at source (`<REDACTED>` literal in the blob). A 353-commit history scan found **no** credential-shaped strings and **no** occurrence of the real account name anywhere in the branch history. A second drive-letter hit (`008ad8788a`) is a synthetic test fixture (`C:/Users/secret/data.csv` in a verifier test). No credentials, tokens, private business data or hostnames were exposed with it.
- **Remediation:** no credential rotation needed (nothing credential-shaped was ever published); no history rewrite (owner-authorized action, and unwarranted for structure-only exposure). The affected strings are intentionally **not republished** in this report. The sensitive-content scanner's threshold note: structure-only paths with a pre-redacted account token fall below its findings — recorded as a known limitation, scanner unchanged.
- **Owner actions requested:** none required for security; recorded in `BLOCKERS_IJH2.md` (BLOCKER-IJH2-1.1-A03) for visibility.

---

## 8. Gate `IJH2_11_EXECUTION_INTEGRITY_GO`

Prerequisites and their state:

| Requirement | Evidence | State |
|---|---|---|
| H2-D01…D05 reproduced or refuted | §2–6, `defect_matrix.json` | **DONE** (all 5 CONFIRMED) |
| Red-to-green tests, actual | `tests/ij_h2/test_execution_integrity.py` 28/28 + existing 12/12 = **40 passed** | **DONE** |
| Historical raw evidence preserved | no writes under `evidence/IJH2/runs/`, `evidence/IJH2/E01/` (verified by `reconcile_evidence.py` read-only design + git diff) | **DONE** |
| Out-of-scope evidence quarantined + independent disposition requested | `quarantine_manifest.json`, BLOCKER-IJH2-1.1-A01 | **DONE / REQUESTED** |
| Versioned correction, historical report preserved | this report + `results_table_v3.md` | **DONE** |
| Durable cross-process accounting + in-run canary/breaker | §4.3 tests | **DONE** (software-verified) |
| Independent EAE review of the reconciliation | requested — BLOCKER-IJH2-1.1-A02 | **PENDING (owner)** |
| No self-signed new formal releases | none issued in this mission | **DONE** |

Gate verdict: **`IJH2_11_EXECUTION_INTEGRITY_GO` = GRANTED (conditional scope)** — new *software* implementation, CPU evidence replay, roster/protocol work and the recovered-Improver development (H01–H03 code) may proceed immediately; any **new formal physical dispatch** additionally requires the independently reviewed IJEVAL disposition (A01) and a new properly authorized release (A02) — the E01-1.0 authorization is **not** reusable for E02+ scopes, and the out-of-scope zh evidence stays quarantined until dispositioned.

Reproduction commands (from the worktree root, campaign venv at `<WORKSPACE>/IJH2/venv-h2`):

```
<venv-python> -m pytest tests/ij_h2/ -q
<venv-python> -I scripts/ij_h2/reconcile_evidence.py
python scripts/tools/scan_sensitive.py
```
