# IJ-NANO-14A Terminology Clarification v1

Versioned clarification of scientific terminology used in IJ-NANO-48H
deliverables, published per order §3. Historical trial records are not
changed; only the reading of conclusions is clarified. Superseded
quantitative claims remain governed by the 1.2R withdrawals (see
`MISSION_STATE_IJNANO_N03_PROGRESSIVE.json` history).

## C-1. "Zero transport failures" ≠ "zero model-task failures"

The 48H campaign recorded 3,840 physical attempts = 3,840 recorded
trials with zero transport failures, zero retries and zero quarantine.
This statement concerns the transport/runtime layer only. 2,301 of the
3,840 trials were NOT semantically correct first-pass outcomes (1,300
EMPTY_OUTPUT, 747 INVALID_OUTPUT, 254 INCORRECT at frozen protocol).
Zero transport failures establishes execution integrity, not capability.

## C-2. Budget exhaustion: what it establishes and what it does not

Every EMPTY_OUTPUT trial terminated with `finish_reason=length` at the
frozen 1,024-token generation budget. Budget exhaustion therefore
establishes the immediate cause of the empty final output. It does NOT
establish that the model could not eventually produce a correct answer
with a larger budget, and it does NOT establish latent semantic
correctness of any answer that was never emitted. Recoverability is
measurable only by a budget-ladder experiment (14A P4), not by
assertion.

## C-3. Standalone cognitive adapter transfer ≠ HF native-harness reproduction

E2 measured whether published harness-adapter (LoRA) weights change
bare cognitive-task outcomes under local Q8_0 + F16-LoRA chat inference
with the frozen renderer. Classification LOCAL_REPRODUCTION means the
mechanics reproduced locally; it is NOT a reproduction of the original
Hugging Face native-harness evaluation pipelines, and it does not
contradict results obtained under those harnesses. Claims about the
original harnesses require experiment E3 (blocked, see
`BLOCKERS_IJNANO_48H.md`).

## C-4. The 48H campaign is not a 48-hour uninterrupted single-configuration GPU soak

The campaign clock ran 2026-11-28T04:34Z → 2026-11-30T04:34Z and was
never restarted, but physical execution proceeded in authorization-gated
blocks with safe pauses; the GPU was idle-by-design from H+9.9 to H+44
while no authorized work remained. Stability and resource profiles in
`reports/IJNANO_48H_STABILITY_AND_RESOURCE_PROFILE.md` describe the
executed blocks, not one continuous 48-hour saturated soak. Soak-style
endurance claims are out of scope for that evidence.

## C-5. Leg vocabulary (carried clarification for 14A reading)

`classification` follows the production leg (qualified parser +
evaluator). The `reference` leg is an independent interpreter + oracle
used for assurance, not a third verdict class. Where the legs disagree
(observed exactly on the 747 production-INVALID trials, where the
reference leg extracted a complete answer), the disagreement is itself
evidence requiring mechanism attribution — it is not silently resolved
in either direction, and never reported as two trials.
