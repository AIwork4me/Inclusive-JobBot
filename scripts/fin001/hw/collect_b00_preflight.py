"""Collect the FIN01.1 B00 preflight inventory as machine-readable JSON.

Read-only. Extends the historical HW00 host inventory with the Windows ML 2.x
/ AMDGPU EP facts that matter for the v0.4.0 MinerU Agent-first profile:

* DXGI adapter identity (LUID, vendor/device id, dedicated VRAM) for every
  adapter, so an EP session can be bound to the exact physical device.
* Windows ML / ONNX Runtime package presence (Appx + python environments).
* C++ toolchain presence (B-005 follow-up).
* ROCm user-mode installation identity (venv packages, HIP DLLs).
* Competing GPU process check at collection time.

Writes evidence/FIN001/FIN011/B00_WINML_ROCM_PREFLIGHT.json.

ASCII-safe output; host names, user names and serial numbers are not
collected. Local absolute paths are redacted to <repo>/<home>.
"""

from __future__ import annotations

import ctypes
import json
import os
import pathlib
import re
import subprocess
import sys
import datetime

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "evidence" / "FIN001" / "FIN011" / "B00_WINML_ROCM_PREFLIGHT.json"

# --------------------------------------------------------------------------- #
# DXGI adapter enumeration via ctypes (no pywin32 dependency)
# --------------------------------------------------------------------------- #
# IID_IDXGIFactory1 = {770aae78-f26f-4dba-a829-253c83d1b387} in memory layout
IID_IDXGIFactory1 = (ctypes.c_byte * 16)(
    0x78, 0xae, 0x0a, 0x77, 0x6f, 0xf2, 0xba, 0x4d,
    0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87)


class DXGI_ADAPTER_DESC(ctypes.Structure):
    _fields_ = [
        ("Description", ctypes.c_wchar * 128),
        ("VendorId", ctypes.c_uint),
        ("DeviceId", ctypes.c_uint),
        ("SubSysId", ctypes.c_uint),
        ("Revision", ctypes.c_uint),
        ("DedicatedVideoMemory", ctypes.c_size_t),
        ("DedicatedSystemMemory", ctypes.c_size_t),
        ("SharedSystemMemory", ctypes.c_size_t),
        ("AdapterLuidLow", ctypes.c_ulong),
        ("AdapterLuidHigh", ctypes.c_long),
    ]


