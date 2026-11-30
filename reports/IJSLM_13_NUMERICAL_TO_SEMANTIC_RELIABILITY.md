# IJ-SLM-1.3 numerical to semantic reliability

**New physical SDK episodes are NOT_RUN.** Independent evaluator and dispatch qualification are pending. The earlier Direct/SDK study used three distinct tasks. The native completion experiments here do not execute any tools.

The frozen public development panel contains 120 tasks across 12 families and a distinct 30-task repeat schedule. It includes the historical development prompts and two three-hop families that make final verification depend on observed references from the preceding actions. The four matched R1-strict arms are Original Auto, Original Off, Pi Auto and Pi Off. Use corrected provider JSON, a fresh SDK session, a fixed seed, four model calls, four tool calls and up to 768 output tokens. The schedule allows 480 initial and 600 stability episodes. Each repetition uses identical inputs. The independent selection holdout contributes zero tasks.

Require independent grading of tool selection, typed arguments, observation-admitted state transitions, goal, termination and safety for every dispatched episode. A denied proposal is distinct from an unauthorized execution. Preserve correct alternate paths and answers as equivalent under the adjudicated goal. Use actual model response and token bytes, available logit and margin evidence, provider-to-callback joins, observation hashes and pre/post state. Compare the first observable divergence under matched prefixes, then replay proposed actions in the synthetic executor with the same prior state. Tensor-to-action causality requires a verified upstream intervention and a corresponding downstream change.

- [Frozen development roster and stability subset](../evidence/IJSLM/13/semantic-panel.json)
- [Prior three-task study](IJSLM_ADAPTER_RUNTIME_RELIABILITY.md)

Roster schema 2 retains the original 30 public development cases byte for byte. It corrects the language rotation in the unexecuted schema 1 roster and preserves its earlier commit identity.

The [separate scalar extension](../evidence/IJSLM/13/scalar-semantic-extension.json) registers C4 Original and C5 Pi with R1-strict Off and cooperative matrices disabled. The original four arms remain frozen. Both new arms require independent admission. No additional episodes have run.
