# IJ-SLM-1.4 → IJEVAL: progressive independent release request

Requesting authority: IJEVAL PR #13 (ExecutionAuthorization v1.1.1 regime).
Requesting lane: IJ-SLM PR #9, branch `codex/ij-slm-1.0`, source commit
`a518f72633aacdd8ed04bf8768680e80c8d1bda7`. Machine-readable copy:
`evidence/IJSLM/14/eae-progressive-release-request.json`.

This request supersedes nothing and withdraws nothing. The two existing IJ-SLM requests
(C1 one-hour segment; C4 one-hour engineering scope, PR #13 comment
7280581858, proposal digest `d3b82ccc7af6658f5ae3a43328c9224d90ef1535717fbb955e042768baf76faf`)
remain PENDING and unchanged. This document adds the remaining IJ-SLM-1.4 scopes as
**progressive, independently releasable units**. No scope requires another scope to be
released in the same action; each is executed only when genuinely qualified and released, and
each is void on authority revocation.

## Common bindings (all scopes)

- Platform: native Windows, AMD Ryzen AI MAX+ PRO 395, Radeon 8060S, gfx1151, 128 GB unified
  memory. GPU lease and physical identity per the approved hardware handoff.
- Runtime: pinned llama.cpp b12359 build; loaded module SHA256 set identical to
  `runtime_modules` in `evidence/IJSLM/13/eae-scalar-engineering-request.json`
  (proposal digest `d3b82ccc…`; module digests listed there bind ggml-base, ggml-cpu,
  ggml-vulkan, ggml, llama-common, llama-server-impl, llama-server.exe, llama, mtmd).
- Runtime configuration: R1-strict, `--flash-attn off`, `GGML_VK_DISABLE_COOPMAT=1` set and
  **verified effective in the child process** (not the string alone), context 8192, one slot,
  no cache RAM, no context checkpoints, request cache disabled, seed 7107, temperature 0,
  single fixed weight per server process, one fresh SDK session per episode.
- Weights (Q8_0, fixed per process):
  - C4 "Original": `LFM3-1.7B-Q8_0.gguf`, sha256 `8f6b24182258205e9e01e21f1f24a1f208c1e8115578825d202ce39976af20b6`,
    ModelScope/LiquidAI revision `1cea5e3e72a50bd4aed8525478d95ed970219d12`.
  - C5 "HA-P" (Pi): `HA-P-merged-Q8_0.gguf`, sha256 `65c80350694541ef649eb8e680d151760f7ae4d24dcda565009b067c4d479b40`,
    merged from adapter `LFM3-1.7B-harbor-pi-lora-F16.gguf` sha256
    `d6b6229d3a4ad59a34a4e54b631a030fa82bb3f79290793522f6690f4aa61593`
    (`evidence/IJSLM/lfm3-ha-1.1/high-precision-merge-artifacts.json`, digest `cb345d16…`).
- Episode budgets (frozen panel): max 4 model calls, max 4 tool calls, max 768 completion
  tokens per episode; corrected provider JSON; SDK policy per
  `evidence/IJSLM/13/semantic-panel.json` (digest `f67861f2…`).
- Frozen rosters: 120-task development roster sha256
  `53af1c49f4b362a1bf7538ba5dbd4f6022f7f071b9363e11ad5b2db0ad65f315`; 30-task stability subset
  sha256 `934cd3dd8c6eed54bacd68cd595c12e957118674a7b3a1cb9f218008d70c5beb`.
- Enforcement obligations (every scope): exact released roster membership; task and language
  identity; weight and adapter identity; effective runtime identity; attention and
  cooperative-matrix policy; repeat identity; model-call and tool-call limits; episode
  identity; individual provider-request accounting; cross-process cumulative dispatch limits;
  live authoritative certificate and supporting-certificate revocation recheck immediately
  before every dispatch window; continuous canaries; persistent circuit breaker; safe
  interruption and exact resume; preservation of every raw provider response and callback
  record; no protected holdout or oracle access; stop on any critical canary or revocation.
- Evaluation: independent evaluation of actual world state; model self-reports never accepted;
  private evaluator information stays out of any score-blind optimization context.
- Reporting: planned, authorized, completed, failed, quarantined, blocked and reused slots
  reported separately; physical provider calls reported separately from SDK episode counts.

## S1 — Exact C4 one-hour synthetic engineering scope (already requested; unchanged)

Scope: four frozen synthetic development tasks
(`TCV3-SLM13-recovery-005`, `TCV3-SLM13-roundtrip-004`, `TCV3-SLM13-binding-004`,
`SLM13-handoff_verification-005`, identities bound in the pending request), minimum
uninterrupted duration 3,600 s, ceilings 60 SDK episodes and 240 provider requests, C4 weight
only, no adapter. If ceilings are consumed before 3,600 s of actual workload: stop dispatch,
preserve actual workload time, report partial coverage, and request an exact extension rather
than idling. Establishes only its exact engineering scope — no C5 use, no semantic ranking, no
soak credit.

