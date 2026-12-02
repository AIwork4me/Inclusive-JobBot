"""FIN01.2 F04-A refinement: on the ORIGINAL layout model file, map the AV
against (a) ORT graph-optimization level and (b) RNG seed (data dependence).

Background: the crash reproduces on the original inference.onnx with
seed-20261201 std=1 inputs (differential p0_ib_c0), but NOT on a
re-serialized full-prefix copy with extra promoted outputs - the bug is
sensitive to graph serialization / output-buffer layout. If optimization
level changes the outcome, the trigger is an ORT graph transform (e.g., a
fused subgraph handed to the EP); the seed map characterizes the data
dependence for the upstream reproducer.

Fresh subprocess per probe; no cache, no profiling (the crashing combo).
"""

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
import onnxruntime as opt_rt
import onnxruntime as ort
import subprocess as sp
model, out, seed, optlevel = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
loc = sp.run(["powershell","-NoProfile","-Command",
  "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
  capture_output=True, text=True, timeout=60).stdout.strip()
ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
res={}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.graph_optimization_level={"all":ort.GraphOptimizationLevel.ORT_ENABLE_ALL,
                                 "basic":ort.GraphOptimizationLevel.ORT_ENABLE_BASIC,
                                 "disable":ort.GraphOptimizationLevel.ORT_DISABLE_ALL}[optlevel]
    so.add_provider_for_devices([devs[0]], {})
    s=ort.InferenceSession(model, so)
    rng=np.random.default_rng(seed)
    feed={"im_shape":np.array([[800.0,800.0]],np.float32),
          "image":rng.standard_normal((1,3,800,800)).astype(np.float32),
          "scale_factor":np.array([[1.0,1.0]],np.float32)}
    s.run(None, feed)
    res["rc"]=0
except Exception as e:
    res["rc"]=1; res["err"]=f"{type(e).__name__}: {str(e)[:250]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(seed: int, optlevel: str, workdir: pathlib.Path, tag: str,
        timeout: int = 480) -> dict:
    out = workdir / f"{tag}.json"
    try:
        proc = subprocess.run(
            [str(VENV_PY), "-I", "-c", RUNNER, str(MODEL), str(out),
             str(seed), optlevel],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
            env={**{k: os.environ.get(k, "") for k in
                    ("PATH", "SYSTEMROOT", "TEMP", "USERPROFILE")}})
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        rc = None
    rec = {"tag": tag, "seed": seed, "opt_level": optlevel, "returncode": rc,
           "crash_av": rc in (-1073741819, 3221225477), "timeout": rc is None}
    if out.is_file():
        try:
            rec["inner"] = json.loads(out.read_text(encoding="utf-8"))
        except Exception:
            rec["inner_raw"] = out.read_text(encoding="utf-8")[:250]
    return rec


def main() -> int:
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="f04_opt_"))
    results = []
    # optimization-level map at the known-crashing seed
    for lvl in ("all", "basic", "disable"):
        r = run(20261201, lvl, workdir, f"seed20261201_{lvl}")
        results.append(r)
        print(f"seed=20261201 opt={lvl:7s}: rc={r['returncode']} crash={r['crash_av']}",
              flush=True)
    # seed map at default optimization
    for seed in (4, 7, 42, 20261202):
        r = run(seed, "all", workdir, f"seed{seed}_all")
        results.append(r)
        print(f"seed={seed:<9} opt=all    : rc={r['returncode']} crash={r['crash_av']}",
              flush=True)
    out = OUT_DIR / "F04_LAYOUT_OPT_SEED_MAP.json"
    out.write_text(json.dumps(
        {"schema_version": 1,
         "artifact_id": "FIN012_F04_LAYOUT_OPT_SEED_MAP",
         "generated_utc": utc_now(), "model": "original inference.onnx (no re-serialization)",
         "results": results}, indent=1) + "\n", encoding="utf-8")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
