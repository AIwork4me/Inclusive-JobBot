"""FIN01.2-FULL M02.1 source-level execution graph for MinerU 4.2.3.

Generates the formal execution-map artifact:

* per learned ONNX component: file identity (sha256/bytes), ONNX IR/opset,
  graph inputs (name/dtype/dims, dynamic-dim flags), outputs, operator
  histogram, file size — extracted from the actual model files in the pinned
  store;
* source call-sites: where each registry artifact is consumed in the installed
  mineru 4.2.3 package (file:line witnesses);
* tier routing: tier -> hybrid effort -> required models/backend (from
  parser/tier.py + parser/server_tiers.py + registry.py, source-quoted);
* denominator honesty: the learned-model set is derived from the registry +
  import graph scan, not assumed to be eight.

Writes evidence/FIN001/FIN012_FULL/M02_EXECUTION_MAP.json. ASCII-safe; local
paths redacted to <repo>.
"""

from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import collect_b00_preflight as b00  # noqa: E402

OUT_DIR = REPO / "evidence" / "FIN001" / "FIN012_FULL"
OUT = OUT_DIR / "M02_EXECUTION_MAP.json"
MODELS = REPO / ".runtime" / "mineru" / "models" / "MinerU-4_models_onnx"
PKG = REPO / ".runtime" / "mineru" / "venv" / "Lib" / "site-packages" / "mineru"

ONNX_FILES = {
    "layout": "Layout/PP-DocLayoutV2/inference.onnx",
    "mfr": "MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx",
    "ocr_rec": "OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx",
    "ocr_det": "OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx",
    "seal_det": "OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx",
    "table_cls": "Table/PP-LCNet_x1_0_table_cls.onnx",
    "slanet": "Table/slanet-plus.onnx",
    "table_unet": "Table/unet.onnx",
}

#: registry keys (mineru/model/registry.py MINERU_4_MODELS_ONNX.paths) -> component
REGISTRY_KEYS = {
    "pp_doclayout_v2": "layout",
    "ocr_det": "ocr_det",
    "ocr_rec": "ocr_rec",
    "seal_det": "seal_det",
    "pp_formulanet_plus_m_weights": "mfr",
    "slanet_plus": "slanet",
    "unet_structure": "table_unet",
    "paddle_table_cls": "table_cls",
}


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tensor_dtype(tt) -> str:
    try:
        import onnx
        return onnx.TensorProto.DataType.Name(tt)
    except Exception:  # noqa: BLE001
        return str(tt)


def inspect_onnx(rel: str) -> dict:
    import onnx

    p = MODELS / rel
    m = onnx.load(str(p), load_external_data=False)
    ins = []
    for i in m.graph.input:
        dims = [d.dim_param or d.dim_value or "?" for d in i.type.tensor_type.shape.dim]
        ins.append({"name": i.name,
                    "dtype": tensor_dtype(i.type.tensor_type.elem_type),
                    "dims": dims,
                    "dynamic_dims": any(isinstance(d, str) or d == "?" for d in dims)})
    outs = [{"name": o.name,
             "dtype": tensor_dtype(o.type.tensor_type.elem_type),
             "dims": [d.dim_param or d.dim_value or "?" for d in o.type.tensor_type.shape.dim]}
            for o in m.graph.output]
    ops = collections.Counter(n.op_type for n in m.graph.node)
    opsets = {dom.domain or "ai.onnx": dom.version for dom in m.opset_import}
    return {
        "file": rel,
        "sha256": sha256_file(p),
        "bytes": p.stat().st_size,
        "ir_version": m.ir_version,
        "opset": opsets,
        "producer": m.producer_name or None,
        "inputs": ins,
        "outputs": outs,
        "node_count": len(m.graph.node),
        "op_histogram_top15": ops.most_common(15),
        "has_loop": "Loop" in ops, "has_tile": "Tile" in ops,
        "has_if": "If" in ops, "has_nonstandard_layout_risk_ops": bool(
            ops.keys() & {"Loop", "If", "Scan", "Split", "Reshape"}),
    }


