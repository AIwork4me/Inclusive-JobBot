# FIN012 A08 wrapper — enters the MSVC dev env then runs the devel build.
$ErrorActionPreference = 'Stop'
$here  = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\host_remediation"
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vsRoot  = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
$vcvars  = Join-Path $vsRoot 'VC\Auxiliary\Build\vcvars64.bat'
$envOut  = cmd /c "`"$vcvars`" & set"
foreach ($line in $envOut) {
    if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { Set-Item "Env:$($Matches[1])" $Matches[2] }
}
& powershell -NoProfile -ExecutionPolicy Bypass -File `
    "C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\scripts\fin001\build_llamacpp_b9892_hip_devel.ps1"
exit $LASTEXITCODE
