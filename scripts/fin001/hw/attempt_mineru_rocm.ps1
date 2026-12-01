<#
.SYNOPSIS
  Bounded, reversible attempt to install MinerU 4.2.3 with the ROCm 10.2.0 torch
  already proven on this host, in a SEPARATE virtual environment.

.DESCRIPTION
  The official MinerU 4.2.3 dependency set declares onnxruntime-directml for
  win32/AMD64 and mineru-llama-cpp for the VLM. Neither is a ROCm execution
  provider. This script therefore answers one narrow question:

    does MinerU import and expose a ROCm torch device at all?

  It is not allowed to silently substitute a DirectML or CPU run for ROCm
  evidence; it records what happened and nothing more.

.NOTES
  ASCII only. Windows PowerShell 5.1.
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = "",
  [string]$RocmTorchVersion = "2.15.0+rocm10.2.0",
  [string]$MineruVersion = "4.2.3"
)

$ErrorActionPreference = "Continue"
if (-not $RepoRoot) {
  if (-not $PSScriptRoot) { throw "PSScriptRoot empty; pass -RepoRoot." }
  $RepoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
}
$base = Join-Path $RepoRoot ".runtime\mineru"
$venv = Join-Path $base "venv"
$logs = Join-Path $base "logs"
New-Item -ItemType Directory -Force -Path $base, $logs | Out-Null
$log = Join-Path $logs ("mineru_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")

function Log([string]$m) {
  $line = "[" + (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ") + "] " + $m
  Write-Output $line
  Add-Content -Path $log -Value $line -Encoding utf8
}

# Resolve the system interpreter without hard-coding a user profile path.
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw "No python interpreter found on PATH." }
if (-not (Test-Path $py)) { $py = (Get-Command python).Source }

if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
  Log "creating venv $venv"
  & $py -m venv $venv
}
$vpy = Join-Path $venv "Scripts\python.exe"
Log "venv python: $vpy"

$amd = "https://stable.repo.amd.com/rocm/whl-next/"
$pypi = "https://pypi.org/simple"

Log "installing ROCm torch $RocmTorchVersion (official stable AMD index)"
& $vpy -m pip install --disable-pip-version-check --no-input --retries 5 --timeout 120 `
   --index-url $amd "torch==$RocmTorchVersion" 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "STAGE_FAIL torch install ($LASTEXITCODE)"; Log "ATTEMPT_RESULT=BLOCKED"; exit 3 }

Log "installing mineru==$MineruVersion WITHOUT dependency resolution (to protect the ROCm torch)"
& $vpy -m pip install --disable-pip-version-check --no-input --retries 5 --timeout 120 `
   --index-url $pypi --no-deps "mineru==$MineruVersion" 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "STAGE_FAIL mineru fetch ($LASTEXITCODE)"; Log "ATTEMPT_RESULT=BLOCKED"; exit 4 }

Log "attempting import of mineru with the ROCm torch present"
$probe = @"
import json, sys
report = {}
try:
    import torch
    report["torch"] = torch.__version__
    report["hip"] = getattr(torch.version, "hip", None)
    report["cuda_available"] = bool(torch.cuda.is_available())
    report["device0"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    report["arch"] = getattr(torch.cuda.get_device_properties(0), "gcnArchName", None) if torch.cuda.is_available() else None
except Exception as exc:
    report["torch_error"] = type(exc).__name__ + ": " + str(exc)[:300]
try:
    import mineru
    report["mineru_version"] = getattr(mineru, "__version__", None)
    report["mineru_import"] = "OK"
except Exception as exc:
    report["mineru_import"] = "FAIL"
    report["mineru_error"] = type(exc).__name__ + ": " + str(exc)[:400]
print("PROBE_JSON=" + json.dumps(report))
"@
$probePath = Join-Path $base "probe.py"
[System.IO.File]::WriteAllText($probePath, $probe, (New-Object System.Text.UTF8Encoding($false)))
$out = & $vpy $probePath 2>&1 | Out-String
Log ("probe output: " + $out.Trim())

Log "ATTEMPT_RESULT=RECORDED"
