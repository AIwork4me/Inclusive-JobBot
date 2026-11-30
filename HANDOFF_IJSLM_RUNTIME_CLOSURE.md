# IJ-SLM-1.2 handoff

Resume Draft PR #9 in the existing research worktree. Use the approved asset root and its pinned Python environment. Run from the worktree with PYTHONPATH set to `src;.`. The baseline and candidate have distinct binary manifests. Use a fresh private output directory per attempt.

```powershell
python scripts/tools/verify_lfm3_ha11_manifest.py
python -m benchmarks.slm10.runtime_closure routing --assets ASSET_ROOT --output PRIVATE_R0
python -m benchmarks.slm10.runtime_closure routing --assets ASSET_ROOT --output PRIVATE_R1 --r1-engine R1_ENGINE --r1-manifest evidence/IJSLM/RUNTIME_CLOSURE/r1-manifest.json
python -m benchmarks.slm10.runtime_closure shortconv --assets ASSET_ROOT --output PRIVATE_SHORTCONV
python -m benchmarks.slm10.runtime_closure positive --assets ASSET_ROOT --output PRIVATE_POSITIVE
```

[Mission order](docs/IJSLM_RUNTIME_CLOSURE_MISSION_ORDER.md) · [Gates](MISSION_STATE_IJSLM_RUNTIME_CLOSURE.json) · [Blockers](BLOCKERS_IJSLM_RUNTIME_CLOSURE.md)

## Isolated source rebuild

The source archive pins llama.cpp at `b1b770d90d94cad9e9ea5b993bdbc383a522fb28` and carries the existing observer source delta. The original Vulkan backend module comes from the pinned R0 directory. Run the following commands from the research worktree with a checkout of the pinned upstream source, a VS x64 developer environment and the existing CMake/Ninja installation.

~~~powershell
$assets = (Resolve-Path '../..').Path
$baselineSource = Join-Path $assets '.scratch/ij07-llama-trace'
$source = Join-Path $assets '.scratch/ijslm-12-rebuild-source'
$build = Join-Path $assets '.scratch/ijslm-12-rebuild-build'
$engine = Join-Path $assets '.scratch/ijslm-12-rebuilt-strict-engine'
$evidence = 'evidence/IJSLM/RUNTIME_CLOSURE'
git -C $baselineSource worktree add --detach $source b1b770d90d94cad9e9ea5b993bdbc383a522fb28
git -C $source apply (Resolve-Path "$evidence/baseline-observer-source.diff").Path
git -C $source apply (Resolve-Path 'patches/lfm3-ha-1.1/llama-b12359-reject-unknown-lora-id.patch').Path
git -C $source apply (Resolve-Path 'patches/lfm3-ha-1.1/llama-b12359-validate-lora-request.patch').Path
$options = Get-Content (Join-Path $assets '.scratch/ij07-llama-trace-build/CMakeCache.txt') | ForEach-Object {
    if ($_ -match '^((?:LLAMA|GGML)_[A-Z0-9_]+):(?:BOOL|UNINITIALIZED)=(.+)$') {
        '-D'+$Matches[1]+'='+$Matches[2]
    }
}
cmake -S $source -B $build -G Ninja -DCMAKE_BUILD_TYPE=Release @options
cmake --build $build --target llama-server --parallel 8
New-Item -ItemType Directory $engine
Get-ChildItem (Join-Path $assets '.tools/ijslm-native-observer-vulkan-v2') -File |
    Where-Object Extension -In '.dll','.exe' | Copy-Item -Destination $engine
Copy-Item (Join-Path $build 'bin/llama-server-impl.dll') $engine
& (Join-Path $engine 'llama-server.exe') --list-devices
Get-ChildItem $engine -File | Get-FileHash -Algorithm SHA256
~~~

Use a new manifest and admission if a rebuild yields a different DLL digest. The measured candidate was linked with MSVC 19.52 and Ninja in x64 Release. For observer builds, apply the ShortConv observer patch and then the attention observer extension before the build. Record both source digests and observe the opt-in synchronization caveat.

## Revalidation

Use the [integration contract](docs/IJSLM_FACTORY_MODEL_RUNTIME_CONTRACT.md) for the commands for fixed weights, strict routing, matched repeats and guarded consumer trials. For ShortConv, repeat the same capture mode with the attention observer manifest and engine in the sequence auto, off, auto. Use a new output folder for each launch. The CPU reference is the separate `cpu-shortconv` mode. Keep physical and CPU results under their own run IDs.
