<#
.SYNOPSIS
  Install the official ROCm Core SDK 10.2.0 Python distribution for Windows into an
  isolated, application-local virtual environment. No system-wide change is made.

.DESCRIPTION
  Source of truth (verified 2026-12-01):
    https://rocm.docs.amd.com/en/docs-10.2.0/install/rocm.html
    pip index: https://stable.repo.amd.com/rocm/whl-next/

  The AMD "stable" wheel index is a PEP 503 index. It is NOT the nightly channel
  (rocm.nightlies.amd.com). This script refuses to use any nightly or preview index.

  Everything is written under <repo>/.runtime/rocm102 so removal is a directory delete.

.NOTES
  ASCII only. Windows PowerShell 5.1 reads BOM-less scripts in the local code page.
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = "",
  [string]$PythonExe = "",
  [string]$GfxTarget = "gfx1100",
  [string]$RocmVersion = "10.2.0",
  [string]$TorchVersion = "2.15.0",
  [string]$TorchVisionVersion = "0.29.2",
  [string]$TorchAudioVersion = "2.11.1",
  [switch]$Recreate
)

$ErrorActionPreference = "Stop"

# $PSScriptRoot is not populated in param-block default expressions under Windows
# PowerShell 5.1, so the repository root is resolved here in the body instead.
if (-not $RepoRoot) {
  if (-not $PSScriptRoot) { throw "PSScriptRoot is empty; pass -RepoRoot explicitly." }
  $RepoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
}
if (-not (Test-Path (Join-Path $RepoRoot "AGENTS.md"))) { throw "RepoRoot does not look like the repository: $RepoRoot" }

$IndexUrl = "https://stable.repo.amd.com/rocm/whl-next/"
$Forbidden = @("nightlies", "preview", "rc")

if ($IndexUrl -match "nightlies|preview") { throw "Refusing a non-stable ROCm index: $IndexUrl" }

$base = Join-Path $RepoRoot ".runtime\rocm102"
$venv = Join-Path $base "venv"
$logs = Join-Path $base "logs"
New-Item -ItemType Directory -Force -Path $base, $logs | Out-Null

$logFile = Join-Path $logs ("install_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")
function Log([string]$m) {
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ").ToString(), $m
  Write-Output $line
  Add-Content -Path $logFile -Value $line -Encoding utf8
}

if (-not $PythonExe) {
  $cand = @("py", "python")
  $PythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
  if (-not $PythonExe) { throw "No python interpreter found on PATH." }
}
Log "python interpreter: $PythonExe"
$pyVer = & $PythonExe -c "import sys;print('%d.%d.%d'%sys.version_info[:3])"
Log "python version: $pyVer"
if ($pyVer -notmatch "^3\.(11|12|13|14)\.") { throw "Unsupported Python $pyVer for ROCm $RocmVersion (need 3.11-3.14)." }

if ($Recreate -and (Test-Path $venv)) { Log "removing existing venv"; Remove-Item -Recurse -Force $venv }

if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
  Log "creating venv at $venv"
  & $PythonExe -m venv $venv
  if ($LASTEXITCODE -ne 0) { throw "venv creation failed ($LASTEXITCODE)" }
}

$vpy = Join-Path $venv "Scripts\python.exe"
Log "venv python: $vpy"

# The AMD stable index carries setuptools but not the "wheel" package; modern setuptools
# builds the rocm sdist without it, so wheel is not requested.
Log "bootstrapping setuptools from the AMD stable index"
& $vpy -m pip install --disable-pip-version-check --no-input --retries 5 --timeout 60 --index-url $IndexUrl "setuptools" 2>&1 | Tee-Object -FilePath $logFile -Append
if ($LASTEXITCODE -ne 0) { throw "bootstrap install failed ($LASTEXITCODE)" }

$specs = @(
  "rocm[libraries,device-$GfxTarget]==$RocmVersion",
  "torch[device-$GfxTarget]==$TorchVersion+rocm$RocmVersion",
  "torchvision[device-$GfxTarget]==$TorchVisionVersion+rocm$RocmVersion",
  "torchaudio==$TorchAudioVersion+rocm$RocmVersion"
)
Log ("installing: " + ($specs -join " "))
& $vpy -m pip install --disable-pip-version-check --no-input --no-build-isolation --retries 5 --timeout 120 --index-url $IndexUrl @specs 2>&1 | Tee-Object -FilePath $logFile -Append
if ($LASTEXITCODE -ne 0) { throw "ROCm install failed ($LASTEXITCODE)" }

Log "recording installed distribution set"
& $vpy -m pip freeze | Set-Content -Path (Join-Path $base "pip_freeze.txt") -Encoding utf8
& $vpy -m pip list --format=json | Set-Content -Path (Join-Path $base "pip_list.json") -Encoding utf8

Log "recording rocm-sdk identity"
$sdk = & $vpy -c "import rocm_sdk,json;print(json.dumps({'version':getattr(rocm_sdk,'__version__',None),'target':rocm_sdk.determine_target_family() if hasattr(rocm_sdk,'determine_target_family') else None},default=str))" 2>&1
Log "rocm_sdk: $sdk"
$sdk | Set-Content -Path (Join-Path $base "rocm_sdk_identity.json") -Encoding utf8

Log "INSTALL_DONE"
