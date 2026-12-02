"""FIN01.2 F04-A differential: isolate the layout native-AV trigger.

Historical B03 layout probe (crashes): enable_profiling=True, inputs
standard_normal (mean 0, std 1), provider options {} (no cache).
FIN012 minimizer probe (does NOT crash): no profiling, inputs 0.45+0.1*std,
provider options {cache_dir}.

Fresh subprocess per combination; record rc (0xC0000005 = -1073741819).
"""

from __future__ import annotations

import datetime as dt
import itertools
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
MODEL = REPO / ".runtime/mineru/models/MinerU-4_models_onnx/Layout/PP-DocLayoutV2/inference.onnx"
CACHE = REPO / ".runtime/fin001/f03_migx_cache"
OUT_DIR = REPO / "evidence/FIN001/FIN012"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"

RUNNER = r'''
import json, sys, pathlib
import numpy as np
import onnxruntime as ort
import subprocess as sp
model, out, cache, profiling, inputmode, use_cache = sys.argv[1:7]
loc = sp.run(["powershell","-NoProfile","-Command",
  "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
  capture_output=True, text=True, timeout=60).stdout.strip()
ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
res={}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    if profiling=="1":
        so.enable_profiling=True
        so.profile_file_prefix=str(pathlib.Path(out).with_suffix(".prof"))
    opts={"cache_dir":cache} if use_cache=="1" else {}
    so.add_provider_for_devices([devs[0]], opts)
    s=ort.InferenceSession(model, so)
    rng=np.random.default_rng(20261201)
    if inputmode=="b03":
        feed={"im_shape":np.array([[800.0,800.0]],np.float32),
              "image":rng.standard_normal((1,3,800,800)).astype(np.float32),
              "scale_factor":np.array([[1.0,1.0]],np.float32)}
    else:
        feed={"im_shape":np.array([[800.0,800.0]],np.float32),
              "image":(rng.standard_normal((1,3,800,800))*0.1+0.45).astype(np.float32),
              "scale_factor":np.array([[1.0,1.0]],np.float32)}
    s.run(None, feed)
    res["rc"]=0
except Exception as e:
    res["rc"]=1; res["err"]=f"{type(e).__name__}: {str(e)[:300]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(profiling: str, inputmode: str, use_cache: str, workdir, tag) -> dict:
    out = workdir / f"{tag}.json"
    proc = subprocess.run(
        [str(VENV_PY), "-I", "-c", RUNNER, str(MODEL), str(out), str(CACHE),
         profiling, inputmode, use_cache],
        capture_output=True, text=True, timeout=900,
        env={**{k: os.environ.get(k, "") for k in
                ("PATH", "SYSTEMROOT", "TEMP", "USERPROFILE")}})
    rec = {"tag": tag, "profiling": profiling, "input": inputmode,
           "cache": use_cache, "returncode": proc.returncode,
           "crash_av": proc.returncode == -1073741819}
    if out.is_file():
        rec["inner"] = json.loads(out.read_text(encoding="utf-8"))
    return rec


def main() -> int:
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="f04_diff_"))
    results = []
    for profiling, inputmode, use_cache in itertools.product("01", "b03", "01"):
        tag = f"p{profiling}_i{inputmode[:2]}_c{use_cache}"
        r = run(profiling, inputmode, use_cache, workdir, tag)
        results.append(r)
        print(f"{tag}: rc={r['returncode']} crash={r['crash_av']}", flush=True)
    out = OUT_DIR / "F04_LAYOUT_DIFFERENTIAL.json"
    out.write_text(json.dumps(
        {"schema_version": 1, "artifact_id": "FIN012_F04_LAYOUT_DIFFERENTIAL",
         "generated_utc": utc_now(),
         "model": "PP-DocLayoutV2/inference.onnx",
         "factors": ["enable_profiling", "input distribution", "cache_dir option"],
         "results": results}, indent=1) + "\n", encoding="utf-8")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
