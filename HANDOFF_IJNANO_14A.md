# HANDOFF — IJ-NANO-1.4A

## Where this mission starts from

IJ-NANO-48H finalized 2026-11-30 (H+44.1, final commits `0aba98e` →
`e1b6ffa`): 3,840/3,840 physical trials sealed across five scopes, zero
integrity problems, remote verified. This mission (1.4A) continues PR #11
from `e1b6ffa` without restarting the 48H campaign and without repeating
completed physical evidence.

## Read first

1. `docs/IJNANO_14A_MISSION_ORDER.md` — the order (verbatim, sha256
   `c916f87f…`).
2. `MISSION_STATE_IJNANO_14A.json` — gates, preregistered panels,
   reconciliation, non-negotiables.
3. `TASK_LEDGER_IJNANO_14A.md` — task status + physical accounting.
4. `BLOCKERS_IJNANO_14A.md` — what is blocked and by whom.
5. `docs/IJNANO_14A_TERMINOLOGY_CLARIFICATION.md` — corrected scientific
   terminology for campaign conclusions.
6. `reports/IJNANO_48H_FINAL_REPORT.md` and
   `reports/IJNANO_03_SLM_COGNITIVE_CAPABILITY_ATLAS.md` — the executed
   baseline this mission audits and extends.

## Execution state at freeze

- P0 complete: order committed verbatim, plan frozen
  (`IJNANO_14A_RESEARCH_PLAN_FROZEN` GRANTED), terminology clarified.
- P1 COMPLETE (2026-11-30): offline failure-mechanism audit finished —
  `reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md`,
  `evidence/IJNANO/14A/failure_mechanism_atlas.json`,
  `evidence/IJNANO/14A/trial_mechanism_ledger.jsonl`. Headline: A1
  budget-empty 1,300 (all EMPTY trials finish=length at exactly 1,024
  tokens; reasoning channel NOT captured — transport.py:133 keeps only
  message.content), A2 truncated 58, B parse-lost 690 (ALL judged
  INCORRECT by the reference oracle — zero content-correct answers
  masked by parsing), C semantic 253, CORRECT 1,539; D/F/G empty;
  undeclared output contracts established as family-level E findings.
  Pinned-parser replay agreed with sealed verdicts on 3,840/3,840.
  Gate `IJNANO_14A_FAILURE_MECHANISM_ATLAS_READY` = PASS.
- P2 COMPLETE (2026-11-30): platform re-verified
  (`evidence/IJNANO/14A/platform_verification.json`); reasoning-policy
  runtime contract v1 (`docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md`);
  EAE qualification request R-0..R-7 published
  (`docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md`) and posted on
  PR #13. Physical P3+ remains BLOCKED on EAE releases (14A-B-001);
  R-0 (reasoning-policy wire-verification diagnostic) gates every
  P3/P4 dispatch.
- AUTH-0 preparation (2026-11-30, continuing while EAE scopes are
  pending): runner capture extension IMPLEMENTED — `transport.py`
  carries `REASONING_POLICY_FLAGS` (T0/T1/T2-64/128/256/512) and
  persists `message.reasoning_content` into telemetry; `campaign.py`
  writes content-addressed `artifacts_reasoning/<sha24>.json`, records
  `reasoning_artifact_sha256` on the row, strips the raw text, and
  accepts `--reasoning-policy`. Renderer digest intentionally changed
  → all 14A experiments run under NEW identities (guarded by test);
  sealed 48H evidence untouched. Tests:
  `tests/ij_nano/test_n03h_reasoning_capture.py` 10/10; n03h 25/25;
  n03_runner 24/24.
- R-0 EXECUTION PHASE OPENED (2026-11-30, order
  `docs/IJNANO_14A_R0_MISSION_ORDER.md` sha256 `ae7d0431…` committed
  verbatim): EAE released
  `N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1` (AUTH-1, checksum
  `452cf6b3…`, roster digest `0ad89739…`, 48 slots, pin `1bff10d`,
  registry gen 6, cert `512efb617a9cb4c8` stays revoked). Lanes
  reconciled at IJNANO `87c3057` = remote, IJEVAL `f0328a5` = remote.
- S0 COMPLETE (2026-11-30, commit `732244b`): R0-D01..D07 closed
  red-to-green. Red 27/33 at the audited HEAD → green 34/34 at
  `732244b` (`tests/ij_nano/test_n14a_r0_runner_integrity.py`);
  regressions: reasoning_capture 10/10, n03h_bootstrap 15/15,
  n03_runner 24/24, full tests/ij_nano discovery 348/348.
  `IJNANO_14A_R0_RUNNER_INTEGRITY_GO` GRANTED (S0 software-readiness
  scope ONLY). Report:
  `reports/IJNANO_14A_R0_RUNNER_INTEGRITY_CLOSURE.md`; evidence:
  `evidence/IJNANO/14A/R0_RUNNER_INTEGRITY/`. New runner machinery:
  slot-direct roster execution + `plan_integrity_report` (exact
  equality), `runtime_identity_digest` transport keying with
  fail-closed `_bind_transport`, v2 slot-aware trial identities +
  `SlotAwareDualPathSession`, `wire.py` lossless field-state capture
  (`n14a-r0-wire-capture-v1`), `dispatch.py` DispatchLedger (pre-send
  intents, atomic 48-limit, UNCERTAIN dispositions, retry allowance
  0), `resume_integrity_check`, durable EAE recheck + scope-pin
  admission. S1 (physical 48-slot execution) is now UNBLOCKED but
  still requires: fresh clean-slate workdir, host GPU lease, per-slot
  policy servers — dispatch rules in the campaign CLI
  (`run --scope AUTH-1-R0`).
