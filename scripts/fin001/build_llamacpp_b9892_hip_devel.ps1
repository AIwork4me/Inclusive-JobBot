# FIN012 A08 — llama.cpp b9892 HIP source build against the ROCm 10.2
# DEVELOPMENT wheel SDK (rocm[devel] from stable.repo.amd.com whl-next).
#
# Supersedes build_llamacpp_b9892_hip.ps1 (runtime-wheel attempt): the devel
# wheel provides lib/cmake/{hip,hipblas,rocblas} with the TheRock-exported
# targets (hip::host/hip::device, roc::hipblas, roc::rocblas) that ggml-hip
# b9892 links against, plus hipcc/clang/bitcode. Official docs/build.md
# Windows recipe: Ninja, gfx1100, GGML_HIP=ON, clang/clang++ from HIP_PATH\bin.
#
# MUST run from a shell that first ran vcvars64 (MSVC host linker; hipcc
# targets x86_64-pc-windows-msvc).
# Output goes to a SEPARATE candidate dir; the verified prebuilt
# (HIP_PREBUILT_REFERENCE) is never overwritten.
param(
    [string]$DevelSdk = "",   # defaults to the rocm102-devel venv _rocm_sdk_devel
    [string]$Source   = "",
    [string]$BuildDir = "",
    [int]$Jobs = 8
)
$ErrorActionPreference = 'Continue'

$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
$devel = $DevelSdk
if (-not $devel) {
    $devel = Join-Path $repo '.runtime\rocm102-devel\venv\Lib\site-packages\_rocm_sdk_devel'
}
$Source   = ($Source   -replace '<repo>', $repo); if (-not $Source)   { $Source   = Join-Path $repo '.runtime\upstream\llamacpp-b9892-src' }
$BuildDir = ($BuildDir -replace '<repo>', $repo); if (-not $BuildDir) { $BuildDir = Join-Path $repo '.runtime\upstream\llamacpp-b9892-win-hip-srcbuild-devel' }

if (-not (Get-Command cl -ErrorAction SilentlyContinue)) {
    Write-Error 'cl.exe not on PATH - run vcvars64 first (missions/FIN012/host_remediation/vsdev.ps1)'
    exit 1
}
foreach ($f in @("$devel\bin\hipcc.exe", "$devel\lib\llvm\bin\clang.exe",
                 "$devel\lib\llvm\bin\clang++.exe",
                 "$devel\lib\cmake\hip\hip-config.cmake",
                 "$devel\lib\cmake\hipblas\hipblas-config.cmake",
                 "$devel\lib\cmake\rocblas\rocblas-config.cmake",
                 "$devel\lib\llvm\amdgcn\bitcode\oclc_abi_version_400.bc",
                 "$devel\lib\hipblas.lib", "$devel\lib\rocblas.lib")) {
    if (-not (Test-Path $f)) { Write-Error "missing devel SDK piece: $f"; exit 1 }
}

# HIP_PATH drives both ggml-hip's CMAKE_PREFIX_PATH append ($ENV{ROCM_PATH})
# and the SDK clang's baked-in toolchain discovery.
$env:HIP_PATH = $devel
$env:ROCM_PATH = $devel
$env:PATH = "$devel\bin;$devel\lib\llvm\bin;$env:PATH"
$env:HIP_DEVICE_LIB_PATH = "$devel\lib\llvm\amdgcn\bitcode"

New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null

Write-Host "=== configure (Ninja, gfx1100, GGML_HIP, devel SDK) ==="
& cmake -S $Source -B $BuildDir -G Ninja `
    -DGPU_TARGETS=gfx1100 -DGGML_HIP=ON `
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ `
    -DCMAKE_PREFIX_PATH="$devel" `
    -DCMAKE_BUILD_TYPE=Release 2>&1 |
    Tee-Object "$BuildDir\configure.log" | Select-Object -Last 6
if ($LASTEXITCODE -ne 0) { Write-Error "configure failed ($LASTEXITCODE)"; exit 1 }

Write-Host "=== build (-j $Jobs) ==="
& cmake --build $BuildDir -- -j $Jobs 2>&1 |
    Tee-Object "$BuildDir\build.log" | Select-Object -Last 5
if ($LASTEXITCODE -ne 0) { Write-Error "build failed ($LASTEXITCODE)"; exit 1 }

Write-Host "=== candidate identity ==="
$exe = Join-Path $BuildDir 'bin\llama-server.exe'
if (Test-Path $exe) {
    $h = (Get-FileHash $exe -Algorithm SHA256).Hash.ToLower()
    $lines = @(
        "llama-server.exe sha256 = $h",
        "devel sdk = $devel",
        "hipcc = " + (& "$devel\bin\hipcc.exe" --version 2>&1 | Select-Object -First 1),
        "clang = " + (& "$devel\lib\llvm\bin\clang.exe" --version 2>&1 | Select-Object -First 1),
        "source = $Source (b9892 / ee445f93d8a0a5033a46d1960e901ef5caec9a41)",
        "built_utc = " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    )
    $lines | Tee-Object "$BuildDir\CANDIDATE_IDENTITY.txt"
    Write-Host 'HIP_SOURCE_BUILD_CANDIDATE ready (numerical/functional/perf/quality'
    Write-Host 'qualification REQUIRED before it can replace the prebuilt reference)'
} else { Write-Error 'llama-server.exe not produced'; exit 1 }
