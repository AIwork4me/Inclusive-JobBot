# FIN012 Overnight Product Delivery Report (CN) — DRAFT (data filling at seal)

Overnight Mission v1.0 · 2026-12-03 21:34 → 2026-12-04 07:34 (+0800)
Repos: MinerU-ROCm `mission/mineru-windows-gfx1100-rocm102-production-rc` ·
Inclusive-JobBot `mission/fin012-mineru-production-qualified-integration`

---

## A. Executive Product Scorecard

| Product Result | Actual Result | Verdict |
|---|---|---|
| OmniDocBench v1.6 Overall | NOT MEASURED — data-use authorization DENIED at real gate preflight (fail-closed honored; 0 formal pages touched) | FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION |
| Full benchmark coverage | 0/1651 (blocked as above; runner/config freeze inherited and ready) | BLOCKED |
| Agent-first input Token saving | `<FILL from LAYER1_SCORE>` (Layer-1 deterministic, MiniCPM5-2B tokenizer) | MEASURED (tool-level) |
| Agent-first total Token saving | Layer-1: input-context accounting only (Layer-2 SLM BLOCKED on physical authorization) | PARTIAL |
| Evidence completeness | `<FILL>` | `<FILL>` |
| First-attempt correct rate | `<FILL>` | `<FILL>` |
| Tool calls/task | `<FILL>` | `<FILL>` |
| GPU-seconds/correct task | honest resource proxies only (no fabricated cost) | `<FILL>` |
| End-to-end latency | `<FILL>` | `<FILL>` |
| MinerU RC version | 1.1.0-rc.1 HYBRID_ENGINEERING_RC (PROFILE-B) | DELIVERED (candidate; not qualified) |
| FIN-001 integration | demo chain on synthetic evidence `<FILL>` | `<FILL>` |
| 24h stability | NOT RUN (only 1h engineering gate tonight: `<FILL>`) | HONEST NOT_RUN/partial |

## B. Product Result A — Quality

- Formal OmniDocBench v1.6 BLOCKED (authorization). Real gate_use output
  recorded (3 fail-closed axes). Owner/reviewer actions: exact SHA256s,
  review process, resume commands in
  MinerU-ROCm `missions/FIN012/OVERNIGHT_OWNER_AND_REVIEWER_ACTIONS.md`.
- What WAS measured tonight: VLM functional requalification (inherited,
  11/12 + 5/5 negatives with the multi_page reclassification), the W02
  workload transcription quality (per-page protocol), and tier execution
  truth (W03). No formal quality score is claimed.

## C. Product Result B — Agent-first (Layer 1, deterministic)

- 320-task frozen roster (6 families; dev 202 / confirm 118 by document),
  oracle digest-bound; queries derive from field labels only.
- A/B/C/D four-arm results `<FILL: LAYER1_SCORE.json>`; hard constraints
  (cross-doc contamination, invalid locator acceptance, critical-field
  false acceptance) `<FILL>`.
- Layer-2 (real SLM) NOT RUN — physical-experiment authorization missing;
  Layer-1 numbers are tool-level only and MUST NOT be quoted as SLM savings.

## D. Product Result C — Release Candidate

- RC 1.1.0-rc.1 (HYBRID_ENGINEERING_RC): manifest + profile matrix + API
  contract + deployment/rollback guides + 9 deploy scripts (eval script
  fail-closed on authorization) + SBOM seed + consumer handoff draft.
- Four-tier execution map FINAL with runtime verification `<FILL>`.
- Clean-install validation in a fresh isolated env: honest status `<FILL>`.

## E. Scientific Research Progress

- W02 MATERIAL FINDING: single-page-per-turn transcription boundary
  (`<|txt_contd_src|>` after image 1); A12 multi_page PASS reclassified
  AMBIGUOUS_PAGE1_ONLY. Token-budget controller redesigned to per-page
  protocol; original max_context failure scenario re-executed RED→GREEN
  (attempt 3 C3: coverage 1.0).
- ROOT-01 real-input repro probe `<FILL>`; ROOT-02 phase attribution
  `<FILL>`; ROOT-03 patch remains uncompiled (no local MIGraphX build env;
  upstream PR candidates #5574/#5575 don't cover the loop-carried case).
- Attempt ledger discipline: attempt1 sealed (prompt defect), attempt2
  sealed (A/B/C-batched boundary table), attempt3 (per-page protocols),
  attempt4 (per-turn budget fix, crosstab).

## F. Stability

- 1h engineering gate `<FILL>`; 8h/24h NOT RUN (owner-attended windows
  required); fault injection NOT RUN tonight.

## G. GitHub Delivery

| Repo | Branch | Local HEAD | Remote HEAD | Notes |
|---|---|---|---|---|
| MinerU-ROCm | mission/…production-rc | `<FILL>` | `<FILL>` | `<FILL>` |
| Inclusive-JobBot | mission/fin012-… | `<FILL>` | `<FILL>` | `<FILL>` |

## H. Pending Decisions (owner/reviewer only)

1. OmniDocBench v1.6 data-use approval (3 axes in the owner-actions doc;
   blocks Product Result A).
2. Independent reviewer assignment (A04 package ready).
3. Layer-2 SLM physical-experiment authorization (blocks real 2B SLM
   numbers).
4. 8h/24h stability windows (machine availability).
5. ROOT-03 upstream contribution (needs AMD build env or upstream
   collaboration).

## I. Resume Instructions

See `missions/FIN012/OVERNIGHT_RESUME.md` (MinerU-ROCm) — fresh-session
entry points per wave, all state on-disk and pushed.
