# IJ-NANO-1.4A — R-0 Runner Integrity Closure & Progressive Physical Execution

## 0. Mission Identity

Repository:

https://github.com/AIwork4me/Inclusive-JobBot

Owner lane:

- IJ-NANO.
- Issue #10.
- Draft PR #11.

Existing branch:

`mission/ij-nano-1.0-slm-native-agentic-runtime`

Last audited IJ-NANO HEAD:

`87c3057dc3649889d6e2db1459534d8253d4c122`

Last audited IJEVAL HEAD:

`f0328a54470ae5cd7879f72de60880e6fcd859c3`

R-0 release revision:

`1bff10d`

R-0 experiment:

`N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1`

Physical platform:

- Native Windows.
- AMD Radeon RX 7900 XTX 24GB.
- gfx1100.
- Existing pinned llama.cpp b12359.
- Vulkan primary backend.
- Existing pinned Q8_0 models.

Primary models:

- S1: MiniCPM5-2B.
- S2: LFM3-1.7B.
- S3: Qwen3.5-2B.

Act as a Principal AI Research Scientist, AI Infrastructure Engineer, llama.cpp Runtime Engineer, Software Reliability Engineer, Benchmark Scientist and Agentic Runtime Architect.

Continue the existing IJ-NANO-1.4A mission.

Do not restart the completed 48H campaign.

Do not create a replacement branch or a new competing research mission.

The EAE owner has released R-0 diagnostic execution authorization.

The immediate objectives are:

1. Close the multi-policy Runner integrity defects.
2. Execute the actual authorized 48-slot R-0 diagnostic roster.
3. Establish model-specific physical reasoning-policy behavior.
4. Release the downstream experiment rosters to IJEVAL.
5. Progressively execute formal physical research.
6. Deliver actionable Runtime assets to IJ-FACTORY and IJ-H2.
7. Publish implementation, evidence and research conclusions to GitHub.

Continue all independently executable work without unnecessary interruptions.

Scientific integrity first.

---

# PART I — MISSION RECONCILIATION

## 1. Preserve all completed evidence

Read and obey:

- AGENTS.md.
- Existing IJ-NANO-1.4A mission order.
- Existing mission state.
- Task ledgers.
- Blocker ledgers.
- Handoff documents.
- EAE compatibility contracts.
- Repository security and publication policies.

Inspect:

`docs/IJNANO_14A_MISSION_ORDER.md`

`docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md`

`docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md`

`docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md`

`reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md`

`docs/IJEVAL_14A_RELEASE_READINESS.md`

Consume the actual R-0 release and authoritative roster:

`evidence/IJEVAL/N14A_R0/release.json`

`evidence/IJEVAL/N14A_R0/diagnostic_roster.json`

Verify current remote HEADs and actual local worktree state.

The commits listed in this order are audited reference points, not instructions to downgrade newer valid work.

If a defect described below has already been repaired at a newer HEAD, independently verify its regression coverage and actual behavior rather than repeating the implementation.

Preserve:

- 3,840 sealed 48H physical trials.
- Original five sealed research scopes.
- 1,920 original-model cognitive trials.
- 1,920 incremental Adapter trials.
- Corrected N02RR evidence.
- Existing EAE certificates and revocation history.
- Completed AUTH-0 implementations.
- Existing mission ledgers.
- Protected confirmation populations.
- Historical reports and original verdicts.

Do not overwrite historical evidence.

## 2. Establish precise mission state

Update the existing:

`MISSION_STATE_IJNANO_14A.json`

`TASK_LEDGER_IJNANO_14A.md`

`BLOCKERS_IJNANO_14A.md`

`HANDOFF_IJNANO_14A.md`

Record:

- Current remote identities.
- Actual R-0 authorization state.
- Remaining Runner defects.
- Pending R-1 through R-7 releases.
- Exact physical GPU ownership.
- Available runtime profiles.
- Applicable experiment rosters.
- Independent qualification requirements.

Do not describe R-0 execution authorization as proof of supported reasoning behavior.

Distinguish:

A. Authorized to execute a diagnostic.

B. Actual runtime behavior observed.

C. Diagnostic behavior independently accepted.

D. Formal benchmark scope qualified.

E. Formal benchmark executed.

---

# PART II — S0: RUNNER INTEGRITY CLOSURE

## 3. Source-level reproduction before repair

Audit:

`benchmarks/ij_nano/n03h/campaign.py`

`benchmarks/ij_nano/n03h/transport.py`

`benchmarks/ij_nano/n03h/eae.py`

and the actual associated authorization, persistence, roster, replay and analysis modules.

At the audited revision, the Runner was originally designed for a simpler single-policy cognitive campaign.

The newly authorized R-0 experiment introduces multiple reasoning policies and repeated trials.

These are materially different execution requirements.

Reproduce or refute every defect below using CPU-only tests before dispatching physical requests.

Do not invent a defect if the actual current implementation already handles it correctly.

---

## 4. R0-D01 — Authoritative roster preservation

At the audited revision, `execution_plan()` reconstructs trials using distinct case and model lists, hardcodes `protocol="chat"` and does not preserve every released policy and repetition identity.

The existing code resembles:

```python
"trials": [
    {"case_id": c, "model": m, "protocol": "chat"}
    for c in chunk for m in model_order
]
```

This may collapse the R-0 roster from 48 logical slots to six execution rows.

### Required reproduction

Load the actual released diagnostic roster.

Compare:

- Released roster membership.
- Planned execution rows.
- Unique slot identities.
- Per-model counts.
- Per-policy counts.
- Repetition counts.

Establish the actual failure with a regression test.

### Required repair

Consume the authoritative roster directly.

Preserve every released identity field, including:

- Exact released slot identity.
- Experiment identity.
- Case identity.
- Model identity.
- Reasoning policy.
- Protocol.
- Repetition identity.
- Probe purpose.
- Applicable configuration identity.

Grouping and scheduling may change execution order only where permitted.

They must never remove, duplicate or introduce logical slots.

### Acceptance

Require exact equality between authorized and planned roster membership.

The expected released R-0 design is:

- Three models.
- Six reasoning policies.
- Two primary probe tasks.
- 36 primary slots.
- 12 registered repeated slots.
- 48 total slots.
- 16 slots per model.

The authoritative release artifact remains the final source of truth.

If actual released membership differs from this summary, reconcile the discrepancy with IJEVAL rather than synthesizing replacement rows.

Run existing N03 and N03H regression tests.

Preserve compatibility with historical single-policy execution.

---

## 5. R0-D02 — Bind the actual reasoning policy

At the audited revision, `_start_transport()` uses the campaign-global:

```python
reasoning_policy=self.reasoning_policy
```

Transport instances may be keyed only by model identity.

This creates a risk that multiple reasoning-policy slots are executed using one server configuration.

### Required reproduction

Create two released test slots with identical case and model identities but different reasoning policies.

Verify whether the current Runner:

- Launches the correct server configuration.
- Reuses an incompatible transport.
- Sends the correct actual request configuration.
- Records the correct effective policy.
- Detects a policy mismatch before dispatch.

### Required repair

Bind every physical dispatch to its authorized roster policy.

Use a transport identity containing all relevant runtime parameters, including:

- Model identity.
- Model hash.
- Adapter identity, if applicable.
- Runtime binary hash.
- Backend.
- Chat Template identity.
- Reasoning mode.
- Reasoning budget.
- Total generation budget.
- Context configuration.
- Sampling policy.
- Output protocol.
- Schema or Grammar identity where applicable.

For server-level reasoning controls, start or reuse only a compatible server process.

Do not assume request-level override support when the runtime implements a server-level setting.

For request-level controls, verify the actual emitted provider request.

The registered configuration and the observed effective configuration must agree.

### Acceptance

A mismatched transport must fail closed before physical dispatch.

Require negative controls for:

- T0 transport used for T1.
- T2-64 transport used for T2-256.
- Wrong model.
- Wrong binary.
- Wrong protocol.
- Wrong context.
- Wrong total generation budget.

Do not rely only on configured command-line strings.

---

## 6. R0-D03 — Complete trial identity

At the audited revision, the trial key resembles:

```python
def _trial_key(self, t):
    return f"{t['case_id']}|{t['model']}|{t['protocol']}"
```

This is insufficient for distinguishing different reasoning policies, protocol variants and repeated trials.

### Required repair

Implement a canonical, collision-resistant trial identity.

