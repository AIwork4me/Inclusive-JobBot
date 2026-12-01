"""FIN01.2 F00 host readiness collector (successor to FIN01.1 B00 preflight).

Read-only. Reuses the FIN01.1 probe functions (dxgi_adapters, appx_probe,
python_envs, toolchain, gpu_processes, redact) and adds FIN01.2-specific
facts:

* Windows build identity (UBR included).
* Driver package identity per display adapter (CIM).
* ROCm 10.2 user-mode venv identity + physical sanity suite result
  (executes scripts/fin001/hw/run_hw01_sanity.py with the rocm102 venv
  interpreter; a fresh run id, never a cached FIN01.1 verdict).
* AMDGPU EP MSIX identity.
* Storage headroom on the repository drive.

Writes evidence/FIN001/FIN012/F00_HOST_READINESS.json. ASCII-safe; host
names, user names and serial numbers are not collected; local absolute
paths are redacted to <repo>/<home>.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import collect_b00_preflight as b00  # noqa: E402  (same-directory reuse)

OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012"
OUT = OUT_DIR / "F00_HOST_READINESS.json"
ROCM_PY = REPO / ".runtime" / "rocm102" / "venv" / "Scripts" / "python.exe"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact_deep(text: str) -> str:
    """b00.redact plus the doubled-backslash form: MIOpen warnings quote
    Windows paths with escaped separators ("C:\\\\Users\\\\..."), which the
    plain replace misses."""
    text = b00.redact(text)
    repo2 = str(REPO).replace("\\", "\\\\")
    home = os.environ.get("USERPROFILE", "###")
    text = text.replace(repo2, "<repo>").replace(home.replace("\\", "\\\\"), "<home>")
    return text


def windows_build() -> dict:
    try:
        import winreg
        k = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
        cv = winreg.QueryValueEx(k, "CurrentVersion")[0]
        ubr = winreg.QueryValueEx(k, "UBR")[0]
        build = winreg.QueryValueEx(k, "CurrentBuildNumber")[0]
        disp = winreg.QueryValueEx(k, "DisplayVersion")[0]
        prod = winreg.QueryValueEx(k, "ProductName")[0]
        return {"product": prod, "display_version": disp,
                "version": cv, "build": build, "ubr": ubr,
                "full": f"{build}.{ubr}"}
    except Exception as exc:  # pragma: no cover - diagnostic only
        return {"error": repr(exc)}


def cim_video() -> list[dict]:
    ps = ("Get-CimInstance Win32_VideoController | "
          "Select-Object Name,DriverVersion,DriverDate | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=90)
        data = json.loads(out.stdout or "[]")
        if isinstance(data, dict):
            data = [data]
        return data
    except Exception as exc:
        return [{"error": repr(exc)}]


def ep_msix() -> dict:
    ps = ("Get-AppxPackage *WinML*Amd* | Select-Object Name,Version,"
          "InstallLocation | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=90)
        data = json.loads(out.stdout or "null")
        if isinstance(data, list):
            data = data[0] if data else None
        if data and "InstallLocation" in data:
            data["InstallLocation"] = b00.redact(data["InstallLocation"])
        return data or {"present": False}
    except Exception as exc:
        return {"error": repr(exc)}


def rocm_sanity() -> dict:
    """Run the physical ROCm 10.2 sanity suite with a fresh run id.

    Output goes to the FIN012 directory (--out); the historical
    evidence/FIN001/FIN01/HW/HW01_ROCM102_RUNTIME.json is never touched.
    """
    if not ROCM_PY.exists():
        return {"status": "BLOCKED", "reason": "rocm102 venv interpreter absent"}
    script = HERE / "run_hw01_sanity.py"
    out_path = OUT_DIR / "F00_HW01_ROCM102_SANITY.json"
    try:
        proc = subprocess.run(
            [str(ROCM_PY), str(script), "--run-id",
             "FIN012-F00-HW01-" + dt.datetime.now().strftime("%Y%m%dT%H%M%SZ"),
             "--out", str(out_path)],
            capture_output=True, text=True, timeout=900,
            cwd=str(REPO))
        return {"status": "EXECUTED", "returncode": proc.returncode,
                "stdout_tail": redact_deep(proc.stdout[-4000:]),
                "stderr_tail": redact_deep(proc.stderr[-2000:]),
                "wrote": "evidence/FIN001/FIN012/F00_HW01_ROCM102_SANITY.json"}
    except Exception as exc:
        return {"status": "ERROR", "error": redact_deep(repr(exc))}


def storage_headroom() -> dict:
    try:
        import ctypes
        free = ctypes.c_ulonglong(0)
        total = ctypes.c_ulonglong(0)
        ctypes.windll.kernel32.GetDiskFreeSpaceExW(
            str(REPO.anchor), ctypes.byref(free), ctypes.byref(total), None)
        return {"drive": REPO.anchor, "free_bytes": free.value,
                "total_bytes": total.value}
    except Exception as exc:
        return {"error": repr(exc)}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_F00_HOST_READINESS",
        "generated_utc": utc_now(),
        "collector": "scripts/fin001/hw/collect_f00_readiness.py",
        "predecessor": "evidence/FIN001/FIN011/B00_WINML_ROCM_PREFLIGHT.json",
        "privacy": {
            "collects_hostname": False,
            "collects_username": False,
            "collects_serial_numbers": False,
            "note": "Hardware/runtime identity only; local paths redacted.",
        },
        "git": {"head": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(REPO),
            capture_output=True, text=True).stdout.strip()},
        "windows_build": windows_build(),
        "dxgi": {"adapters": b00.dxgi_adapters()},
        "cim_video_drivers": cim_video(),
        "winml_amdgpu_ep_msix": ep_msix(),
        "python_environments": b00.python_envs(),
        "cpp_toolchain": b00.toolchain(),
        "gpu_process_check": b00.gpu_processes(),
        "storage": storage_headroom(),
        "rocm102_physical_sanity": rocm_sanity(),
        "driver_gap": {
            "installed": "32.0.21030.2001 (2025-09-25, WU WHQL branch)",
            "rocm_102_official": "Adrenalin 26.11.2 = 32.0.32029.2010",
            "blocker": "B-010",
            "note": ("User-mode ROCm 10.2 wheels and WinML AMDGPU EP min "
                     "(24.12.1) run on the installed driver; the ROCm 10.2 "
                     "compatibility-matrix driver requirement remains unmet."),
        },
    }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("wrote", b00.redact(str(OUT)))
    sanity = doc["rocm102_physical_sanity"]
    print("sanity:", sanity.get("status"), "rc", sanity.get("returncode"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