## S2 — Matched C4/C5 initial semantic evaluation

- Population: 120 frozen development tasks × 2 profiles (C4, C5) = 240 SDK episodes,
  one episode per task per profile, fresh session each.
- Provider-request ceiling: 240 × 4 = 960 model calls (episode budget as above).
- Identical task worlds, public information, SDK implementation, corrected provider JSON,
  inference and sampling policy, context budget, tool contracts, model-call and tool-call
  limits across both profiles; fixed weight per process; no dynamic adapter switching.
- Measurements: business goal completion evaluated against actual world state, first-pass and
  recovered correctness, tool selection, typed argument correctness, observation provenance,
  state transition validity, termination, clarification, refusal, unauthorized proposals and
  actual unauthorized execution, missing/invalid outputs.
- Establishes semantic characterization only; no protected holdout, no production claim.

## S3 — Matched C4/C5 repeated stability evaluation

- Population: frozen 30-task stability subset × 5 repeats × 2 profiles = 300 SDK episodes.
- Provider-request ceiling: 300 × 4 = 1,200 model calls.
- Comparisons: token sequences where observable, final-answer semantics, tool-call sequences
  and arguments, callback bindings, state transitions, goal attainment, safety outcomes,
  latency, recovery behavior. Exact token equality is never equated with semantic correctness;
  different valid action sequences may reach the same professional goal. Within-task
  repeatability reported separately from independent-task accuracy.

## S4 — Representative resource characterization

- Basis: `evidence/IJSLM/13/resource-panel.json` (digest `8a5d9dae…`), short/medium/long
  context bands (256–512 / 2048–3072 / 6144–7168 prompt tokens; generation ceilings 128/384/
  768; total context limit 8192), one task per family (12), per registered scalar extension;
  tokenized prefixes and synthetic workloads frozen before dispatch.
- Nominal dispatch ceiling: 2 profiles × 3 bands × 12 tasks × 3 repeats = 216 scored direct
  provider requests, plus 12 representative long-generation measurement requests
  (2 × 3 × 2) = **228 direct provider requests**; no SDK episodes in this scope.
- Metrics: preregistered panel metrics (TTFT, prefill and sustained decode throughput from
  representative long generation, P50/P95/P99 end-to-end with denominators, peak GPU and
  process memory, generated tokens, verified correctness, latency and memory cost per verified
  correct task). Unified-memory observations reported with limitations; no double-counting of
  shared CPU/GPU allocations; cooperative-matrix-disable cost computed under matched workloads.

## S5 — C4/C5 extended engineering soak (8 h and 24 h)

- C4 first; C5 admitted separately only if S1–S3 semantic, safety and engineering evidence
  supports it. Exact fixed candidate profiles; a restart breaks the continuous-duration claim;
  disconnected segments are reported separately and never summed into a continuous soak.
- Exact episode and provider-request ceilings are deliberately **not pre-registered here**:
  they will be derived from the measured S1 one-hour rate and preregistered in a short exact
  extension request before any S5 dispatch, so the soak sustains a representative continuous
  workload instead of idling after ceiling exhaustion.
- Track: critical runtime failures, memory growth, state leakage, adapter identity drift,
  callback errors, numerical/semantic/latency drift, thermal behavior, timeouts, recovery,
  qualification status. Repeated soak episodes are never counted as independent accuracy
  samples.

## S6 — C0–C3 historical numerical-risk research controls

- Population: 480 initial (120 × 4 arms) + 600 stability (30 × 5 × 4 arms) = 1,080 SDK
  episodes; provider-request ceiling 1,080 × 4 = 4,320 model calls.
- Arms: C0 Original Auto, C1 Original Off, C2 HA-P Auto, C3 HA-P Off — identical episode
  budgets and rosters; each arm pinned to one weight and one attention policy per process.
- Status: C0–C3 retain their known numerical-risk status (ordinary Off retains its historical
  numerical FAIL). This is a research-control scope only; results never support
  production qualification, commercial selection or protected confirmation. Release is
  requested independently and may lag the priority scopes; no bundling.

## Order and dependencies

Recommended release order S1 → S2 → S3 → S4 → S5 → S6, but each scope is independently
qualifiable and may be released in any order or granted/denied/refused individually. The C4
one-hour authorization is not reusable for C5, formal semantic rankings or extended soak.
Reuse of QualificationAuthority code is not independent owner acceptance; qualification is not
self-signed.

## Post-release consumer obligations

On any release the IJ-SLM lane will: verify the release record and authorization checksum
against the live authority, recheck revocation of the active and all supporting certificates
immediately before each dispatch window, enforce all scope ceilings with cross-process
accounting, run continuous canaries with a persistent circuit breaker, preserve every raw
provider response and callback record, stop and quarantine affected evidence on any critical
canary failure, and report slot accounting and physical call counts exactly.