Bind:

- Experiment version.
- Released slot ID.
- Roster digest.
- Case ID.
- Task-world identity where applicable.
- Model identity.
- Weight hash.
- Adapter identity.
- Runtime identity.
- Backend identity.
- Renderer identity.
- Reasoning policy.
- Generation budget.
- Output protocol.
- Schema or Grammar identity.
- Sampling configuration.
- Repeat index.
- Seed.
- Capture implementation identity.
- Evaluator identity.

Use stable canonical serialization.

Do not depend on incidental dictionary ordering or human-readable labels.

### Required controls

Demonstrate that changing any identity-bearing parameter produces a distinct logical identity where appropriate.

Verify:

- All 48 R-0 slots have unique identities.
- Completed T0 cannot suppress T1.
- Completed T2-64 cannot suppress T2-256.
- One repeat cannot overwrite another.
- A different capture version cannot reuse incompatible historical artifacts.
- A changed evaluator cannot silently inherit a previous verdict.

Preserve original historical artifact identities.

Use a versioned identity contract for new experiments.

---

## 7. R0-D04 — Preserve actual reasoning-channel evidence

At the audited revision, transport extraction includes behavior equivalent to:

```python
reasoning_content = message.get("reasoning_content") or ""
```

This can collapse distinct wire states.

### Required repair

Preserve the complete raw provider request and complete raw response.

Distinguish at minimum:

- FIELD_ABSENT.
- FIELD_NULL.
- FIELD_EMPTY_STRING.
- FIELD_NONEMPTY.
- FIELD_INVALID_TYPE.
- RESPONSE_TRUNCATED.
- RESPONSE_MISSING.
- TRANSPORT_ERROR.

Apply equivalent distinctions to final-answer content.

Do not replace missing telemetry with zero.

Do not equate an empty extracted reasoning field with zero generated reasoning tokens.

Capture where supported:

- Actual message content.
- Actual reasoning content.
- Response field presence.
- Raw usage counters.
- Prompt tokens.
- Completion tokens.
- Reasoning-token telemetry.
- Final-answer-token telemetry.
- Finish reason.
- Raw timing metadata.
- Actual request configuration.
- Server launch arguments.
- Relevant rendered prompt evidence.

If exact reasoning-token counts are unavailable, record the limitation.

Do not silently substitute retokenized text length for actual generated-token telemetry.

Retokenized estimates may be reported separately with explicit provenance.

### Acceptance

Create actual parser and evidence-persistence witnesses for all field states.

Verify lossless round-trip preservation of raw evidence.

Require the new capture identity to differ from the historical capture implementation where semantics changed.

---

## 8. R0-D05 — Dispatch limits and physical attempt accounting

At the audited revision, `_submit_with_retry()` may execute multiple physical provider requests while an outer counter records only one physical attempt.

This can violate the actual authorized dispatch budget.

### Required repair

Implement authoritative physical-dispatch accounting.

Before sending each provider inference request:

1. Verify current execution authorization.
2. Verify exact roster membership.
3. Verify effective model and protocol identity.
4. Verify current authoritative revocation state.
5. Verify the remaining authorized dispatch budget.
6. Persist a unique dispatch intent or reservation.
7. Consume or reserve the applicable dispatch allowance atomically.
8. Send the actual request.

Count actual physical attempts, not only completed logical trials.

Include:

- Successful requests.
- Failed provider requests.
- Timeouts after dispatch.
- Cancelled in-flight requests.
- Uncertain requests that may have reached the server.
- Retries.

Do not decrement an already consumed allowance merely because the response failed to return.

Do not classify an uncertain dispatched request as never executed without evidence.

### R-0-specific rule

R-0 has a released dispatch limit of 48.

Do not exceed that limit.

A retry is not free.

If an authorized slot has an uncertain or failed dispatch and the release does not provide retry allowance, retain its correct disposition and request a separately authorized recovery scope.

Do not consume another slot's identity to retry it.

Do not claim 48/48 completed logical outcomes if additional unregistered physical requests were necessary.

Qualification canaries, model warmups and admission probes must be separately recorded and actually authorized according to their respective scope.

They must not be hidden inside benchmark counts or treated as unbounded free inference.

### Mandatory controls

Test:

- Retry exceeding remaining budget.
- Crash after dispatch intent.
- Crash after request transmission.
- Crash after response receipt.
- Crash before completion persistence.
- Duplicate dispatch reservation.
- Resume after timeout.
- Revocation during retry.
- Dispatch 49 under the 48-dispatch authorization.
- Wrong experiment ID.
- Wrong repeat identity.

The actual integrated dispatch path must refuse every unauthorized attempt.

---

## 9. R0-D06 — Resume and checkpoint correctness

Audit the actual persistence and resume lifecycle.

The Runner must distinguish:

- PLANNED.
- AUTHORIZED.
- RESERVED.
- DISPATCHED.
- RESPONSE_RECEIVED.
- EVALUATED.
- SEALED.
- FAILED.
- QUARANTINED.
- UNCERTAIN.
- BLOCKED.
- NOT_RUN.

Implement or reuse an atomic state-transition mechanism.

On resume:

- Verify the original roster digest.
- Verify experiment identity.
- Verify configuration identity.
- Verify raw artifact hashes.
- Verify dispatch ledger.
- Verify current qualification.
- Verify current revocation state.
- Verify completed logical membership.
- Reconcile uncertain requests.

Do not blindly skip an existing output file.

Do not overwrite a completed trial with a new response.

Do not duplicate a previously consumed dispatch allowance.

### Required fault injection

Inject interruption at each critical state boundary.

Resume through a fresh Runner process.

Demonstrate:

- No duplicate credit.
- No silent loss.
- No identity collision.
- No unauthorized redispatch.
- No hidden partial result.
- Correct remaining-budget accounting.

---

## 10. R0-D07 — Real EAE consumer integration

Use the actual pinned EAE source.

Do not substitute a TEST_DOUBLE for physical authorization.

Verify:

- Trusted ExecutionEvidence.
- Authoritative qualification-state lookup.
- Exact release checksum.
- Certificate identities.
- Roster digest.
- Dispatch limit.
- Experiment identity.
- Authorization purpose.
- Actual consumer-side enforcement.
- Current revocation state.

The historical certificate:

`512efb617a9cb4c8`

has been revoked in the existing drill history.

Do not revive it through a stale snapshot.

Use the actual current authoritative registry and the certificates bound to the released scope.

Do not trust a cached boolean such as `authorized=True` after the underlying qualification has been revoked.

Run actual integrated negative controls for:

- Revoked primary certificate.
- Revoked supporting certificate.
- Stale registry snapshot.
- Evidence replacement.
- Wrong protocol.
- Wrong roster.
- Wrong experiment purpose.
- Authorization-level mismatch.
- Dispatch-limit bypass.
- TEST_DOUBLE authorization.
- Tampered release.

A valid R-0 authorization permits diagnostic execution only.

It does not authorize R-1, R-2, R-3 or any business-task benchmark.

---

## 11. Runner integrity acceptance gate

Before physical R-0 execution, require:

1. Exact authoritative roster preservation.
2. Exact 48-slot logical membership.
3. Unique complete slot identities.
4. Per-slot reasoning-policy binding.
5. Actual effective configuration verification.
6. Lossless wire evidence preservation.
7. Missing versus null versus empty distinction.
8. Accurate physical attempt accounting.
9. Atomic dispatch-limit enforcement.
10. Safe interruption and resume.
11. Real EAE authorization integration.
12. Authoritative revocation enforcement.
13. Existing N03/N03H regression compatibility.
14. Fail-closed publication behavior.

Reproduce defects before repair.

Preserve red-to-green evidence.

Run all applicable existing and new tests.

Publish:

`reports/IJNANO_14A_R0_RUNNER_INTEGRITY_CLOSURE.md`

`evidence/IJNANO/14A/R0_RUNNER_INTEGRITY/`

Gate:

`IJNANO_14A_R0_RUNNER_INTEGRITY_GO`

Do not grant this gate solely from mocked transport success.

CPU controls establish software readiness. Actual physical behavior remains the next independent gate.

---

# PART III — S1: R-0 PHYSICAL WIRE VERIFICATION

## 12. Physical preflight

Verify actual hardware:

- AMD Radeon RX 7900 XTX.
- gfx1100.
- Vulkan physical device.
- Driver version.
- Physical GPU memory.
- Actual model server process.
- Socket-to-PID ownership.
- Model server binary hash.
- Loaded runtime library hashes.
- GPU layer offload.
- Model weight identities.
- Tokenizer identities.
- Chat Template identities.

Reconcile these identities against the released R-0 scope.

Acquire the existing host-wide physical GPU lease.

Do not interfere with other active missions.

The IJ-H2 Harness² research mission may also be scheduled on this host.

Do not permit concurrent physical GPU ownership.

Maintain strict worktree and process ownership.

Do not change drivers, system settings, security configuration or network settings without applicable approval.

---

## 13. Execute the actual R-0 roster

Use only the released:

`N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1`

Authorization:

AUTH-1 diagnostic execution only.

Expected nominal matrix:

Three models × six policies × two primary probe tasks.

Policies:

- T0: Default thinking.
- T1: Thinking disabled.
- T2-64: Reasoning budget 64.
- T2-128: Reasoning budget 128.
- T2-256: Reasoning budget 256.
- T2-512: Reasoning budget 512.

Primary probe tasks:

- C02-d00.
- C04-d00.

Include all preregistered repeat slots.

Use exact released slot identities and policy parameters.

Do not invent extra probes under the R-0 authorization.

If additional probes are needed, prepare a separate follow-on diagnostic request for IJEVAL.

---

## 14. Verify actual reasoning suppression

For T1, distinguish:

A. The model genuinely stops generating reasoning tokens.

B. The runtime changes Chat Template instructions but the model continues reasoning.

C. Reasoning is generated but hidden by response extraction.

D. The policy is unsupported.

E. Available evidence is insufficient.

Inspect:

- Actual server arguments.
- Actual rendered prompt.
- Chat Template behavior.
- Relevant `enable_thinking` behavior.
- Raw generated-token evidence where supported.
- Raw response fields.
- Usage counters.
- Finish reason.
- Final-answer emission.

Do not classify T1 as successful solely because `reasoning_content` is empty.

Do not infer suppression from CLI help text.

---

## 15. Verify actual reasoning-budget enforcement

For T2-64/128/256/512, determine:

- Whether the budget is accepted.
- Whether the budget is actually applied.
- Whether generated reasoning remains bounded.
- Whether the final-answer transition occurs.
- Whether the model emits a complete final answer.
- Whether the total generation limit is shared with reasoning.
- Whether the runtime overruns the requested reasoning budget.
- Whether reasoning-budget behavior depends on the Chat Template.

Classify per model and policy:

- HARD_ENFORCED.
- SOFT_ENFORCED.
- UNSUPPORTED.
- NOT_ESTABLISHED.

Do not infer hard enforcement merely because a short reasoning trace happens to fit within the requested budget.

A genuinely informative enforcement witness must provide evidence that the policy reaches or exercises the relevant boundary.

If the released tasks never stress the boundary, report NOT_ESTABLISHED and request targeted diagnostic authorization.

Document any token-budget overshoot and its cause.

---

## 16. Verify final-answer transition

Determine whether reaching a reasoning-budget limit results in:

- Correct transition to final answer.
- Incomplete reasoning termination.
- Empty final answer.
- Truncated final answer.
- Invalid output.
- Complete but semantically incorrect output.
- Runtime error.

Distinguish:

- Output availability.
- Output structure.
- Semantic correctness.

The R-0 panel is too small to establish comparative model accuracy.

Do not rank models using R-0.

Do not present diagnostic probe successes as formal cognitive benchmark results.

---

## 17. R-0 evidence package

For each slot, preserve:

- Released slot identity.
- Model identity.
- Actual effective configuration.
- Actual physical request.
- Complete raw response.
- Capture state.
- Usage counters.
- Token evidence.
- Finish reason.
- Final-answer disposition.
- Enforcement classification.
- Timing.
- Physical process witness.
- Authorization reference.
- Canary status.
- Dispatch-ledger entry.
- Artifact digest.

Publish a machine-readable protocol passport for each model.

Suggested outputs:

`atlas/ij_nano/r0_model_reasoning_policy_passports.json`

`reports/IJNANO_14A_R0_PHYSICAL_WIRE_VERIFICATION.md`

`evidence/IJNANO/14A/R0/manifest.json`

`evidence/IJNANO/14A/R0/dispatch_ledger.json`

`evidence/IJNANO/14A/R0/behavior_acceptance_request.json`

The actual file layout may follow existing repository conventions.

Every headline result must be traceable to real evidence.

---

## 18. Submit R-0 for independent acceptance

Notify IJEVAL through Issue #10 and PR #13.

Provide:

- Exact IJ-NANO commit.
- R-0 evidence manifest.
- Authoritative roster digest.
- Dispatch count.
- Completed logical count.
- Raw evidence references.
- Per-model policy classifications.
- Remaining uncertainties.
- Requested formal protocol scopes.

Request independent behavior acceptance.

Do not self-grant formal R-1 qualification.

Report separately:

- `IJNANO_14A_R0_RUNNER_INTEGRITY_GO`
- `IJNANO_14A_R0_DIAGNOSTIC_EXECUTION_COMPLETE`
- `IJNANO_14A_R0_BEHAVIOR_ACCEPTANCE`
- `IJNANO_14A_R1_FORMAL_AUTHORIZATION`

These are distinct gates.

---

# PART IV — S2: PROGRESSIVE QUALIFICATION HANDOFF

## 19. Eliminate the qualification waiting cycle

The IJEVAL owner has reported that R-1/R-2/R-3 remain blocked pending actual IJ-NANO rosters.

Do not wait until R-0 completes to begin preparing these rosters.

During CPU Runner hardening and R-0 preparation, freeze and publish the independently definable parts of:

- R-1 reasoning-policy matrix.
- R-2 total-generation-budget matrix.
- R-3 output-protocol matrix.
- Contract Clarity factorial.
- Larger-model reference panel.
- Adaptive policy evaluation panel.
- Learnability panel.
- N07 Runtime mechanism panel.

For scopes that depend on R-0 outcomes, distinguish:

- Frozen intended roster.
- Candidate policy combinations.
- Applicable physical combinations.
- Final qualification prerequisites.

Do not remove unsupported rows silently.

Retain the original planned roster and mark their actual applicability.

---

## 20. Roster handoff requirements

For every scope publish:

- Experiment ID.
- Scientific hypothesis.
- Planned roster.
- Case identities.
- Model identities.
- Protocol identities.
- Reasoning policies.
- Generation budgets.
- Sampling policies.
- Repeat and seed identities.
- Applicable task semantics.
- Expected output contracts.
- Proposed execution limits.
- Evaluation requirements.
- Raw evidence requirements.
- Applicable safety conditions.
- Requested authorization level.

Use deterministic roster generation.

Publish actual roster digests.

Do not submit an aggregate slot count without the corresponding executable slot-level roster.

IJEVAL must be able to independently verify membership and issue an exact scope-bound release.

---

## 21. Coordinate qualification priorities

Request progressive releases in this order:

1. R-0 behavior acceptance.
2. R-1 reasoning-budget scope.
3. R-2 total-generation-budget scope.
4. R-3 output-representation scope.
5. Contract Clarity factorial scope.
6. R-5 adaptive budget scope.
7. R-4 larger-model references.
8. R-6 learnability.
9. R-7 Runtime mechanism research.

Prepare independent scopes concurrently where possible.

Do not require every scope to complete before consuming the first eligible release.

Do not modify the active IJEVAL worktree.

Do not create a competing qualification authority.

Use immutable committed snapshots and actual trusted release evidence.

---

# PART V — S3: OFFLINE ATTRIBUTION CORRECTION

## 22. Reconcile the 3,840 historical trials

Preserve the existing formal historical verdicts.

The latest offline audit reports:

- A1: 1,300.
- A2: 58.
- B: 690.
- C: 253.
- CORRECT: 1,539.
- Total: 3,840.

Reconcile these counts with the underlying sealed artifacts.

The newly completed production-parser replay must be accurately described according to its actual validation depth.

If the audit replay verifies parser classifications but does not independently recompute full semantic correctness, call it parser-classification replay agreement.

Do not describe it as a new independent full semantic re-evaluation.

Do not invalidate the original qualified dual-path verdicts merely because this later audit has a narrower scope.

---

## 23. Correct the reasoning-budget attribution

The 1,300 A1 empty outputs establish:

- Empty final-answer content.
- Total generation-budget exhaustion.

The historical transport did not capture the complete reasoning channel.

Therefore, the actual historical reasoning content and latent semantic correctness are unknown.

Do not state as established fact that all 1,300 cases would have been solved with more tokens.

Do not treat the absence of a final answer as proof that the model lacks the underlying capability.

Use the new physical experiments to determine actual recovery.

---

## 24. Diagnostic semantic interpretation of 690 B-class trials

IJEVAL has reproduced that the pinned Batch C Reference Oracle may return INCORRECT on malformed output without executing a semantic comparison.

Consume the delivered independent diagnostic semantic interpreter.

Verify its actual qualification scope and witnesses.

Independently classify the 690 historical B-class trials, where supported, into:

A. Fully semantically correct but structurally invalid.

B. Partially semantically correct.

C. Semantically incorrect.

D. NOT_EVALUABLE.

Preserve the actual original responses.

Do not infer missing answer fields from reference expectations.

Do not use hidden answers to repair model output.

Do not present diagnostic semantic recovery as formal first-pass success.

The result must remain a separate diagnostic interpretation layer.

If the interpreter cannot safely evaluate a task family, retain NOT_EVALUABLE.

Do not force every historical response into a semantic verdict.

Publish:

`reports/IJNANO_14A_SEMANTIC_STRUCTURAL_RECONCILIATION.md`

---

## 25. Correct C22 and analogous metadata attribution

IJEVAL has independently verified:

- C22 requires `is_error` and `code`.
- `construction.wrapper` is builder metadata.
- Omitting `construction` does not itself make the answer incorrect.

Withdraw the incorrect historical attribution through a versioned addendum.

Audit analogous construction metadata across C01–C32.

Never expose hidden construction metadata through generated JSON Schemas or prompts.

Do not introduce a model-facing requirement merely because the evaluator internally stores a field.

Publish corrected public output contracts with independent review.

---

# PART VI — S4: R-1 REASONING-BUDGET FORMAL EXPERIMENT

## 26. Execute R-1 only after actual qualification

Use the existing registered 60-case development panel.

Models:

- MiniCPM5-2B.
- LFM3-1.7B.
- Qwen3.5-2B.

Policies:

- T0.
- T1.
- T2-64.
- T2-128.
- T2-256.
- T2-512.

Nominal roster:

3 models × 6 policies × 60 cases = 1,080 slots.

Preserve every planned logical slot.

Execute only actually qualified combinations.

Unsupported combinations remain explicitly recorded.

Do not fabricate equivalent policies for unsupported runtime behavior.

Hold total generation budget constant in the primary reasoning-policy comparison.

Keep semantic task information, model weights, sampling and other applicable inference settings matched.

Use the actual effective settings verified through R-0.

---

## 27. Required outcomes

For every model, policy and cognitive family report:

- Semantic correctness.
- Structural validity.
- Empty-output rate.
- Invalid-output rate.
- Reasoning-budget compliance.
- Actual reasoning-token telemetry.
- Final-answer-token telemetry.
- Total generated tokens.
- Prompt tokens.
- TTFT where available.
- Decode throughput.
- End-to-end latency.
- Verified success coverage.
- Evaluation coverage.
- Resource cost per verified correct task.

Report paired gains and losses.

Do not choose a globally optimal budget from aggregate accuracy alone.

Identify task-family-specific differences.

Include worst-family regressions.

Generate:

- Per-model reasoning-budget Pareto frontier.
- Outcome-transition matrices.
- Per-family capability recovery.
- Actual policy-enforcement evidence.

Gate:

`IJNANO_REASONING_BUDGET_CHARACTERIZED`

---

# PART VII — S5: R-2 TOTAL-GENERATION-BUDGET EXPERIMENT

## 28. Execute the independent generation-budget ladder

Use the preregistered 60-case difficult-task panel.

Prioritize:

- C02 goal extraction.
- C04 multiple constraints.
- C15.
- C17–C24 planning and recovery.
- C30 multilingual consistency.

Use the actual frozen task taxonomy.

Include previously correct regression cases.

Compare:

- G0: 1,024 total generation tokens.
- G1: 2,048 total generation tokens.
- G2: 4,096 total generation tokens.

Nominal roster:

3 models × 3 policies × 60 cases = 540 slots.

Hold the reasoning policy fixed within the primary causal contrast.

Do not change reasoning policy and total generation budget simultaneously.

Execute only under the actual R-2 release.

---

## 29. Measure recovered correctness

For each treatment calculate:

- EMPTY → CORRECT.
- EMPTY → INCORRECT.
- EMPTY → INVALID_OUTPUT.
- INVALID_OUTPUT → CORRECT.
- INCORRECT → CORRECT.
- CORRECT → INCORRECT.
- CORRECT → EMPTY.
- CORRECT → INVALID_OUTPUT.
- Remaining unresolved outcomes.

Report:

1. Fraction of previously empty outputs that now contain a final answer.
2. Fraction of previously empty outputs that become semantically correct.
3. Net correctness improvement after regressions.
4. Additional generated-token cost.
5. Additional latency.
6. Resource cost per recovered correct task.

Distinguish output recovery from task-solving recovery.

Do not extrapolate an enriched difficult-task panel directly to the complete 3,840 historical population without an appropriate sampling design and analysis.

Gate:

`IJNANO_GENERATION_BUDGET_CAUSAL_EFFECT_CHARACTERIZED`

---

# PART VIII — S6: CONTRACT CLARITY AND R-3 OUTPUT PROTOCOLS

## 30. Contract Clarity × Reasoning Policy factorial

This experiment is mandatory because the previous cognitive evaluation identified task families with missing or ambiguous output-format declarations.

Use a separately preregistered 60-case development panel.

Prioritize:

- C02.
- C04.
- C15.
- C17.
- C19.
- C22.
- C23.
- C24.

Include previously correct regression cases.

Four arms:

D0:

Original default thinking + original task description.

D1:

Original default thinking + explicit output contract.

D2:

Qualified efficient reasoning policy + original task description.

D3:

Qualified efficient reasoning policy + explicit output contract.

Nominal roster:

3 models × 4 arms × 60 cases = 720 slots.

---

## 31. Experimental fairness

Hold constant:

- Model weights.
- Public semantic facts.
- Total generation budget.
- Sampling policy.
- Context configuration.
- Runtime identity.
- Evaluation semantics.

No constrained decoding in this factorial.

Only the format declaration may differ between the two contract-clarity conditions.

Do not add expected values or task-specific solution hints.

Do not expose hidden construction metadata.

Do not insert an example containing the actual task answer.

Use answer-neutral structural examples only when independently justified and equally appropriate for the registered contrast.

Select the efficient reasoning policy using separate development evidence.

Freeze it before examining factorial treatment outcomes.

If a common semantic evaluation contract cannot be preserved across an arm, register that difference explicitly.

---

## 32. Estimate the factorial effects

Contract effect under default thinking:

D1 − D0.

Reasoning effect under original contract:

D2 − D0.

Joint effect:

D3 − D0.

Interaction effect:

D3 − D2 − D1 + D0.

Also report conditional effects:

- Contract effect under efficient reasoning.
- Reasoning effect under explicit contract.

Use paired task-level analysis.

Account for task-family clustering.

Do not infer synergy merely because D3 has the highest observed result.

Publish:

`reports/IJNANO_14A_CONTRACT_CLARITY_FACTORIAL.md`

`atlas/ij_nano/contract_clarity_effects.json`

This experiment is a direct input to IJ-H2 and IJ-FACTORY.

It establishes whether task-contract improvement is a high-value Harness optimization.

---

## 33. R-3 output-representation matrix

Preserve the existing planned matrix.

Compare applicable configurations:

- O0: Native unconstrained Chat.
- O1: Chat with qualified JSON Schema.
- O2: Completion with qualified Grammar.
- O3: Compact structured action representation.

Use 60 matched development cases.

Nominal maximum:

3 models × 4 representations × 60 cases = 720 slots.

Require independently qualified representation-specific production and reference evaluation legs.

Do not assume the previous Chat evaluation contract applies unchanged.

Register actual applicability.

Do not force every cognitive primitive into an inappropriate output representation.

---

## 34. Separate explicit contracts from constrained decoding

For JSON Schema experiments, include or identify an exactly matched comparator:

Explicit output contract + unconstrained Chat.

This is necessary to distinguish:

- Improvement from telling the model what output is required.
- Improvement from constraining generation.
- Improvement from changing representation.
- Chat versus Completion effects.

If exact comparison requires additional slots beyond the original 720, preregister those slots and obtain explicit qualification.

Do not silently add physical dispatches.

Do not claim constrained decoding caused all observed gains when prompt clarity changed simultaneously.

---

## 35. Trusted final-answer parsing

Reuse or extend the already implemented trusted final-answer parser.

Verify its actual independent qualification.

Preserve raw responses.

Reject:

- Multiple competing final answers.
- Ambiguous answer boundaries.
- Truncated output presented as complete.
- Duplicate JSON keys.
- Non-finite numeric values.
- Invalid IDs.
- Missing required fields.
- Unknown fields where the contract forbids them.
- Unsupported action formats.
- Unqualified reasoning-fragment extraction.

No hidden semantic repair.

No expected-answer substring matching.

No reference-derived slot filling.

If a new model call repairs an invalid response, record it as recovery rather than first-pass success.

Distinguish:

- Syntax.
- Structure.
- Semantics.
- Correct action.
- Correct parameters.
- Correct execution.
- Correct final business state.

Gate:

`IJNANO_OUTPUT_PROTOCOLS_QUALIFIED_AND_CHARACTERIZED`

---

# PART IX — S7: ADAPTIVE COGNITIVE BUDGETING

## 36. Implement capability-aware inference policy

Continue the existing Adaptive Cognitive Budget Controller.

Do not discard completed AUTH-0 implementation.

Use the actual physical R-0/R-1/R-2/R-3 evidence.

Implement a versioned Inference Protocol Compiler and model capability passport.

The controller selects:

- Thinking policy.
- Reasoning budget.
- Total generation budget.
- Output representation.
- Context policy.
- Applicable final-answer parser.
- Allowed recovery policy.

Select only configurations supported within the actual qualified model/runtime scope.

---

## 37. Observable policy inputs

The adaptive controller may use only inference-time observable information:

- Model identity.
- Public task category.
- Public input length.
- Visible constraint count.
- Available tool count.
- Required output format.
- Observable dependency depth.
- Previous permitted runtime state.
- Resource availability.

It must not use:

- Hidden answers.
- Future model outcomes.
- Evaluator labels for the current unseen task.
- Confirmation metadata.
- Hidden complexity labels unavailable in production.

If a task classifier is needed, measure its actual errors, calls, latency and resource consumption.

Do not give the adaptive policy a free perfect classifier.

---

## 38. Adaptive policy evaluation

Compare:

- B0: Fixed default policy.
- B1: Fixed thinking-disabled policy.
- B2: Best frozen fixed bounded policy.
- B3: Adaptive capability-aware policy.

Use a separate 60-case transfer-audit population.

Nominal roster:

3 models × 4 policies × 60 cases = 720 slots.

Tune only on development evidence.

Freeze the actual policy table and classifier configuration before transfer-audit execution.

Require actual applicable R-5 authorization.

Protected confirmation requires AUTH-3.

Do not use the transfer-audit outcomes to select the winning policy and then claim independent confirmation.

---

## 39. Minimum sufficient intelligence criteria

Measure:

- Semantic accuracy.
- Worst-family degradation.
- Empty-output rate.
- Structural validity.
- Generated tokens.
- Reasoning tokens.
- Context tokens.
- Policy-selection overhead.
- Mean latency.
- Tail latency.
- Memory.
- Verified resource cost per successful task.

Identify the smallest observed resource configuration satisfying preregistered quality and safety requirements.

Do not force one reasoning budget across all models or tasks.

Produce a Pareto frontier.

A cheaper policy that significantly degrades task quality is not automatically preferable.

Gate:

`IJNANO_ADAPTIVE_COGNITIVE_BUDGET_GO`

Grant only when supported by the actual qualified acceptance criteria.

---

# PART X — S8: LARGER-MODEL CAPABILITY REFERENCE

## 40. Execute R-4

Use the existing pinned:

- 8B reference model.
- 14B reference model.

Evaluate 160 matched development cases per model.

Nominal roster:

2 reference models × 160 cases = 320 slots.

Verify:

- Exact model asset identity.
- Actual runtime support.
- Actual memory configuration.
- GPU layer offload.
- Context availability.
- Qualified inference policy.
- Evaluation scope.

If a model cannot fit in VRAM under the intended configuration, record the actual admitted configuration separately.

Do not hide CPU offload.

---

## 41. Compare actual cognitive capability gaps

Use two distinct comparisons where applicable:

A. Matched-resource inference.

B. Qualified model-specific efficient inference.

Report:

- Cognitive family correctness.
- Structural validity.
- Empty-output rate.
- Planning and recovery.
- Generated tokens.
- Decode throughput.
- End-to-end latency.
- Memory.
- Resource cost per successful task.

Larger models are benchmark subjects, not ground-truth authorities.

Determine which approximately 2B model limitations remain after protocol and output-contract recovery.

Gate:

`IJNANO_RESIDUAL_CAPABILITY_GAP_CHARACTERIZED`

---

# PART XI — S9: LEARNABILITY ATLAS

## 42. Execute R-6

After applicable protocol recovery, execute the existing stochastic development panel.

Models:

- MiniCPM5-2B.
- LFM3-1.7B.
- Qwen3.5-2B.

Use 60 registered development cases per model.

Eight independently seeded stochastic attempts per case.

Nominal roster:

3 models × 60 cases × 8 attempts = 1,440 slots.

Use actual qualified sampling settings.

Record all seeds and effective configurations.

Do not use protected confirmation tasks.

---

## 43. Classify observed success distributions

For each model and task family distinguish:

- CONSISTENT_SUCCESS: 8/8.
- MIXED_SUCCESS: 1–7/8.
- NO_OBSERVED_SUCCESS: 0/8.
- PROTOCOL_ADDRESSABLE.
- RUNTIME_ADDRESSABLE.
- HARNESS_ADDRESSABLE_HYPOTHESIS.
- POTENTIAL_POST_TRAINING_CANDIDATE.
- INSUFFICIENT_EVIDENCE.

Do not interpret 0/8 as proof that the model cannot learn the task.

Do not classify a parser failure, missing task contract or runtime defect as an intrinsic learning limitation.

Identify tasks with useful potential reward variation for future GRPO experiments.

Require:

- Correct task semantics.
- Trustworthy independent reward.
- Distinguishable correct and incorrect outcomes.
- Valid alternative solutions.
- Reward-tampering controls.
- Appropriate safety disposition.

Do not perform model training in this mission.

Publish:

`reports/IJNANO_14A_MODEL_LEARNABILITY.md`

`atlas/ij_nano/model_learnability_matrix.json`

Gate:

`IJNANO_MODEL_LEARNABILITY_ATLAS_READY`

---

# PART XII — S10: EVIDENCE-DRIVEN NANOAGENT RUNTIME

## 44. Continue N06B/C implementation

Use actual failure and intervention evidence.

Reuse the existing repaired NanoAgent integrity foundation.

Consume applicable pinned PR #9 handoff components:

- Phase-aware tool policy.
- Lossless typed argument binder.
- Adapter identity guard.
- Fixed-adapter process isolation.
- Model capability profiling.
- Qualified state and cache policies.

Implement or complete:

1. Inference Protocol Compiler.
2. Adaptive Cognitive Budget Controller.
3. Minimum Sufficient Context Compiler.
4. Dependency-aware Tool Router.
5. State-dependent Grammar.
6. Provenance-aware Slot Binder.
7. Typed State.
8. Conditional Action Graph.
9. Bounded Recovery.
10. Deterministic Goal Predicate.

For each mechanism document:

- Observed failure it addresses.
- Causal hypothesis.
- Required inputs.
- Actual implementation.
- Trust boundary.
- Independent qualification.
- Physical evidence.
- Resource cost.
- Known limitations.

Do not add unnecessary generic Agent abstractions.

Prefer the smallest mechanism that solves the observed problem.

---

## 45. Execute R-7 / N07 causal pilot

Preserve the originally registered nominal 3,600-slot matrix.

The established experimental structure includes:

- A0: Raw baseline.
- A1: Compact context.
- A2: Dependency-aware tool filtering.
- A3: State-dependent Grammar.
- A4: Provenance-aware slot binding.
- A5: Typed state.
- A6: Bounded recovery.
- A7: Compact action DSL.
- A8: Combined qualified mechanisms.
- A9: Actual effGen comparison where applicable.

