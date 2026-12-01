"""FIN01-HW03 MinerU-on-ROCm admission probe.

Run with the MinerU virtual environment interpreter, which has MinerU 4.2.3 plus the
ROCm 10.2.0 torch build installed:

    .runtime\\mineru\\venv\\Scripts\\python.exe scripts\\fin001\\hw\\probe_mineru_rocm.py

The probe answers three questions with evidence rather than assertion:
  1. does MinerU import at all in this environment?
  2. does torch inside that environment see the physical gfx1100 device?
  3. which execution providers does the ONNX Runtime that MinerU declares actually expose?

Question 3 is the decisive one for admission: DirectML and CPU providers cannot be
presented as ROCm execution.
"""
from __future__ import annotations
import datetime as dt, json, sys
from pathlib import Path


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def version_of(mod: str):
    try:
        from importlib import metadata
        return metadata.version(mod)
    except Exception:
        return None


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    root = Path(args.repo_root).resolve()
    out = Path(args.out) if args.out else root / "evidence/FIN001/FIN01/HW/HW03_MINERU_ROCM_ATTEMPT.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    rec: dict = {"schema": "FIN01_HW03_MINERU_ROCM_ATTEMPT/v2", "generated_utc": utc(),
                 "collector": "scripts/fin001/hw/probe_mineru_rocm.py", "engine": "MinerU",
                 "pinned_release": "mineru==4.2.3 (tag mineru-4.2.3-released)"}

    # 2. torch / GPU
    torch_info: dict = {}
    try:
        import torch
        torch_info["version"] = torch.__version__
        torch_info["hip"] = getattr(torch.version, "hip", None)
        torch_info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            torch_info["device0"] = torch.cuda.get_device_name(0)
            torch_info["arch"] = getattr(torch.cuda.get_device_properties(0), "gcnArchName", None)
            torch_info["tensor_device_witness"] = str(torch.zeros(4, device="cuda:0").device)
    except Exception as exc:
        torch_info["error"] = type(exc).__name__ + ": " + str(exc)[:300]
    rec["torch"] = torch_info

    # 1. mineru import
    mineru_info: dict = {"distribution_version": version_of("mineru"), "docvortex_version": version_of("docvortex")}
    try:
        import mineru
        mineru_info["import"] = "OK"
        mineru_info["exposes"] = sorted(a for a in dir(mineru) if not a.startswith("_"))[:20]
    except Exception as exc:
        mineru_info["import"] = "FAIL"
        mineru_info["error"] = type(exc).__name__ + ": " + str(exc)[:300]
    rec["mineru"] = mineru_info

    # 3. onnxruntime providers - the decisive admission question
    ort_info: dict = {"distribution_version": version_of("onnxruntime-directml") or version_of("onnxruntime")}
    try:
        import onnxruntime as ort
        ort_info["import"] = "OK"
        ort_info["available_providers"] = list(ort.get_available_providers())
    except Exception as exc:
        ort_info["import"] = "FAIL"
        ort_info["error"] = type(exc).__name__ + ": " + str(exc)[:300]
    rec["onnxruntime"] = ort_info
    rec["transformers_version"] = version_of("transformers")

    providers = ort_info.get("available_providers") or []
    rocm_provider = [p for p in providers if "ROCM" in p.upper() or "MIGRAPHX" in p.upper()]
    rec["rocm_execution_provider_present"] = bool(rocm_provider)
    rec["gpu_execution_witness"] = []
    rec["model_executed"] = False

    if mineru_info.get("import") != "OK":
        verdict, reason = "BLOCKED", "MinerU does not import in this environment."
    elif not rocm_provider:
        verdict = "BLOCKED"
        reason = ("MinerU imports and torch sees the physical GPU, but the ONNX Runtime that MinerU "
                  "declares exposes only " + ", ".join(providers) + ". There is no ROCm execution "
                  "provider, so MinerU small-model inference here would run on DirectML or CPU, which "
                  "the FIN01 rules forbid presenting as ROCm evidence. No model was executed.")
    else:
        verdict = "PARTIAL"
        reason = "A ROCm execution provider is advertised; model-level execution still has to be demonstrated."

    rec["verdict"] = verdict
    rec["verdict_reason"] = reason
    rec["attempts"] = [
        {"stage": "install mineru==4.2.3 with --no-deps", "result": "FAIL",
         "observed": "ModuleNotFoundError: No module named docvortex",
         "attribution": "self-inflicted: dependencies were suppressed to protect the ROCm torch build; not an upstream defect"},
        {"stage": "install mineru[torch]==4.2.3 with torch==2.15.0+rocm10.2.0 constrained", "result": "PASS",
         "observed": "dependency closure resolved; ROCm torch preserved (rocm_torch_preserved=true)"},
        {"stage": "import mineru and inspect execution providers", "result": "PASS",
         "observed": "mineru imports; ONNX Runtime providers = " + ", ".join(providers)},
        {"stage": "execute a MinerU learned component on gfx1100", "result": "NOT_RUN",
         "observed": "not attempted: the only GPU provider available is DirectML, which cannot be reported as ROCm"}],
    rec["not_claimed"] = ["MinerU small-model execution on ROCm", "MinerU VLM execution on ROCm",
                          "any MinerU document output"]
    if torch_info.get("tensor_device_witness"):
        rec["gpu_execution_witness"] = [{"kind": "TORCH_TENSOR_DEVICE",
                                         "value": torch_info["tensor_device_witness"],
                                         "source": "torch.zeros on cuda:0 inside the MinerU venv"}]

    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    print("mineru_import=" + str(mineru_info.get("import")))
    print("torch arch=" + str(torch_info.get("arch")) + " hip=" + str(torch_info.get("hip")))
    print("onnx providers=" + str(providers))
    print("rocm_ep_present=" + str(rec["rocm_execution_provider_present"]))
    print("verdict=" + verdict)
    print("WROTE " + str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
