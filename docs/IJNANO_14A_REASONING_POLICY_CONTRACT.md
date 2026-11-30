# IJ-NANO-14A Reasoning & Generation Policy Runtime Contract v1

Order §9–§14 deliverable. Static verification of the pinned engine's
reasoning-policy surface; per-model wire verification is preregistered
as an AUTH-1 diagnostic step and gates physical dispatch of P3/P4.

## Engine identity

- Pinned llama.cpp build `b12359`, commit `b1b770d90`,
  `runtime/llama-cpp/vulkan/llama-server.exe`
  (sha256 `38c5affb…`, ggml-vulkan.dll `9cc0d941…`), re-verified
  2026-11-30 (`evidence/IJNANO/14A/platform_verification.json`).
- `--help` of this exact binary declares the flags below. No engine
  modification is planned; if one ever becomes necessary it is a
  separately identified and qualified configuration (order §9).

## Verified native policy surface (from `--help` of the pinned binary)

| Flag | Semantics (as declared by the binary) |
|---|---|
| `--reasoning [on\|off\|auto]` | use reasoning/thinking in chat; default `auto` (detect from template) |
| `--reasoning-budget N` | token budget for thinking: `-1` unrestricted, `0` immediate end, `N>0` token budget (default `-1`) |
| `--reasoning-budget-message MSG` | message injected before the end-of-thinking tag when the budget is exhausted (default none) |
| `--reasoning-format FORMAT` | `none` / `deepseek` / `deepseek-legacy` / `auto` (default) — controls thought extraction into `message.reasoning_content` |
| `--reasoning-effort LEVEL` | effort level passed to templates that support it |
| `--chat-template-kwargs JSON` | extra template params (e.g. `{"enable_thinking": false}` where the template supports it) |
| `--jinja` (default enabled) | model-metadata chat template engine |
| `-j, --json-schema SCHEMA` / `--grammar` | constrained decoding (P5 O1/O2 surfaces) |

## Frozen policy mapping (P3 ladder)

| Policy | Server configuration | Notes |
|---|---|---|
| T0 default thinking | `--reasoning auto` (all reasoning flags otherwise default) | exactly the sealed 48H server configuration — byte-identical flags |
| T1 thinking disabled | `--reasoning off` | primary control; `--chat-template-kwargs {"enable_thinking": false}` only as a preregistered cross-check where a template supports it |
| T2-N (N ∈ 64/128/256/512) | `--reasoning-budget N`, `--reasoning-budget-message` default (none) | the injected-message variant is NOT part of the primary ladder |
| G0/G1/G2 (P4) | `max_tokens` = 1,024 / 2,048 / 4,096 with reasoning policy fixed | request-parameter change only |

All other sampling/context identity stays frozen: temperature 0,
seed 42, `-c 8192 -ngl 99 --jinja --cache-reuse 256 --metrics`.

## Budget accounting rules (order §10)

- Total generation budget = `max_tokens` (reasoning + final answer
  combined), identical across compared policies within a ladder.
- Reasoning budget = server-side thinking cap (`--reasoning-budget`).
- Wire verification must establish, per model: (a) T1 yields zero
  `reasoning_content`; (b) T2-N bounds reasoning tokens by N
  (soft enforcement is acceptable if measured and reported); (c) the
  interaction between the thinking cap and the `max_tokens` total cap
  is measured (which limit binds first); (d) `finish_reason` accounting
  under each policy.
- A policy × model combination that fails wire verification is
  classified UNSUPPORTED or BLOCKED in the roster (order §9), never
  silently substituted.

## Capture extension (P1 finding F1 — required runner change)

- Persist `message.reasoning_content` (and per-channel token counts)
  alongside `content` for every trial. The sealed campaign discarded
  this channel (`benchmarks/ij_nano/n03h/transport.py:133`), leaving
  1,300 A1 trials without reasoning evidence.
- The extension changes the renderer/transport digest → **new
  experiment identities** for all 14A experiments. Sealed 48H evidence
  is NOT reused across the identity change; T0/G0 rows are re-executed
  physically inside the preregistered ladders (they are part of the
  1,080 / 540 nominal slots).
- Reasoning content is evidence, never a verdict source: reasoning
  fragments containing the expected answer remain failures (order §5,
  §16).

## Status

- Static verification: COMPLETE (this document, 2026-11-30).
- Per-model wire verification: BLOCKED pending an AUTH-1 diagnostic
  release (see `docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md`, item R-0).
- Physical P3/P4 dispatch: BLOCKED pending `14A-REASONING-POLICY` and
  `14A-GENERATION-BUDGET` scope releases (14A-B-001).
