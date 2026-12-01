# W7900 operator replay and runtime re-admission

Physical validation belongs to the W7900 owner. Bind the host, driver, Vulkan device and target lease before launch. Keep capture data in a local private directory. The published evidence contains tensor metadata and hashes. The exact raw spans are regenerated with the pinned weights.

1. Check out llama.cpp `b1b770d90d94cad9e9ea5b993bdbc383a522fb28` in a new target-owned directory. Apply the [ordered source delta and routing instructions](../../../HANDOFF_IJSLM_RUNTIME_CLOSURE.md), then the [attention input diagnostic patch](../../../patches/lfm3-ha-1.1/llama-b12359-capture-attention-inputs.patch) for the observer build. Keep a separate strict runtime with the capture callback inactive.
2. Bind the [model, adapter, tokenizer and template hashes](../../../configs/ij_slm/factory_model_runtime_profiles.json). Use the local Vulkan SDK, compiler and backend names from the target environment. Record their version and full loaded library hashes.
3. Build both the runtime and the replay harness. Use a private install prefix.

```sh
cmake -S "$LLAMA_SOURCE" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_BACKEND_DL=ON -DLLAMA_BUILD_TESTS=ON -DLLAMA_BUILD_NUMBER=12359 -DLLAMA_BUILD_COMMIT=b1b770d90d94cad9e9ea5b993bdbc383a522fb28 -DCMAKE_INSTALL_PREFIX="$PREFIX"
cmake --build "$BUILD" --parallel 8
cmake --install "$BUILD"
cmake -S portability/w7900/ijslm13 -B "$OPERATOR_BUILD" -DCMAKE_PREFIX_PATH="$PREFIX"
cmake --build "$OPERATOR_BUILD"
"$BUILD/bin/test-backend-ops" test -b Vulkan0 -o FLASH_ATTN_EXT
```

4. Verify the loaded device from `llama-server --list-devices`. Launch one loopback server at a time. The baseline arguments bind the model alias `lfm3-ha`, 8,192 context, one slot, all 25 layers offloaded, no RAM cache, zero checkpoints, embedded template and offline mode. Validate actual listening process and GPU counters on the target. Run the short and warm Original witness with `--flash-attn auto`, `--flash-attn off`, then restore Auto. Run `python portability/w7900/ijslm13/capture_server.py --port 19313 --capture OUT.jsonl` against the owner-managed loopback server. Use `IJSLM_SHORTCONV_TENSOR_TRACE` and `IJSLM13_CAPTURE_ATTENTION_INPUTS=1` only in the Observer Auto capture. Implement the target-native process and counter capture for Linux. The committed Windows diagnostic launcher is host-specific.
5. Use `export_layout.py <input-index.jsonl> <row> <layout.txt>` on locally captured graph sources. Run `ijslm13-attention-replay <module-dir> Vulkan0 <layout.txt> <inputs.bin> 3 <output-prefix>` and repeat with CPU. A receipt produced by the Windows capture driver can also generate the four layouts and a masked-row intervention with `prepare_pairs.py <report.json> <inputs.bin> <output-dir>`. Compare output hashes, max absolute deltas and reconstructed parameters under new run IDs. This isolated harness recreates source spans and strides with independent backing allocations. Original pipeline and buffer identities require instrumentation at the target Vulkan dispatch.
6. Replay the [Off failure and passing control roster](../../../evidence/IJSLM/13/off-target-roster.json), then the [46 routing controls](../../../evidence/IJSLM/RUNTIME_CLOSURE/r1-strict-routes.json) on the uninstrumented strict build. Keep R0, strict and Observer identities distinct. Follow the [semantic panel contract](../../../reports/IJSLM_13_NUMERICAL_TO_SEMANTIC_RELIABILITY.md) after independent target approval.

Bind evidence to upstream SHA, ordered patch hashes, compiler/options, process/module hashes, weights and adapter, host and GPU digests, attention/cache/seed/slot policy, roster, request and result hashes, elapsed time, disposition and authority. Keep target CPU and Radeon results distinct. Archive any guard or runtime failure before rerunning.

The replay binary accepts a trailing `non-fused` argument for the separately registered matmul, masked softmax and value-projection reference. Its recorded output is a distinct experimental identity.
