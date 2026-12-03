# FIN012 P0.01.F — llama.cpp b9892 HIP source build (HIP_SOURCE_BUILD_CANDIDATE)
# Official recipe: docs/build.md "Using CMake for Windows" (gfx1100), with the
# HIP toolchain taken from the rocm102 wheels (_rocm_sdk_core: hipcc 7.17.26434
# + AMD clang 24.0.0git, target x86_64-pc-windows-msvc) instead of a system
# HIP SDK. MUST run from a shell that first ran vcvars64 (MSVC host linker).
#
# Output goes to a SEPARATE candidate dir; the verified prebuilt
# (HIP_PREBUILT_REFERENCE) is never overwritten.
param(
    [string]$Source = "<repo>\.runtime\upstream\llamacpp-b9892-src",
    [string]$BuildDir = "<repo>\.runtime\upstream\llamacpp-b9892-win-hip-srcbuild",
    [int]$Jobs = 8
)
# NOTE: native tools (cmake/ninja/clang) write progress to stderr; with
# ErrorActionPreference=Stop PS5.1 turns the first stderr line into a
# terminating error. Rely on explicit $LASTEXITCODE checks instead.
$ErrorActionPreference = 'Continue'

$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
$Source = $Source -replace '<repo>', $repo
$BuildDir = $BuildDir -replace '<repo>', $repo
$core = Join-Path $repo '.runtime\rocm102\venv\Lib\site-packages\_rocm_sdk_core'

if (-not (Get-Command cl -ErrorAction SilentlyContinue)) {
    Write-Error 'cl.exe not on PATH - run vcvars64 first (missions/FIN012/host_remediation/vsdev.ps1)'
}
foreach ($f in @("$core\bin\hipcc.bat", "$core\lib\llvm\bin\clang.exe",
                 "$core\lib\llvm\amdgcn\bitcode\oclc_abi_version_400.bc")) {
    if (-not (Test-Path $f)) { Write-Error "missing toolchain piece: $f" }
}

$env:HIP_PATH = $core
$env:PATH = "$core\bin;$core\lib\llvm\bin;$env:PATH"
$env:HIP_DEVICE_LIB_PATH = "$core\lib\llvm\amdgcn\bitcode"

Write-Host "=== configure (Ninja, gfx1100, GGML_HIP) ==="
& cmake -S $Source -B $BuildDir -G Ninja `
    -DGPU_TARGETS=gfx1100 -DGGML_HIP=ON `
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ `
    -DCMAKE_BUILD_TYPE=Release 2>&1 | Tee-Object "$BuildDir\configure.log"
if ($LASTEXITCODE -ne 0) { Write-Error "configure failed ($LASTEXITCODE)"; exit 1 }

Write-Host "=== build (-j $Jobs) ==="
& cmake --build $BuildDir -- -j $Jobs 2>&1 |
    Tee-Object "$BuildDir\build.log" | Select-Object -Last 5
if ($LASTEXITCODE -ne 0) { Write-Error "build failed ($LASTEXITCODE)"; exit 1 }

Write-Host "=== candidate identity ==="
$exe = Join-Path $BuildDir 'bin\llama-server.exe'
if (Test-Path $exe) {
    $h = (Get-FileHash $exe -Algorithm SHA256).Hash.ToLower()
    "llama-server.exe sha256 = $h" | Tee-Object "$BuildDir\CANDIDATE_IDENTITY.txt"
    Write-Host 'HIP_SOURCE_BUILD_CANDIDATE ready (numerical/functional/perf/quality'
    Write-Host 'qualification REQUIRED before it can replace the prebuilt reference)'
} else { Write-Error 'llama-server.exe not produced'; exit 1 }
