# BLOCKERS — IJ-NANO-1.4A

Carried from IJ-NANO-48H (`BLOCKERS_IJNANO_48H.md`) plus new 14A items.
Every blocker names its owner and the exact resume condition.

| ID | Blocker | Affects | Owner | Resume condition |
|----|---------|---------|-------|------------------|
| 14A-B-001 | No EAE releases yet for any 14A scope: thinking-disabled chat, bounded-thinking chat, reasoning-budget variants, total-generation-budget variants (1024/2048/4096), schema-constrained decoding, grammar-constrained completion, compact structured action output, larger-model reference evaluation, adaptive budget policy, repeated stochastic learnability, NanoAgent Runtime mechanisms | P3–P9 physical dispatch | IJEVAL lane (PR #13) | Per-scope released checksums consumable under per-scope EAE pins; request published in `docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md`; old 1,024-token chat certificates grant nothing for new protocols |
| 14A-B-002 | AUTH-3 protected confirmation (960 slots) blocked by design | final confirmation | mission owner | owner freeze of model identities/policies; population never opened for coverage |
| 14A-B-003 | E3/E4 sandbox: no docker/WSL on host | native reproduction, cross-harness | machine owner (AGENTS.md: system software changes need owner) | owner installs/authorizes sandbox or approves source-study-only path |
| 14A-B-004 | E5 factorial requires IJ-FACTORY coordination + business-evaluation qualification | P10 | IJ-FACTORY lane | qualified business-eval population agreed; never bypass IJN-B-002 |
| 14A-B-005 | Larger-model (8B/14B) asset admission: exact identity, runtime support, context capacity, memory under intended configuration unverified | P6 | IJ-NANO (this lane, after EAE scope) | platform verification + separate admission battery; report actual admitted configuration; no full-GPU-residency claim if CPU offload occurs |
| 14A-B-006 | `git push` intermittent connection resets on this host | delivery | environment | retry-push loop with 30–45 s backoff; verify remote HEAD explicitly (48H-proven pattern) |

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
