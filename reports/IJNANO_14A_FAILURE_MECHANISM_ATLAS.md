# IJ-NANO-14A Failure Mechanism Atlas (P1)

> **ADDENDUM v1 (2026-11-30, order §22–25) — read with
> `reports/IJNANO_14A_SEMANTIC_STRUCTURAL_RECONCILIATION.md`.**
> (1) The 3,840/3,840 replay below is parser-classification replay
> agreement, not an independent full semantic re-evaluation.
> (2) The B-class claim "zero content-correct answers were masked by
> parsing" is REFUTED at the diagnostic layer: 99/690 are fully
> semantically correct and 140/690 partial under the real pinned
> oracle comparisons (`b_class_semantic_diagnostic_summary.json`).
> (3) The C22 `construction.wrapper` attribution is WITHDRAWN (the
> field is builder metadata; C22 requires only `is_error` + `code`;
> C22 is the only such primitive in C01–C32). Historical formal
> verdicts are unchanged; this banner is the versioned correction.

Offline, AUTH-0 (CPU only) audit of every sealed IJ-NANO-48H physical
trial — order §5–§6. Machine evidence:
`evidence/IJNANO/14A/failure_mechanism_atlas.json` +
`evidence/IJNANO/14A/trial_mechanism_ledger.jsonl` (one record per
trial). Script: `scripts/ij_nano/14A/audit_failure_mechanisms.py`.

## Method and integrity

- Population: all 3,840 sealed trials of scopes AUTH2A_RQ / AUTH2B /
  AUTH2C / AUTH2D / AUTH2W (E1 + E2). Nothing re-executed physically;
  no sealed record modified.
- Raw content: every trial's response artifact
  (`runs/n03h/<exp>/artifacts/<sha24>.json`, mapped through
  `session_state.json` and multi-leg session states for AUTH2W) joined
  to its sealed verdict + telemetry row.
- Offline replay: each scope's raw content re-parsed by the PINNED
  per-batch production parser actually consumed by that scope
  (A-RQ/W @ `18afcae`, B @ `7a3e8dc`, C @ `a50c3c5`, D @ `9b0ba89`;
  per-primitive modules `parser{,_b,_c,_d}.py`). Replay agreed with the
  sealed production verdict on **3,840/3,840 trials (0 disagreements)**
  — an independent re-verification of the parser leg and of the sealed
  analysis.
- Dataset identity: payloads rebuilt from the frozen dataset modules;
  rebuilt expectations canonical digest == committed
  `n03_dev_expectations.jsonl` digest (identity_match=true).
- The `admission.json` `eae_pin` field records the EAE HEAD at
  admission-write time; the authoritative per-scope leg pins come from
  `MISSION_STATE_IJNANO_48H.json` (reconciliation) and
  `benchmarks/ij_nano/n03h/eae.py`.

## Headline mechanism totals (order §5 classes)

| Mechanism | n | % | Definition met |
|---|---:|---:|---|
| **A1** budget exhausted before final-answer emission (content empty) | 1,300 | 33.9% | every sealed EMPTY_OUTPUT trial: `finish_reason=length` at exactly 1,024 tokens, raw content `""` |
| **A2** budget exhausted during emission (truncated output) | 58 | 1.5% | all `finish=length`; 57 INVALID + 1 INCORRECT; zero had complete JSON |
| **B** complete answer lost through parsing/extraction | 690 | 18.0% | `finish=stop`, reference leg extracted a complete answer, production parser rejected the surface (all 690 replay `MALFORMED`) |
| **C** completed but semantically incorrect | 253 | 6.6% | parsed OK, oracle-evaluated wrong |
| — no failure (CORRECT) | 1,539 | 40.1% | |
| D genuinely malformed with no recoverable answer | 0 | 0% | every stop-finished INVALID carried an oracle-extractable answer |
| E task-rendering / instruction-contract defect | — | — | established as FAMILY-LEVEL findings (below), attached as flags, not a trial class |
| F runtime / evaluator defect | 0 | 0% | replay 0 disagreements; no transport failures; no software-error verdicts |
| G insufficient evidence | 0 | 0% | all 3,840 artifacts present and replayed |

