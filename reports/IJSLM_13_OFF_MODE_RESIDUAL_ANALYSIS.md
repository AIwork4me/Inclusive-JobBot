# IJ-SLM-1.3 Off-mode residual analysis

Four Vulkan process receipts and one zero-offload CPU reference completed the frozen targeted roster. Each process issued ten diagnostic completions. The four GPU processes also issued 30 telemetry proof completions in total. The physical 8060S process proofs and full native top-32 responses are in the [sealed results](../evidence/IJSLM/13/off-target-results.json). The targeted experiment covers Original and OpenCode.

| Comparison to fresh witness | Original, both Vulkan binaries | OpenCode, both Vulkan binaries | CPU Original |
|---|---:|---:|---:|
| Reuse, each of four | FAIL, 0.03153944 | PASS, 0.000003815 | PASS, 0 |
| Erase followed by same input | FAIL, 0.03153944 | PASS, 0.000003815 | PASS, 0 |
| Erase after the registered preceding input | PASS, 0 | FAIL, 0.01808500 | PASS, 0 |
| Passing control repeat | PASS, 0 | PASS, 0 | PASS, 0 |

Deltas are maximum absolute log-probability differences over top-32 token IDs present in both arrays. The Original drift changed nine rank placements and the OpenCode preceding-input contrast changed two. Top-1 identity and the sampled sequence were stable in these contrasts. The registered 1e-5 gate remains active.

New capture hashes match the historical baseline and all four historical repeats for both weights on both runtimes. That recovers 16 of the 96 historical failed repeat arrays exactly. Their historical maximum deltas are 0.03153944 for Original and 0.01808691 for OpenCode. The historical OpenCode baseline matches the new preceding-input cell, which differs from the new fresh baseline. The subsequent expanded run recovered the remaining 80. The source archive and the new capture run identities are retained separately.

The controls establish a dependency on the preceding workload and show that the tested slot erase is insufficient for the Original witness on Vulkan. Disabling Flash Attention leaves these observations intact. The CPU reference used one process and the Original weight. The internal mechanism, Pi and Hermes controls, OpenCode CPU comparison and independent fresh-process replication remain open. K2 mechanism verdict is **INCONCLUSIVE**.

## Synchronized graph comparison

The separate graph observer run reproduced all ten Original native score hashes exactly. The failing reuse and reset contrasts first differ at the observed layer-2 `attn_out-2` CONT output. After the registered preceding input, the first observed difference moved to layer 12 CONT and the native scores matched exactly. A CONT output establishes a localization boundary. The observer has incomplete upstream operator coverage. OpenCode displayed the same failure pattern but instrumented score arrays differed from uninstrumented scores by up to 6.34e-5 over the witness cells. Its layer-6 CONT observation remains specific to the instrumented run. [Observer result](../evidence/IJSLM/13/off-observer-results.json)

## Complete targeted replay

The expanded roster covered the 12 failing weight/prompt groups, with their preceding archived prompt, four repeats per group and matched passing controls. It ran 160 diagnostic completions and 57 telemetry completions on eight verified Radeon processes. Each binary reproduced all 48 historical failures and matched their repeat score hashes exactly. All eight passing control pairs passed. Only one preceding completion was replayed, which differs from the original full-panel sequence. For two Pi groups the new initial score array differs from the archived baseline. Their historical deltas use the archived initial array and the hash-restored repeat array.

| Weight | Failed pairs per runtime | Range of historical maximum absolute log-probability delta | Pairs with rank or top-32 membership changes |
|---|---:|---:|---:|
| Original | 4 | 0.03153944 | 4 |
| OpenCode | 20 | 0.01808691 to 0.07140589 | 20 |
| Pi | 12 | 0.00002861 to 0.03348398 | 8 |
| Hermes | 12 | 0.00001335 to 0.06686211 | 8 |

Each column agrees across R0 and R1-strict. The generated token sequence and top-1 ID remain unchanged for all historical Off failures. Individual decision margins and same-token score distributions are in the [expanded physical results](../evidence/IJSLM/13/off-expanded-results.json). The substrate for the Off failures remains INCONCLUSIVE.

The scalar process control removed all 48 failed contrasts under R1-strict and passed all 480 pairs in the complete four-weight run. This establishes a repeatability mitigation for the registered runtime. The precise underlying Off graph instruction remains INCONCLUSIVE. [Scalar regression](IJSLM_13_RUNTIME_REGRESSION.md)
