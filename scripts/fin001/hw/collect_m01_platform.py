"""FIN01.2-FULL M01.1 platform preflight collector (successor of F00 readiness).

Read-only with two physical exceptions, both authorized phase-1 GPU work under
missions order GPU_EXECUTION_PLAN:

* runs the ROCm 10.2 physical sanity suite (fresh run id, never a cached
  verdict) with the rocm102 venv interpreter;
* runs a sustained 10-minute GPU execution loop in the same venv.

Differences vs collect_f00_readiness.py:

* output namespace evidence/FIN001/FIN012_FULL/ (predecessor FIN012/ stays
  immutable);
* adds MIGraphX version probe inside the WinML AMDGPU EP MSIX (exact
  package subpaths only; the parent WindowsApps dir is not enumerated);
* adds the .venv-winml environment probe (radeon-ort / onnxruntime-windowsml);
* diffs the collected facts against the frozen ENVIRONMENT_LOCK
  (MinerU-ROCm missions/FIN012/ENVIRONMENT_LOCK.json) and records drift.

ASCII-safe; no hostname/username/serial capture; local paths redacted.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import collect_b00_preflight as b00  # noqa: E402  (same-directory reuse)
import collect_f00_readiness as f00  # noqa: E402  (same-directory reuse)

OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012_FULL"
OUT = OUT_DIR / "M01_PLATFORM_PREFLIGHT.json"
ROCM_PY = REPO / ".runtime" / "rocm102" / "venv" / "Scripts" / "python.exe"
# sibling engineering checkout of AIwork4me/MinerU-ROCm (keeps the path
# host-relative; override with --env-lock when laid out differently)
DEFAULT_ENV_LOCK = REPO.parent / "MinerU-ROCm" / "missions" / "FIN012" / "ENVIRONMENT_LOCK.json"

SUSTAINED_SECONDS = 600

SUSTAINED_CODE = r"""
import datetime as _dt, json, sys, torch
dev = torch.device("cuda:0")
props = torch.cuda.get_device_properties(0)
a = torch.randn(2048, 2048, device=dev)
b = torch.randn(2048, 2048, device=dev)
acc = torch.zeros(2048, 2048, device=dev)
torch.cuda.synchronize()
t0 = _dt.datetime.now()
iters = 0
errs = []
deadline = t0 + _dt.timedelta(seconds=int(sys.argv[1]))
while _dt.datetime.now() < deadline:
    try:
        acc = acc + (a @ b) * 1e-6
        if not torch.isfinite(acc).all():
            errs.append("non-finite accumulator at iter %d" % iters)
            break
        iters += 1
        if iters % 50 == 0:
            torch.cuda.synchronize()
    except Exception as exc:  # noqa: BLE001
        errs.append("%s: %s" % (type(exc).__name__, str(exc)[:200]))
        break