- S2 COMPLETE (2026-11-30, commit `7e3ead8`): downstream rosters
  frozen + published BEFORE R-0 execution — R-1 (1,080 slots, digest
  `1502bb90…`), R-2 (540, `3d346494…`), R-3 (720, `7c7491d4…`),
  Contract Clarity factorial (720, `6da70399…`); panels DEV-60 /
  DIFF-60 / CC-60 registered; handoff doc
  `docs/IJNANO_14A_DOWNSTREAM_ROSTER_HANDOFF.md` → IJEVAL can
  qualify without waiting.
- S3 COMPLETE (2026-11-30, commit `664ab13`): semantic/structural
  reconciliation published
  (`reports/IJNANO_14A_SEMANTIC_STRUCTURAL_RECONCILIATION.md`) —
  690 B-class trials classified through REAL pinned oracle
  comparisons: A=99 fully-correct-structurally-invalid / B=140
  partial / C=22 / D=429 NOT_EVALUABLE; atlas "zero content-correct"
  claim REFUTED diagnostically; P1 replay renamed parser-
  classification replay agreement; C22 `construction.wrapper`
  attribution WITHDRAWN (only such primitive in C01–C32); atlas
  ADDENDUM v1 banner. Diagnostic layer only; zero historical
  verdicts modified.
- S1 COMPLETE (2026-11-30, commit `a19fbc1`): R-0 EXECUTED AND
  SEALED — 48/48 slots, exactly 48 physical attempts = 48 ledger
  intents, 0 uncertain/failed, 0 integrity problems, seal
  14:48:09Z. One live fault (crash-after-response at slot 1, my
  SlotAwareDualPathSession bug) recovered OFFLINE from the preserved
  wire artifact per §60 with zero new dispatches; fault class now a
  permanent red-to-green test (36/36). Wire findings (diagnostic
  only): T1 server-level suppression on all 3 models (token-grade
  NOT_ESTABLISHED — runtime exposes no reasoning-token counters);
  T2 ladder monotone with exercised boundaries (char-provenance
  layer recorded); T0 reproduces the A1 mechanism LIVE on
  LFM3+Qwen with the reasoning channel captured; all 12 preregistered
  repeat pairs byte-identical. Report:
  `reports/IJNANO_14A_R0_PHYSICAL_WIRE_VERIFICATION.md`; evidence:
  `evidence/IJNANO/14A/R0/`; passports:
  `atlas/ij_nano/r0_model_reasoning_policy_passports.json`.
  Gates: DIAGNOSTIC_EXECUTION_COMPLETE = PASS;
  BEHAVIOR_ACCEPTANCE REQUESTED (PR #13 comment 7282131901);
  R1_FORMAL_AUTHORIZATION REQUESTED against the frozen roster.
- NEXT (awaiting IJEVAL): R-0 behavior acceptance → R-1 release →
  execute R-1 (1,080 slots) via the same integrity-gated runner;
  R-2/R-3 rosters already published. GPU lease released at seal.

## How to resume

1. `git -C <IJNANO worktree> fetch && git rev-parse HEAD` — verify
   remote identity; never force-push, never merge PR #11.
2. Check `TASK_LEDGER_IJNANO_14A.md` for current IN_PROGRESS row.
3. Offline audit: `python -I scripts/ij_nano/14A/audit_failure_mechanisms.py`
   (writes `evidence/IJNANO/14A/`; run from repo root; never edit sealed
   scope directories).
4. Physical dispatch requires, per scope: EAE released checksum consumed
   under a per-scope pin (`runtime/eae_pin/<rev>/`), fresh canary sweep
   with per-batch leg injection, host GPU lease via
   `benchmarks/root_cause/gpu_lease.py`, and a clean campaign workdir
   (stale OPEN breakers silently suppress re-runs).
5. Commits: stage → `python -I scripts/tools/publish_check.py --staged`
   (bare, never piped; BLOCKED = hard stop; re-`git add` after any fix)
   → small logical commit → retry-push → verify remote HEAD → update
   Issue #10 / PR #11 at milestones.

## Hard rules (from order + AGENTS.md)

- Single-writer per worktree; IJEVAL/IJSDK/PR #9/Factory worktrees are
  read-only for this lane — notify via GitHub/handoff.
- Every result is PASS / FAIL / INCONCLUSIVE / BLOCKED / NOT_RUN.
- No hidden answer access; no benchmark optimization through answer
  substitution; reasoning fragments are never final answers.
- Preregister every panel before observing treatment outcomes; freeze
  adaptive policies before the transfer-audit population.
- No credentials, private paths, or unlicensed assets in evidence.
