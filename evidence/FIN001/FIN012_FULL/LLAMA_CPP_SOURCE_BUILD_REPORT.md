# LLAMA_CPP_SOURCE_BUILD_REPORT — FIN01.2 A08 (2026-12-03)

## Outcome

**Native Windows HIP source build SUCCEEDED and passed the A/B
qualification against the official prebuilt.** The v1.2-era blocker
("wheel layout is runtime-only: no hipblas/rocblas headers/imports/cmake")
is resolved by the official `rocm[devel]` wheel (A07): ggml-hip's
`find_package(hip/hipblas/rocblas)` resolves through the devel wheel's
`lib/cmake` configs, and upstream b9892 already links the TheRock-exported
targets (`hip::host`, `hip::device`, `roc::hipblas`, `roc::rocblas`).

## Toolchain

| Piece | Identity |
|---|---|
| Source | llama.cpp b9892 / ee445f93d8a0a5033a46d1960e901ef5caec9a41 |
| SDK | rocm[libraries,devel,device-gfx1100]==10.2.0 (whl-next; A07-qualified) |
| hipcc | HIP 7.17.26434-2a0e6e6771 |
| clang | AMD clang 24.0.0git (llvm-project bdc35841), x86_64-pc-windows-msvc |
| Host linker | MSVC 19.44.35230 (vcvars64), Ninja, CMake 3.31.6 |
| Configure | `-G Ninja -DGPU_TARGETS=gfx1100 -DGGML_HIP=ON -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_PREFIX_PATH=<devel>` (docs/build.md Windows recipe) |
| Build | 631/631 targets; 139 "compiling for gfx1100" lines in build.log |

Candidate: `llama-server.exe` sha256
`38582d16d3ed80f14a90eaf69960ce814a5c7b27407c5362830a4d9e8985e705`
(separate dir; prebuilt never touched).

## A/B qualification (A08_SRCBUILD_AB.json — ALL GATES PASS)

- Model: MinerU2.5-Pro-2605-1.2B Q8_0 GGUF + Q8_0 mmproj (MODEL_LOCK pins).
- Boot args: frozen M03 recipe (`-c 8192 -np 1 -ngl all -fa on
  --image-min-tokens 1024 --image-max-tokens 1600 --special`) + `--verbose`.
- G1 boot+device: both engines ROCm0 AMD Radeon RX 7900 XTX. PASS
- G2 output equality: **exact string match** on the fixed synthetic
  statement page (temperature 0). PASS
- G3 determinism: repeat request identical within each engine. PASS
- G4 residency: 25/25 layers offloaded, KV caches dev=ROCm0,
  CLIP using ROCm0 — both engines. PASS
- G5 recordings: server timings + buffer sizes captured. PASS

Residency symmetry (identical to prebuilt, validating A09 carry-over):
mmproj weights 943.60 MiB on ROCm0, CPU compute buffer 19.11 MiB
(= upstream input staging per HIP_RESIDENCY_ADJUDICATION), ROCm0 compute
267.08 MiB.

Throughput (single sample, not a perf claim): prefill 1254 vs 1074 tok/s
(prebuilt vs candidate), decode 366.0 vs 374.8 tok/s.

Both engines hit `finish_reason: length` at the 512-token probe cap on the
statement page — consistent with the A12 F1 hypothesis (contract-less
sampling); the causal experiment matrix is A12.2.

## Operational notes

- The candidate's `ggml-hip.dll` imports `hipblas.dll` from the devel SDK
  tree at runtime (prebuilt bundles its own `libhipblas.dll`) — the
  candidate's launch PATH includes `_rocm_sdk_devel\bin`. Recorded in the
  A/B script; no DLL mixing (SDK-internal consistency, amdhip64_7.dll from
  the driver like the prebuilt).
- Full multimodal parse + structured-document quality + OmniDocBench-scale
  performance comparison remain under the A12/A13 flow; the prebuilt stays
  the production engine until the Generation Contract is settled and the
  candidate passes the functional requalification.
