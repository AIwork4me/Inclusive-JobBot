[CmdletBinding()]
param([string]$RepoRoot = "")
$ErrorActionPreference = "Continue"
if (-not $RepoRoot) { $RepoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) }
$base = Join-Path $RepoRoot ".runtime\mineru"
$vpy  = Join-Path $base "venv\Scripts\python.exe"
$logs = Join-Path $base "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$log  = Join-Path $logs ("mineru_stage2_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")
function Log([string]$m) { $l = "[" + (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ") + "] " + $m; Write-Output $l; Add-Content -Path $log -Value $l -Encoding utf8 }

$constraints = Join-Path $base "constraints.txt"
$torchLine = "torch==2.15.0+rocm10.2.0"
[System.IO.File]::WriteAllText($constraints, $torchLine, (New-Object System.Text.UTF8Encoding($false)))
Log "constraint pinned: $torchLine"

Log "installing mineru[torch] with the ROCm torch constrained"
& $vpy -m pip install --disable-pip-version-check --no-input --retries 5 --timeout 120 `
   --index-url https://pypi.org/simple --extra-index-url https://stable.repo.amd.com/rocm/whl-next/ `
   --constraint $constraints "mineru[torch]==4.2.3" 2>&1 | Tee-Object -FilePath $log -Append
Log ("pip exit=" + $LASTEXITCODE)

Log "verifying torch was not replaced by a non-ROCm build"
$probe = @"
import json
r = {}
try:
    import torch
    r["torch"] = torch.__version__
    r["hip"] = getattr(torch.version, "hip", None)
    r["cuda_available"] = bool(torch.cuda.is_available())
    r["arch"] = getattr(torch.cuda.get_device_properties(0), "gcnArchName", None) if torch.cuda.is_available() else None
    r["rocm_torch_preserved"] = bool(getattr(torch.version, "hip", None))
except Exception as exc:
    r["torch_error"] = type(exc).__name__ + ": " + str(exc)[:300]
for mod in ("docvortex", "mineru", "onnxruntime", "transformers"):
    try:
        m = __import__(mod)
        r[mod + "_import"] = "OK"
        r[mod + "_version"] = getattr(m, "__version__", None)
        if mod == "onnxruntime":
            r["onnxruntime_providers"] = list(m.get_available_providers())
    except Exception as exc:
        r[mod + "_import"] = "FAIL"
        r[mod + "_error"] = type(exc).__name__ + ": " + str(exc)[:200]
print("PROBE_JSON=" + json.dumps(r))
"@
$probePath = Join-Path $base "probe2.py"
[System.IO.File]::WriteAllText($probePath, $probe, (New-Object System.Text.UTF8Encoding($false)))
$out = & $vpy $probePath 2>&1 | Out-String
Log ("probe2: " + $out.Trim())
Log "STAGE2_DONE"