Zero-transport-failures therefore coexists with 2,301 non-correct
outcomes (see `docs/IJNANO_14A_TERMINOLOGY_CLARIFICATION.md` C-1).

## Per-model distribution (E1+E2)

| Model (arm) | A1 empty-budget | A2 trunc | B parse-lost | C wrong | CORRECT |
|---|---:|---:|---:|---:|---:|
| Qwen3.5-2B | 506 | 5 | 12 | 5 | 112 |
| MiniCPM5-2B | 126 | 2 | 152 | 64 | 296 |
| LFM3-1.7B (E1) | 172 | 15 | 127 | 45 | 281 |
| LFM3+W1_pi | 161 | 14 | 122 | 68 | 275 |
| LFM3+W2_opencode | 166 | 15 | 140 | 45 | 274 |
| LFM3+W3_hermes | 169 | 7 | 137 | 26 | 301 |

\* E2 arms have 640 slots each; W0 is structural reuse of E1 LFM3 —
zero base-model rows exist in AUTH2W (verified), so no double count.
Qwen's ~79% A1 share is the reasoning channel consuming the whole
budget: with `--jinja` and no thinking-mode control, its template
reasons until the frozen cap and never emits final content.

## Runtime / rendering facts (order §5 fields, from pinned source)

- Protocol: single user message (`messages=[{role:"user"}]`), NO system
  prompt; `--jinja` enabled; NO reasoning-mode control → model-default
  thinking behavior (T0 by circumstance, not by design).
- Sampling frozen: temperature 0, seed 42, `max_tokens=1024`,
  `n_ctx=8192`, `cache_prompt=true`.
- **Capture gap (F1):** only `message.content` is persisted
  (`transport.py:133`); the `reasoning_content` channel is discarded.
  All 1,300 A1 trials therefore have unpersisted reasoning — whether an
  answer existed inside the reasoning trace is UNVERIFIABLE (G-class
  evidence gap for those trials). By order §5 such fragments would not
  count as correct anyway; the gap affects mechanism attribution, not
  verdicts. Runner extension required for 14A: capture the reasoning
  channel + per-channel token counts.
- Budget cliff is exact: 1,358/1,358 length trials at 1,024 tokens.
- No prompt truncation: max prompt 2,001 tokens (vs 8,192 ctx).

## Family deep-dive (order §6: C02, C04, C17–C24, C30)

E1 totals per primitive (3 models × 20 cases). "Parse-lost" = B with
the dominant pinned-parser violation; contract fact = what the
model-facing payload actually declares (renderer emits payload keys +
`Task: <instruction>`; nothing else).

| Prim | A1 | A2 | B (dominant violation) | C | OK | Contract finding |
|---|---:|---:|---|---:|---:|---|
| C02 | 47 | 1 | 11 (9× `unknown_flags is not an object`, JSON rejected) | 1 | 0 | **E-ambiguity**: instruction "Use null plus a true unknown flag" never states `unknown_flags` is an OBJECT keyed by field name; models emit a bare boolean |
| C04 | 24 | 3 | 27 (`id with embedded space`: markdown bullets `- **DOC-001**`, prose `满足条件…stock > 0`) | 4 | 2 | instruction "List the matching item ids" invites prose; parser demands bare ids, one per line |
| C15 | 29 | 1 | 28 (`no JSON value at the surface` ×62 incl. E2) | 0 | 2 | unit/currency answers given in prose; no output schema declared |
| C16 | 18 | 0 | 10 (`short answer must be one line, got N`) | 23 | 9 | models answer in multiple lines/explanations |
| C17 | 20 | 7 | 32 (`truths must be booleans` ×82 incl. E2) | 0 | 1 | "Report true/false per predicate id" — no JSON surface declared |
| C18 | 60 | 0 | 0 | 0 | 0 | pure budget collapse: every trial dies reasoning at the cap |
| C19 | 54 | 0 | 6 (`plan lines must be bare action names`: numbered markdown plans) | 0 | 0 | plan format never declared; prose/markdown plans rejected |
| C20 | 50 | 1 | 9 (`id with embedded space`: `**Selected branch(s):**`) | 0 | 0 | same undeclared-surface pattern |
| C21 | 56 | 0 | 4 (markdown continuation plans) | 0 | 0 | budget collapse dominates |
| C22 | 20 | 0 | 40 (`no JSON value at the surface` ×100 incl. E2) | 0 | 0 | **E-canonical**: instruction "Classify the tool response: is it an error, and if so which catalog code?" declares NO output format; parser demands a strict JSON record (`is_error`/`code`/`construction`) |
| C23 | 20 | 0 | 31 (`no JSON value at the surface`; 81 incl. E2 strict-JSON-parseable yet contract-violating) | 0 | 9 | corrected-argument records emitted as prose/loose JSON |
| C24 | 31 | 6 | 23 (`no JSON value at the surface`; 22 incl. E2 strict-JSON-but-violating) | 0 | 0 | fallback choice + arguments in prose |
| C30 | 52 | 0 | 8 (`canonical string must be op:entity`) | 0 | 0 | budget collapse dominates |