def dxgi_adapters():
    """Enumerate physical adapters with LUID and dedicated VRAM."""
    try:
        dxgi = ctypes.oledll.dxgi  # HRESULT-raising on failure
        factory = ctypes.c_void_p()
        dxgi.CreateDXGIFactory1(IID_IDXGIFactory1, ctypes.byref(factory))

        class FACTORY_VTBL(ctypes.Structure):
            _fields_ = [("QueryInterface", ctypes.c_void_p), ("AddRef", ctypes.c_void_p),
                        ("Release", ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)),
                        ("SetPrivateData", ctypes.c_void_p),
                        ("SetPrivateDataInterface", ctypes.c_void_p), ("GetPrivateData", ctypes.c_void_p),
                        ("GetParent", ctypes.c_void_p),
                        ("EnumAdapters", ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                                            ctypes.c_uint,
                                                            ctypes.POINTER(ctypes.c_void_p))),
                        ("MakeWindowAssociation", ctypes.c_void_p), ("GetWindowAssociation", ctypes.c_void_p),
                        ("CreateSwapChain", ctypes.c_void_p), ("CreateSoftwareAdapter", ctypes.c_void_p)]

        class FACTORY(ctypes.Structure):
            _fields_ = [("lpVtbl", ctypes.POINTER(FACTORY_VTBL))]

        class ADAPTER_VTBL(ctypes.Structure):
            # IDXGIAdapter: IUnknown(3) + IDXGIObject{SetPrivateData,
            # SetPrivateDataInterface, GetPrivateData, GetParent}(4) +
            # {EnumOutputs, GetDesc, CheckInterfaceSupport} -> GetDesc is slot 8.
            _fields_ = [("QueryInterface", ctypes.c_void_p), ("AddRef", ctypes.c_void_p),
                        ("Release", ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)),
                        ("SetPrivateData", ctypes.c_void_p), ("SetPrivateDataInterface", ctypes.c_void_p),
                        ("GetPrivateData", ctypes.c_void_p), ("GetParent", ctypes.c_void_p),
                        ("EnumOutputs", ctypes.c_void_p),
                        ("GetDesc", ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                                       ctypes.POINTER(DXGI_ADAPTER_DESC))),
                        ("CheckInterfaceSupport", ctypes.c_void_p)]

        class ADAPTER(ctypes.Structure):
            _fields_ = [("lpVtbl", ctypes.POINTER(ADAPTER_VTBL))]

        f = ctypes.cast(factory, ctypes.POINTER(FACTORY)).contents
        adapters = []
        idx = 0
        while True:
            adapter = ctypes.c_void_p()
            # DXGI_ERROR_NOT_FOUND (0x887a0002) ends enumeration
            hr = f.lpVtbl.contents.EnumAdapters(factory, idx, ctypes.byref(adapter))
            if hr != 0:
                break
            a = ctypes.cast(adapter, ctypes.POINTER(ADAPTER)).contents
            desc = DXGI_ADAPTER_DESC()
            if a.lpVtbl.contents.GetDesc(adapter, ctypes.byref(desc)) == 0:
                adapters.append({
                    "description": desc.Description,
                    "vendor_id": f"0x{desc.VendorId:04x}",
                    "device_id": f"0x{desc.DeviceId:04x}",
                    "dedicated_video_memory_bytes": desc.DedicatedVideoMemory,
                    "adapter_luid": f"{desc.AdapterLuidHigh & 0xffffffff:08x}-{desc.AdapterLuidLow & 0xffffffff:08x}",
                })
            a.lpVtbl.contents.Release(adapter)
            idx += 1
        f.lpVtbl.contents.Release(factory)
        return {"error": None, "adapters": adapters}
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc), "adapters": []}


def redact(text: str) -> str:
    text = text.replace(str(REPO), "<repo>").replace(os.environ.get("USERPROFILE", "###"), "<home>")
    return text


def run(cmd: list[str], timeout: int = 60) -> dict:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return {"rc": p.returncode, "out": redact(p.stdout.strip())[:4000],
                "err": redact(p.stderr.strip())[:2000]}
    except Exception as exc:  # noqa: BLE001
        return {"rc": -1, "out": "", "err": repr(exc)}


def appx_probe() -> dict:
    ps = ("Get-AppxPackage | Where-Object { $_.Name -match 'WindowsAI|MachineLearning|WindowsAppRuntime|AdaptiveCards' } | "
          "Select-Object Name, Version, PackageFullName | ConvertTo-Json -Compress")
    r = run(["powershell", "-NoProfile", "-Command", ps])
    pkgs = []
    try:
        data = json.loads(r["out"]) if r["out"] else []
        pkgs = data if isinstance(data, list) else [data]
    except Exception:  # noqa: BLE001
        pkgs = [{"raw": r["out"][:500]}]
    return {"query": "Get-AppxPackage Name -match WindowsAI|MachineLearning|WindowsAppRuntime",
            "packages": pkgs, "rc": r["rc"]}


def python_envs() -> list[dict]:
    envs = []
    venvs = {
        "rocm102": REPO / ".runtime" / "rocm102" / "venv",
        "mineru": REPO / ".runtime" / "mineru" / "venv",
    }
    for name, venv in venvs.items():
        py = venv / "Scripts" / "python.exe"
        if not py.is_file():
            envs.append({"env": name, "present": False})
            continue
        probe = run([str(py), "-c",
                     "import importlib.metadata as m;"
                     "rows=[];"
                     "[rows.append(p.name+'=='+p.version) for p in m.distributions() "
                     "if p.name and p.name.lower() in ('onnxruntime','onnxruntime-directml','torch',"
                     "'mineru','mineru[core]','rocm-sdk-core','amd-torch-device-gfx1100','numpy','onnx')];"
                     "print('\\n'.join(sorted(rows)))"])
        envs.append({"env": name, "present": True, "python": redact(str(py)), "packages": probe["out"].splitlines()})
    base = run([sys.executable, "-c",
                "import importlib.metadata as m;"
                "rows=[];"
                "[rows.append(p.name+'=='+p.version) for p in m.distributions() "
                "if p.name and p.name.lower() in ('onnxruntime','onnxruntime-directml','jsonschema')];"
                "print('\\n'.join(sorted(rows)))"])
    envs.append({"env": "system-python", "present": True, "python": redact(sys.executable),
                 "packages": base["out"].splitlines()})
    return envs


