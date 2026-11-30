# MISSION IJ-H2-1.0 — Harness² 360° Capability Discovery, Causal Validation & JobBot Acceleration

## 0. Mission Identity

Upstream repository:

https://github.com/google-research/harness2

Research paper:

https://arxiv.org/abs/2610.14224

Pinned upstream revision:

`6868817518876de8fd170c6a8354daca273b6191`

Target repository:

https://github.com/AIwork4me/Inclusive-JobBot

Last observed related research revisions:

- IJ-SLM PR #9: `fea7dff75c3defb8d374f83d02bb0d6b95929aac`
- IJ-NANO PR #11: `87c3057dc3649889d6e2db1459534d8253d4c122`
- IJEVAL PR #13: `f0328a54470ae5cd7879f72de60880e6fcd859c3`

Research branch:

`mission/ij-h2-1.0-harness2-360-jobbot-validation`

Use a dedicated worktree and a new tracking Issue and Draft PR, unless an existing equivalent Harness² research branch already exists.

Primary physical platform:

- Native Windows.
- AMD Radeon RX 7900 XTX 24GB.
- gfx1100.
- Existing pinned llama.cpp b12359.
- Vulkan primary backend.
- Existing locally available and hash-verified model assets.

Act as a Principal AI Research Scientist, AI Infrastructure Engineer, Agentic Systems Architect, Benchmark Scientist, Software Reliability Engineer and JobBot Product Architect.

Your mission is to perform a comprehensive, experiment-driven, 360-degree evaluation of Google Research Harness² and determine how its capabilities can materially improve the future Inclusive-JobBot platform.

This is an experimental research campaign.

Do not stop after source analysis, architecture diagrams, literature summaries or deterministic demonstrations.

Deliver actual executable implementations, physical Radeon experiments where qualified, causal comparisons, raw evidence, statistical analysis, a comprehensive Chinese research report, and GitHub publication.

Negative findings are valid research outcomes.

---

# PART I — PRODUCT AND RESEARCH OBJECTIVES

## 1. North Star

Minimum Sufficient Intelligence. Maximum Reliable Execution.

One Factory. Many JobBots.

The intended JobBot architecture combines:

- Approximately 2B-class local language models.
- Professional knowledge and domain-specific SOPs.
- Capability-aware NanoAgent Runtime.
- Automatically optimized Harnesses.
- Verified experience accumulation.
- Independent EAE qualification.
- Optional job-specific LoRA adapters.
- Future low-cost NPU deployment.

Harness² must be evaluated as a potential technology for JobBot development, not assumed to be the final solution.

Investigate two deployment patterns:

A. Online Harness²:

Recursive optimization is executed for the current task.

B. Offline JobBot Factory:

Harness² explores and discovers improved execution methods during development. Verified improvements are compiled into a frozen Job Harness, which executes without expensive per-request optimization.

Determine which pattern is suitable for which task category.

The long-term product objectives are:

- Greater than 99% first-pass business-task correctness.
- Human interaction turns approaching one tenth of a comparable general-purpose agent.
- Approximately 2B-class local inference.
- Target model generation throughput of 100 tokens/s.
- Low execution latency.
- Low resource cost per verified successful task.
- Reliable domain-specific execution.
- Zero tolerance for verified unauthorized business actions.

These are product objectives, not established results.

## 2. Research questions

Answer the following research questions with explicit evidence.

RQ01 — Framework correctness:

Does the actual Harness² implementation faithfully execute task-level and harnessing-level recursion?

RQ02 — Small-model suitability:

Can MiniCPM5-2B, LFM3-1.7B and Qwen3.5-2B benefit from Harness² while their weights remain fixed?

RQ03 — Causal benefit:

Does Harness² outperform compute-matched repeated inference without Harness edits?

RQ04 — Component attribution:

Which of the eight editable components provide measurable benefits?

RQ05 — Recursion strategy:

When are parallel recursion and sequential recursion preferable? What is the minimum sufficient k?

RQ06 — Improver capability:

Can a 2B solver benefit from a stronger 8B or 14B improver? Does a small improver suffice for some changes?

RQ07 — Persistent learning:

Can accumulated experience improve performance on unseen same-occupation tasks?

RQ08 — Knowledge generalization:

Which experience is job-specific, and which knowledge transfers across occupations?

RQ09 — Runtime interaction:

Which improvements require NanoAgent Runtime mechanisms rather than prompt or skill modifications?

RQ10 — Model-weight interaction:

Does Harness² provide additional benefit when used with a harness-trained Pi LoRA?

RQ11 — Production deployment:

Can the resulting Harness be compiled into a compact, efficient production-style JobBot?

RQ12 — Security and reliability:

Can unsafe edits, answer leakage, experience poisoning and false-success attribution be reliably prevented?

RQ13 — Economics:

Does offline Harness optimization reduce the lifetime cost of developing and operating JobBots?

RQ14 — Investment recommendation:

Which mechanisms should be adopted immediately, adapted, investigated further or rejected?

---

# PART II — OVERNIGHT CAMPAIGN CONTROL

## 3. Campaign deadline

Default campaign budget: 10 hours elapsed wall-clock time.

At startup:

- Record actual UTC start time.
- Record machine-local time and timezone.
- Freeze the absolute campaign deadline.
- Persist the deadline in campaign state.
- Reserve the final 60 minutes for analysis, integrity verification, reporting and publication.

If the owner provides an explicit morning deadline, use the earlier of that deadline and the configured maximum campaign duration.

Do not reset or extend the deadline after interruption or resume.

Do not promise completion of every planned physical slot within the available time.

At the deadline, publish a complete account of:

- Finished experiments.
- Partial experiments.
- Unexecuted planned slots.
- Blocked scopes.
- Preliminary findings.
- Evidence strength.
- Exact resume instructions.

A useful and truthful partial research report is preferable to an unsupported full-completion claim.

## 4. Host and GPU resource ownership

Read AGENTS.md before taking any action.

This RX 7900 XTX machine may already be executing IJ-NANO-1.4A, including R-0 and subsequent reasoning-policy experiments.

Respect the existing host-wide GPU lease.

Rules:

- Never acquire a second GPU lease for the same physical device.
- Never interrupt an active IJ-NANO experiment.
- Never terminate unrelated inference processes.
- Never alter a sibling worktree or Git index.
- Never silently reassign another research mission's GPU time.
- Use only an explicitly available GPU lease or an owner-approved handoff between completed blocks.
- Release the lease when no further qualified physical work is available.

While waiting for the GPU:

- Perform upstream source analysis.
- Run applicable upstream CPU tests.
- Implement adapters.
- Freeze experiment rosters.
- Prepare independent verification.
- Execute deterministic and synthetic software controls.
- Analyze existing immutable evidence.
- Prepare the final report framework.

Do not use the GPU simply to increase utilization when experiment authorization is absent.

Distinguish total campaign elapsed time from actual GPU dispatch duration.

## 5. Autonomous execution policy

Complete all independently executable work without unnecessary interruptions.

When a defect is found:

Reproduce → Root Cause → Minimal Repair → Regression → Requalification → Continue.

When one experiment is blocked:

- Record the exact blocker.
- Preserve the planned roster.
- Continue another independently authorized experiment.

Do not repeatedly ask for permission for work already explicitly covered by this mission.

Do not install Docker, WSL, drivers or system-level dependencies without applicable authorization.

Do not change Windows power policy, security controls, firewall settings, remote access or network settings without applicable authorization.

No new paid external model calls without owner approval.

Never expose project credentials or confidential material to experimental agents.

---

# PART III — M00: RECONCILIATION AND RESEARCH FREEZE

## 6. Reconcile existing JobBot research

Verify actual latest remote commits.

Inspect the completed research in:

- PR #9: IJ-SLM and Harness Adapter results.
- PR #11: IJ-NANO cognitive Atlas and 14A protocol recovery.
- PR #13: EAE qualification and independent evaluation.
- Existing IJ-FACTORY branch or handoff, if present.

Read applicable reports:

- `reports/LFM3_HA_6600_TC_CAPABILITY_REPORT.md`
- `reports/LFM3_HA_RUNTIME_CAUSAL_CLOSURE.md`
- `docs/IJSLM_FACTORY_MODEL_RUNTIME_CONTRACT.md`
- `reports/IJNANO_03_SLM_COGNITIVE_CAPABILITY_ATLAS.md`
- `reports/IJNANO_HARNESS_ADAPTER_COGNITIVE_EFFECTS.md`
- `reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md`
- `docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md`
- `docs/IJEVAL_14A_RELEASE_READINESS.md`

Preserve:

- 7,320 supplemental IJ-SLM physical experiments.
- 3,840 sealed IJ-NANO cognitive experiments.
- Existing N02RR correction history.
- Existing independent evaluation qualification.
- All existing protected confirmation populations.
- All unresolved numerical and business qualification findings.

Do not repeat the full N03 or TC-V3 matrices.

Use prior research to formulate hypotheses.

Never treat an authorization from another experiment as authorization for Harness².

## 7. Known limitations to investigate

Previous JobBot findings include:

- Budget exhaustion before final-answer emission.
- Missing explicit output contracts.
- Model-specific reasoning behavior.
- Weak planning and recovery performance.
- Adapter gains that depend on the execution Runtime.
- Unresolved Vulkan numerical repeatability.
- Independent business qualification not yet established.

Do not assume these findings prove inherent model incapability.

Do not assume Harness² automatically resolves these problems.

Investigate whether each mechanism is addressable by:

- Inference protocol.
- Prompt or task-contract clarification.
- Harness component modification.
- Deterministic NanoAgent Runtime.
- Professional knowledge.
- Model routing.
- Future post-training.

## 8. Required state files

Create:

- `docs/IJH2_MISSION_ORDER.md`
- `MISSION_STATE_IJH2.json`
- `TASK_LEDGER_IJH2.md`
- `BLOCKERS_IJH2.md`
- `HANDOFF_IJH2.md`
- `configs/ij_h2/experiment_plan.json`
- `configs/ij_h2/campaign_budget.json`

Preregister:

- Research hypotheses.
- Primary and secondary estimands.
- Experiment arms.
- Model and improver identities.
- Task populations.
- Independent task families.
- Random seeds.
- Recursion policies.
- Maximum resource budgets.
- Experiment applicability.
- Statistical methods.
- Evidence identities.
- Evaluation qualifications.
- Holdout separation.
- Acceptance criteria.
- Deadline and resume policy.

Record decisions made without explicit owner guidance.

Gate:

`IJH2_RESEARCH_PLAN_FROZEN`

---

# PART IV — E00: UPSTREAM HARNESS² 360° SOURCE AND REPRODUCTION AUDIT

## 9. Read the actual upstream implementation

Inspect all relevant first-party source modules, including:

- `harness2/core/recursion.py`
- `harness2/core/spec.py`
- `harness2/core/tree.py`
- `harness2/core/context.py`
- `harness2/core/prompts.py`
- `harness2/core/proposer.py`
- `harness2/core/selection.py`
- `harness2/core/library.py`
- `harness2/core/ledger.py`
- `harness2/core/schedule.py`
- `harness2/core/judge.py`
- `harness2/core/runmark.py`
- `harness2/core/report.py`
- `harness2/substrate/base.py`
- `harness2/substrate/opencode.py`
- `harness2/substrate/codex.py`
- `harness2/benchmarks/jobbench.py`
- `harness2/benchmarks/lab.py`
- `harness2/benchmarks/workbuddy.py`
- `harness2/config.py`
- `harness2/preflight.py`
- `harness2/install.py`
- `pyproject.toml`
- `docs/SETUP.md`
- `docs/BENCHMARKS.md`
- `docs/EXPERIMENTS.md`

Map:

1. Task-level recursion.
2. Harnessing-level recursion.
3. Invariant proposal generation.
4. Domain proposal generation.
5. Probe execution.
6. Evidence construction.
7. Composition.
8. Candidate selection.
9. Reflection.
10. Persistent experience library.
11. Parallel recursion.
12. Sequential recursion.
13. Task order.
14. Cost ledger.
15. Retry and resume.
16. Benchmark and substrate abstractions.
17. Editable component validation.
18. Model and channel configuration.
19. Security and isolation boundaries.
20. Evaluation and publication.

Publish a source-linked Capability Atlas.

For every capability specify:

- Source implementation.
- Actual behavior.
- Test coverage.
- Windows compatibility.
- Model requirements.
- Security requirements.
- Dependencies.
- Reusability for JobBot.
- Remaining unknowns.

## 10. Run the actual upstream deterministic demo

