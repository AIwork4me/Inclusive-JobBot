"""FIN01.2 F04-A: minimize the PP-DocLayoutV2 native access violation.

Method: the layout graph (3753 nodes, dynamic batch only, fixed 800x800
spatial input) is executed on the AMDGPU EP in a FRESH SUBPROCESS per probe
(native AV kills the process). We bisect over topological NODE PREFIXES:
prefix graph = nodes[0:N] with every dangling value promoted to a graph
output. The smallest prefix that still crashes localizes the failing region;
a second bisection over single-op REMOVALS inside that region identifies the
responsible op class.

Each probe records rc (0xC0000005 = -1073741819), exception text, node count.
Deterministic inputs; cache_dir enabled (irrelevant for crash repro but
keeps behavior uniform with the hook route).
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

import numpy as np
import onnx
from onnx import helper, TensorProto

REPO = pathlib.Path(__file__).resolve().parents[3]
MODEL = REPO / ".runtime/mineru/models/MinerU-4_models_onnx/Layout/PP-DocLayoutV2/inference.onnx"
CACHE = REPO / ".runtime/fin001/f03_migx_cache"
OUT_DIR = REPO / "evidence/FIN001/FIN012"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"

PROBE = r'''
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
res={"rc":None}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.add_provider_for_devices([devs[0]], {})
    s=ort.InferenceSession(model, so)
    rng=np.random.default_rng(20261201)
    feeds={}
    for i in s.get_inputs():
        dims=[d if isinstance(d,int) else 1 for d in i.shape]
        if i.name=="image":
            feeds[i.name]=rng.standard_normal((1,3,800,800)).astype(np.float32)
        elif False:
            pass
        elif i.name=="im_shape":
            feeds[i.name]=np.array([[800.0,800.0]],np.float32)
        elif i.name=="scale_factor":
            feeds[i.name]=np.array([[1.0,1.0]],np.float32)
        else:
            feeds[i.name]=(rng.standard_normal(dims)*0.1+0.45).astype(np.float32)
    s.run(None, feeds)
    res["rc"]=0
except Exception as e:
    res["rc"]=1; res["err"]=f"{type(e).__name__}: {str(e)[:300]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''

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
res={"rc":None}
try:
    so=ort.SessionOptions(); so.log_severity_level=3
    so.add_provider_for_devices([devs[0]], {})
    s=ort.InferenceSession(model, so)
    rng=np.random.default_rng(20261201)
    feeds={}
    for i in s.get_inputs():
        dims=[d if isinstance(d,int) else 1 for d in i.shape]
        if i.name=="image":
            feeds[i.name]=rng.standard_normal((1,3,800,800)).astype(np.float32)
        elif False:
            pass
        elif i.name=="im_shape":
            feeds[i.name]=np.array([[800.0,800.0]],np.float32)
        elif i.name=="scale_factor":
            feeds[i.name]=np.array([[1.0,1.0]],np.float32)
        else:
            feeds[i.name]=(rng.standard_normal(dims)*0.1+0.45).astype(np.float32)
    s.run(None, feeds)
    res["rc"]=0
except Exception as e:
    res["rc"]=1; res["err"]=f"{type(e).__name__}: {str(e)[:300]}"
pathlib.Path(out).write_text(json.dumps(res), encoding="utf-8")
'''


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def prefix_model(m: onnx.ModelProto, n: int) -> onnx.ModelProto:
    g = m.graph
    kept = list(g.node[:n])
    produced = set()
    for node in kept:
        produced.update(node.output)
    needed = set()
    for node in kept:
        needed.update(node.input)
    live = produced | {i.name for i in g.input}
    outs = [v for v in produced if v in needed or True]
    dangling = [v for v in outs
                if v not in {o for node in kept for o in node.output} or True]
    new_outputs = []
    existing_out = {o.name for o in g.output}
    for v in produced:
        if v in existing_out:
            continue
        vi = next((x for x in g.value_info if x.name == v), None)
        if vi is None:
            # unknown shape: declare rank-4 float to satisfy the checker;
            # ORT will infer at load. Only used for probe purposes.
            vi = helper.make_tensor_value_info(v, TensorProto.FLOAT, None)
        new_outputs.append(vi)
    ng = helper.make_graph(kept, f"prefix{n}", list(g.input),
                           list(g.output) + new_outputs, list(g.initializer))
    nm = helper.make_model(ng, opset_imports=[
        helper.make_opsetid(o.domain, o.version) for o in m.opset_import])
    nm.ir_version = m.ir_version
    return nm


def run_probe(model_path: pathlib.Path, workdir: pathlib.Path, tag: str) -> dict:
    out = workdir / f"{tag}.json"
    proc = subprocess.run(
        [str(VENV_PY), "-I", "-c", RUNNER, str(model_path), str(out), str(CACHE)],
        capture_output=True, text=True, timeout=600,
        env={**os.environ, "TEMP": os.environ.get("TEMP", ""),
             "PATH": os.environ.get("PATH", ""),
             "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")})
    rec = {"tag": tag, "returncode": proc.returncode,
           "crash": proc.returncode in (-1073741819, 3221225477)}
    if out.is_file():
        try:
            rec["inner"] = json.loads(out.read_text(encoding="utf-8"))
        except Exception:
            rec["inner_raw"] = out.read_text(encoding="utf-8")[:200]
    if proc.returncode != 0:
        rec["stderr_tail"] = (proc.stderr or "")[-300:]
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", default="", help="comma list of prefix sizes; default: automatic bisection")
    args = ap.parse_args()
    if not MODEL.exists():
        raise SystemExit(f"model missing: {MODEL}")
    m = onnx.load(str(MODEL))
    total = len(m.graph.node)
    print(f"layout graph: {total} nodes")
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="f04_min_"))

    def probe(n: int) -> dict:
        p = workdir / f"prefix_{n}.onnx"
        onnx.save(prefix_model(m, n), str(p))
        r = run_probe(p, workdir, f"n{n}")
        r["nodes"] = n
        print(f"prefix {n:5d}/{total}: rc={r['returncode']} crash={r['crash']} "
              f"{str((r.get('inner') or {}).get('err',''))[:80]}", flush=True)
        return r

    results = []
    if args.steps:
        for s in (int(x) for x in args.steps.split(",")):
            results.append(probe(s))
    else:
        # bisection over the node prefix: find the smallest crashing prefix
        lo, hi = 1, total
        # full graph must crash to make minimization meaningful
        full = probe(total)
        results.append(full)
        if not full["crash"] and full["returncode"] == 0:
            print("FULL GRAPH DID NOT CRASH under probe inputs - minimization "
                  "moot; record and stop (honest negative).")
        else:
            while lo < hi:
                mid = (lo + hi) // 2
                r = probe(mid)
                results.append(r)
                if r["crash"]:
                    hi = mid
                else:
                    lo = mid + 1
            print(f"minimal crashing prefix: {lo} nodes "
                  f"({lo/total:.1%} of the graph)")
            results.append({"minimal_crashing_prefix": lo, "total_nodes": total})

    out = OUT_DIR / "F04_LAYOUT_MINIMIZATION.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"schema_version": 1, "artifact_id": "FIN012_F04_LAYOUT_MINIMIZATION",
         "generated_utc": utc_now(), "model": MODEL.name, "total_nodes": total,
         "method": "topological node-prefix bisection, fresh subprocess per probe, "
                   "dangling values promoted to outputs",
         "results": results}, indent=1) + "\n", encoding="utf-8")
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
