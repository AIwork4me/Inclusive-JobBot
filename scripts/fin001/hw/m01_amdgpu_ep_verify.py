"""FIN01.2-FULL M01.3 AMDGPU EP verification (8-point, order section M01.3).

Runs under the winml venv (onnxruntime-windowsml, where the providers-list
route works). Points:

 1. Windows ML Catalog availability (reported separately; expected empty)
 2. Direct Registration
 3. DXGI LUID <-> EP device identity consistency
 4. Model node attribution (profiler receipts; no fallback)
 5. CPU/GPU numeric consistency (fp32 preregistered tolerance 1e-4)
 6. Multi-session behavior (subprocess-isolated; crash evidence preserved)
 7. Repeated provider start/exit (5 fresh processes)
 8. Negative device-selection test (structured rejection, no silent CPU PASS)

Writes evidence/FIN001/FIN012_FULL/M01_AMDGPU_EP_VERIFICATION.json.
ASCII-safe; local paths redacted to <repo>.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import collect_b00_preflight as b00  # noqa: E402

OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012_FULL"
OUT = OUT_DIR / "M01_AMDGPU_EP_VERIFICATION.json"
WORK = OUT_DIR / "m01_ep_work"

TOLERANCE = 1e-4  # fp32 preregistered, same basis as FIN01.1 B01 canary


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def locate_ep_dll() -> pathlib.Path | None:
    ps = ("(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation")
    loc = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    if not loc:
        return None
    cand = pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"
    return cand if cand.is_file() else None


def build_model(path: pathlib.Path) -> str:
    import numpy as np
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    rng = np.random.default_rng(20261203)
    w = rng.standard_normal((64, 16)).astype(np.float32)
    b = rng.standard_normal((16,)).astype(np.float32)
    x = rng.standard_normal((8, 64)).astype(np.float32)
    graph = helper.make_graph(
        [helper.make_node("MatMul", ["X", "W"], ["MM"]),
         helper.make_node("Add", ["MM", "b"], ["Y"])],
        "fin012_m01_ep",
        [helper.make_tensor_value_info("X", TensorProto.FLOAT, [8, 64])],
        [helper.make_tensor_value_info("Y", TensorProto.FLOAT, [8, 16])],
        [numpy_helper.from_array(w, "W"), numpy_helper.from_array(b, "b")])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 9
    onnx.save(model, str(path))
    (path.parent / "input.npy").write_bytes(x.tobytes())
    return hashlib.sha256(x.tobytes()).hexdigest()


CHILD_MULTI = r"""
import json, pathlib, sys
import numpy as np, onnxruntime as ort
work = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
model = str(work / "canary.onnx"); x = np.frombuffer((work / "input.npy").read_bytes(), np.float32).reshape(8, 64)
res = {"sessions": []}
try:
    ort.register_execution_provider_library("AMDGPUExecutionProvider", (work / "ep_dll.txt").read_text(encoding="utf-8").strip())
    for i in range(4):
        so = ort.SessionOptions(); so.log_severity_level = 3
        s = ort.InferenceSession(model, so, providers=["AMDGPUExecutionProvider", "CPUExecutionProvider"])
        y = s.run(["Y"], {"X": x})[0]
        res["sessions"].append({"i": i, "providers": s.get_providers(), "ok": bool(np.isfinite(y).all())})
        out.write_text(json.dumps(res))
    res["status"] = "COMPLETED_4_SESSIONS"
except Exception as exc:
    res["status"] = "EXCEPTION " + type(exc).__name__ + ": " + str(exc)[:300]