Verify the current frozen registered arm definitions.

Do not silently redefine A9 or any other treatment.

Nominal matrix:

3 models × 10 configurations × 120 tasks = 3,600 slots.

Execute only the actually qualified arms.

If a mechanism is unsupported or unqualified, retain the corresponding registered disposition.

Do not replace an unavailable native baseline with a simulated implementation and claim equivalence.

---

## 46. Mechanism-level causal attribution

For each intervention report:

- Paired correctness improvement.
- Structural reliability.
- Recovery effect.
- False completion.
- Context reduction.
- Model calls.
- Tool proposals.
- Actual tool executions.
- Redundant operations.
- Generated tokens.
- End-to-end latency.
- Memory.
- Safety outcomes.
- Regressions.

For combined mechanisms, use targeted interaction experiments where applicable.

Do not assume every component is useful merely because the combined configuration improves.

Separate:

- Intrinsic model cognition.
- Protocol-assisted model capability.
- Runtime-assisted capability.
- Job-specific professional knowledge.
- Deterministic business execution.

If the Runtime performs a deterministic calculation, do not claim the model acquired that mathematical ability.

Gate:

`IJNANO_RUNTIME_CAUSAL_MECHANISMS_CHARACTERIZED`

---

# PART XIII — S11: MODEL × RUNTIME ADAPTER COORDINATION

## 47. Consume PR #9 Runtime research

The IJ-SLM lane owns:

- Adapter-routing reliability.
- ShortConv state behavior.
- Vulkan numerical reliability.
- Fixed-adapter execution profiles.
- Pi Adapter revalidation.

Consume only pinned and actually qualified results.

Do not duplicate its numerical root-cause investigation.

Do not replace the RX 7900 XTX experimental baseline with an 8060S-derived runtime binary without local physical admission.

The previously observed Pi Adapter benefit is a development hypothesis, not a production-selection result.

---

## 48. Conditional E5 factorial

Coordinate ownership with IJ-FACTORY and IJ-H2.

Preserve:

S0: LFM3 Original + Reference Runtime.

S1: LFM3 Original + qualified NanoAgent.

S2: LFM3 Pi Adapter + Reference Runtime.

S3: LFM3 Pi Adapter + the same qualified NanoAgent used by S1.

Use 120 matched development agent tasks per arm.

Nominal roster:

4 × 120 = 480 episodes.

Require actual business-evaluation qualification.

Respect IJN-B-002.

Freeze the Runtime treatment before comparing weight configurations.

Do not let each weight condition independently optimize its Runtime and then call the experiment a fixed two-factor comparison.

Estimate:

Runtime effect = S1 − S0.

Adapter effect = S2 − S0.

Joint effect = S3 − S0.

Interaction effect = S3 − S2 − S1 + S0.

Use paired family-aware uncertainty estimates.

If IJ-FACTORY or IJ-H2 has already executed an exactly equivalent qualified experimental scope, reuse actual evidence.

Otherwise, keep their distinct experimental populations separate.

Do not duplicate identical factorial populations.

This is conditional follow-on work.

It must not delay the primary protocol-recovery mission.

---

# PART XIV — S12: EARLY FACTORY AND HARNESS² HANDOFF

## 49. Do not wait for full mission completion

The IJ-FACTORY and IJ-H2 owners need verified Runtime evidence.

Publish incremental handoffs after each meaningful accepted experiment.

Recommended releases:

### Handoff v0.1

After R-0 independent behavior acceptance:

- Model-specific thinking behavior.
- Supported reasoning controls.
- Unsupported controls.
- Actual wire evidence.
- Capture and parsing requirements.

### Handoff v0.2

After R-1/R-2:

- Reasoning-budget Pareto frontier.
- Generation-budget Pareto frontier.
- Recovered cognitive capability.
- Per-family resource requirements.

### Handoff v0.3

After Contract Clarity and R-3:

- Explicit output-contract requirements.
- Structural output mechanisms.
- Constrained-decoding benefit.
- Trusted final-answer extraction.
- Recommended Harness optimization targets.

### Handoff v0.4

After adaptive policy qualification:

- Capability-aware protocol selection.
- Runtime policy configuration.
- Efficient execution profiles.
- Actual transfer-audit results.

### Handoff v1.0

After N07:

- Qualified NanoAgent mechanism configuration.
- Supported model and protocol combinations.
- Residual capability gaps.
- Factory integration examples.

Release each handoff only to the extent that its evidence actually supports the stated scope.

---

## 50. Provide concrete guidance to Harness² research

Deliver a Capability-to-Harness Mapping.

For each observed failure family identify:

A. Failures solved by explicit task contracts.

B. Failures solved by reasoning-budget control.

C. Failures solved by output representation.

D. Failures requiring deterministic Runtime assistance.

E. Failures requiring professional Skills or SOPs.

F. Failures potentially addressable by Harness² search.

G. Failures potentially addressable by post-training.

H. Failures requiring stronger models or human escalation.

This mapping must be based on actual qualified intervention evidence.

Do not recommend Harness² optimization merely because an initial model output was incorrect.

If a simple protocol change resolves a failure, prefer that simpler solution over expensive recursive Harness search.

Publish:

`atlas/ij_nano/capability_to_harness_mapping.json`

`reports/IJNANO_14A_HARNESS2_OPTIMIZATION_HANDOFF.md`

---

## 51. Factory Runtime Contract

Deliver or update:

`docs/IJNANO_FACTORY_RUNTIME_CONTRACT.md`

`configs/ij_nano/factory_runtime_profiles.json`

`atlas/ij_nano/factory_model_capability_passports.json`

Include:

- Exact model identity.
- Runtime identity.
- Backend identity.
- Supported thinking mode.
- Supported reasoning budget.
- Total generation budget.
- Qualified output protocol.
- Context policy.
- Final-answer parser.
- Tool execution policy.
- Applicable cognitive families.
- Applicable Runtime mechanisms.
- Qualification certificate.
- Actual resource profile.
- Known limitations.
- Reproduction procedure.

Provide executable local integration examples.

Consumers must be able to use immutable committed snapshots.

Do not require direct access to an active sibling worktree.

---

## 52. Cross-platform portability

The evidence from this mission is Windows + RX 7900 XTX specific.

The Factory may run on Linux + Radeon PRO W7900.

The IJ-H2 mission may run on the same RX 7900 XTX under a separate experiment scope.

Provide:

- Backend-independent API contracts.
- Portable model capability metadata.
- Runtime configuration requirements.
- Required local re-admission checks.
- Minimal cross-host matching panels.
- Parser and tokenizer compatibility checks.
- Actual physical verification instructions.

Do not transfer physical qualification, throughput or latency claims automatically between hosts.

Do not grant business qualification from cognitive recovery alone.

Gate:

`IJNANO_FACTORY_RUNTIME_FOUNDATION_READY`

---

# PART XV — CONTINUOUS EXECUTION AND GPU SCHEDULING

## 53. Nominal research accounting

Preserve the full registered research plan:

| Scope | Nominal logical slots |
|---|---:|
| R-0 | 48 |
| R-1 Reasoning Budget | 1,080 |
| R-2 Generation Budget | 540 |
| R-3 Output Protocol | 720 |
| Contract Clarity Factorial | 720 |
| R-5 Adaptive Policy | 720 |
| R-4 Larger-model Reference | 320 |
| R-6 Learnability | 1,440 |
| R-7 N07 | 3,600 |
| Conditional E5 | 480 |
| Total | 9,668 |

These are nominal planned logical slots.

They do not represent 9,668 unique physical requests.

Track separately:

- Planned logical slots.
- Applicable slots.
- Authorized slots.
- Completed logical slots.
- Unique physical attempts.
- Additional model calls.
- Recovery calls.
- Retries.
- Diagnostic probes.
- Canaries.
- Exact reused evidence.
- BLOCKED.
- NOT_RUN.
- NOT_APPLICABLE.
- QUARANTINED.

Do not add overlapping scopes into a misleading completed-physical count.

---

## 54. Execution priority

Use this priority order:

P0:

1. Runner integrity closure.
2. R-0 physical diagnostic execution.
3. Independent R-0 behavior acceptance.
4. R-1/R-2/R-3 roster publication.
5. R-1 reasoning-budget execution.
6. R-2 generation-budget execution.
7. Contract Clarity factorial.
8. R-3 output-protocol execution.
9. Early Factory and Harness² handoff.