def toolchain() -> dict:
    return {
        "cmake": run(["cmake", "--version"])["out"].splitlines()[:1],
        "ninja": run(["ninja", "--version"])["out"].splitlines()[:1],
        "cl": run(["where", "cl"])["out"].splitlines()[:1],
        "vswhere": run([r"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe",
                        "-products", "*", "-property", "installationPath"])["out"].splitlines()[:2],
    }


def gpu_processes() -> dict:
    ps = ("Get-Process | Where-Object { $_.ProcessName -match 'llama|python|onnx|mineru' } | "
          "Select-Object Id, ProcessName | ConvertTo-Json -Compress")
    r = run(["powershell", "-NoProfile", "-Command", ps])
    procs = []
    try:
        data = json.loads(r["out"]) if r["out"] else []
        procs = data if isinstance(data, list) else [data]
    except Exception:  # noqa: BLE001
        procs = []
    mine = os.getpid()
    return {"note": "candidate GPU-consuming processes at collection time (self excluded)",
            "processes": [{"pid": p.get("Id"), "name": p.get("ProcessName")}
                          for p in procs if isinstance(p, dict) and p.get("Id") != mine]}


def main() -> int:
    doc = {
        "schema": "FIN011_B00_PREFLIGHT/v1",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "collector": "scripts/fin001/hw/collect_b00_preflight.py",
        "privacy": {"collects_hostname": False, "collects_username": False,
                    "collects_serial_numbers": False,
                    "note": "Hardware/runtime identity only; local paths redacted."},
        "dxgi": dxgi_adapters(),
        "appx": appx_probe(),
        "python_environments": python_envs(),
        "cpp_toolchain": toolchain(),
        "gpu_process_check": gpu_processes(),
        "official_requirements": {
            "windows_ml_amdgpu_ep": {
                "min_driver": "Adrenalin Edition 24.12.1 or later",
                "min_package": "Microsoft.Windows.AI.MachineLearning 2.5.96",
                "min_os_build": 26100,
                "source": "https://learn.microsoft.com/en-us/windows/ai/new-windows-ml/supported-execution-providers#amd-gpu-amd",
                "quote": "Requirements: - Adrenalin Edition 24.12.1 or later",
            },
            "rocm_1020_windows": {
                "required_driver": "AMD Software: Adrenalin Edition 26.11.2 (RN-RAD-WIN-26-11-2)",
                "required_driver_store_version": "32.0.32029.2010",
                "listed_supported_os": "Windows 11 25H2",
                "source_release_notes": "https://rocm.docs.amd.com/en/docs-10.2.0/about/release-notes.html",
                "source_matrix": "https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html",
                "quote": "AMD Software: Adrenalin Edition 26.11.2",
            },
            "host_driver_mapping": {
                "installed": "32.0.21030.2001 (2025-09-25)",
                "adrenalin_marketing_name": "UNKNOWN (absent from the official GPUOpen version table; "
                                            "Windows Update WHQL branch bounded between 25.9.2 and 25.10.2)",
                "mapping_source": "https://gpuopen.com/version-table/",
            },
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    amd = [a for a in doc["dxgi"]["adapters"] if a["vendor_id"] == "0x1002"]
    print("dxgi error:", doc["dxgi"]["error"], "| amd adapters:", len(amd))
    for a in amd:
        print(" ", a["description"], a["device_id"], "luid", a["adapter_luid"],
              "vram", a["dedicated_video_memory_bytes"])
    print("wrote", redact(str(OUT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
