# IJ-SLM-1.3 Vulkan attention mechanism

**Masked K/V padding causality is established at the isolated operator boundary. The exact source-level shader or driver mechanism is INCONCLUSIVE.**

On the pinned Windows Radeon 8060S, the graph observer recovered the original layer-2 FLASH_ATTN_EXT output hashes for the short and warm witnesses. The actual scheduled Q, mask, active K/V values, shapes, strides, view offsets and operator parameters agreed across each pair. K/V differences were confined to three rows per witness. Every compared query masked each of those rows with negative infinity. All observed K/V values were finite.

| Witness | Active K/V rows | Fully masked rows | Changed fully masked rows | Isolated Vulkan max output delta | Zero masked K/V | Restore original |
|---|---:|---:|---|---:|---:|---:|
| Short | 13 | 243 | 13–15 | 0.0000285134 | 0 | 0.0000285134 |
| Warm | 1,357 | 179 | 1,357–1,359 | 0.0000152588 | 0 | 0.0000152588 |

These are F32 operator-output deltas. The 1e-5 historical acceptance applies to native log probabilities and ranked token IDs. The two scales describe different observables.

The standalone graph reproduced both initial and repeat server output fingerprints for both modes using the archived Vulkan library. All three submissions in each fresh isolation process repeated bitwise. Zeroing only the fully masked K/V rows made both outputs equal to the initial output. Restoring the captured bytes restored the original outputs. The CPU fused reference returned identical paired results for all interventions. The reduction to a fresh process and a one-operator graph establishes that prior whole-model work is unnecessary when the original changing K/V bytes are replayed. Those bytes are sufficient under the tested Vulkan operator.

The post-synchronization observer preserved the earlier output differences. It reports logical input spans, graph owners and view metadata. Driver dispatch bindings, exact shader specialization and original Vulkan buffer lifecycle remain separate evidence. The operator replay independently allocates buffers and uses the same backend module. Its output fingerprints connect it to the model witness. The internal-cause gate remains **INCONCLUSIVE** pending source-level intervention and independent regression controls.

- [Physical graph input receipt](../evidence/IJSLM/13/attention-input-results.json)
- [Isolated replay receipt](../evidence/IJSLM/13/operator-replay-results.json)
- [Portable reproducer](../portability/w7900/ijslm13/README.md)

## Cooperative matrix control

The pinned Vulkan device reported KHR cooperative matrix capability. Setting only `GGML_VK_DISABLE_COOPMAT=1` removed both captured-pair differences. A separate performance-logging-only pass preserved the original output hashes and both deltas. The runtime setting selects another shader path according to the upstream tuning code. The experiment identifies the cooperative-matrix path dependency on this host. Exact runtime pipeline specialization and the source instruction still require capture and intervention. [Scalar control](../evidence/IJSLM/13/operator-scalar-results.json) · [Profiler control](../evidence/IJSLM/13/operator-profile-results.json)