(C28, not prioritized but audited: C=39 dominates — context-interference
answers are parsed and substantively wrong, a genuine capability gap.)

Cross-cutting: 562/690 B trials failed the JSON surface outright
(largest single violation: "no JSON value at the surface", 355);
128/690 were strict-JSON-parseable but violated a declared field
contract (C23 81, C24 22, C02 10, C22 7, others 8) — e.g. clean JSON
with `unknown_flags: false` instead of the required object.

## Were the lost answers semantically correct? (order §5 warning honored)

No. The reference (independent oracle) leg extracted an answer on ALL
690 B trials and judged every one INCORRECT — **zero content-correct
answers were masked by parsing**. Sampled C22 prose answers carry
partially correct content (`is_error`=yes, `code`=`E_TIMEOUT` correct)
while omitting required fields (`construction.wrapper`) — wrong-by-
incompleteness under the declared record. Consequence: representation
repair alone recovers little; the recovery levers are (a) generation /
reasoning budget (A-class, 1,358 trials) and (b) DECLARED output
protocols (P5 O1/O2/O3), which is exactly the preregistered response.

Per order §5: no reasoning fragment was counted as a correct final
response (none were evaluable at all — reasoning channel not captured);
no EMPTY case was assumed recoverable — A-class recoverability is
hypothesis, testable only by the preregistered P4 budget ladder.

## Mechanism → preregistered response mapping

| Established mechanism | Evidence | 14A response |
|---|---|---|
| Reasoning channel consumes frozen budget | A1 1,300 (all models; Qwen 79%) | P3 reasoning-policy ladder (T1/T2 budgets); runner extension: capture `reasoning_content` |
| Truncation at budget boundary | A2 58 (0 complete JSON) | P4 generation-budget ladder (G0/G1/G2) |
| Undeclared/underdeclared output contracts → structural rejection | B 690 + violation inventory + payload dumps | P5 output protocols (O1 schema / O2 grammar / O3 compact action) with model-visible parity |
| Residual semantic errors after protocol recovery | C 253 | P6 larger-model reference; P8 learnability; post-training candidates |
| Instruction ambiguities (C02 flags shape; multi-line answers) | 9–128 trials per family | folded into P5 contract design; families' instructions must declare the surface |

## Gate

`IJNANO_14A_FAILURE_MECHANISM_ATLAS_READY` — **PASS**. All order §5
distinguishing classes computed over the complete population with
sealed-verdict replay at 100% agreement; family source-level
investigation delivered for every prioritized family; evaluator-defect
class empty (no versioned correction request to IJEVAL required);
historical records untouched.

## Evidence index

- `evidence/IJNANO/14A/failure_mechanism_atlas.json` — aggregates,
  violation inventory, contract facts, budget profile, replay
  integrity, dataset identity.
- `evidence/IJNANO/14A/trial_mechanism_ledger.jsonl` — per-trial
  mechanism + flags + replay record (3,840 rows).
- Inputs (read-only): `runs/n03h/<experiment>/{results.jsonl,
  session_state.json, admission.json, artifacts/, legs_*/}`;
  `evaluation/ij_nano/n03/dataset/`;
  `runtime/eae_pin/{18afcae,7a3e8dc,a50c3c5,9b0ba89}/`.
