"""FIN01-HW01 physical ROCm 10.2.0 sanity run on the real GPU.

Run this with the ROCm 10.2.0 virtual environment interpreter, for example:

    .runtime\\rocm102\\venv\\Scripts\\python.exe scripts\\fin001\\hw\\run_hw01_sanity.py

What it establishes, and what it does not:

* It proves that this process ran real tensor kernels on the physical GPU and
  that the results agree with a CPU reference within a stated tolerance.
* It does NOT prove that MinerU or PaddleOCR can execute; that is HW03/HW05.
* A failure writes a BLOCKED/FAIL record with the real exception text. It never
  downgrades to a CPU "pass" and never fabricates a witness.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import datetime as dt
import hashlib
import json
import os
import platform
import sys
import traceback
from pathlib import Path
from typing import Any

REQUIRED_ARCH = "gfx1100"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: str) -> str | None:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


REDACTIONS: list[tuple[str, str]] = []


def redact(text: str) -> str:
    """Replace machine-local absolute paths so evidence can be committed."""
    if not text:
        return text
    out = text
    for needle, token in REDACTIONS:
        if needle:
            out = out.replace(needle, token)
            out = out.replace(needle.replace("\\", "/"), token.replace("\\", "/"))
    return out


def loaded_modules(scan_dirs: list[str]) -> list[dict[str, Any]]:
    """Report which runtime DLLs the OS really mapped into this process.

    GetModuleHandleW returns non-NULL only for a module already loaded, which is
    a stronger statement than "the file exists on disk".
    """
    import re

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetModuleHandleW.restype = wt.HMODULE
    k32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
    k32.GetModuleFileNameW.restype = wt.DWORD
    k32.GetModuleFileNameW.argtypes = [wt.HMODULE, wt.LPWSTR, wt.DWORD]
    pattern = re.compile(r"amdhip|hipblas|rocblas|MIOpen|comgr|rocm|amd_|hiprt|amdhip64", re.IGNORECASE)

    candidates: dict[str, str] = {}
    for d in scan_dirs:
        try:
            for name in os.listdir(d):
                if name.lower().endswith(".dll") and pattern.search(name):
                    candidates.setdefault(name, os.path.join(d, name))
        except OSError:
            continue
    out: list[dict[str, Any]] = []
    for name, path in sorted(candidates.items()):
        handle = k32.GetModuleHandleW(name)
        if not handle:
            continue
        buf = ctypes.create_unicode_buffer(2048)
        k32.GetModuleFileNameW(handle, buf, 2048)
        real = buf.value or path
        out.append({
            "name": name,
            "loaded": True,
            "path": redact(real),
            "sha256": sha256_file(real),
        })
    return out


def record_identity(dist_names: list[str]) -> list[dict[str, Any]]:
    from importlib import metadata

    records: list[dict[str, Any]] = []
    for name in dist_names:
        try:
            dist = metadata.distribution(name)
        except Exception:
            records.append({"name": name, "installed": False})
            continue
        entry: dict[str, Any] = {
            "name": dist.metadata.get("Name", name),
            "version": dist.version,
            "installed": True,
        }
        record_path = None
        for f in dist.files or []:
            if str(f).endswith("RECORD"):
                record_path = dist.locate_file(f)
                break
        if record_path and Path(record_path).is_file():
            raw = Path(record_path).read_bytes()
            entry["record_sha256"] = hashlib.sha256(raw).hexdigest()
            entry["record_entries"] = raw.count(b"\n")
        records.append(entry)
    return records


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="FIN01-HW01 ROCm physical sanity")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out", default="")
    ap.add_argument("--run-id", default="")
    args = ap.parse_args(argv)

    root = Path(args.repo_root).resolve()
    REDACTIONS.append((str(root), "<repo>"))
    home = os.environ.get("USERPROFILE") or os.environ.get("HOME") or ""
    if home:
        REDACTIONS.append((home, "<home>"))
    run_id = args.run_id or ("HW01-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-"
                             + hashlib.sha256(os.urandom(16)).hexdigest()[:6])
    out = Path(args.out) if args.out else root / "evidence/FIN001/FIN01/HW/HW01_ROCM102_RUNTIME.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "schema": "FIN01_HW01_ROCM_RUNTIME/v1",
        "run_id": run_id,
        "created_utc": utc_now(),
        "collector": "scripts/fin001/hw/run_hw01_sanity.py",
        "python": {
            "executable": redact(sys.executable),
            "version": sys.version.split()[0],
            "is_venv": sys.prefix != sys.base_prefix,
            "prefix": redact(sys.prefix),
        },
        "host": {"platform": platform.platform(), "machine": platform.machine()},
        "checks": [],
        "verdict": "NOT_RUN",
        "blocked_reason": None,
    }

    def check(test_id: str, ok: bool, detail: str, evidence: Any = None) -> bool:
        entry = {"test_id": test_id, "status": "PASS" if ok else "FAIL", "detail": detail}
        if evidence is not None:
            entry["evidence"] = evidence
        report["checks"].append(entry)
        return ok

    try:
        import torch  # noqa: PLC0415
        import torch.nn.functional as F  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        report["verdict"] = "BLOCKED"
        report["blocked_reason"] = "torch import failed: " + type(exc).__name__ + ": " + str(exc)
        report["traceback"] = traceback.format_exc()[-4000:]
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("BLOCKED: " + report["blocked_reason"])
        print("WROTE " + str(out))
        return 2

    report["torch"] = {
        "version": torch.__version__,
        "hip_version": getattr(torch.version, "hip", None),
        "cuda_version_field": getattr(torch.version, "cuda", None),
        "rocm_sdk_field": getattr(torch.version, "rocmsdk", None),
        "hip_compiler": getattr(torch.version, "hip_compiler", None) if hasattr(torch.version, "hip_compiler") else None,
        "cuda_available": bool(torch.cuda.is_available()),
        "device_count": int(torch.cuda.device_count()) if torch.cuda.is_available() else 0,
        "arch_list": list(getattr(torch.cuda, "get_arch_list", lambda: [])()),
    }

    if not check("torch.version.hip_present", bool(report["torch"]["hip_version"]),
                 "torch.version.hip = " + repr(report["torch"]["hip_version"])):
        report["verdict"] = "FAIL"

    if not torch.cuda.is_available():
        report["verdict"] = "BLOCKED"
        report["blocked_reason"] = "torch.cuda.is_available() is False under a ROCm build"
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("BLOCKED: " + report["blocked_reason"])
        print("WROTE " + str(out))
        return 2

    props = torch.cuda.get_device_properties(0)
    arch = getattr(props, "gcnArchName", "") or ""
    report["device"] = {
        "index": 0,
        "name": props.name,
        "gcn_arch_name": arch,
        "arch_matches_required": arch.startswith(REQUIRED_ARCH),
        "required_arch": REQUIRED_ARCH,
        "total_memory_bytes": int(props.total_memory),
        "multi_processor_count": int(getattr(props, "multi_processor_count", 0)),
    }
    check("device.arch_is_gfx1100", arch.startswith(REQUIRED_ARCH),
          "gcnArchName = " + repr(arch), {"name": props.name, "total_memory_bytes": int(props.total_memory)})

    try:
        free_b, total_b = torch.cuda.mem_get_info()
        report["device"]["mem_info_total_bytes"] = int(total_b)
        report["device"]["mem_info_free_bytes"] = int(free_b)
    except Exception as exc:  # noqa: BLE001
        report["device"]["mem_info_error"] = str(exc)

    dev = torch.device("cuda:0")

    # 1. allocate / write / read roundtrip
    t = torch.arange(0, 4096, dtype=torch.float32, device=dev)
    back = t.cpu()
    ok = bool(torch.equal(back, torch.arange(0, 4096, dtype=torch.float32)))
    check("memory.write_read_roundtrip", ok, "arange(4096) copied back intact",
          {"tensor_device": str(t.device)})

    # 2. FP32 matmul against a CPU float64 reference
    torch.manual_seed(0)
    a = torch.randn(512, 512, device=dev)
    b = torch.randn(512, 512, device=dev)
    c = a @ b
    check("matmul.tensor_on_gpu", str(c.device).startswith("cuda"), "result device = " + str(c.device),
          {"witness_kind": "TORCH_TENSOR_DEVICE"})
    ref = (a.double().cpu() @ b.double().cpu())
    err = float((c.double().cpu() - ref).abs().max().item())
    scale = float(ref.abs().max().item()) + 1e-12
    check("matmul.fp32_matches_cpu_reference", err / scale < 1e-5,
          "relative max abs error = %.3e (tolerance 1e-5)" % (err / scale),
          {"max_abs_error": err, "scale": scale})

    # 3. repeatability on the same inputs
    c2 = a @ b
    check("matmul.repeatable_bitwise", bool(torch.equal(c, c2)), "two identical runs are bitwise equal")

    # 4. FP16
    ah = a.half()
    bh = b.half()
    ch = ah @ bh
    refh = (ah.float().double().cpu() @ bh.float().double().cpu())
    errh = float((ch.float().double().cpu() - refh).abs().max().item())
    check("matmul.fp16_runs_on_gpu", str(ch.device).startswith("cuda") and errh / scale < 5e-2,
          "fp16 relative max abs error = %.3e" % (errh / scale), {"max_abs_error": errh})

    # 5. BF16 (officially supported on gfx1100)
    try:
        ab = a.bfloat16()
        bb = b.bfloat16()
        cb = ab @ bb
        refb = (ab.float().double().cpu() @ bb.float().double().cpu())
        errb = float((cb.float().double().cpu() - refb).abs().max().item())
        check("matmul.bf16_runs_on_gpu", str(cb.device).startswith("cuda") and errb / scale < 1.0e-1,
              "bf16 relative max abs error = %.3e" % (errb / scale), {"max_abs_error": errb})
    except Exception as exc:  # noqa: BLE001
        check("matmul.bf16_runs_on_gpu", False, "bf16 raised " + type(exc).__name__ + ": " + str(exc)[:300])

    # 6. convolution, the operator a layout/table model actually needs
    try:
        x = torch.randn(2, 3, 64, 64, device=dev)
        w = torch.randn(8, 3, 3, 3, device=dev)
        y = F.conv2d(x, w, padding=1)
        yref = F.conv2d(x.double().cpu(), w.double().cpu(), padding=1)
        cerr = float((y.double().cpu() - yref).abs().max().item())
        yscale = float(yref.abs().max().item()) + 1e-12
        check("conv2d.runs_and_matches", str(y.device).startswith("cuda") and cerr / yscale < 1e-4,
              "conv2d relative max abs error = %.3e" % (cerr / yscale), {"max_abs_error": cerr})
    except Exception as exc:  # noqa: BLE001
        check("conv2d.runs_and_matches", False, "conv2d raised " + type(exc).__name__ + ": " + str(exc)[:300])

    # 7. scaled dot product attention, the operator the document VLMs need
    try:
        q = torch.randn(2, 8, 128, 64, device=dev)
        k = torch.randn(2, 8, 128, 64, device=dev)
        v = torch.randn(2, 8, 128, 64, device=dev)
        o = F.scaled_dot_product_attention(q, k, v)
        oref = F.scaled_dot_product_attention(q.double().cpu(), k.double().cpu(), v.double().cpu())
        oerr = float((o.double().cpu() - oref).abs().max().item())
        check("attention.sdpa_runs_and_matches", str(o.device).startswith("cuda") and oerr < 1e-4,
              "sdpa max abs error = %.3e" % oerr, {"max_abs_error": oerr})
    except Exception as exc:  # noqa: BLE001
        check("attention.sdpa_runs_and_matches", False,
              "scaled_dot_product_attention raised " + type(exc).__name__ + ": " + str(exc)[:300])

    # 8. synchronisation and a sustained loop (proves asynchronous queues drain)
    try:
        torch.cuda.synchronize()
        start = dt.datetime.now()
        acc = torch.zeros(1024, 1024, device=dev)
        for _ in range(20):
            acc = acc + (a.repeat(2, 2) * 0.001)
        torch.cuda.synchronize()
        elapsed = (dt.datetime.now() - start).total_seconds()
        check("sync.sustained_loop", True, "20 iterations synchronised in %.3f s" % elapsed,
              {"seconds": elapsed})
    except Exception as exc:  # noqa: BLE001
        check("sync.sustained_loop", False, "loop raised " + type(exc).__name__ + ": " + str(exc)[:300])

    report["memory_peak"] = {
        "max_memory_allocated_bytes": int(torch.cuda.max_memory_allocated()),
        "max_memory_reserved_bytes": int(torch.cuda.max_memory_reserved()),
    }

    scan_dirs = [os.path.join(sys.prefix, "Lib", "site-packages", "_rocm_sdk_libraries", "bin"),
                 os.path.join(sys.prefix, "Lib", "site-packages", "_rocm_sdk_core", "bin"),
                 os.path.join(sys.prefix, "Lib", "site-packages", "torch", "lib"),
                 os.path.join(sys.prefix, "Scripts")]
    report["loaded_runtime_module_scan_dirs"] = [redact(d) for d in scan_dirs]
    report["loaded_runtime_modules"] = loaded_modules(scan_dirs)
    report["package_identity"] = record_identity([
        "rocm-sdk-core", "rocm-sdk-libraries", "rocm-sdk-device-gfx1100",
        "amd-torch-device-gfx1100", "torch", "torchvision", "torchaudio", "rocm",
    ])
    try:
        import rocm_sdk  # noqa: PLC0415

        report["rocm_sdk"] = {"version": getattr(rocm_sdk, "__version__", None)}
    except Exception as exc:  # noqa: BLE001
        report["rocm_sdk"] = {"error": str(exc)[:200]}

    failures = [c["test_id"] for c in report["checks"] if c["status"] != "PASS"]
    if failures:
        report["verdict"] = "FAIL"
        report["blocked_reason"] = "failed checks: " + ", ".join(failures)
    else:
        report["verdict"] = "PASS"

    report["evidence_integrity"] = {
        "bound_to_run_id": True,
        "remote_inference_used": False,
        "synthetic_telemetry": False,
        "stale_cache_used": False,
    }

    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("verdict=" + report["verdict"])
    for c in report["checks"]:
        print("  [%s] %s: %s" % (c["status"], c["test_id"], c["detail"][:160]))
    print("device=" + str(report["device"].get("name")) + " arch=" + str(report["device"].get("gcn_arch_name")))
    print("WROTE " + str(out))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
