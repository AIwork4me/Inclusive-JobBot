# IJ-SLM-1.4 Vulkan source investigation (P7, initial source mapping)

Status: analysis only — no GPU dispatch, no binary change, nonblocking track. Upstream source
audited read-only at the pinned commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`
(`.scratch/ij06-llama-p0`, exact upstream commit of the C4 request).

## 1. Source identification

The tested fused cooperative-matrix flash-attention path is
`ggml/src/ggml-vulkan/vulkan-shaders/flash_attn_cm2.comp` (589 lines; companion
`flash_attn_cm1.comp`, shared `flash_attn_base.glsl`). The V side of the fused P·V product:

- V enters through `layout(binding = 2) buffer V` (line 118) and is gathered per element or
  per vector by `faGatherV` / `faGatherVVector` (lines 146, 174) over `decodeBufFA_V` byte
  blocks (lines 47–66) with block-size dispatch `FaBlockBytesV`.
- `main()` builds cooperative-matrix tensor layouts (lines ~283–300):
  - `tensorLayoutQ` uses `gl_CooperativeMatrixClampModeConstantNV`.
  - `tensorLayoutK` and `tensorLayoutV` use a **specialization `Clamp`** mode; V's block size
    `bs_v = USE_SPARSE ? max(FA_GATHER_BS, BLOCK_SIZE_V) : BLOCK_SIZE_V` (line ~296) and
    `tensorLayoutV = setTensorLayoutDimensionNV(tensorLayoutV, KV_iter, HSV)`.
- Stride alignment hints `q_stride &= ~7` (and conditionally `k_stride`, `v_stride`) are
  applied only when `Clamp != gl_CooperativeMatrixClampModeConstantNV` (lines ~305–312) —
  masked/partial tiles therefore take a different stride/clamp regime than the Q path.
- `replacePadding` (line 214) explicitly replaces out-of-range elements, and the sparse mask
  path (`faAddSparseMask`, line 196) writes `NEG` for slots ≥ `split_kv` — the S side is
  explicitly guarded, while the V side relies on the clamp mode of the tensor layout.

## 2. Mapping to the established causal findings

| Established finding | Source mechanism candidate |
|---|---|
| Fully masked V changes affect the fused coopmat path | Masked V rows inside a coopmat tile are read through `tensorLayoutV` with clamp mode `Clamp` and gather byte offsets `uint(r - blockCoords[0]) * v_stride * FaBlockBytesV`; what a masked lane actually reads is clamp-mode- and driver-defined. |
| V-only zeroing removes the observed difference | Zeroing masked V bytes makes every clamp-mode outcome (edge-clamp, constant, undefined read) numerically identical, so the pairing difference disappears. |
| K-only zeroing does not remove it | `tensorLayoutK` participates only in S (QK^T), whose masked positions are overwritten by `faAddSparseMask`/`replacePadding` before exp — the S guard absorbs masked-K bytes. |
| Disabling cooperative matrix removes the difference | Non-coopmat fallback reads V through ordinary loads with explicit bounds checks. |

The consistent hypothesis: **the fused coopmat V read at partial tiles is not fully clamped
to initialized memory in the tested `Clamp` specialization, so masked-lane V bytes (driver/
memory-dependent) enter P·V**. This is a shader-level root-cause candidate consistent with
all six established findings; it is not yet demonstrated.

## 3. Registered perturbation matrix (CPU-prepared, GPU execution requires authorized diagnostic scope)

1. Reproduce the operator with the portable isolated reproducer (established baseline).
2. Vary: `Clamp` specialization (ConstantNV vs Clamp vs edge), `bs_v` (1 vs `FA_GATHER_BS`
   vs `BLOCK_SIZE_V`), `KV_iter` mod tile size (full vs partial final tile), V byte pattern
   in masked region (zeros, NaNs, alternating, captured bytes), view offsets/strides.
3. Required per variant: original reproduction, minimal source intervention (explicit
   `replacePadding`-style clamp on the V layout or zero-fill of the final V tile),
   original-path restoration control, independent CPU reference, Vulkan backend regressions,
   performance comparison.
4. Keep the ordinary-Off residual mechanism separate until the same cause is demonstrated.

Any changed binary requires its own admission and never enters the qualified semantic
campaign silently. Upstream submission remains blocked pending owner authorization; the
existing maintainer draft gets this mapping at the next milestone.

## 4. Verification limits

Source mapping only: the clamp-mode hypothesis is consistent with, but not yet demonstrated
against, the retained perturbation evidence. No GPU work was performed in this step.
