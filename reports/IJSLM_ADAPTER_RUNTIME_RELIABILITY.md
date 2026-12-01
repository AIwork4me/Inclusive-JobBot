# IJ-SLM-1.2 adapter runtime reliability

The same three public TC-V3 development tasks ran on all four weights and both runtime binaries at both attention settings. Each configuration ran Direct, corrected SDK JSON and corrected SDK streaming, with matched seed and 768-token provider budget. That yields 144 trajectories, 311 provider requests and 119 successful SDK callback bindings. The early 65,535-token SDK condition remains a permanent unmatched-budget control. The original 8,489 callback and 6,600 sealed compatibility counts remain archived under their own identities.

| Profile | Weight | Direct correctness | SDK JSON correctness | SDK SSE correctness | Provider requests | Bound SDK callbacks |
|---|---|---:|---:|---:|---:|---:|
| R0 auto | Original | 3/3 | 2/3 | 2/3 | 20 | 8 |
| R0 auto | OpenCode | 3/3 | 3/3 | 1/3 | 20 | 8 |
| R0 auto | Pi | 3/3 | 3/3 | 2/3 | 19 | 7 |
| R0 auto | Hermes | 3/3 | 2/3 | 2/3 | 20 | 8 |
| R0 off | Original | 3/3 | 3/3 | 3/3 | 18 | 6 |
| R0 off | OpenCode | 3/3 | 2/3 | 2/3 | 20 | 8 |
| R0 off | Pi | 3/3 | 3/3 | 2/3 | 19 | 7 |
| R0 off | Hermes | 3/3 | 2/3 | 2/3 | 20 | 8 |
| R1-strict auto | Original | 3/3 | 2/3 | 1/3 | 21 | 9 |
| R1-strict auto | OpenCode | 3/3 | 3/3 | 2/3 | 19 | 7 |
| R1-strict auto | Pi | 3/3 | 3/3 | 3/3 | 18 | 6 |
| R1-strict auto | Hermes | 3/3 | 2/3 | 2/3 | 20 | 8 |
| R1-strict off | Original | 3/3 | 3/3 | 3/3 | 18 | 6 |
| R1-strict off | OpenCode | 3/3 | 1/3 | 2/3 | 21 | 9 |
| R1-strict off | Pi | 3/3 | 3/3 | 3/3 | 18 | 6 |
| R1-strict off | Hermes | 3/3 | 2/3 | 2/3 | 20 | 8 |

Correctness is the original scoped execution-process metric, including typed action binding, observation provenance and termination where applicable. The pilot preserves bounded Direct and corrected SDK results. Under R1-strict off, Pi passed 3/3 in SDK JSON and 3/3 in SDK SSE. Original passed 3/3 and 3/3, respectively. These three paired tasks cannot establish that Pi's historical gain survives the configuration change. On R1-strict, changing attention changed 5 of 36 ordered action digests and 3 of 36 terminal answer digests. The diagnostic does not isolate a direct tensor-to-business causal link.

Existing host controls address duplicate and unknown tool identity and scope binding. The new physical pilot preserves the trace linkage for the exercised paths. Explicit callback cancellation, multi-slot task interleaving and a larger independently admitted task roster remain open. The observed trajectories support bounded reliability characterization. Formal role selection and unsafe external actions require independent authority.

[SDK trace assessment](../evidence/IJSLM/RUNTIME_CLOSURE/summary.json) · [Matched effective budgets](../evidence/IJSLM/RUNTIME_CLOSURE/sdk-effective-budgets.json) · [Historical compatibility](LFM3_HA_6600_TC_CAPABILITY_REPORT.md)
