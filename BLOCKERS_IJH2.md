# BLOCKERS_IJH2

Open blockers for IJ-H2-1.0. Each blocker records the exact blocker, owner of the decision, and resume condition.

## B-IJH2-001: Physical GPU experiments require an IJH2-scoped EAE release

- Status: OPEN
- Blocker: AUTH-1/AUTH-2 physical execution is gated on a new Harness²-scope EAE release from the existing PR #13 evaluation authority. IJ-NANO R-0 reasoning-wire authorization does NOT cover Harness² (mission section 58). No self-issued authorization.
- Owner: evaluation authority semantics already shipped in IJEVAL (PR #13); IJ-H2 requests the smallest useful scope after M01 integration is ready.
- Resume condition: IJH2-scoped release registered with bound identities (models, improver, runtime, task population, harness identity, protocol, recursion policy, dispatch limits, evaluation identity, purpose).
- Interim: all Wave A CPU work proceeds without the lease.

## B-IJH2-002: Official upstream benchmarks expected BLOCKED on this host

- Status: OPEN (verify during E00)
- Blocker: WorkBuddy requires Docker; upstream recommends Linux for benchmarks; the Codex executor disables its sandbox and the host forbids unrestricted executors and new WSL/Docker installs (AGENTS.md: machine-owner approval required).
- Owner: machine owner (per AGENTS.md).
- Resume condition: approved isolated official-benchmark environment, or owner-authorized Docker/WSL install. Until then: retain BLOCKED, run bounded local JobBot benchmark integration instead. Distinguish upstream-deterministic reproduction (A), model-backed local-channel execution (B), official benchmark reproduction (C), and JobBot transfer research (D) — never merge the claims.

## B-IJH2-003: Unrestricted generated scripts/plugins lack real OS isolation

- Status: OPEN (permanent unless isolation is independently established)
- Blocker: no proven OS sandbox for arbitrary code execution on this host; a Python import filter or temp directory is NOT a sandbox (mission section 18).
- Owner: mission order (immutable constraint).
- Resume condition: none planned this campaign; corresponding upstream components (C7 Scripts, C8 Plugins as arbitrary code) are evaluated only via trusted pre-approved implementations or validated declarative representations; raw variants marked BLOCKED.

## B-IJH2-004: Qwen3-8B/14B VRAM feasibility for improver arms

- Status: OPEN (measure during M01 admission)
- Blocker: 24GB GPU may not simultaneously fit solver + improver + KV caches; sequential loading required; model-switch cost must be measured and accounted.
- Owner: IJ-H2 campaign controller.
- Resume condition: sequential loading admission with recorded load times and peak VRAM; do not report CPU-offloaded execution as fully GPU-resident.

## B-IJH2-005: Windows Vulkan numerical repeatability remains unresolved from prior research

- Status: OPEN (inherited, IJ-NANO finding)
- Blocker: Vulkan temp-0 logprobs are not bitwise repeatable (prior evidence); score-sensitive comparisons must rely on semantic correctness, not bitwise identity.
- Owner: inherited finding; IJ-H2 records any new observations.
- Resume condition: report as inherited limitation in all quantitative claims.

## BLOCKER-IJH2-1.1-A01: Independent IJEVAL disposition of out-of-scope E01 execution (H2-D01)

- Status: OPEN (opened 2026-12-01, IJ-H2-1.1 H00)
- Blocker: E01-1.0 physically executed 12 zh task IDs per solver (plus unledgered zh evidence) that appear in NO released roster version; `P-K1-en` was released but does not exist in the dataset. The out-of-scope evidence (ledgered zh rows: 264; plus unledgered S1-A0 zh and E05B attempts) is preserved in place and quarantined per `evidence/IJH2/11/quarantine_manifest.json`; it must not be retroactively labeled as authorized and is excluded from formal use until dispositioned.
- Owner: independent IJEVAL review authority (PR #13 lineage) — NOT self-dispositionable in this worktree.
- Resume condition: recorded independent disposition (formalize / annotate as diagnostic / discard) for each quarantined artifact class.

## BLOCKER-IJH2-1.1-A02: No self-signed formal releases; independent review required (H2-D03)

- Status: OPEN (standing constraint)
- Blocker: the E01-1.0 release chain was issued and validated inside the IJ-H2 worktree (QualificationAuthority code + local PR#13-lineage registry copy). Per mission IJ-H2-1.1 §H00 this does not establish independent owner acceptance. 4 of the 12 certificates in the authorization payload also bind stale dataset revisions (`evidence/IJH2/11/release_lineage.json`).
- Owner: independent IJEVAL review authority / machine owner.
- Resume condition: any NEW formal physical scope (E02-R and beyond) requires an independently reviewed release with slot-level roster binding, durable cross-process accounting and the score-blind evidence pipeline implemented in this mission. No new formal release is issued from this worktree until then.

## BLOCKER-IJH2-1.1-A03: Publication incident disposition recorded (no owner action required)

- Status: CLOSED-AS-SCOPED (2026-12-01)
- Blocker: historical local-path exposure (`fa50525ebf`, 2026-11-24, `evidence/IJ06/performance/reference-qwen3-vulkan/reference.json`) — account token was already redacted at source; 353-commit history scan found no credentials and never the real account name. Structure-only exposure; no credential rotation required; no history rewrite (owner-authorized action, unwarranted here).
- Owner: machine owner (visibility only).
- Resume condition: none (re-open only if the owner orders a history rewrite).
