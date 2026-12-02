"""FIN01.2 F04-B/C: reproduce and localize the mfr layout rejection and the
slanet dynamic-shape parse failure on the AMDGPU EP.

mfr (PP-FormulaNet_plus-M): MIGraphX check_shapes.hpp 'standard: loop:
Shapes are not in standard layout' - expected at RUN time; we capture the
exact failing stage (session creation vs first inference) and the full error.

slanet (slanet-plus): 'PARSE_TILE: dynamic shape is not supported' -
expected at PARSE time (session creation). We additionally attempt:
  (a) the model as-is on EP (capture the error),
  (b) graph rewrites, each separately recorded and each semantics-preserving
      candidate only REPORTED here - no rewrite is adopted without its own
      equivalence evidence (mission F04-D):
      - Loop unrolling is NOT attempted (unbounded risk); instead we record
        the Loop's body op inventory for upstream reporting.

Fresh subprocess per probe. Deterministic inputs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[3]
BASE = REPO / ".runtime/mineru/models/MinerU-4_models_onnx"
MODELS = {
    "mfr": BASE / "MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx",
    "slanet": BASE / "Table/slanet-plus.onnx",
}
CACHE = REPO / ".runtime/fin001/f03_migx_cache"
OUT_DIR = REPO / "evidence/FIN001/FIN012"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"

RUNNER = r'''
import json, sys, pathlib
import numpy as np
import onnxruntime as ort
import subprocess as sp
model, out, cache = sys.argv[1], sys.argv[2], sys.argv[3]
loc = sp.run(["powershell","-NoProfile","-Command",
  "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
  capture_output=True, text=True, timeout=60).stdout.strip()
ep = pathlib.Path(loc)/"ExecutionProvider"/"amdgpu-ep.dll"
ort.register_execution_provider_library("AMDGPUExecutionProvider", str(ep))
devs=[d for d in ort.get_ep_devices() if d.ep_name=="AMDGPUExecutionProvider"]
res={"stage":None}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.add_provider_for_devices([devs[0]], {"cache_dir": cache})
    res["stage"]="session_creation"
    s=ort.InferenceSession(model, so)
    res["stage"]="input_probe"
    rng=np.random.default_rng(9)
    feeds={}
    for i in s.get_inputs():
        dims=[]
        for d in i.shape:
            dims.append(d if isinstance(d,int) else (3 if "encoder/image" in i.name or i.name=="x" else 1))
        feeds[i.name]=(rng.standard_random() if False else rng.standard_normal(dims)*0.1+0.45).astype(np.float32)
    res["stage"]="first_inference"
    s.run(None, feeds)
    res["stage"]="completed"; res["rc"]=0
except Exception as e:
    res["rc"]=1; res["stage_error"]=f"{type(e).__name__}: {str(e)[:600]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def probe(model: pathlib.Path, workdir: pathlib.Path, tag: str) -> dict:
    out = workdir / f"{tag}.json"
    proc = subprocess.run(
        [str(VENV_PY), "-I", "-c", RUNNER, str(model), str(out), str(CACHE)],
        capture_output=True, text=True, timeout=900,
        env={**{k: os.environ.get(k, "") for k in
                ("PATH", "SYSTEMROOT", "TEMP", "USERPROFILE")}})
    rec = {"tag": tag, "model": model.name, "returncode": proc.returncode,
           "crash_av": proc.returncode == -1073741819}
    if out.is_file():
        try:
            rec["inner"] = json.loads(out.read_text(encoding="utf-8"))
        except Exception:
            rec["inner_raw"] = out.read_text(encoding="utf-8")[:300]
    rec["stderr_tail"] = (proc.stderr or "")[-400:]
    return rec


def loop_inventory(model: pathlib.Path) -> dict:
    import onnx
    m = onnx.load(str(model))
    loops = []
    for n in m.graph.node:
        if n.op_type == "Loop":
            body_ops = [b.op_type for b in n.attribute[0].g.node] \
                if n.attribute else []
            loops.append({"name": n.name, "body_op_types": body_ops[:30],
                          "inputs": list(n.input), "outputs": list(n.output)})
    return {"loop_count": len(loops), "loops": loops}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="mfr,slanet")
    args = ap.parse_args()
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="f04_bc_"))
    results = {}
    for name in args.models.split(","):
        model = MODELS[name]
        if not model.exists():
            results[name] = {"missing": str(model)}
            continue
        r = probe(model, workdir, name)
        if name == "slanet":
            r["graph_loop_inventory"] = loop_inventory(model)
        results[name] = r
        print(name, "->", json.dumps({k: r.get(k) for k in
                                      ("returncode", "crash_av", "inner")})[:300],
              flush=True)
    out = OUT_DIR / "F04_MFR_SLANET_REPRO.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"schema_version": 1,
         "artifact_id": "FIN012_F04_MFR_SLANET_REPRO",
         "generated_utc": utc_now(), "results": results},
        indent=1) + "\n", encoding="utf-8")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
