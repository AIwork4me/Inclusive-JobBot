# Maintainer draft for masked K/V sensitivity in Vulkan FLASH_ATTN_EXT

On llama.cpp b12359 at `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`, layer-2 FLASH_ATTN_EXT on Windows Radeon 8060S gfx1151 and driver 32.0.22018.5 changes F32 output when finite K/V data changes solely in three rows that every query masks with negative infinity. The mask and active K/V bytes are unchanged.

The short capture uses Q [128,13,16,1], K/V [128,256,4,1] and mask [256,13,1,1]. The warm capture uses Q [128,333,16,1], K/V [128,1536,4,1] and mask [1536,333,1,1]. K/V is F16. Grouped head ratio is four. The original differing rows are 13 to 15 and 1357 to 1359, respectively.

The isolated [ggml replay harness](../portability/w7900/ijslm13/README.md) recreates the captured input views. Use the [capture observer](../patches/lfm3-ha-1.1/llama-b12359-capture-attention-inputs.patch) and pinned local model assets to obtain the spans. Run fresh processes for initial, repeat, masked rows zeroed and original bytes restored. Reused submissions of each identical span are bitwise stable. The paired Vulkan output deltas are 2.85134e-5 and 1.52588e-5. Zeroing makes each pair equal and restoring the data returns the original outputs. CPU outputs remain equal for each pair.

The regression criterion is bitwise equality between outputs under a change exclusively to finite K/V in fully masked rows. The recorded Vulkan variant fails it. The observer patch and adapter routing patches are independently reviewable. The responsible shader instruction or driver behavior and a corrective source patch are pending.

[Measured evidence](IJSLM_13_VULKAN_ATTENTION_ROOT_CAUSE.md)

Zeroing only masked V removes both differences. Zeroing only masked K leaves both deltas unchanged. A process-local cooperative-matrix disable removes the differences. A profiler-only control restores the original hashes. Separate Vulkan matmul, masked softmax and value projection show no paired difference on the captured operands.