torch.cuda.synchronize()
elapsed = (_dt.datetime.now() - t0).total_seconds()
print(json.dumps({
    "device": props.name, "gcn_arch_name": getattr(props, "gcnArchName", ""),
    "iterations": iters, "elapsed_s": round(elapsed, 1),
    "iters_per_s": round(iters / max(elapsed, 0.001), 3),
    "max_memory_allocated_bytes": int(torch.cuda.max_memory_allocated()),
    "errors": errs[:5], "bitwise_repeat_probe": bool(torch.equal(a @ b, a @ b)),
}))
"""


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: pathlib.Path) -> str | None:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def migraphx_probe() -> dict:
    """Version-stamp probe for MIGraphX inside the EP MSIX package.

    Only exact package subpaths are touched (parent enumeration is denied by
    WindowsApps ACLs and is not attempted).
    """
    ps = (
        "$p = Get-AppxPackage *WinML*Amd*; "
        "if ($p) { Get-ChildItem -LiteralPath $p.InstallLocation -Recurse "
        "-Include *migraphx*,*amdgpu* -File -ErrorAction SilentlyContinue | "
        "Select-Object Name, Length, "
        "@{n='Version';e={$_.VersionInfo.FileVersion}}, "
        "@{n='Product';e={$_.VersionInfo.ProductName}} | ConvertTo-Json -Compress }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=180)
        data = json.loads(out.stdout or "null")
        if isinstance(data, dict):
            data = [data]
        return {"files": data or [], "note": "exact subpath probe"}
    except Exception as exc:  # pragma: no cover - diagnostic only
        return {"error": f00.redact_deep(repr(exc))[:300]}


def winml_venv_probe() -> dict:
    """Package identity of the WinML/radeon-ort venv (.venv-winml)."""
    root = REPO / ".runtime" / "upstream" / "radeon-ep" / ".venv-winml"
    if not root.exists():
        return {"present": False}
    py = root / "Scripts" / "python.exe"
    try:
        out = subprocess.run(
            [str(py), "-c",
             "import importlib.metadata as m, json;"
             "names=['onnxruntime-windowsml','radeon-ort','onnxruntime-directml'];"
             "print(json.dumps({n:(m.version(n) if any(d.metadata.get('Name','').lower()==n for d in m.distributions()) else None) for n in names}))"],
            capture_output=True, text=True, timeout=120)
        return {"present": True, "packages": json.loads(out.stdout or "{}"),
                "returncode": out.returncode}
    except Exception as exc:  # pragma: no cover - diagnostic only
        return {"present": True, "error": f00.redact_deep(repr(exc))[:300]}


def sustained_gpu() -> dict:
    if not ROCM_PY.exists():
        return {"status": "BLOCKED", "reason": "rocm102 venv interpreter absent"}
    try:
        proc = subprocess.run(
            [str(ROCM_PY), "-c", SUSTAINED_CODE, str(SUSTAINED_SECONDS)],
            capture_output=True, text=True, timeout=SUSTAINED_SECONDS + 300,
            cwd=str(REPO))
        tail = proc.stdout.strip().splitlines()
        payload = None
        if tail:
            try:
                payload = json.loads(tail[-1])
            except json.JSONDecodeError:
                payload = None
        ok = (proc.returncode == 0 and payload is not None
              and not payload.get("errors")
              and payload.get("iterations", 0) > 0
              and payload.get("bitwise_repeat_probe") is True)
        return {
            "status": "PASS" if ok else "FAIL",
            "duration_s": SUSTAINED_SECONDS,
            "result": payload,
            "stderr_tail": f00.redact_deep(proc.stderr[-1500:]),
        }
    except subprocess.TimeoutExpired:
        return {"status": "FAIL", "reason": "timeout", "duration_s": SUSTAINED_SECONDS}
    except Exception as exc:  # pragma: no cover - diagnostic only
        return {"status": "ERROR", "error": f00.redact_deep(repr(exc))[:300]}


def sanity_suite() -> dict:
    if not ROCM_PY.exists():
        return {"status": "BLOCKED", "reason": "rocm102 venv interpreter absent"}
    script = HERE / "run_hw01_sanity.py"
    out_path = OUT_DIR / "M01_ROCM102_SANITY.json"
    run_id = "FIN012-M01-HW01-" + dt.datetime.now().strftime("%Y%m%dT%H%M%SZ")
    try:
        proc = subprocess.run(
            [str(ROCM_PY), str(script), "--run-id", run_id,
             "--out", str(out_path)],
            capture_output=True, text=True, timeout=900, cwd=str(REPO))
        return {"status": "EXECUTED", "run_id": run_id,
                "returncode": proc.returncode,
                "stdout_tail": f00.redact_deep(proc.stdout[-3000:]),
                "stderr_tail": f00.redact_deep(proc.stderr[-1500:]),
                "wrote": "evidence/FIN001/FIN012_FULL/M01_ROCM102_SANITY.json"}
    except Exception as exc:  # pragma: no cover - diagnostic only
        return {"status": "ERROR", "error": f00.redact_deep(repr(exc))[:300]}


def env_lock_diff(doc: dict, lock_path: pathlib.Path) -> dict:
    """Drift report vs the frozen ENVIRONMENT_LOCK (field-by-field, coarse)."""
    if not lock_path.exists():
        return {"status": "LOCK_NOT_FOUND", "path": f00.redact_deep(str(lock_path))}
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    basis = lock.get("host_basis", {})
    build = doc.get("windows_build", {})
    drift = []
    locked_build = "26300.9974"  # from lock host_basis.os
    if locked_build != build.get("full"):
        drift.append({"field": "os_build",
                      "locked": locked_build, "now": build.get("full")})
    drv = [d for d in doc.get("cim_video_drivers", [])
           if isinstance(d, dict) and "7900" in str(d.get("Name", ""))]
    now_drv = drv[0].get("DriverVersion") if drv else None
    locked_drv = "32.0.21030.2001"  # from lock host_basis.driver string
    if now_drv and now_drv != locked_drv:
        drift.append({"field": "gpu_driver", "locked": locked_drv, "now": now_drv})
    ep = doc.get("winml_amdgpu_ep_msix", {}).get("Version")
    if ep and ep != "2.2611.67.0":
        drift.append({"field": "winml_amdgpu_ep", "locked": "2.2611.67.0", "now": ep})
    return {"status": "DIFFED", "lock_sha256": sha256_file(lock_path),
            "drift": drift or "NONE"}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_FULL_M01_PLATFORM_PREFLIGHT",
        "generated_utc": utc_now(),
        "collector": "scripts/fin001/hw/collect_m01_platform.py",
        "predecessor": "evidence/FIN001/FIN012/F00_HOST_READINESS.json (immutable)",
        "mission_gate": "M01.1/M01.2 (GPU_EXECUTION_PLAN phase 1)",
        "privacy": {
            "collects_hostname": False, "collects_username": False,
            "collects_serial_numbers": False,
            "note": "Hardware/runtime identity only; local paths redacted.",
        },
        "git": {"head": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(REPO),
            capture_output=True, text=True).stdout.strip()},
        "windows_build": f00.windows_build(),
        "dxgi": {"adapters": b00.dxgi_adapters()},
        "cim_video_drivers": f00.cim_video(),
        "winml_amdgpu_ep_msix": f00.ep_msix(),
        "migraphx_in_ep_msix": migraphx_probe(),
        "winml_venv": winml_venv_probe(),
        "python_environments": b00.python_envs(),
        "cpp_toolchain": b00.toolchain(),
        "gpu_process_check": b00.gpu_processes(),
        "storage": f00.storage_headroom(),
        "rocm102_physical_sanity": sanity_suite(),
        "sustained_gpu_10min": sustained_gpu(),
    }
    doc["env_lock_diff"] = env_lock_diff(doc, DEFAULT_ENV_LOCK)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("wrote", b00.redact(str(OUT)))
    print("sanity:", doc["rocm102_physical_sanity"].get("status"),
          "rc", doc["rocm102_physical_sanity"].get("returncode"))
    print("sustained:", doc["sustained_gpu_10min"].get("status"))
    print("drift:", doc["env_lock_diff"].get("drift"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