P1:

10. Adaptive Cognitive Budget Controller.
11. R-4 larger-model comparison.
12. R-6 Learnability Atlas.
13. N06B/C Runtime implementation.
14. R-7 N07 causal research.

P2:

15. Conditional E5 Adapter factorial.
16. Additional independent confirmation when properly authorized.
17. Additional portability and resource research.

Execute independently qualified scopes as soon as they become available.

Do not delay a qualified experiment because an unrelated scope is blocked.

---

## 55. Coordinate with overnight IJ-H2 campaign

The user may run:

`IJ-H2-1.0 — Harness² 360° Capability Discovery, Causal Validation & JobBot Acceleration`

on this same RX 7900 XTX host.

Maintain a host-wide GPU ownership ledger.

Rules:

- Exactly one physical GPU owner at a time.
- Do not interrupt active experiments.
- Complete or safely pause a matched block before handing off.
- Persist exact resume state.
- Release unused GPU leases when waiting for qualification.
- Do not create two incompatible local model servers competing for VRAM.
- Do not terminate an unrelated mission's server.

If IJ-NANO is blocked by EAE, allow an explicitly approved independent qualified IJ-H2 workload to use the available GPU.

If IJ-H2 owns the GPU, continue IJ-NANO CPU preparation.

Do not assume permission to preempt another mission.

Publish current GPU owner, active scope and pending work in the existing handoff files.

---

## 56. Persistent execution

Use the existing N03/N03H persistent Runner.

Extend it only where necessary.

Support:

- Exact roster membership.
- Authorization-aware dispatch.
- Complete experiment identity.
- Atomic persistence.
- Unique physical dispatch ledger.
- Bounded retries.
- Safe pause.
- Exact resume.
- Evidence quarantine.
- Offline replay.
- Qualification-aware analysis.
- Publication.

Execute balanced matched blocks.

Avoid completing every trial for one treatment while leaving all comparison arms unexecuted.

Grouping by model or runtime configuration may reduce model-switching overhead, but must preserve scientific balance and applicable task-order requirements.

Record actual execution order.

---

## 57. Unattended execution

If the owner specifies an overnight, 24-hour or 48-hour research budget:

- Record actual start UTC.
- Freeze the absolute deadline.
- Persist the deadline.
- Do not reset the campaign clock after resume.
- Reserve a reporting and publication window.
- Stop starting long experiments before the deadline.
- Safely persist incomplete work.
- Publish exact remaining scope and resume commands.

Do not promise that all 9,668 planned slots fit into the time budget.

Measure actual throughput before estimating remaining execution time.

Do not reduce planned populations to meet a deadline.

Do not modify Windows sleep, power or security settings without applicable authorization.

If GitHub becomes unavailable, preserve local commits and bounded pending publication state.

Do not claim remote delivery before verification.

---

# PART XVI — EVALUATION ASSURANCE

## 58. Authorization boundaries

Use the actual authoritative EAE.

Follow:

AUTH-0: CPU software preparation.

AUTH-1: diagnostic physical execution.

AUTH-2: formal development.

AUTH-3: protected confirmation.

R-0 authorization does not imply R-1 authorization.

A qualified model does not imply every protocol is qualified.

A qualified protocol does not imply every task family is qualified.

A qualified cognitive task does not imply business-task qualification.

A qualified Windows Runtime does not imply Linux Runtime qualification.

Consume only exact applicable releases.

Recheck authoritative revocation before every affected physical inference dispatch.

---

## 59. Continuous canaries

Reuse the actual EAE mechanisms.

Execute applicable full-family witnesses:

- Before execution.
- Before configuration changes.
- Every 25 benchmark trials or five minutes, whichever occurs first.
- After resume.
- Before sealing.
- Before publication.

Use actual production and independent reference paths.

Do not count canaries as model-performance observations.

Record canary resource costs separately.

---

## 60. Fault containment and recovery

When an integrity fault occurs:

1. Suspend affected dispatch.
2. Account for in-flight work.
3. Preserve complete raw evidence.
4. Determine potential contamination scope.
5. Quarantine affected evidence.
6. Revoke affected qualification where applicable.
7. Reproduce the failure.
8. Establish root cause.
9. Repair within the authorized ownership boundary.
10. Execute permanent regressions.
11. Obtain requalification.
12. Replay recoverable evidence.
13. Resume valid remaining work.

Software and evaluator failures must not silently become model failures.

A genuine model failure must not trigger unregistered answer correction.

If a shared-core qualification defect is found, stop dependent experiments.

Continue independent authorized scopes only when their independence is established.

Prefer offline evidence recovery when actual raw artifacts are sufficient.

Do not unnecessarily rerun physical inference.

---

# PART XVII — STATISTICS AND SCIENTIFIC ANALYSIS

## 61. Primary analysis

Use matched task-level comparisons.

Account for:

- Task-family clustering.
- Shared task worlds.
- Repeated stochastic attempts.
- Reused baseline evidence.
- Multiple comparisons.
- Unresolved evaluator outcomes.
- Applicability differences.
- Missing observations.

Report:

- Absolute correctness.
- Paired effect sizes.
- Paired wins and losses.
- Appropriate confidence intervals.
- Conditional semantic accuracy.
- Evaluation coverage.
- Verified success coverage.
- First-pass correctness.
- Recovered correctness.
- Structural validity.
- Resource efficiency.

Do not use marginal-proportion confidence intervals as substitutes for paired-effect confidence intervals.

Do not interpret overlapping marginal confidence intervals as proof of no difference.

Do not treat repeated attempts on one task as independent business tasks.

For small independent-family counts, disclose the uncertainty limitations.

---

## 62. Define actual recovery metrics

For an intervention T relative to baseline B, report:

Recovered correctness:

Previously incorrect or empty baseline cases that become independently verified correct under T.

Regression:

Previously correct baseline cases that become incorrect, empty or otherwise invalid under T.

Net improvement:

Recovered correctness minus regressions, normalized by the applicable paired denominator.

Also report:

- Output recovery without semantic recovery.
- Structural recovery without semantic recovery.
- Resource cost of recovery.
- Remaining unknown outcomes.

Do not equate parser acceptance with correct task execution.

---

## 63. Failure mechanism attribution

For every significant remaining failure, classify the strongest supported mechanism:

- Intrinsic model limitation hypothesis.
- Reasoning-budget limitation.
- Total generation exhaustion.
- Chat Template.
- Missing output contract.
- Structural representation.
- Tool-call protocol.
- Context interference.
- Runtime state.
- Backend numerical behavior.
- Task specification.
- Parser.
- Evaluator.
- Insufficient evidence.

Establish source-level root cause where evidence permits.

Use controlled interventions to validate causal hypotheses.

Do not force every failure into a known bucket.

Do not describe correlation as confirmed causation.

---

# PART XVIII — REQUIRED DELIVERABLES

## 64. Technical reports

Publish:

`reports/IJNANO_14A_R0_RUNNER_INTEGRITY_CLOSURE.md`

`reports/IJNANO_14A_R0_PHYSICAL_WIRE_VERIFICATION.md`

`reports/IJNANO_14A_SEMANTIC_STRUCTURAL_RECONCILIATION.md`

`reports/IJNANO_14A_PROTOCOL_RECOVERY.md`

`reports/IJNANO_14A_REASONING_BUDGET_PARETO.md`

`reports/IJNANO_14A_GENERATION_BUDGET_ABLATION.md`

`reports/IJNANO_14A_CONTRACT_CLARITY_FACTORIAL.md`

`reports/IJNANO_14A_OUTPUT_PROTOCOL_COMPARISON.md`

`reports/IJNANO_14A_ADAPTIVE_COGNITIVE_BUDGET.md`

`reports/IJNANO_14A_LARGER_MODEL_REFERENCE.md`

`reports/IJNANO_14A_MODEL_LEARNABILITY.md`

`reports/IJNANO_14A_RUNTIME_CAUSAL_EVALUATION.md`

`reports/IJNANO_14A_HARNESS2_OPTIMIZATION_HANDOFF.md`

`reports/IJNANO_14A_FACTORY_HANDOFF.md`

`reports/IJNANO_14A_FINAL_REPORT.md`

Do not create empty report placeholders and mark them complete.

Blocked reports must state exact blockers, missing evidence and resume requirements.

