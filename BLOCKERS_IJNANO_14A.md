# BLOCKERS — IJ-NANO-1.4A

Carried from IJ-NANO-48H (`BLOCKERS_IJNANO_48H.md`) plus new 14A items.
Every blocker names its owner and the exact resume condition.

| ID | Blocker | Affects | Owner | Resume condition |
|----|---------|---------|-------|------------------|
| 14A-B-001 | ~~No EAE releases yet for any 14A scope~~ **UPDATED 2026-11-30**: R-0 wire diagnostic RELEASED (checksum 452cf6b3…, AUTH-1, 48 slots, pin 1bff10d) — Runner integrity closure (S0) still gates its physical execution. Remaining pending releases: R-1 reasoning budget, R-2 generation budget, R-3 output protocols, Contract Clarity factorial, R-5 adaptive, R-4 larger-model, R-6 learnability, R-7 Runtime mechanisms. R-0 authorization does NOT imply R-1+ authorization; diagnostic ≠ formal qualification. | P3–P9 physical dispatch (R-0 unblocked after S0) | IJEVAL lane (PR #13) | Per-scope released checksums consumable under per-scope EAE pins; R-1..R-3 additionally await frozen slot-level rosters from this lane (order §19-20); old 1,024-token chat certificates grant nothing for new protocols |
| 14A-B-002 | AUTH-3 protected confirmation (960 slots) blocked by design | final confirmation | mission owner | owner freeze of model identities/policies; population never opened for coverage |
| 14A-B-003 | E3/E4 sandbox: no docker/WSL on host | native reproduction, cross-harness | machine owner (AGENTS.md: system software changes need owner) | owner installs/authorizes sandbox or approves source-study-only path |
| 14A-B-004 | E5 factorial requires IJ-FACTORY coordination + business-evaluation qualification | P10 | IJ-FACTORY lane | qualified business-eval population agreed; never bypass IJN-B-002 |
| 14A-B-005 | Larger-model (8B/14B) asset admission: exact identity, runtime support, context capacity, memory under intended configuration unverified | P6 | IJ-NANO (this lane, after EAE scope) | platform verification + separate admission battery; report actual admitted configuration; no full-GPU-residency claim if CPU offload occurs |
| 14A-B-006 | `git push` intermittent connection resets on this host | delivery | environment | retry-push loop with 30–45 s backoff; verify remote HEAD explicitly (48H-proven pattern); NEVER pipe push through `tail &&` chains (masks the failure exit — hit 2026-11-30 on the roster push) |
| 14A-B-007 | R-7 N07 slot roster cannot be frozen: arm definitions must be verified from the registered N07 contract after N06B/C runtime-mechanism implementation (order §44–45, §20 forbids aggregate counts without executable membership) | P9 | IJ-NANO (this lane, after N06B/C) | N06B/C mechanisms implemented + arm definitions verified → deterministic 3,600-slot roster published with digest |
| 14A-B-008 | GPU owned by the IJ-H2 E01 run (`run_e01.py --model S1 --arms A0,A1,A2`, deadline 2026-11-30T22:22:30Z) | R-0 physical execution | IJ-H2 lane (§55 single-owner rule) | owner releases; then IJ-NANO acquires the host-wide lease and runs the exact 48-slot R-0 roster (fresh clean-slate workdir, ≤48 ledgered dispatches) |

## Carried preserved blockers (not 14A-owned)

- IJE-B-004: IJ-SDK D01–D03 unrepaired (owned by IJ-SDK mission).
- IJN-B-002: formal business claims (>99% reliability) require independent
  evidence; narrowed to formal business claims only.

## Rules

- Software failures must never silently become model failures.
- When a scope is blocked, continue genuinely authorized (AUTH-0) work;
  never run unauthorized experiments merely to keep the GPU busy.
- When authorization is pending: CPU preparation, source analysis, test
  development and runner integration continue.
