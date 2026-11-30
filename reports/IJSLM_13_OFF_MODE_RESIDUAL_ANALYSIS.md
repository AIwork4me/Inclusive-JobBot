# IJ-SLM-1.3 Off-mode residual analysis

Four Vulkan process receipts and one zero-offload CPU reference completed the frozen targeted roster. Each process issued ten diagnostic completions. The four GPU processes also issued 30 telemetry proof completions in total. The physical 8060S process proofs and full native top-32 responses are in the [sealed results](../evidence/IJSLM/13/off-target-results.json). The targeted experiment covers Original and OpenCode.

| Comparison to fresh witness | Original, both Vulkan binaries | OpenCode, both Vulkan binaries | CPU Original |
|---|---:|---:|---:|
| Reuse, each of four | FAIL, 0.03153944 | PASS, 0.000003815 | PASS, 0 |
| Erase followed by same input | FAIL, 0.03153944 | PASS, 0.000003815 | PASS, 0 |
| Erase after the registered preceding input | PASS, 0 | FAIL, 0.01808500 | PASS, 0 |
| Passing control repeat | PASS, 0 | PASS, 0 | PASS, 0 |

Deltas are maximum absolute log-probability differences over top-32 token IDs present in both arrays. The Original drift changed nine rank placements and the OpenCode preceding-input contrast changed two. Top-1 identity and the sampled sequence were stable in these contrasts. The registered 1e-5 gate remains active.

New capture hashes match the historical baseline and all four historical repeats for both weights on both runtimes. That recovers 16 of the 96 historical failed repeat arrays exactly. Their historical maximum deltas are 0.03153944 for Original and 0.01808691 for OpenCode. The historical OpenCode baseline matches the new preceding-input cell, which differs from the new fresh baseline. The remaining 80 historical failed repeat arrays are unobserved.

The controls establish a dependency on the preceding workload and show that the tested slot erase is insufficient for the Original witness on Vulkan. Disabling Flash Attention leaves these observations intact. The CPU reference used one process and the Original weight. The internal mechanism, Pi and Hermes controls, OpenCode CPU comparison and independent fresh-process replication remain open. K2 mechanism verdict is **INCONCLUSIVE**.

## Synchronized graph comparison

The separate graph observer run reproduced all ten Original native score hashes exactly. The failing reuse and reset contrasts first differ at the observed layer-2 `attn_out-2` CONT output. After the registered preceding input, the first observed difference moved to layer 12 CONT and the native scores matched exactly. A CONT output establishes a localization boundary. The observer has incomplete upstream operator coverage. OpenCode displayed the same failure pattern but instrumented score arrays differed from uninstrumented scores by up to 6.34e-5 over the witness cells. Its layer-6 CONT observation remains specific to the instrumented run. [Observer result](../evidence/IJSLM/13/off-observer-results.json)