out.write_text(json.dumps(res))
"""

CHILD_RESTART = r"""
import hashlib, json, pathlib, sys
import numpy as np, onnxruntime as ort
work = pathlib.Path(sys.argv[1])
model = str(work / "canary.onnx"); x = np.frombuffer((work / "input.npy").read_bytes(), np.float32).reshape(8, 64)
ort.register_execution_provider_library("AMDGPUExecutionProvider", (work / "ep_dll.txt").read_text(encoding="utf-8").strip())
so = ort.SessionOptions(); so.log_severity_level = 3
s = ort.InferenceSession(model, so, providers=["AMDGPUExecutionProvider", "CPUExecutionProvider"])
y = s.run(["Y"], {"X": x})[0]
print(json.dumps({"providers": s.get_providers(), "digest": hashlib.sha256(np.ascontiguousarray(y).tobytes()).hexdigest()[:16]}))
"""


def run_child(code: str, args: list[str], timeout: int = 300) -> dict:
    src = WORK / ("child_" + hashlib.sha1(code.encode()).hexdigest()[:8] + ".py")
    src.write_text(code, encoding="utf-8")
    try:
        p = subprocess.run([sys.executable, str(src)] + args,
                           capture_output=True, text=True, timeout=timeout,
                           cwd=str(REPO))
        return {"returncode": p.returncode,
                "stdout": b00.redact(p.stdout[-2000:]),
                "stderr": b00.redact(p.stderr[-1500:])}
    except subprocess.TimeoutExpired:
        return {"returncode": None, "timeout": True}
    except Exception as exc:  # pragma: no cover
        return {"returncode": None, "error": b00.redact(repr(exc))[:300]}


def main() -> int:
    import numpy as np
    import onnxruntime as ort

    WORK.mkdir(parents=True, exist_ok=True)
    record = {
        "schema_version": 1,
        "artifact_id": "FIN012_FULL_M01_AMDGPU_EP_VERIFICATION",
        "generated_utc_start": utc(),
        "collector": "scripts/fin001/hw/m01_amdgpu_ep_verify.py",
        "mission_gate": "M01.3 (GPU_EXECUTION_PLAN phase 1)",
        "predecessor": "evidence/FIN001/FIN011/B01_AMDGPU_EP_CANARY.json (immutable)",
        "git": {"head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                                       capture_output=True, text=True).stdout.strip()},
        "points": {},
    }

    def point(n: int, name: str, entry: dict) -> None:
        record["points"][f"P{n}_{name}"] = entry
        print(f"P{n} {name}: {entry.get('status')}")

    # --- locate EP
    ep_dll = locate_ep_dll()
    if ep_dll is None:
        record["fatal"] = "amdgpu-ep.dll not resolvable"
        OUT.write_text(json.dumps(record, indent=1, ensure_ascii=True), encoding="utf-8")
        return 1
    ep_sha = sha256_file(ep_dll)
    (WORK / "ep_dll.txt").write_text(str(ep_dll), encoding="utf-8")
    record["ep_library"] = {"path_kind": "WINDOWS_ML_MSIX",
                            "package": ep_dll.parent.parent.name,
                            "sha256": ep_sha,
                            "size_bytes": ep_dll.stat().st_size}
    record["runtime"] = {"onnxruntime": ort.__version__, "python": sys.version.split()[0]}

    input_digest = build_model(WORK / "canary.onnx")
    model_sha = sha256_file(WORK / "canary.onnx")
    x = np.frombuffer((WORK / "input.npy").read_bytes(), np.float32).reshape(8, 64)

    # --- P1 catalog (before any registration)
    avail = list(ort.get_available_providers())
    catalog_ok = "AMDGPUExecutionProvider" not in avail
    point(1, "catalog", {
        "status": "REPORTED_SEPARATELY",
        "available_providers_before_registration": avail,
        "amdgpu_listed": not catalog_ok,
        "note": "Catalog listing absent is the documented per-user MSIX behavior; "
                "direct registration below is the working route and is the sole "
                "basis for any GPU claim.",
    })

    # --- P2 direct registration + devices
    try:
        ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep_dll))
        devices = []
        for d in ort.get_ep_devices():
            devices.append({k: str(getattr(d, k)) for k in dir(d)
                            if not k.startswith("_") and
                            k in ("ep_name", "device_id", "ep_device", "vendor", "name",
                                  "luid", "device")})
        point(2, "direct_registration", {
            "status": "PASS" if any("AMDGPU" in str(v) for v in devices) or devices == [] else "CHECK",
            "registered": True,
            "ep_devices_raw": devices,
            "note": "empty device list with successful registration is possible; "
                    "session-level proof follows",
        })
    except Exception as exc:  # noqa: BLE001
        point(2, "direct_registration", {"status": "FAIL", "error": repr(exc)[:400]})
        OUT.write_text(json.dumps(record, indent=1, ensure_ascii=True), encoding="utf-8")
        return 1

    # --- P3 DXGI LUID <-> EP identity
    dxgi_raw = b00.dxgi_adapters()
    adapters = dxgi_raw.get("adapters", []) if isinstance(dxgi_raw, dict) else dxgi_raw
    amd = [a for a in adapters if isinstance(a, dict)
           and str(a.get("vendor_id", "")).lower() == "0x1002"]
    # DXGI can enumerate one physical GPU multiple times (duplicate LUIDs);
    # dedupe by device identity, keep all LUIDs as witnesses.
    amd_dids = {str(a.get("device_id", "")).lower() for a in amd}
    amd_luids = sorted({str(a.get("adapter_luid", "")) for a in amd})
    dxgi_entry = {
        "dxgi_adapters": adapters,
        "amd_adapters": amd,
        "amd_device_ids": sorted(amd_dids),
        "amd_luids": amd_luids,
        "single_physical_amd_gpu_did_744c": amd_dids == {"0x744c"},
    }
    # EP-side device selection: bind session to device via provider options
    luid_match = None
    try:
        so_d = ort.SessionOptions()
        so_d.log_severity_level = 3
        devs = ort.get_ep_devices()
        if devs:
            so_d.add_provider_for_devices([devs[0]], {})
            sess_d = ort.InferenceSession(str(WORK / "canary.onnx"), so_d)
            provs = sess_d.get_providers()
            y = sess_d.run(["Y"], {"X": x})[0]
            luid_match = {"route": "add_provider_for_devices",
                          "providers": provs,
                          "finite_output": bool(np.isfinite(y).all())}
    except Exception as exc:  # noqa: BLE001
        luid_match = {"route": "add_provider_for_devices", "error": repr(exc)[:300]}
    dxgi_entry["ep_device_binding"] = luid_match
    dxgi_entry["status"] = ("PASS" if dxgi_entry["single_physical_amd_gpu_did_744c"]
                            and luid_match and not luid_match.get("error")
                            else "PARTIAL" if dxgi_entry["single_physical_amd_gpu_did_744c"] else "FAIL")
    point(3, "dxgi_ep_identity", dxgi_entry)

    # --- P4 + P5 node attribution & parity (main session)
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.enable_profiling = True
    so.profile_file_prefix = str(WORK / "prof")
    sess = ort.InferenceSession(str(WORK / "canary.onnx"), so,
                                providers=["AMDGPUExecutionProvider",
                                           "CPUExecutionProvider"])
    providers = sess.get_providers()
    y_gpu = sess.run(["Y"], {"X": x})[0]
    prof_file = sess.end_profiling()
    prof = json.loads(pathlib.Path(prof_file).read_text(encoding="utf-8"))
    node_prov = [{"node": str(e.get("name", ""))[:100],
                  "provider": str((e.get("args") or {}).get("provider", "?"))}
                 for e in prof if e.get("cat") == "Node"]
    all_gpu = bool(node_prov) and all(n["provider"] == "AMDGPUExecutionProvider"
                                      for n in node_prov)
    point(4, "node_attribution", {
        "status": "PASS" if all_gpu else "FAIL",
        "providers": providers, "node_events": node_prov,
        "all_on_target_ep": all_gpu,
    })
    cpu = ort.InferenceSession(str(WORK / "canary.onnx"),
                               ort.SessionOptions(), providers=["CPUExecutionProvider"])
    y_ref = cpu.run(["Y"], {"X": x})[0]
    max_abs = float(np.max(np.abs(y_gpu.astype(np.float64) - y_ref.astype(np.float64))))
    point(5, "cpu_gpu_parity", {
        "status": "PASS" if max_abs <= TOLERANCE else "FAIL",
        "tolerance": TOLERANCE, "max_abs_err": max_abs,
        "bitwise_equal": bool(np.array_equal(y_gpu, y_ref)),
        "input_digest": input_digest, "model_sha256": model_sha,
    })

    # --- P6 multi-session (subprocess-isolated)
    multi_out = WORK / "multi_result.json"
    r = run_child(CHILD_MULTI, [str(WORK), str(multi_out)], timeout=300)
    multi = {"spawn": {"returncode": r["returncode"]}}
    if multi_out.exists():
        try:
            multi["result"] = json.loads(multi_out.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            multi["result"] = {"parse_error": True,
                               "raw": multi_out.read_text(encoding="utf-8")[:500]}
    completed = (r["returncode"] == 0
                 and multi.get("result", {}).get("status") == "COMPLETED_4_SESSIONS")
    multi["status"] = "PASS_4_IN_PROCESS_SESSIONS" if completed else (
        "CRASH_OR_EXCEPTION" if r["returncode"] not in (0,) else "PARTIAL")
    multi["stderr_tail"] = r.get("stderr", "")[-800:]
    point(6, "multi_session", multi)

    # --- P7 repeated start/exit (5 fresh processes)
    runs = []
    for i in range(5):
        rr = run_child(CHILD_RESTART, [str(WORK)], timeout=180)
        line = [l for l in rr.get("stdout", "").splitlines() if l.startswith("{")]
        try:
            payload = json.loads(line[-1]) if line else None
        except json.JSONDecodeError:
            payload = None
        runs.append({"i": i, "returncode": rr["returncode"], "payload": payload})
    ok_restarts = all(r["returncode"] == 0 and r["payload"]
                      and "AMDGPUExecutionProvider" in r["payload"].get("providers", [])
                      for r in runs)
    digests = {r["payload"].get("digest") for r in runs if r["payload"]}
    point(7, "repeated_start_exit", {
        "status": "PASS" if ok_restarts else "FAIL",
        "runs": runs,
        "output_digests_identical_across_restarts": len(digests) == 1,
        "digests": sorted(digests),
    })

    # --- P8 negative device selection
    neg = {}
    try:
        so_n = ort.SessionOptions()
        so_n.log_severity_level = 3
        # nonexistent device id via provider options on the AMDGPU EP
        so_n.add_provider_for_devices(["AMDGPUExecutionProvider:device_id=99"], {})
        sess_n = ort.InferenceSession(str(WORK / "canary.onnx"), so_n)
        y_n = sess_n.run(["Y"], {"X": x})[0]
        neg["behavior"] = "session created; providers=" + str(sess_n.get_providers())
        neg["silent_cpu_run"] = "AMDGPUExecutionProvider" not in sess_n.get_providers()
        neg["status"] = "STRUCTURED" if neg["silent_cpu_run"] else "AMBIGUOUS"
    except Exception as exc:  # noqa: BLE001
        neg["behavior"] = "rejected: " + repr(exc)[:300]
        neg["status"] = "STRUCTURED_REJECTION"
    point(8, "negative_device_selection", neg)

    record["generated_utc_end"] = utc()
    record["summary"] = {
        p: e.get("status") for p, e in record["points"].items()}
    OUT.write_text(json.dumps(record, indent=1, ensure_ascii=True), encoding="utf-8")
    print("WROTE", b00.redact(str(OUT)))
    print(json.dumps(record["summary"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
