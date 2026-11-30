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
- P2+ physical work is BLOCKED on EAE scope releases (14A-B-001);
  qualification request to be published and coordinated via PR #13
  (comment only — IJEVAL worktree is read-only for this lane).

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
