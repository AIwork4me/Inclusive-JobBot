"""FIN01.2 F04-C prep (CPU-only): locate dynamic-shape Tile ops in
slanet-plus.onnx and characterize their inputs, to evaluate legal static
specialization or equivalent decompositions.

Also scans PP-FormulaNet_plus-M.onnx for transpose/stride patterns tied to
the 'Shapes are not in standard layout' rejection, and PP-DocLayoutV2 for
op inventory (AV investigation prep). Read-only graph analysis, no GPU.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import onnx

REPO = pathlib.Path(__file__).resolve().parents[3]
BASE = REPO / ".runtime/mineru/models/MinerU-4_models_onnx"
MODELS = {
    "slanet": BASE / "Table/slanet-plus.onnx",
    "mfr": BASE / "MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx",
    "layout": BASE / "Layout/PP-DocLayoutV2/inference.onnx",
}


def dims_of(vi) -> list:
    shape = vi.type.tensor_type.shape
    out = []
    for d in shape.dim:
        out.append(d.dim_value if d.HasField("dim_value") else
                   (d.dim_param if d.HasField("dim_param") else "?"))
    return out


def main() -> int:
    report = {}
    for name, path in MODELS.items():
        if not path.exists():
            report[name] = {"missing": str(path)}
            continue
        m = onnx.load(str(path))
        g = m.graph
        vi = {i.name: i for i in list(g.input) + list(g.value_info)}
        inits = {i.name: list(i.dims) for i in g.initializer}
        ops = {}
        for n in g.node:
            ops.setdefault(n.op_type, 0)
            ops[n.op_type] += 1
        entry = {"ops": dict(sorted(ops.items(), key=lambda kv: -kv[1])),
                 "inputs": {i.name: dims_of(i) for i in g.input},
                 "opset": {o.domain: o.version for o in m.opset_import},
                 "ir_version": m.ir_version}

        if name == "slanet":
            tiles = []
            for n in g.node:
                if n.op_type != "Tile":
                    continue
                inp = n.input[0]
                reps = n.input[1] if len(n.input) > 1 else ""
                rep_info = None
                if reps in inits or any(i.name == reps for i in g.initializer):
                    for init in g.initializer:
                        if init.name == reps:
                            rep_info = list(np.frombuffer(
                                init.raw_data or b"", dtype=np.int64)) if init.raw_data \
                                else list(init.dims)
                src_dims = dims_of(vi[inp]) if inp in vi else (
                    "init" + str(inits.get(inp)) if inp in inits else "?")
                tiles.append({"node": n.name, "input": inp,
                              "input_dims": src_dims,
                              "repeats_input": reps,
                              "repeats_const": rep_info,
                              "outputs": list(n.output)})
            entry["tile_nodes"] = tiles
        if name == "mfr":
            entry["transpose_count"] = ops.get("Transpose", 0)
            entry["reshape_count"] = ops.get("Reshape", 0)
            entry["dynamic_input_dims"] = dims_of(g.input[0])
        report[name] = entry

    out = REPO / "evidence/FIN001/FIN012/F04_GRAPH_INSPECTION.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=str) + "\n",
                   encoding="utf-8")
    for name in report:
        e = report[name]
        if "missing" in e:
            print(name, "MISSING", e["missing"])
            continue
        print(f"{name}: {sum(e['ops'].values())} nodes, {len(e['ops'])} op types, "
              f"inputs={list(e['inputs'])}")
        if "tile_nodes" in e:
            for t in e["tile_nodes"]:
                print("  Tile:", t["input"], t["input_dims"],
                      "repeats:", t["repeats_input"], t["repeats_const"])
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