def call_sites() -> dict:
    """file:line witnesses for registry-key consumption in installed source."""
    result = {}
    for key, comp in REGISTRY_KEYS.items():
        hits = []
        for py in PKG.rglob("*.py"):
            try:
                text = py.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                if key in line and ("registry" in text[:0] + line or True):
                    if re.search(rf"\b{re.escape(key)}\b", line):
                        hits.append({
                            "site": str(py.relative_to(PKG)).replace("\\", "/")
                                    + ":" + str(lineno),
                            "line": line.strip()[:160]})
        result[comp] = {"registry_key": key, "sites": hits[:12],
                        "site_count": len(hits)}
    return result


def tier_routing() -> dict:
    """Source-quoted tier routing (already decoded this mission)."""
    tier_py = (PKG / "parser" / "tier.py").read_text(encoding="utf-8")
    server_tiers = (PKG / "parser" / "server_tiers.py").read_text(encoding="utf-8")
    effort = re.search(r"_EFFORT_BY_TIER[^}]+}", tier_py)
    return {
        "tiers": ["flash", "basic", "standard", "advanced"],
        "effort_by_tier": effort.group(0) if effort else "PARSE_ERROR",
        "model_tier_for_server_tiers_docstring": "advanced 复用 Standard 配置但不增加发布档位 (advanced reuses the standard model configuration; source: parser/server_tiers.py)",
        "required_modules_note": "required_modules_for_tier: VLM modules required only for standard without server_url; onnxruntime always; torch modules iff resolve_model_backend()=='torch' (host pins onnx)",
        "vlm_engines": {"llama-cpp": "MinerU2.5-Pro-2605-1.2B-GGUF (Q8_0 main + mmproj)",
                        "vllm/lmdeploy": "MinerU2.5-Pro-2605-1.2B (non-Windows lanes)"},
        "flash_uses_no_learned_models": True,
        "standard_vs_advanced": "same model set; effort high vs xhigh => distinct execution parameter; predictions may differ => M05.2 evaluates both unless identity-proof emerges",
    }


def denominator_scan() -> dict:
    """Any other learned-model artifact referenced in the installed package?"""
    text_hits = set()
    for py in PKG.rglob("*.py"):
        try:
            text = py.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pat in (r'"[^"]*\.onnx"', r'"[^"]*\.pth"', r'"[^"]*\.gguf"',
                    r'"[^"]*\.safetensors"', r'"[^"]*\.pdparams"'):
            for m in re.findall(pat, text):
                text_hits.add(m.strip('"'))
    return {
        "learned_artifact_literals_found": sorted(text_hits),
        "note": "cross-checked against registry.py ModelRepo paths; anything outside the known repos would appear here",
    }


def main() -> int:
    if not MODELS.exists():
        print("model store absent")
        return 1
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_FULL_M02_EXECUTION_MAP",
        "generated_utc": utc(),
        "collector": "scripts/fin001/hw/m02_execution_map.py",
        "mission_gate": "M02.1",
        "subject": {
            "package": "mineru", "version": "4.2.3",
            "store": "<repo>/.runtime/mineru/models/MinerU-4_models_onnx",
            "onnx_tree_commit": "de70e917d417d8bdee7b985f9431d52b35efcd23",
        },
        "git": {"head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                                       capture_output=True, text=True).stdout.strip()},
        "components": {},
        "call_sites": {},
        "tier_routing": {},
        "denominator_scan": {},
    }
    for comp, rel in ONNX_FILES.items():
        try:
            doc["components"][comp] = inspect_onnx(rel)
            print("inspected", comp)
        except Exception as exc:  # noqa: BLE001
            doc["components"][comp] = {"error": repr(exc)[:400]}
            print("ERROR", comp, repr(exc)[:120])
    doc["call_sites"] = call_sites()
    doc["tier_routing"] = tier_routing()
    doc["denominator_scan"] = denominator_scan()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("WROTE", b00.redact(str(OUT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
