# IJ-SLM-1.2 matched runtime regression

The frozen panel used 30 distinct prompts from ten public development families, four weights, five completions per prompt and four runtime/attention profiles. All 2,400 short completions were real Vulkan execution. Each block compares four repeated requests with the initial same-process request at the frozen top-32 rank and absolute log-probability tolerance of 1e-5. A slot erase separated prompt groups. The completion workload requested four tokens. Latencies are native combined prompt and decode timings for repeat requests. Memory is peak observed process GPU commitment, in MiB. Counts describe paired development observations.

| Profile | Weight | Numerical pairs | Token pairs | p50 ms | p95 ms | p99 ms | Median decode tok/s | Peak GPU MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R0 auto | Original | 0/120 | 120/120 | 61.75 | 67.42 | 70.58 | 86.6 | 2315 |
| R0 auto | OpenCode | 0/120 | 120/120 | 73.10 | 78.99 | 81.63 | 76.9 | 2400 |
| R0 auto | Pi | 0/120 | 116/120 | 73.30 | 78.81 | 81.87 | 76.5 | 2400 |
| R0 auto | Hermes | 0/120 | 120/120 | 72.86 | 78.11 | 82.13 | 76.8 | 2400 |
| R0 off | Original | 116/120 | 120/120 | 62.44 | 68.11 | 70.91 | 86.8 | 2572 |
| R0 off | OpenCode | 100/120 | 120/120 | 73.57 | 79.56 | 83.86 | 77.3 | 2642 |
| R0 off | Pi | 108/120 | 120/120 | 74.16 | 81.62 | 84.15 | 76.3 | 2642 |
| R0 off | Hermes | 108/120 | 120/120 | 73.45 | 80.67 | 86.81 | 76.7 | 2642 |
| R1-strict auto | Original | 0/120 | 120/120 | 61.81 | 66.68 | 68.22 | 86.9 | 2315 |
| R1-strict auto | OpenCode | 0/120 | 120/120 | 73.48 | 78.53 | 80.25 | 76.3 | 2400 |
| R1-strict auto | Pi | 0/120 | 116/120 | 72.72 | 79.17 | 82.45 | 77.1 | 2400 |
| R1-strict auto | Hermes | 0/120 | 120/120 | 72.90 | 80.08 | 83.68 | 76.6 | 2400 |
| R1-strict off | Original | 116/120 | 120/120 | 62.44 | 68.36 | 71.17 | 87.0 | 2572 |
| R1-strict off | OpenCode | 100/120 | 120/120 | 73.31 | 80.56 | 82.23 | 76.7 | 2642 |
| R1-strict off | Pi | 108/120 | 120/120 | 73.33 | 79.11 | 83.33 | 76.8 | 2642 |
| R1-strict off | Hermes | 108/120 | 120/120 | 73.77 | 80.23 | 82.89 | 77.0 | 2642 |

The routing-only change preserves the attention-policy split. Flash Attention off mitigates the original recurrent witness and substantially improves the matched numerical panel. Remaining pair failures prevent an unconditional numerical-repeatability acceptance. Exact token repeatability and scoped consumer outcomes have their own denominators. A source repair for the internal Vulkan attention mechanism and independent EAE qualification remain open. **IJSLM_RUNTIME_REPAIR_REGRESSION_GO is FAIL** at the frozen broad numerical threshold.

[Matched statistics](../evidence/IJSLM/RUNTIME_CLOSURE/summary.json) · [R0 auto](../evidence/IJSLM/RUNTIME_CLOSURE/r0-repeat-panel.json) · [R0 off](../evidence/IJSLM/RUNTIME_CLOSURE/r0-off-repeat-panel.json) · [R1-strict auto](../evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-repeat-panel.json) · [R1-strict off](../evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-off-repeat-panel.json)