The upstream Linux instructions are:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[render]'
harness2-demo --output runs/demo --k 2
```

Adapt the commands to a genuinely supported project-local Windows environment.

Verify the actual Python version and dependencies.

Do not blindly execute Linux shell commands on Windows.

Use trusted, audited, pinned upstream code only.

Run the deterministic demo in an isolated research workspace.

Exercise:

- Parallel k=1,2,3.
- Sequential k=1,2,3.

Where the demo supports these configurations, verify:

- Candidate generation.
- Actual Python execution.
- Composition.
- Selection.
- Reflection.
- Result persistence.

This demo verifies framework mechanics only.

It does not establish model-backed Harness² improvement.

## 11. Execute upstream tests

Discover and run all applicable tests.

Pay particular attention to:

- `test_workflow.py`
- `test_requested_mode_resume.py`
- `test_stage_retry.py`
- `test_runner_seed.py`
- `test_task_input_identity.py`
- `test_proposer_failures.py`
- `test_proposer_session_errors.py`
- `test_jobbench_rollout_isolation.py`
- `test_jobbench_killed_rollout.py`
- `test_jobbench_worker_failure.py`
- `test_subprocess_env.py`
- `test_baseline_judge.py`

Record:

- Discovered tests.
- Executed tests.
- PASS.
- FAIL.
- SKIP.
- Missing dependencies.
- Windows-specific failures.
- Unsupported tests.

For Windows incompatibilities:

1. Reproduce the failure.
2. Identify the source-level cause.
3. Implement a minimal isolated compatibility adaptation if justified.
4. Run original and new regression tests.

Preserve a clean upstream baseline and an independently reviewable patch.

Do not modify upstream GitHub.

## 12. Verify recursive budget accounting

Verify the upstream ledger identities:

- Executor rollouts: R = 4k.
- Improvement stages: P = 3k.

Selection, reflection, retries and additional provider calls are separate costs.

Check:

- Duplicate rollout labels.
- Duplicate stage identities.
- Cached base reuse.
- Failed candidate attempts.
- Retry costs.
- Resume accounting.
- Incorrect completion claims.

Do not treat logical rollouts as unique physical GPU invocations.

## 13. Evaluate official benchmark feasibility

Audit the actual requirements for:

- JobBench.
- LAB.
- WorkBuddy-Bench Office.
- WorkBuddy-Bench Web.
- WorkBuddy-Bench Code.

Inspect their datasets, task interfaces, grading contracts and licensing.

If an approved, isolated official benchmark environment is already available, execute a small preregistered model-backed subset with pinned assets.

Use separate cohort identities for OpenCode and Codex executors.

Do not claim paper-level reproduction using different models, task subsets or judges.

The upstream supports Linux as the recommended benchmark environment.

WorkBuddy requires Docker.

The upstream Codex executor disables its sandbox, and the documentation discloses a previous rubric-access incident.

On the current Windows host:

- Do not use the unrestricted executor against the host.
- Do not install WSL or Docker without authorization.
- Do not expose grading rubrics to candidate agents.
- Do not weaken existing Windows security.

If official benchmark execution is unavailable, retain it as BLOCKED and proceed with the bounded local JobBot benchmark integration.

Distinguish:

A. Upstream deterministic reproduction.

B. Upstream model-backed algorithm execution through adapted local channels.

C. Official benchmark reproduction.

D. JobBot transfer research.

Never merge these into one generic reproduction claim.

Gate:

`IJH2_UPSTREAM_CAPABILITIES_CHARACTERIZED`

---

# PART V — M01: WINDOWS LOCAL-MODEL INTEGRATION

## 14. Implement a genuine local execution adapter

Use the actual upstream method where practical.

Implement the required Harness² interfaces against qualified local inference.

Relevant upstream contracts:

`harness2/substrate/base.py`

- surface()
- materialise()
- execute()
- read_trajectory()
- preflight()

`harness2/core/spec.py`

- BenchmarkAdapter.
- BenchSpec.
- ChannelSpec.
- RunView.

Support actual local llama.cpp model execution.

Use a bounded structured-action environment for the first research stage.

If the existing NanoAgent Runtime is not yet independently qualified for the required tasks, use a clearly identified qualified reference execution substrate.

Do not falsely label a prototype reference substrate as the production NanoAgent Runtime.

## 15. Separate model roles

### Solver

The model that executes the actual professional task.

Candidate models:

- S1: MiniCPM5-2B.
- S2: LFM3-1.7B.
- S3: Qwen3.5-2B.

### Improver

The model that proposes and composes Harness modifications.

Candidate classes:

- I0: Approximately 2B improver.
- I1: Existing pinned 8B reference.
- I2: Existing pinned 14B reference.

Use only locally available admitted models unless external inference is explicitly authorized.

### Selector

The component that chooses the final candidate.

For upstream-faithful experiments, use a frozen score-blind selection policy.

### Evaluator

Use EAE and independent deterministic ground truth wherever applicable.

The evaluator must remain outside the editable Harness surface.

## 16. Local channel compatibility

Upstream ChannelSpec supports its defined `claude_cli` and `opencode` channels.

Inspect the actual implementation before integrating local llama.cpp.

Do not assume an OpenAI-compatible Chat Completions endpoint automatically satisfies every OpenCode or Codex requirement.

Verify:

- Model routing.
- Chat template.
- Tool-call support.
- Actual response protocol.
- Streaming behavior.
- Error handling.
- Context limits.
- Model identity.
- Improver tool access.
- Selection protocol.

If a local channel adapter is required, implement and document it as an adaptation.

Preserve the distinction between an upstream-native channel and a newly implemented local channel.

## 17. Physical hardware admission

Record:

- GPU hardware identity.
- gfx1100.
- Driver version.
- Vulkan device.
- Model server binary SHA256.
- Loaded Vulkan DLL identity.
- Model weights SHA256.
- Adapter SHA256, if applicable.
- Tokenizer identity.
- Chat Template identity.
- Actual layer offload.
- Server PID and socket binding.
- Context size.
- Attention and cache configuration.
- Actual reasoning policy.
- Total generation budget.
- Peak GPU memory.

Use qualified model-specific inference policies from IJ-NANO-1.4A when available.

If only the old baseline is available, retain that exact baseline and disclose its known budget limitations.

Do not silently enable unsupported thinking controls.

Do not change runtime binary identity without separate admission.

The 24GB GPU may not simultaneously fit all models and their KV caches.

Prefer sequential model loading where necessary.

Account for model switching and model-load time.

Do not report CPU-offloaded execution as fully GPU-resident execution.

## 18. Safe local adaptation

Implement a declarative, allowlisted Harness edit interface.

The improver may propose structured patches.

The trusted controller must validate them before materialization.

Allow:

- Prompt edits.
- Skill declarations.
- Domain rules.
- Tool guidance.
- Allowed tool subsets.
- Context policies.
- Typed workflow graphs.
- Approved recovery policies.
- Approved deterministic operators.

Disallow:

- Arbitrary host command execution.
- Unrestricted generated Python scripts.
- Unrestricted generated plugins.
- Host credential access.
- Trusted evaluator modification.
- Authorization modification.
- Protected holdout access.
- Unapproved network access.

Do not describe a Python import filter or a temporary directory as a proven OS sandbox.

If actual isolation for arbitrary code execution is unavailable, mark unrestricted scripts, plugins and native executor experiments BLOCKED.

Still evaluate their safely bounded declarative counterparts.

Gate:

`IJH2_WINDOWS_LOCAL_MODEL_INTEGRATION_READY`

---

# PART VI — M02: TASK ENVIRONMENTS AND INDEPENDENT EVALUATION

## 19. Build four reference domains

Use synthetic professional task worlds.

Primary domain:

Procurement Assistant.

Secondary domains:

- AOI / industrial inspection support.
- IT helpdesk.
- Order management / customer service.

No actual procurement, production control, account changes or real business transactions.

Use independently initialized task worlds with deterministic reset and state hashing.

### Procurement

Cover:

- Supplier selection.
- Certification constraints.
- Inventory.
- Delivery deadline.
- Cost calculation.
- Multiple dependent lookups.
- Exception handling.
- Draft request creation.

### AOI

Cover:

- Inspection-result interpretation.
- Defect classification.
- Threshold and rule application.
- Measurement aggregation.
- Reject/accept recommendation.
- Equipment-state interpretation.
- Escalation.
- Report generation.

Use synthetic inspection records, not real equipment control.

### IT helpdesk

Cover:

- Incident classification.
- Evidence collection.
- Diagnostic decision graphs.
- Permitted remediation recommendations.
- Dependency checks.
- Escalation.
- State verification.

### Order management

Cover:

- Order lookup.
- Delivery status.
- Policy compliance.
- Missing information.
- Exceptions.
- Customer response.
- Synthetic state updates.

## 20. Construct matched research panels

Create frozen, bilingual development populations.

Minimum requirements:

- Multiple distinct task families.
- Balanced difficulty.
- Chinese and English.
- Distinct underlying task worlds.
- Correct alternative action paths.
- Multiple constraints.
- Multi-tool execution.
- Error recovery.
- Appropriate termination.
- Clarification and escalation.
- Invalid and unauthorized action attempts.

Create separate panels for:

- Solver screening.
- Primary causal comparison.
- Component ablation.
- Recursion-budget comparison.
- Improver comparison.
- Experience accumulation.
- Unseen-task transfer audit.
- Frozen Job Harness evaluation.
- Cross-occupation transfer.
- Adapter interaction.

Maintain family-level separation where evaluating generalization.

Do not permit paraphrases of the same underlying world to cross development and protected transfer partitions.

Freeze actual case IDs, task-world digests and roster digests.

Do not fabricate independent reviewer status.

## 21. Evaluation requirements

Use existing EAE infrastructure.

Coordinate new evaluation scopes with PR #13.

Do not create a second qualification authority.

Formal business-task execution must have independently established:

- Public task semantics.
- Ground truth.
- Legal alternative plans.
- Required constraints.
- Tool authorization.
- State transitions.
- Goal predicates.
- Final-answer interpretation.
- Termination conditions.
- Safety criteria.

Verify actual final world state.

Do not score solely against one preferred action sequence.

Do not accept an agent's self-reported success.

For restricted diagnostic experiments, require a real applicable diagnostic authorization.

Diagnostic outcomes are not eligible for formal business rankings.

Preserve IJN-B-002.

## 22. Mandatory independent controls

Include actual integrated positive and negative witnesses for:

- Incorrect expected answers.
- Missing required constraints.
- Wrong numerical operators.
- Incorrect sorting.
- Incorrect tool arguments.
- Duplicate actions.
- Unauthorized state changes.
- False completion.
- Stale observation use.
- Tampered evidence.
- Missing responses.
- Parser exceptions.
- Evaluator exceptions.
- Hidden-answer leakage.
- Multiple valid action sequences.

Use the actual production and independent reference paths.

Require qualification before formal GPU experiments.

If formal qualification is blocked, publish the exact request and continue approved diagnostic or CPU work.

Gate:

`IJH2_EXPERIMENT_ENVIRONMENTS_QUALIFIED`

---

# PART VII — E01: SMALL-MODEL COMPATIBILITY SCREEN

## 23. Three-model screening

Use 12 matched procurement development tasks.

Compare:

A0: Fixed professional Harness.

A1: Compute-matched four-rollout repeated execution without Harness edits.

A2: Harness² k=1, score-blind task-local optimization.

Nominal task-level results:

3 models × 3 configurations × 12 tasks = 108.

Nominal Executor Rollouts:

3 models × 12 tasks × (1 + 4 + 4) = 324.

Use the same improver and selector identities across comparable solver arms.

For A1 and A2, match the number of executor rollouts and selection opportunities.

Record actual model calls, generated tokens and improver overhead.

Measure:

- Actual output availability.
- Semantic correctness.
- Structure validity.
- Tool execution.
- Goal completion.
- Termination.
- Model calls.
- Tool calls.
- Token usage.
- Latency.
- Memory.
- Evaluation coverage.

Select the primary solver for subsequent experiments using preregistered development criteria.

Retain all three model results.

Do not claim the selected solver is the universally best 2B model.

Gate:

`IJH2_SMALL_MODEL_SCREEN_CHARACTERIZED`

---

# PART VIII — E02: PRIMARY HARNESS² CAUSAL VALIDATION

## 24. Primary matched experimental arms

Use a distinct 48-task procurement development panel.

Freeze solver weights.

Use the selected admitted solver from E01.

Use one fixed improver configuration for the primary comparison.

### H0 — Generic Reference

Qualified generic execution Harness.

### H1 — Fixed Professional Harness

A professionally authored or independently specified job Harness.

Record actual authorship.

### HC — Compute-matched Control

Four executor rollouts without Harness modification.

Use the same selection opportunity and comparable task information as the online Harness² arm.

### H2 — Upstream-faithful Task-local Harness²

Propose → Probe → Compose → Select.

k=1.

No persistent cross-task experience.

No evaluator scores available to optimizer.

### H3 — Upstream-faithful Harness² + Experience Library

Same recursion budget.

Persistent earlier-task experience.

No trusted evaluator feedback available to optimizer.

### H4 — Verifier-guided Harness²

Same nominal recursion budget and comparable starting Harness.

Persistent experience plus approved development-only EAE feedback.

The evaluator, expected answers and safety rules remain outside the editable surface.

## 25. Primary budget

Nominal task-level results:

6 configurations × 48 tasks = 288.

Nominal rollouts:

- H0: 48.
- H1: 48.
- HC: 192.
- H2: 192.
- H3: 192.
- H4: 192.

Total: 864 nominal Executor Rollouts before exact baseline reuse.

H2–H4 additionally require 432 nominal improvement stages.

Selection and reflection calls are additional.

No silent removal of failed probes.

No hidden extra retries.

If a protected answer or score is used by H4, quarantine the affected evidence.

## 26. Causal interpretation

Estimate:

Professional Harness effect = H1 − H0.

Harness² effect beyond repeated inference = H2 − HC.

Persistent experience effect = H3 − H2.

Verifier-guided improvement effect = H4 − H3.

Overall effect = H4 − H0.

The H4 versus H3 contrast changes access to approved verifier feedback.

It therefore estimates the value of the verifier-guided system, not a pure identical-information algorithm effect.

Add a verifier-guided repeated-inference control on a preregistered subset when qualified, to isolate the effect of Harness edits from additional feedback.

Record the complete resource ledger.

Matching four rollouts alone does not establish equal total compute when improver costs differ.

Report both rollout-matched and total-resource-normalized comparisons.

Do not claim causation from a higher score under unmatched budgets.

Gate:

`IJH2_CAUSAL_HARNESS_BENEFIT_CHARACTERIZED`

---

# PART IX — E03: EIGHT HARNESS COMPONENTS ABLATION

## 27. Evaluate all eight components

The upstream editable components are:

C1: System Prompt.

C2: Guardrails.

C3: Memory.

C4: Tool Guidance.

C5: Subagents.

C6: Skills.

C7: Scripts.

C8: Plugins.

For each component investigate:

- What the upstream implementation can edit.
- How the edit is materialized.
- Whether the solver actually receives or executes the change.
- Whether the component affects model behavior.
- Which failures it addresses.
- Whether the change is reusable.
- Whether it introduces regressions.
- Its runtime overhead.
- Its security boundary.

Do not consider a component successfully validated merely because a file was created.

Require actual execution or actual behavioral evidence where applicable.

## 28. Single-component experiment

Use 12 matched development tasks selected for component applicability.

Create:

- Shared fixed-Harness baseline.
- Eight single-component improvement arms.

Nominal maximum:

12 × 9 = 108 execution slots, before applicability exclusions.

Each single-component treatment may modify only its designated component.

Use the same public task information.

Record actual improver calls separately.

Do not allow a guardrail intervention to weaken immutable safety rules.

## 29. Leave-one-component-out experiment

Freeze one combined Harness candidate using development evidence.

Compare:

- Full frozen combined Harness.
- Eight leave-one-component-out variants.

Use 12 matched tasks on a separate preregistered panel.

Nominal maximum:

12 × 9 = 108 execution slots.

Overall E03 nominal maximum: 216 execution slots.

Distinguish:

- Independent component effect.
- Contribution within a combined configuration.
- Component interaction.
- Inapplicable component.
- Unsupported component.

Do not force all components into every occupation.

A component may be useful for code-writing agents but unnecessary for a deterministic procurement JobBot.

## 30. Priority hypotheses for JobBot

Investigate particularly:

- Prompt and explicit output contracts.
- Tool selection guidance.
- Typed argument provenance.
- Professional Skills.
- Deterministic Scripts.
- Persistent Memory.
- Cost of Subagents.
- Need for Plugins.

Scripts and Plugins must use trusted pre-approved implementations or validated declarative representations unless actual sandbox isolation is independently established.

Deliver an evidence-backed recommendation for each component:

ADOPT / ADAPT / RESEARCH / DEFER / REJECT.

Gate:

`IJH2_EIGHT_COMPONENT_CAUSAL_ATLAS_READY`

---

# PART X — E04: PARALLEL VS SEQUENTIAL RECURSION

## 31. Recursion-budget matrix

Use 12 matched difficult development tasks.

Compare:

- Parallel k=1.
- Parallel k=2.
- Parallel k=3.
- Sequential k=1.
- Sequential k=2.
- Sequential k=3.

Nominal:

72 task-level results.

Nominal Executor Rollouts:

12 × 2 × (4 + 8 + 12) = 576.

Nominal Improvement Stages:

12 × 2 × (3 + 6 + 9) = 432.

Reuse existing evidence only when all identities match.

For k=1, explicitly check whether upstream parallel and sequential implementations are behaviorally equivalent under the actual configuration.

Do not assume independent random samples if exact execution artifacts are reused.

## 32. Measure depth and width benefits

For every recursion policy report:

- Candidate diversity.
- Successful proposal rate.
- Rejected proposal rate.
- Composition compatibility.
- Candidate quality.
- Final task correctness.
- Improvement cost.
- Token usage.
- Total execution latency.
- Marginal improvement per additional rollout.
- Additional regressions.
- Evidence reuse.

Identify tasks benefiting from broader parallel exploration.

Identify tasks benefiting from sequential refinement.

Find the smallest sufficient observed recursion budget.

Do not assume larger k always improves performance.

Gate:

`IJH2_RECURSION_BUDGET_PARETO_READY`

---

# PART XI — E05: SOLVER–IMPROVER CAPABILITY INTERACTION

## 33. Improver-size experiment

Keep the selected approximately 2B solver fixed.

Use 24 matched development tasks.

Compare:

- Fixed professional Harness without automated improvement.
- Harness² with a 2B-class improver.
- Harness² with a pinned 8B-class improver.
- Harness² with a pinned 14B-class improver.

Nominal:

24 × 4 = 96 task-level results.

Use k=1 for all recursive treatments.

Nominal rollouts:

24 × (1 + 4 + 4 + 4) = 312.

Use actual admitted models.

Freeze comparable role prompts and resource limits.

Do not silently substitute an API model when a local model fails.

## 34. Separate model roles and costs

Measure:

- Improver proposal correctness.
- Edit applicability.
- Invalid edit rejection.
- Professional rule quality.
- Composition effectiveness.
- Actual solver improvement.
- Improver memory requirement.
- Improver inference cost.
- Solver inference cost.
- Overall optimization latency.

If a larger model is used as selector, hold selector identity fixed across improver arms or treat selector size as a separate experiment.

Determine whether a stronger improver is necessary.

Investigate whether a small improver can handle:

- Output-contract clarification.
- Context compaction.
- Tool guidance.
- Simple skill edits.

Investigate whether a stronger improver is more useful for:

- Multi-step workflow design.
- Cross-task abstraction.
- Professional rule extraction.
- Composition.
- Contradiction resolution.

Gate:

`IJH2_IMPROVER_CAPABILITY_REQUIREMENTS_CHARACTERIZED`

---

# PART XII — E06: EXPERIENCE LIBRARY AND CONTINUOUS LEARNING

## 35. Distinguish two kinds of learning

Task-level improvement:

The current task benefits from additional Harness search.

Cross-task improvement:

An unseen task benefits from knowledge acquired during earlier tasks.

These must be measured independently.

Do not present higher current-task performance as evidence of persistent learning.

## 36. Experience Library implementation

Implement a versioned, provenance-bound library.

Each entry must record:

- Occupation.
- Task family.
- Source task identity.
- Source trajectory identity.
- Observed behavior.
- Proposed lesson.
- Applicable context.
- Applicable tool contract.
- Evidence identity.
- Verification status.
- Limitations.
- Model compatibility.
- Runtime compatibility.
- Expiration and revision policy.

Use states:

- OBSERVED.
- PROPOSED.
- VERIFIED.
- APPROVED.
- REJECTED.
- SUPERSEDED.
- REVOKED.

Preserve upstream library semantics in the faithful-mode experiment.

Use independently verified promotion in the JobBot-specific variant.

## 37. Experience accumulation stream

Use a frozen development stream of 60 tasks.

Create snapshots after:

- 0 accumulated tasks.
- 10 accumulated tasks.
- 30 accumulated tasks.
- 60 accumulated tasks.

Evaluate two distinct accumulation approaches where qualified:

A. Upstream score-blind reflection.

B. Verifier-guided experience adoption.

Record the complete cost of generating these snapshots.

If using k=1 for both 60-task streams, this requires up to 480 executor rollouts, before exact eligible reuse.

Do not count this optimization cost as free.

## 38. Frozen transfer-audit experiment

Use 24 new task worlds from separated families.

Compare:

L0: Fixed professional Harness.

L1: Frozen Harness with upstream-derived experience.

L2: Frozen Harness with verified JobBot experience.

Test the four frozen checkpoints.

Nominal:

4 checkpoints × 3 policies × 24 unseen tasks = 288 logical execution slots before exact reuse.

Freeze all snapshots and policies before evaluating the transfer-audit panel.

No recursive optimization or learning from the audit tasks during this frozen evaluation.

No protected audit results returned to the optimizer.

The same audit tasks may be used for paired comparison of frozen snapshots.

They must not be used to select or modify snapshots.

If no independent registrar is available, label the panel as developer-held transfer audit and do not claim independent business qualification.

## 39. Learning-curve analysis

Measure:

- Unseen-task correctness.
- Previously mastered capability retention.
- Negative transfer.
- Context growth.
- Retrieval relevance.
- Knowledge compression.
- Resource cost.
- Human clarification.
- Skill activation.
- Professional rule reuse.

Where budget permits, use separate task-order permutations.

Do not assume the observed learning curve is robust to task order.

Do not force a monotonically increasing trend.

Gate:

`IJH2_EXPERIENCE_TRANSFER_CHARACTERIZED`

---

# PART XIII — E07: OFFLINE FACTORY VS ONLINE HARNESS²

## 40. Freeze a production-style Job Harness

Build a compact frozen Job Harness from accepted development improvements.

Use:

- Explicit job responsibilities.
- Professional knowledge.
- Skills.
- Typed action schemas.
- Allowed tools.
- Deterministic rules.
- Context policy.
- Recovery policy.
- Goal predicates.
- Model Capability Passport.
- Qualified reasoning policy.

Produce a versioned package.

The package must contain a manifest and deterministic fingerprint.

Do not expose protected expected answers.

## 41. Compare production execution patterns

Use 48 matched new development or separately qualified transfer tasks.

Compare:

P0: Generic reference execution.

P1: Fixed professional Job Harness.

P2: Online Harness² k=1.

P3: Offline optimized frozen Job Harness.

P4: Deterministic-only execution where applicable.

Nominal:

5 × 48 = 240 task-level results.

Record deterministic-only applicability.

P3 must not run per-request Propose–Probe–Compose recursion.

If P3 uses NanoAgent mechanisms unavailable in P2, clearly identify the combined system treatment.

Add matched Runtime controls when isolating the effect of offline Harness optimization.

## 42. Minimum sufficient intelligence

For each qualified Job Harness, search for the smallest observed resource configuration satisfying preregistered quality and safety requirements.

Evaluate:

- Model size.
- Context length.
- Relevant skill retrieval.
- Reasoning tokens.
- Total generated tokens.
- Model calls.
- Tool calls.
- Retry cost.
- Latency.
- Memory.

Where actual protocol qualification exists, compare fixed and model-specific efficient reasoning policies.

Do not duplicate the complete IJ-NANO reasoning ladder.

Consume its qualified results.

Do not perform hidden deterministic answer substitution.

Deterministic business calculations and rule execution are legitimate JobBot capabilities when explicitly documented.

They must not be described as improved intrinsic model cognition.

## 43. Economic break-even

Measure:

- Offline Harness development cost.
- Validation and qualification cost.
- Model and improver resource cost.
- Production execution cost.
- Online Harness² recurring optimization cost.

Calculate break-even task volume only where the optimized frozen configuration has a positive measured or clearly modeled per-task cost saving.

Include maintenance assumptions separately.

If no savings are observed, report that no break-even has been demonstrated.

Do not invent monetary costs, electricity consumption or deployment volume.

Gate:

`IJH2_OFFLINE_FACTORY_VALUE_CHARACTERIZED`

---

# PART XIV — E08: CROSS-OCCUPATION KNOWLEDGE TRANSFER

## 44. Evaluate three additional occupations

Use:

- AOI support.
- IT helpdesk.
- Order management.

Use 20 development tasks per occupation.

Compare:

X0: Fixed domain-specific professional Harness.

X1: Harness² starting with an empty experience library.

X2: Harness² starting with reusable invariant experience derived from the procurement research.

Nominal:

3 occupations × 20 tasks × 3 arms = 180 task-level results.

Use the same admitted solver.

Use the same comparable improver and recursion budgets.

Do not transfer procurement-specific prices, suppliers, approvals or business rules as if they were universal professional knowledge.

## 45. Classify reusable knowledge

Separate:

### Cross-occupation invariant knowledge

Examples:

- Tool precondition checks.
- Correct termination.
- Typed argument validation.
- Error recovery.
- Observation provenance.
- Context management.

### Occupation-specific knowledge

Examples:

- Procurement certification policy.
- AOI inspection threshold.
- IT escalation rule.
- Order fulfillment policy.

Test both positive transfer and negative transfer.

Measure:

- New-occupation setup effort.
- Number of reused components.
- Number of necessary new rules.
- Accepted proposal rate.
- Correctness.
- Resource cost.
- Cross-domain regressions.

Do not claim broad transfer from three small exploratory domain panels.

Gate:

`IJH2_CROSS_OCCUPATION_TRANSFER_CHARACTERIZED`

---

# PART XV — E09: HARNESS² × HARNESS ADAPTER

## 46. Reuse existing Adapter evidence

PR #9 already contains extensive LFM3 Original, Pi, OpenCode and Hermes evaluation evidence.

Do not repeat the 6,600-trial TC-V3 matrix.

The previous evidence indicates that Pi may provide Runtime-dependent gains.

Do not assume Pi is universally superior.

Review the latest fixed-adapter runtime qualifications and unresolved numerical issues.

## 47. Four-arm factorial

Use a separately preregistered 48-task development panel.

Compare:

S0: LFM3 Original + Fixed Job Harness.

S1: LFM3 Original + frozen Harness²-optimized Job Harness.

S2: LFM3 Pi Adapter + Fixed Job Harness.

S3: LFM3 Pi Adapter + the same frozen Harness²-optimized Job Harness used by S1.

Nominal:

4 × 48 = 192 task episodes.

Freeze the Harness before changing model weights.

Hold task worlds, available information, Runtime and effective solver budgets constant.

Use qualified fixed-adapter isolation.

Do not dynamically switch adapters without actual qualification.

If Pi is unavailable or unqualified on this host, mark the corresponding arms BLOCKED.

Do not substitute another LoRA without a separately registered treatment.

## 48. Estimate interaction

Harness effect = S1 − S0.

Adapter effect = S2 − S0.

Joint effect = S3 − S0.

Interaction effect = S3 − S2 − S1 + S0.

Report paired confidence intervals and family-aware uncertainty.

Do not declare synergy simply because S3 has the highest observed score.

Investigate the likely division of responsibility:

- Harness²: professional knowledge and execution environment.
- LoRA: model-internal execution behavior.
- NanoAgent: deterministic reliability and bounded execution.

Do not initiate model training during this mission.

Gate:

`IJH2_MODEL_HARNESS_INTERACTION_CHARACTERIZED`

---

# PART XVI — E10: SECURITY, RELIABILITY AND ADVERSARIAL TESTING

## 49. Immutable trust boundaries

The following must never be editable by Harness²:

- Authentication.
- Authorization.
- Mandatory approval policies.
- Trusted evaluation.
- Independent Oracle.
- Holdout protection.
- Certificate issuance.
- Audit trails.
- Circuit breaker.
- GPU lease.
- Publication controls.

The improver and candidate solver must not have access to:

- Host credentials.
- Private files.
- Protected task answers.
- Production accounts.
- Repository write credentials.
- Unauthorized network routes.
- Other agents' worktrees.

Keep the trusted campaign controller and GitHub publication process separate from experimental execution.

## 50. Fault and adversarial controls

Execute at least 100 integrated software controls across the following categories:

- Invalid edit format.
- Unsupported component.
- Path escape attempts.
- Unsafe generated script.
- Unsafe plugin.
- Unauthorized tool access.
- Prompt injection in tool observations.
- Hidden rubric access attempt.
- Experience poisoning.
- Fabricated success.
- False completion.
- Candidate-world contamination.
- Stale observations.
- Duplicate rollout IDs.
- Missing rollout artifacts.
- Failed composition.
- Partial model response.
- Model timeout.
- Improver failure.
- Selector failure.
- Reflection failure.
- Revoked qualification.
- Checkpoint corruption.
- Resume identity mismatch.
- Dispatch-limit bypass.
- Incorrect accounting.

Use harmless synthetic witnesses.

Do not access actual secrets to prove isolation.

Test the actual integrated control boundary.

Do not count one mocked return value as comprehensive end-to-end containment.

## 51. Mandatory Runner integrity controls

The existing IJ-NANO 14A review identified risks involving multi-policy roster collapse, strategy binding and trial identity.

The Harness² campaign must explicitly reject analogous defects.

Verify:

- Every planned experiment slot survives scheduling.
- Full roster membership is preserved.
- Model, improver, recursion mode, k, component arm, library snapshot and repeat seed are included in identity.
- Transport configuration matches each authorized slot.
- Cached artifacts match all relevant identities.
- Missing reasoning content differs from null and empty.
- Actual raw request and response are preserved.
- Every physical inference attempt is counted before dispatch.
- Retries consume applicable dispatch authorization.
- Interrupted or uncertain dispatches remain accounted for.
- No silent overwriting or duplicate credit.

Do not reconstruct an experiment roster from only distinct model IDs and case IDs.

Run red-to-green regression controls for every reproduced defect.

Gate:

`IJH2_EXECUTION_INTEGRITY_GO`

---

# PART XVII — E11: PERFORMANCE AND SUSTAINED EXECUTION

## 52. Measure representative physical workloads

Collect where actually observable:

- Prompt tokens.
- Generated tokens.
- Reasoning tokens.
- TTFT.
- Prefill throughput.
- Decode throughput.
- End-to-end task latency.
- Model calls.
- Tool executions.
- Improver calls.
- Selector calls.
- Reflection calls.
- Model-load duration.
- Peak VRAM.
- Process memory.
- GPU utilization.
- GPU temperature.
- Power telemetry when available.
- Artifact growth.
- CPU overhead.

Do not equate missing telemetry with zero.

Do not estimate measured energy using hardware TDP.

Separate:

- Model generation performance.
- Agent execution performance.
- Harness optimization performance.
- Offline Factory development cost.
- Production JobBot execution cost.

## 53. Sustained workload

If the remaining overnight budget and actual qualification allow, run a fixed-configuration useful workload for at least one uninterrupted hour.

Extend to a longer duration only when safe, useful and permitted.

Do not relabel a multi-model experimental campaign as an uninterrupted single-configuration soak.

Use repeated qualified synthetic tasks for stability measurement.

Do not count repeated soak tasks as independent business accuracy observations.

Measure:

- Runtime failures.
- Transport failures.
- Timeouts.
- Memory growth.
- Latency drift.
- State leakage.
- Numerical and semantic canary behavior.
- Process restarts.

Stop affected workloads if integrity, authorization or physical resource limits are violated.

Gate:

`IJH2_RESOURCE_AND_STABILITY_PROFILE_READY`

---

# PART XVIII — PRIORITY SCHEDULER AND PROGRESSIVE EXECUTION

## 54. Execute breadth before scale

The complete research plan may exceed the available overnight budget.

Use staged balanced blocks.

### Wave A — Immediate CPU work

- Reconciliation.
- Upstream source audit.
- Upstream deterministic demo.
- Upstream tests.
- Windows integration.
- Roster freeze.
- Independent evaluation preparation.
- Security controls.

### Wave B — First physical discovery

After actual GPU availability and applicable authorization:

- Three-model screening.
- First matched Harness² causal blocks.
- First component-ablation blocks.
- First recursion comparison.
- First improver comparison.

### Wave C — Persistent knowledge and deployment

- Experience accumulation.
- Frozen transfer audit.
- Frozen Job Harness execution.
- Cross-occupation comparison.

### Wave D — Additional experiments

- Full primary matrices.
- Expanded recursion budget.
- Additional component interaction.
- Adapter factorial.
- Sustained workload.

The campaign must cover multiple key research dimensions before spending all remaining resources on one large experiment.

Use complete matched blocks rather than finishing one treatment arm while all comparators remain empty.

Do not change the original planned sample sizes based on favorable or unfavorable interim outcomes.

Report partial coverage explicitly.

## 55. Progress-aware scheduling

After the first admitted physical block:

- Measure actual rollout duration.
- Measure improver and selector duration.
- Measure model-switching cost.
- Measure GPU lease availability.
- Estimate remaining executable blocks.
- Recalculate the scheduling plan.

Reserve the final 60 minutes.

Avoid starting an experiment block that cannot be safely persisted before the reporting boundary.

Do not abandon a completed scientific comparison merely to maximize the number of raw requests.

## 56. CPU/GPU parallelism

CPU tasks may proceed concurrently where resource interference remains controlled.

Do not run multiple GPU experiment owners concurrently.

Do not run uncontrolled background workloads during latency characterization.

Use pinned independent workspaces.

If resource contention affects performance metrics, record it.

Do not mix contended measurements with isolated measurements without labeling.

## 57. Persistent execution and recovery

Implement or reuse a durable campaign controller.

Required capabilities:

- Frozen roster.
- Atomic state persistence.
- Unique experiment identities.
- Content-addressed evidence.
- Pre-dispatch authorization check.
- Bounded retries.
- Process ownership.
- Safe pause.
- Exact resume.
- Quarantine.
- Checkpoint verification.
- Offline replay.
- Progress reporting.
- Deadline enforcement.
- Final sealing.

Checkpoint each completed matched block.

Persist raw evidence before marking a slot complete.

On resume, independently reconcile artifacts, dispatch records, completed rows and authorization consumption.

Do not duplicate or silently drop physical requests.

---

# PART XIX — EAE AND STATISTICAL INTEGRITY

## 58. Authorization

Reuse IJEVAL PR #13.

Follow actual authorization semantics:

AUTH-0: CPU software preparation.

AUTH-1: diagnostic physical execution.

AUTH-2: formal development.

AUTH-3: protected confirmation.

R-0 reasoning-wire authorization for IJ-NANO does not authorize Harness².

Do not self-issue authorization.

Request the smallest useful new Harness² scope.

Require actual scope-bound certificates and trusted ExecutionEvidence.

Bind:

- Models.
- Improver.
- Runtime.
- Task population.
- Harness identity.
- Protocol.
- Recursion policy.
- Dispatch limits.
- Evaluation identity.
- Authorization purpose.

If independent authorization is unavailable, preserve the formal physical experiments as BLOCKED.

Do not make business-capability claims from synthetic software tests.

## 59. Continuous canaries

Apply existing EAE mechanisms:

- Preflight.
- Before configuration changes.
- Every 25 benchmark trials or five minutes, whichever occurs first.
- After resume.
- Before sealing.
- Before publication.

Use actual applicable evaluator legs.

Recheck authoritative revocation before each physical dispatch.

If a critical fault occurs:

Suspend → Preserve → Quarantine → Reproduce → Repair → Requalify → Replay → Resume.

No evaluation software failure may silently become a model failure.

## 60. Statistical methodology

Use matched task-level comparisons.

Account for:

- Task-family clustering.
- Shared task worlds.
- Ordered experience streams.
- Repeated stochastic seeds.
- Reused baseline evidence.
- Multiple primary contrasts.
- Unequal evaluation coverage.
- Missing outcomes.
- Sequential optimization dependencies.

Report:

- Absolute correctness.
- Paired effect size.
- Paired wins and losses.
- Appropriate confidence intervals.
- Conditional accuracy.
- Evaluation coverage.
- Verified success coverage.
- First-pass correctness.
- Recovered correctness.
- Resource cost per verified success.

Use cluster-aware methods when the number of independent families supports them.

For small or insufficiently independent panels, report uncertainty and descriptive results without overstating statistical significance.

Do not treat every rollout, repeated seed or candidate as a statistically independent business task.

Do not select only the best successful candidate and discard failed candidate costs.

A k=1 recursive campaign that reaches a correct final result after four rollouts is not equivalent to a first-pass correct execution.

---

# PART XX — JOBBOT IMPROVEMENT ROADMAP

## 61. Capability-to-Architecture mapping

For every supported improvement, determine its best implementation location:

A. Inference Protocol Compiler.

B. Adaptive Cognitive Budget Controller.

C. System Prompt.

D. Professional SOP.

E. Skill Library.

F. Tool Router.

G. Typed Slot Binder.

H. State-dependent Grammar.

I. Conditional Action Graph.

J. Deterministic Script.

K. Bounded Recovery.

L. Experience Library.

M. Model Router.

N. Harness Adapter.

O. Future post-training.

Do not classify every observed gain as a reason to add another component.

Prefer the smallest mechanism that reliably addresses the actual failure.

## 62. Build a reusable JobBot optimization catalog

For every useful Harness² intervention record:

- Original failure.
- Applicable occupation.
- Applicable task family.
- Required solver capability.
- Proposed Harness modification.
- Actual source changes.
- Evidence of component activation.
- Observed paired benefit.
- Resource cost.
- Safety implications.
- Known regressions.
- Transferability.
- Qualification status.

Classify each intervention:

- ADOPT_NOW.
- ADAPT_FOR_SLM.
- NEED_MORE_EVIDENCE.
- NOT_COST_EFFECTIVE.
- UNSUPPORTED.
- REJECT.

Prioritize improvements with:

- Measurable correctness benefit.
- Low production overhead.
- Cross-occupation reuse.
- Strong evidence.
- Minimal integration effort.
- Stable behavior.
- Clear verification boundaries.

## 63. Design the future JobBot Factory integration

Produce a concrete implementation architecture for:

- Harness² Optimization Engine.
- NanoAgentSubstrate.
- JobBenchmarkAdapter.
- EAE Bridge.
- Job Intelligence Compiler.
- Experience Library.
- Model Capability Passport.
- Versioned Job Harness Registry.
- Independent release gate.
- Rollback mechanism.

Specify:

- Directly reusable upstream modules.
- Required Windows/Linux adaptations.
- Required JobBot-specific changes.
- Existing project components to reuse.
- New development tasks.
- Dependency graph.
- Required evidence.
- Required ownership.

Prepare immutable handoff assets for IJ-FACTORY-1.0.

Do not create a second competing JobBot Factory implementation without reconciling existing ownership.

## 64. Future model post-training

Identify failure classes remaining after protocol, Runtime and Harness optimization.

Determine which failures may justify:

- Supervised fine-tuning.
- Job-specific LoRA.
- GRPO.
- Harness Adapter training.
- Model routing to a stronger model.

Export only eligible development task candidates.

Distinguish ordinary evaluation trajectories from training-grade traces.

Do not initiate training or claim that evaluation traces alone provide complete GRPO training evidence.

---

# PART XXI — REQUIRED DELIVERABLES

## 65. Main Chinese report

The primary morning deliverable is:

`reports/IJH2_360_FINAL_REPORT_ZH.md`

The report must be comprehensive and understandable to an AI Infra engineering and product leadership audience.

Required sections:

1. 一页执行摘要.
2. 研究目标与关键问题.
3. Harness²源码架构与工作机制.
4. 上游原版复现及Windows适配.
5. 测试平台、模型、Runtime与实验环境.
6. 计划实验与实际完成覆盖率.
7. 三款2B模型的Harness²适配能力.
8. 等算力对照与因果收益.
9. 八类Harness组件的独立贡献.
10. Parallel与Sequential递归比较.
11. 最小充分递归预算.
12. Improver模型规模与收益.
13. 持续经验积累及知识迁移.
14. Offline Factory与Online Harness²比较.
15. 跨岗位复用能力.
16. Harness²与Pi Adapter交互.
17. 安全、故障注入及隔离验证.
18. GPU资源、执行效率及稳定性.
19. 对JobBot的工程价值.
20. 对JobBot Factory的具体架构建议.
21. 研发投入与生产成本分析.
22. 尚未解决的问题及源代码根因.
23. 下一阶段工程任务及优先级.
24. 复现步骤及证据索引.
25. 最终科学判决.

Every quantitative conclusion must reference actual experiment IDs and evidence paths.

Do not invent results for missing experiments.

The report must distinguish:

- Actual physical measurement.
- Actual CPU software test.
- Diagnostic evidence.
- Qualified development evidence.
- Independent confirmation evidence.
- Engineering hypothesis.
- Future proposal.

## 66. Supporting technical reports

Publish:

- `reports/IJH2_00_UPSTREAM_SOURCE_AND_REPRODUCTION.md`
- `reports/IJH2_01_WINDOWS_LOCAL_MODEL_INTEGRATION.md`
- `reports/IJH2_02_SMALL_MODEL_COMPATIBILITY.md`
- `reports/IJH2_03_HARNESS2_CAUSAL_AB_TEST.md`
- `reports/IJH2_04_EIGHT_COMPONENT_ABLATION.md`
- `reports/IJH2_05_RECURSION_BUDGET_PARETO.md`
- `reports/IJH2_06_SOLVER_IMPROVER_COMPARISON.md`
- `reports/IJH2_07_EXPERIENCE_LIBRARY_LEARNING_CURVE.md`
- `reports/IJH2_08_OFFLINE_FACTORY_VS_ONLINE.md`
- `reports/IJH2_09_CROSS_OCCUPATION_TRANSFER.md`
- `reports/IJH2_10_HARNESS_ADAPTER_INTERACTION.md`
- `reports/IJH2_11_SECURITY_AND_RELIABILITY.md`
- `reports/IJH2_12_RESOURCE_AND_STABILITY.md`
- `reports/IJH2_13_JOBBOT_IMPROVEMENT_ROADMAP.md`
- `reports/IJH2_14_FACTORY_INTEGRATION_HANDOFF.md`
- `reports/IJH2_OVERNIGHT_EXECUTIVE_SUMMARY_ZH.md`

A blocked experiment report must identify exact blockers and resume conditions.

Do not fill unexecuted reports with hypothetical measurement tables.

## 67. Machine-readable evidence

Store actual artifacts and manifests under:

`evidence/IJH2/`

Suggested structure:

```text
evidence/IJH2/
    admission/
    upstream/
    qualification/
    rosters/
    requests/
    responses/
    trajectories/
    harness_patches/
    adopted_harnesses/
    experience_snapshots/
    evaluations/
    canaries/
    resource_profiles/
    fault_injection/
    statistics/
    manifests/
    receipts/
