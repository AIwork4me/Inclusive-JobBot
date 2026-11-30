# IJEVAL — IJ-NANO-1.4A Priority Qualification Release

## 0. Identity

Repository: https://github.com/AIwork4me/Inclusive-JobBot

Owner lane: IJEVAL.

Issue #12, Draft PR #13.

Last observed EAE HEAD:

`b4e26cb6d23bcc0eea4323c94d40fd85f8288792`

Latest IJ-NANO HEAD:

`15ec430964c4ccdd2446b8ecfe5b9a13684baa80`

Consume:

`docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md`

`docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md`

`docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md`

`reports/IJNANO_14A_FAILURE_MECHANISM_ATLAS.md`

The IJ-NANO lane has completed AUTH-0 preparation and is waiting for R-0 physical diagnostic authorization.

Do not restart EAE infrastructure development.

The immediate objective is to release trustworthy, progressively consumable physical experiment scopes.

## 1. Release R-0 first

Prioritize the existing R-0 AUTH-1 diagnostic request.

Use the actual pinned runtime, capture extension and applicable diagnostic roster.

Do not require completed physical policy-verification results before issuing authorization to perform that verification.

Separate:

- Authorization to execute diagnostic probes.
- Acceptance of actual observed runtime behavior.
- Formal benchmark qualification.

R-0 permits diagnostic execution only.

Verify per model:

- Default thinking behavior.
- Actual thinking suppression.
- Reasoning-budget enforcement at 64/128/256/512 tokens.
- Interaction with total generation budget.
- Final-answer transition.
- Actual Chat Template behavior.
- Reasoning-channel extraction.
- Missing versus empty reasoning content.
- Actual finish_reason accounting.
- Complete wire evidence.

An empty reasoning_content field is not sufficient proof that no reasoning tokens were generated.

Inspect actual rendered prompts, generated-token evidence and applicable runtime instrumentation.

Distinguish hard enforcement, soft enforcement and unsupported behavior.

Do not grant formal policy qualification from command-line help text.

## 2. Correct semantic versus structural interpretation

Audit the actual pinned Batch C reference Oracle.

At revision `a50c3c5`, parse_class != OK may produce ResponseVerdict.INCORRECT without a semantic comparison.

Therefore, the current 690 reference-INCORRECT results cannot by themselves establish that all 690 outputs contained semantically incorrect answers.

Preserve historical formal verdicts.

Implement a separate diagnostic semantic interpretation contract that distinguishes:

- Fully semantically correct, structurally invalid.
- Partially semantically correct.
- Semantically incorrect.
- Semantic truth not evaluable.

The diagnostic interpreter must not repair or supplement the model's answer using hidden expectations.

Use independently specified interpretation rules.

Require positive, negative, ambiguous and adversarial witnesses.

Do not make these diagnostic results automatically eligible for formal benchmark publication.

## 3. Investigate C22 construction metadata

Inspect:

- production/parser_c.py
- production/evaluator_c.py
- reference/interpreter_c.py
- reference/oracle_c.py

At the exact Batch C pin.

The declared response contract contains is_error and code.

construction.wrapper is builder metadata.

Reproduce or refute the report's claim that omission of construction.wrapper caused semantic failure.

Never require internal construction metadata as a model-facing answer field unless the public task contract independently justifies it.

Publish the correct field-level semantic contract.

If an actual evaluator defect is established, preserve evidence and execute the existing repair, requalification and replay lifecycle.

Do not assume historical corruption without reproduction.

## 4. Progressive formal releases

Continue the already requested scopes in the following priority order:

R-0 → R-1 → R-2 → R-3.

Prepare independent CPU qualification work for all four concurrently where practical.

R-1:

1,080 reasoning-policy slots.

R-2:

540 generation-budget slots.

R-3:

720 output-protocol slots.

Add qualification support for the proposed Contract Clarity × Reasoning Policy factorial panel, after consuming its actual preregistered roster from IJ-NANO.

Require format-only declarations without answer leakage.

Do not combine prompt clarification and constrained decoding into an uninterpretable single intervention.

Keep these experimental identities separate from the sealed 48H baseline.

## 5. Continue subsequent qualification

After the priority scopes, proceed through:

- R-5 adaptive budget policy.
- R-4 larger-model references.
- R-6 learnability.
- R-7 NanoAgent mechanisms.

Reuse the shared EAE infrastructure.

Do not wait for all eight scopes to finish before publishing the first valid release.

Keep Factory business-Oracle development as a separately tracked work package.

Do not delay R-0 for procurement qualification.

## 6. Delivery

Publish actual trusted release evidence with:

- Exact source revision.
- Compatibility version.
- Certificate identity.
- Roster digest.
- Model identities.
- Protocol identities.
- Dispatch limits.
- Authorization level.
- Revocation verification.
- Reproduction procedure.

Update Issue #12 and Draft PR #13.

Notify IJ-NANO through Issue #10.

Use pubgate, commit, push and verify remote HEAD.

Do not acquire the physical GPU lease.

Do not modify the IJ-NANO active worktree.

Do not self-authorize unsupported scopes.

The first priority deliverable is the actual consumable R-0 release.

Continue immediately into R-1/R-2/R-3 qualification without unnecessary interruptions.

Execute now.