---

## 65. Main Chinese executive report

Publish:

`reports/IJNANO_14A_EXECUTIVE_REPORT_ZH.md`

The report must answer:

1. R-0 Runner 原来存在什么问题，是否已经真实修复？
2. 48个授权槽位是否完整执行，实际物理派发是多少？
3. 三款模型的 Thinking Off 是否真正生效？
4. 四档 Reasoning Budget 是硬限制、软限制还是不支持？
5. 预算耗尽后能否正常输出最终答案？
6. 历史690条结构或解析失败中，多少具有可验证的正确语义？
7. 增加生成预算能够恢复多少实际正确率？
8. 明确声明输出契约能够独立提升多少正确率？
9. Schema、Grammar和DSL分别带来什么收益？
10. 哪些认知能力缺口仍然存在？
11. Adaptive Cognitive Budget是否能够降低推理成本？
12. 哪些NanoAgent机制值得采用？
13. 哪些问题适合交给Harness²优化？
14. 哪些问题值得未来RL后训练？
15. IJ-FACTORY应该优先使用哪些模型及Runtime配置？
16. 当前仍有哪些独立资格和产品可靠性风险？

Every numerical conclusion must reference actual experiment evidence.

Do not substitute proposed experiment results for actual measurements.

---

## 66. Machine-readable evidence

Store actual artifacts under:

`evidence/IJNANO/14A/`

Include:

- Authorized rosters.
- Qualification receipts.
- Runtime manifests.
- Physical process witnesses.
- Actual request artifacts.
- Complete raw responses.
- Dispatch ledgers.
- Capture-state records.
- Policy verification.
- Evaluation results.
- Canaries.
- Fault controls.
- Resume verification.
- Statistical outputs.
- Publication receipts.

Use repository-approved storage for large artifacts.

Publish permitted digest-bound references where direct publication is unsuitable.

Do not expose protected confirmation answers.

---

## 67. Capability Atlas

Publish or update:

- Per-model reasoning-policy passports.
- Reasoning-budget Pareto frontier.
- Total-generation-budget Pareto frontier.
- Outcome-transition matrices.
- Contract Clarity effect matrix.
- Output representation comparison.
- Adaptive policy comparison.
- Residual cognitive capability gap.
- Learnability Atlas.
- Runtime mechanism causal-effect matrix.
- Capability-to-Harness Mapping.
- Factory Runtime profiles.
- Exact experiment coverage.

Represent missing values explicitly.

Do not visualize missing or blocked evidence as zero accuracy.

---

## 68. Required figures

Generate reproducible visualizations from actual evidence:

1. R-0 model × reasoning-policy support matrix.
2. Actual reasoning-token budget compliance.
3. Empty-output recovery matrix.
4. Reasoning budget versus correctness.
5. Reasoning budget versus latency.
6. Generation budget versus recovered correctness.
7. Semantic versus structural diagnostic outcomes.
8. Contract Clarity 2×2 factorial.
9. Output protocol ablation.
10. 2B versus 8B/14B capability gap.
11. Adaptive policy Pareto frontier.
12. Learnability distribution.
13. NanoAgent causal mechanism matrix.
14. Capability-to-Harness investment roadmap.
15. Physical coverage and remaining work.

Do not force charts to show a favorable trend.

---

# PART XIX — FINAL ACCEPTANCE

## 69. Report independent gates

Report:

- `IJNANO_14A_R0_RUNNER_INTEGRITY_GO`
- `IJNANO_14A_R0_DIAGNOSTIC_EXECUTION_COMPLETE`
- `IJNANO_14A_R0_BEHAVIOR_ACCEPTANCE`
- `IJNANO_14A_R1_FORMAL_AUTHORIZATION`
- `IJNANO_REASONING_BUDGET_CHARACTERIZED`
- `IJNANO_GENERATION_BUDGET_CAUSAL_EFFECT_CHARACTERIZED`
- `IJNANO_CONTRACT_CLARITY_CAUSAL_EFFECT_CHARACTERIZED`
- `IJNANO_OUTPUT_PROTOCOLS_QUALIFIED_AND_CHARACTERIZED`
- `IJNANO_ADAPTIVE_COGNITIVE_BUDGET_GO`
- `IJNANO_RESIDUAL_CAPABILITY_GAP_CHARACTERIZED`
- `IJNANO_MODEL_LEARNABILITY_ATLAS_READY`
- `IJNANO_RUNTIME_CAUSAL_MECHANISMS_CHARACTERIZED`
- `IJNANO_FACTORY_RUNTIME_FOUNDATION_READY`

Use explicit dispositions:

- PASS.
- FAIL.
- INCONCLUSIVE.
- BLOCKED.
- NOT_RUN.

A scientifically valid negative result may satisfy a characterization milestone.

A gate requiring independent acceptance must not be self-signed.

Do not claim production reliability above 99% from exploratory development experiments.

---

# PART XX — GITHUB DELIVERY

## 70. Continue the existing branch and PR

Repository:

https://github.com/AIwork4me/Inclusive-JobBot

Branch:

`mission/ij-nano-1.0-slm-native-agentic-runtime`

Issue:

https://github.com/AIwork4me/Inclusive-JobBot/issues/10

Draft PR:

https://github.com/AIwork4me/Inclusive-JobBot/pull/11

At every meaningful milestone:

1. Persist evidence.
2. Update mission state.
3. Update task ledger.
4. Update blocker ledger.
5. Run relevant regression tests.
6. Execute actual fail-closed publication checks.
7. Inspect process exit status.
8. Inspect scanner findings.
9. Verify staged contents.
10. Commit.
11. Push normally.
12. Verify exact remote HEAD.
13. Update Issue #10 and PR #11.
14. Notify the appropriate dependency owner.

Do not merge.

Do not force-push.

Do not modify PR #9, PR #13, IJ-H2 or IJ-FACTORY active worktrees.

Do not submit upstream issues or PRs without explicit owner approval.

Do not allow shell pipelines to mask nonzero validation exit codes.

Preserve the actual publication receipts.

Do not publish:

- Credentials.
- Private host paths.
- Protected expected answers.
- Unlicensed model assets.
- Restricted task data.
- Unauthorized proprietary material.

---

## 71. Final report to the owner

Provide:

- Current branch.
- Final local SHA.
- Final verified remote SHA.
- PR #11 URL.
- Issue #10 URL.
- Runner defect reproduction and repair summary.
- Test and CI status.
- Actual R-0 roster coverage.
- Actual physical dispatch count.
- Independent R-0 acceptance status.
- R-1/R-2/R-3 qualification status.
- Completed formal physical experiment counts.
- Reused evidence counts.
- Strongest supported causal findings.
- Most important negative findings.
- Resource and stability measurements.
- Main Chinese report URL.
- Evidence manifest URL.
- Factory Runtime Contract URL.
- Harness² handoff URL.
- Remaining blockers.
- Exact resume commands.

Do not claim the entire mission is complete merely because one priority phase has passed.

---

# FINAL EXECUTION DIRECTIVE

Start immediately.

First:

Reproduce or refute R0-D01 through R0-D07.

Complete red-to-green Runner integrity closure.

In parallel:

Freeze and publish downstream R-1/R-2/R-3 rosters so IJEVAL can prepare qualification without waiting unnecessarily.

Then:

Acquire the available physical GPU lease and execute the exact authorized R-0 diagnostic roster.

Submit real wire evidence for independent behavior acceptance.

Immediately consume each genuinely qualified formal release.

Execute balanced physical experiments.

Publish early Factory and Harness² Runtime handoffs.

Continue through adaptive budgeting, larger-model references, learnability and NanoAgent causal characterization as authorization and physical resources permit.

When a defect is discovered:

Reproduce → Root Cause → Repair → Regress → Requalify → Continue.

When one scope is blocked:

Preserve the blocker and continue independently executable work.

Do not restart completed missions.

Do not duplicate existing sealed evidence.

Do not create a second evaluation authority.

Do not bypass GPU ownership.

Do not bypass independent qualification.

Do not stop after documentation-only delivery.

The final objective is to transform the existing cognitive Atlas into a physically validated, capability-aware, independently qualified inference Runtime foundation that IJ-FACTORY and IJ-H2 can actually consume.

Minimum Sufficient Intelligence.

Maximum Reliable Execution.

Scientific integrity first.

Actual causal discovery second.

Purpose-built JobBot third.

Execute now.