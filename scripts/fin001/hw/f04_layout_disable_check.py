"""FIN01.2 F04-A closure check: does ORT_DISABLE_ALL actually execute the
layout graph ON the EP (node-attributed), or does it silently fall back to
CPU like mfr/slanet? If EP-attributed, capture numeric parity vs the CPU
reference (preregistered tolerances). Profiling on (B03 method)."""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
MODEL = REPO / ".runtime/mineru/models/MinerU-4_models_onnx/Layout/PP-DocLayoutV2/inference.onnx"
OUT_DIR = REPO / "evidence/FIN001/FIN012"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"

RUNNER = r'''
import json, sys, pathlib
import numpy as np
import onnxruntime as ort
import subprocess as sp
model, out = sys.argv[1], sys.argv[2]
loc = sp.run(["powershell","-NoProfile","-Command",
  "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
  capture_output=True, text=True, timeout=60).stdout.strip()
ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
res={}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    so.enable_profiling=True
    so.profile_file_prefix=str(pathlib.Path(out).with_suffix(".prof"))
    so.add_provider_for_devices([devs[0]], {})
    s=ort.InferenceSession(model, so)
    rng=np.random.default_rng(20261201)
    feed={"im_shape":np.array([[800.0,800.0]],np.float32),
          "image":rng.standard_normal((1,3,800,800)).astype(np.float32),
          "scale_factor":np.array([[1.0,1.0]],np.float32)}
    y=s.run(None, feed)
    prof=json.loads(pathlib.Path(s.end_profiling()).read_text(encoding="utf-8"))
    node_events=[e for e in prof if e.get("cat")=="Node"]
    provs=[str((e.get("args") or {}).get("provider","?")) for e in node_events]
    res["node_accounting"]={"executed_node_events":len(node_events),
                            "providers":sorted(set(provs)),
                            "all_on_amdgpu":bool(node_events) and all(p=="AMDGPUExecutionProvider" for p in provs)}
    # CPU reference parity on the same inputs
    cpu=ort.InferenceSession(model, ort.SessionOptions(), providers=["CPUExecutionProvider"])
    y_ref=cpu.run(None, feed)
    max_err=0.0
    for g,r in zip(y,y_ref):
        gi,ri=np.asarray(g),np.asarray(r)
        if gi.shape!=ri.shape:
            res["parity"]={"shape_mismatch":[list(gi.shape),list(ri.shape)]}; break
        max_err=max(max_err,float(np.abs(gi.astype(np.float64)-ri.astype(np.float64)).max()))
    else:
        res["parity"]={"max_abs":max_err}
    res["rc"]=0
except Exception as e:
    res["rc"]=1; res["err"]=f"{type(e).__name__}: {str(e)[:400]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''


def main() -> int:
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="f04_dis_"))
    out = workdir / "layout_disable_all.json"
    proc = subprocess.run(
        [str(VENV_PY), "-I", "-c", RUNNER, str(MODEL), str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=900,
        env={**{k: os.environ.get(k, "") for k in
                ("PATH", "SYSTEMROOT", "TEMP", "USERPROFILE")}})
    rec = {"returncode": proc.returncode,
           "crash_av": proc.returncode in (-1073741819, 3221225477),
           "stderr_tail": (proc.stderr or "")[-300:]}
    if out.is_file():
        rec["inner"] = json.loads(out.read_text(encoding="utf-8"))
    print(json.dumps(rec, indent=1)[:1200])
    dst = OUT_DIR / "F04_LAYOUT_DISABLE_ALL_ATTRIBUTION.json"
    dst.write_text(json.dumps(
        {"schema_version": 1, "artifact_id": "FIN012_F04_LAYOUT_DISABLE_ALL_ATTRIBUTION",
         "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "question": "does ORT_DISABLE_ALL execute layout ON the EP (node-attributed) with numeric parity?",
         "result": rec}, indent=1) + "\n", encoding="utf-8")
    print("WROTE", dst.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