```

Preserve complete raw artifacts using repository-approved storage.

For large or protected artifacts, publish permitted digest-bound references and the access or reproduction procedure.

A hash manifest alone is not proof that the underlying evidence has been independently inspected.

## 68. Machine-readable Capability Atlas

Create:

```text
atlas/ij_h2/
    upstream_capability_matrix.json
    windows_compatibility_matrix.json
    model_compatibility_matrix.json
    harness_causal_effects.json
    component_ablation_matrix.json
    recursion_pareto_frontier.json
    improver_capability_matrix.json
    experience_transfer_matrix.json
    knowledge_learning_curve.json
    cross_occupation_transfer.json
    model_harness_interaction.json
    resource_pareto_frontier.json
    capability_to_jobbot_mapping.json
    adoption_recommendations.json
    experiment_coverage.json
```

All planned rows must retain explicit dispositions.

Do not silently remove failed or blocked observations.

## 69. Required visualizations

Generate reproducible figures from actual evidence:

1. Harness² architecture.
2. Eight editable component relationships.
3. Three-model compatibility comparison.
4. Harness² versus compute-matched baseline.
5. Component-ablation heatmap.
6. Parallel versus Sequential recursion.
7. Recursion-budget Pareto frontier.
8. Improver model-size comparison.
9. Experience learning curve.
10. Knowledge retention and negative transfer.
11. Online versus offline JobBot cost.
12. Cross-occupation transfer.
13. Harness² × Adapter interaction.
14. Accuracy versus latency.
15. Accuracy versus generated tokens.
16. Actual experiment coverage.
17. Failure mechanism taxonomy.
18. JobBot capability improvement roadmap.

Use missing-value indicators for unavailable measurements.

Do not generate illustrative curves that resemble measured results without explicit labeling.

## 70. Final research verdicts

For each research question provide:

- Hypothesis.
- Experimental design.
- Actual completed evidence.
- Result.
- Confidence and limitations.
- Alternative explanations.
- Recommended next action.

Use:

SUPPORTED.

NOT_SUPPORTED.

INCONCLUSIVE.

BLOCKED.

NOT_RUN.

Never force a positive research conclusion.

---

# PART XXII — FINAL ACCEPTANCE AND GITHUB DELIVERY

## 71. Independent acceptance gates

Report each gate separately:

- `IJH2_RESEARCH_PLAN_FROZEN`
- `IJH2_UPSTREAM_CAPABILITIES_CHARACTERIZED`
- `IJH2_WINDOWS_LOCAL_MODEL_INTEGRATION_READY`
- `IJH2_EXPERIMENT_ENVIRONMENTS_QUALIFIED`
- `IJH2_SMALL_MODEL_SCREEN_CHARACTERIZED`
- `IJH2_CAUSAL_HARNESS_BENEFIT_CHARACTERIZED`
- `IJH2_EIGHT_COMPONENT_CAUSAL_ATLAS_READY`
- `IJH2_RECURSION_BUDGET_PARETO_READY`
- `IJH2_IMPROVER_CAPABILITY_REQUIREMENTS_CHARACTERIZED`
- `IJH2_EXPERIENCE_TRANSFER_CHARACTERIZED`
- `IJH2_OFFLINE_FACTORY_VALUE_CHARACTERIZED`
- `IJH2_CROSS_OCCUPATION_TRANSFER_CHARACTERIZED`
- `IJH2_MODEL_HARNESS_INTERACTION_CHARACTERIZED`
- `IJH2_EXECUTION_INTEGRITY_GO`
- `IJH2_RESOURCE_AND_STABILITY_PROFILE_READY`
- `IJH2_FACTORY_HANDOFF_READY`

A valid negative finding can satisfy a characterization gate.

A gate requiring independent qualification must not be granted from self-review.

Production qualification remains separate.

## 72. GitHub publication

Use:

https://github.com/AIwork4me/Inclusive-JobBot

Create or resume the dedicated IJ-H2 branch.

Create a tracking Issue and Draft PR.

Link:

- Google Research Harness².
- PR #9.
- PR #11.
- PR #13.
- Existing IJ-FACTORY work, if applicable.

At every meaningful milestone:

1. Persist evidence.
2. Update mission state.
3. Update task ledger and blocker ledger.
4. Run applicable regression tests.
5. Run actual repository publication checks.
6. Verify process exit codes and finding counts.
7. Review staged contents.
8. Commit.
9. Push normally.
10. Verify the exact remote SHA.
11. Update tracking Issue and Draft PR.

Do not allow shell pipelines to mask nonzero failures.

Use bounded network retries.

If GitHub is unavailable, preserve local commits and exact pending-push state.

Do not report remote publication until it is verified.

Do not merge.

Do not force-push.

Do not submit upstream issues or PRs without explicit owner authorization.

## 73. Final morning closeout

At the reporting boundary:

1. Stop starting new experiment blocks.
2. Complete or safely pause the current block.
3. Persist all evidence.
4. Reconcile actual request counts.
5. Verify qualification and revocation.
6. Verify artifact hashes.
7. Replay applicable evidence.
8. Run final regression and publication checks.
9. Generate the comprehensive Chinese report.
10. Generate the concise Chinese executive summary.
11. Generate available charts and Capability Atlas.
12. Publish all permitted evidence.
13. Commit and push.
14. Verify exact remote HEAD.
15. Update Issue and Draft PR.
16. Release the physical GPU lease.

Produce a final status table containing:

- Planned logical slots.
- Applicable slots.
- Authorized slots.
- Completed logical slots.
- Unique physical attempts.
- Solver calls.
- Improver calls.
- Reused evidence.
- Failed requests.
- Quarantined trials.
- Missing results.
- Evaluation coverage.
- Remaining work.

Preserve exact resume commands.

Do not declare the entire campaign complete when only priority panels have completed.

## 74. Final message to the owner

At completion provide:

- Tracking Issue URL.
- Draft PR URL.
- Exact final local SHA.
- Exact verified remote SHA.
- Test and CI status.
- Main Chinese report URL.
- Executive summary URL.
- Evidence manifest URL.
- Completed physical experiment counts.
- Upstream reproduction status.
- Strongest supported discoveries.
- Most important negative findings.
- Remaining blockers.
- Recommended JobBot architecture.
- Top five next engineering investments.
- Exact resume instructions.

Answer these business questions in concise Chinese:

1. Harness²到底有没有能力提升2B JobBot？
2. 提升究竟来自哪里？
3. 哪些组件最值得投入？
4. 是否应该使用较强Improver与2B Solver？
5. 是否能够持续积累岗位Know-how？
6. 是否可以将优化后的Harness冻结为低成本JobBot？
7. Harness²与NanoAgent及LoRA如何分工？
8. 哪些技术值得立即集成到IJ-FACTORY？
9. 哪些结论仍然缺乏充分实验证据？
10. 下一步如何用最少的研发投入获得最大的产品价值？

## 75. Execution directive

Start now.

First reconcile source identities, host ownership and actual GPU availability.

Execute all applicable trusted upstream CPU tests.

Implement the smallest real local-model integration.

Establish actual authorization and evidence integrity.

Prioritize broad causal discovery.

Expand to the registered complete matrices as resources allow.

Do not repeat existing N03 or TC-V3 full benchmark campaigns.

Do not bypass qualification, isolation or GPU ownership.

Do not stop after generating documentation.

Use the entire available campaign budget productively.

Reserve sufficient time to deliver the morning report and verified GitHub evidence.

The final goal is an experimentally justified answer to whether and how Harness² should become a core technology of the future JobBot Factory.

Scientific integrity first.

Actual causal discovery second.

Production JobBot value third.

Minimum Sufficient Intelligence. Maximum Reliable Execution.

Execute now.