<#
.SYNOPSIS
  Collect the FIN01-HW00 host inventory as machine-readable JSON.

.DESCRIPTION
  Read-only. Writes evidence/FIN001/FIN01/HW/HW00_HOST_INVENTORY.json.

  Notes that matter for correctness:
  * Win32_VideoController.AdapterRAM is a 32-bit field and saturates near 4 GiB on
    a 24 GiB card, so it is recorded but never used as the VRAM figure. The real
    size comes from the display class registry value HardwareInformation.qwMemorySize.
  * Smart App Control / code-integrity state is recorded, never changed.
  * Host names, user names and serial numbers are deliberately NOT collected, so
    the evidence file can be committed without redaction.

.NOTES
  ASCII only: Windows PowerShell 5.1 decodes BOM-less scripts in the local code page.
#>
[CmdletBinding()]
param(
  [string]$RepoRoot = "",
  [string]$OutFile = ""
)

$ErrorActionPreference = "Stop"
if (-not $RepoRoot) {
  if (-not $PSScriptRoot) { throw "PSScriptRoot empty; pass -RepoRoot." }
  $RepoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
}
if (-not $OutFile) { $OutFile = Join-Path $RepoRoot "evidence\FIN001\FIN01\HW\HW00_HOST_INVENTORY.json" }
$outDir = Split-Path -Parent $OutFile
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# Replace machine-local absolute paths so this evidence can be committed.
$script:Redactions = @(
  @{ Needle = $RepoRoot; Token = "<repo>" },
  @{ Needle = $env:USERPROFILE; Token = "<home>" }
)
function Redact([string]$Text) {
  if (-not $Text) { return $Text }
  $out = $Text
  foreach ($r in $script:Redactions) {
    if ($r.Needle) {
      $out = $out.Replace($r.Needle, $r.Token)
      $out = $out.Replace($r.Needle.Replace("\", "/"), $r.Token.Replace("\", "/"))
    }
  }
  return $out
}

function Sha256([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { return $null }
  try { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() } catch { $null }
}

$os = Get-CimInstance Win32_OperatingSystem
$cs = Get-CimInstance Win32_ComputerSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1

$gpus = @()
foreach ($g in (Get-CimInstance Win32_VideoController)) {
  $gpus += [ordered]@{
    name = $g.Name
    driver_version = $g.DriverVersion
    driver_date = if ($g.DriverDate) { $g.DriverDate.ToString("yyyy-MM-dd") } else { $null }
    pnp_device_id = $g.PNPDeviceID
    status = $g.Status
    adapter_ram_wmi_bytes = $g.AdapterRAM
    adapter_ram_wmi_reliable = $false
  }
}

# Real VRAM for AMD adapters: display class registry qwMemorySize (QWORD).
$vram = @()
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
if (Test-Path $classKey) {
  foreach ($sub in (Get-ChildItem $classKey -ErrorAction SilentlyContinue)) {
    $props = Get-ItemProperty -Path $sub.PSPath -ErrorAction SilentlyContinue
    if ($null -eq $props) { continue }
    $desc = $props.DriverDesc
    $mem = $null
    if ($null -ne $props."HardwareInformation.qwMemorySize") { $mem = [int64]$props."HardwareInformation.qwMemorySize" }
    if ($desc) {
      $vram += [ordered]@{
        driver_desc = $desc
        registry_key = $sub.PSChildName
        qw_memory_size_bytes = $mem
        vram_source = "HKLM display class HardwareInformation.qwMemorySize"
      }
    }
  }
}

$hipDlls = @()
foreach ($d in (Get-ChildItem "C:\Windows\System32" -Filter "amdhip64*.dll" -ErrorAction SilentlyContinue)) {
  $fv = $d.VersionInfo
  $hipDlls += [ordered]@{
    name = $d.Name
    path_kind = "SYSTEM32_DRIVER"
    bytes = $d.Length
    file_version = $fv.FileVersion
    product_version = $fv.ProductVersion
    product_name = $fv.ProductName
    sha256 = Sha256 $d.FullName
  }
}

$rocmDirs = @()
foreach ($p in @("C:\Program Files\AMD\ROCm", "C:\Program Files\AMD", "C:\ProgramData\AMD")) {
  $rocmDirs += [ordered]@{ path = $p; exists = (Test-Path -LiteralPath $p) }
}

$envHits = @()
foreach ($e in (Get-ChildItem Env:)) {
  if ($e.Name -match "ROCM|HIP|HSA|AMDGCN|MIGRAPHX") {
    $envHits += [ordered]@{ name = $e.Name; value = (Redact $e.Value) }
  }
}

$disk = @()
foreach ($d in (Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue)) {
  if ($d.Free -ne $null -and $d.Used -ne $null) {
    $disk += [ordered]@{ name = $d.Name; free_bytes = [int64]$d.Free; used_bytes = [int64]$d.Used }
  }
}

$pyVersions = @()
foreach ($cand in @("python", "py")) {
  $cmd = Get-Command $cand -ErrorAction SilentlyContinue
  if ($cmd) {
    try {
      $v = & $cmd.Source -c "import sys;print(sys.version.split()[0])" 2>&1
      $pyVersions += [ordered]@{ command = (Redact $cmd.Source); version = ("$v").Trim() }
    } catch {
      $pyVersions += [ordered]@{ command = (Redact $cmd.Source); version = "ERROR" }
    }
  }
}

$sac = $null
$ci = $null
try {
  $sac = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy" -Name "VerifiedAndReputablePolicyState" -ErrorAction Stop).VerifiedAndReputablePolicyState
} catch { $sac = "UNREADABLE" }
try {
  $ci = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy" -ErrorAction SilentlyContinue)."UsermodeCodeIntegrityPolicyEnforcementStatus"
} catch { $ci = "UNREADABLE" }

$gpuProcesses = @()
foreach ($p in (Get-Process -ErrorAction SilentlyContinue)) {
  if ($p.ProcessName -match "llama|ollama|mineru|paddle|magic-pdf|python|comfy") {
    $gpuProcesses += [ordered]@{ pid = $p.Id; name = $p.ProcessName }
  }
}

$repoHead = $null
try { $repoHead = (& git -C $RepoRoot rev-parse HEAD 2>$null) } catch { $repoHead = $null }

$doc = [ordered]@{
  schema = "FIN01_HW00_HOST_INVENTORY/v1"
  generated_utc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
  collection_script = "scripts/fin001/hw/collect_hw00_host.ps1"
  privacy = [ordered]@{
    collects_hostname = $false
    collects_username = $false
    collects_serial_numbers = $false
    note = "Only hardware and runtime identity is recorded."
  }
  os = [ordered]@{
    caption = $os.Caption
    version = $os.Version
    build = $os.BuildNumber
    architecture = $os.OSArchitecture
  }
  system = [ordered]@{
    manufacturer = $cs.Manufacturer
    model = $cs.Model
    system_family = $cs.SystemFamily
    total_physical_memory_bytes = [int64]$cs.TotalPhysicalMemory
    logical_processors = $cs.NumberOfLogicalProcessors
  }
  cpu = [ordered]@{ name = $cpu.Name; cores = $cpu.NumberOfCores; threads = $cpu.NumberOfLogicalProcessors }
  gpus = $gpus
  vram_registry = $vram
  hip_runtime_dlls_system32 = $hipDlls
  rocm_install_dirs = $rocmDirs
  runtime_env_vars = $envHits
  disks = $disk
  python = $pyVersions
  windows_security_state = [ordered]@{
    smart_app_control_state = $sac
    usermode_code_integrity_enforcement = $ci
    changed_by_this_mission = $false
  }
  powershell = [ordered]@{
    version = $PSVersionTable.PSVersion.ToString()
    edition = $PSVersionTable.PSEdition
    pwsh_on_path = [bool](Get-Command pwsh -ErrorAction SilentlyContinue)
  }
  candidate_gpu_processes = $gpuProcesses
  repo = [ordered]@{ root = "<repo>"; head = ("$repoHead").Trim() }
}

$json = $doc | ConvertTo-Json -Depth 8
[System.IO.File]::WriteAllText($OutFile, $json, (New-Object System.Text.UTF8Encoding($false)))
Write-Output ("WROTE " + $OutFile)
Write-Output ("GPU count: " + $gpus.Count + "; HIP DLLs in System32: " + $hipDlls.Count)
