# IJ-SLM-1.3 disposition

The isolated Vulkan operator reproduced the historical layer-2 short and warm differences from actual captured inputs. The changes were confined to fully masked K/V rows. Zeroing only masked V removed each difference and restoring those bytes reproduced it. Zeroing only K left the differences unchanged. The pinned CPU operator and the Vulkan scalar-path control ignored those changes. The responsible shader instruction, dispatch specialization or driver mechanism is still open.

| Verdict | Status | Evidence |
|---|---|---|
| Archived numerical atlas | PASS | [1,920 pairs, exact Off failure joins](IJSLM_13_RESIDUAL_NUMERICAL_ATLAS.md) |
| Vulkan internal root cause | INCONCLUSIVE | [Masked K/V cause at operator boundary](IJSLM_13_VULKAN_ATTENTION_ROOT_CAUSE.md) |
| Off residual mechanism | INCONCLUSIVE | [History-dependent Vulkan witness, 96 recovered arrays, first observed layer-2 CONT](IJSLM_13_OFF_MODE_RESIDUAL_ANALYSIS.md) |
| Routing qualification | PASS | [Historical and scalar R1-strict 46/46](IJSLM_ADAPTER_ROUTING_RADEON_VALIDATION.md) |
| Full numerical regression | PASS, R1-strict Off scalar only | [480/480 at frozen 1e-5. Ordinary Off remains FAIL.](IJSLM_13_RUNTIME_REGRESSION.md) |
| Token repeatability | PASS scoped to Off, FAIL for each Auto panel | Both historical Off runtimes and the scalar candidate repeated 480/480 token pairs. Historical Auto repeated 476/480 per runtime. |
| Semantic reliability | BLOCKED | [Frozen SDK panel and qualified dispatch gate](IJSLM_13_NUMERICAL_TO_SEMANTIC_RELIABILITY.md) |
| Pi benefit | INCONCLUSIVE | [No new evaluated episodes](IJSLM_13_PI_ADAPTER_REVALIDATION.md) |
| Representative resource efficiency | NOT_RUN | [Matched resource bands](IJSLM_13_RESOURCE_AND_LATENCY_PROFILE.md) |
| Scoped engineering soak | BLOCKED | [Zero continuous hours](IJSLM_13_SOAK_REPORT.md) |
| Factory Runtime candidate | BLOCKED | [Factory handoff](IJSLM_13_FACTORY_HANDOFF.md) |
| Independent selection | NO_QUALIFIED_CONFIGURATION | Protected roster unopened |
| Commercial deployment | BLOCKED | Independent selection, qualification and owner license review |
| W7900 and DX-M2 physical qualification | NOT_RUN | Separate target admission |

The 720 transfer trajectories, 6,600 sealed TC-V3 trials, 2,400 historical numerical requests, 144 Direct/SDK trajectories, 119 SDK callback bindings, 46 routing controls and 208 historical ShortConv snapshots retain their prior identities. No new protected or core selection trials were recorded.
