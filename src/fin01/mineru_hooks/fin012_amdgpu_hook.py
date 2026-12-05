"""FIN01.2 AMDGPU EP routing hook for the MinerU 4.2.3 venv (successor of the
FIN01.1 fin011_amdgpu_hook).

Differences from FIN01.1:
* ocr_det and seal_det route to the AMDGPU EP (were CPU-explicit) using the
  persistent MIGraphX compile cache via the EP provider option
  ``cache_dir`` - measured effect: per-shape first-inference 80-88 s (cold)
  drops to ~0.4-0.5 s in a warm process (evidence/FIN001/FIN012/
  F03_EPCACHE_*.json); warm inference stays 2-9 ms.
* det resize targets snap UP to multiples of 128 (from 32), bounding the
  shape vocabulary so a one-time pre-warm makes every later crop warm.
* layout / mfr / slanet remain CPU-explicit with recorded reasons (F04
  scope; unchanged from FIN01.1 B03 findings).

This file is TRACKED SOURCE (mission FIN01.2 section 14: no essential
integration code only inside venv site-packages). The installer
scripts/fin001/install_fin012_hook.py copies it into the venv and writes the
.pth; the hook is gated by FIN012_AMDGPU_ROUTE=1 and fails closed to MinerU
defaults on any error.
"""

import os

_STATUS = {"active": False, "routes": []}


def _log(msg):
    print(f"[fin012-amdgpu] {msg}", flush=True)


def activate(cache_dir_env="FIN012_MIGX_CACHE_DIR"):
    if _STATUS["active"]:
        return
    try:
        import subprocess
        import pathlib
        import onnxruntime as _ort
        loc = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-AppxPackage -Name 'Microsoft.WinML.AMD.GPU.EP.Framework.2').InstallLocation"],
            capture_output=True, text=True, timeout=60).stdout.strip()
        _ep = pathlib.Path(loc) / "ExecutionProvider" / "amdgpu-ep.dll"
        _ort.register_execution_provider_library("AMDGPUExecutionProvider", str(_ep))
        _amd = [d for d in _ort.get_ep_devices()
                if d.ep_name == "AMDGPUExecutionProvider"]
        if not _amd:
            raise RuntimeError("no AMDGPU EP devices after registration")

        # probe-select the first device that actually executes (duplicated
        # DXGI adapters can expose devices with invalid HIP ordinals)
        import numpy as _np
        from onnx import helper as _h, TensorProto as _tp, numpy_helper as _nh
        _g = _h.make_graph([_h.make_node("Add", ["x", "b"], ["y"])], "p",
                           [_h.make_tensor_value_info("x", _tp.FLOAT, [4])],
                           [_h.make_tensor_value_info("y", _tp.FLOAT, [4])],
                           [_nh.from_array(_np.ones(4, _np.float32), "b")])
        _m = _h.make_model(_g, opset_imports=[_h.make_opsetid("", 17)])
        _m.ir_version = 9
        import onnx as _onnx
        import tempfile
        _probe = pathlib.Path(tempfile.gettempdir()) / "_fin012_probe.onnx"
        _onnx.save(_m, str(_probe))
        _working = None
        for _d in _amd:
            try:
                _so = _ort.SessionOptions()
                _so.add_provider_for_devices([_d], {})
                _s = _ort.InferenceSession(str(_probe), _so)
                _s.run(None, {"x": _np.ones(4, _np.float32)})
                _working = _d
                break
            except Exception as _e:
                _log(f"AMDGPU device skipped: {str(_e)[:90]}")
        if _working is None:
            raise RuntimeError("no executable AMDGPU EP device")
        _dev = _working

        _cache_dir = os.environ.get(cache_dir_env) or str(
            pathlib.Path(os.environ.get("MINERU_HOME", ".")) / "migx_cache")
        pathlib.Path(_cache_dir).mkdir(parents=True, exist_ok=True)

        _EP_KINDS = {"ocr_rec", "table", "unet", "ocr_det", "seal_det"}
        _BLOCKED = {
            "layout": "native AV inside EP (FIN011 B03; F04 investigation)",
            "mfr": "MIGraphX non-standard-layout rejection (FIN011 B03; F04)",
            "slanet": "MIGraphX PARSE_TILE dynamic shape (FIN011 B03; F04)",
        }

        # ---- FA02: measured tuning-policy matrix gate -----------------------
        # The production route must consult the frozen F02 decision artifact
        # (TUNING_POLICY_DECISION.json). Review-pending models (REVIEW_FLAGGED_*
        # verdicts: 3x ocr_rec cells + table_cls@224, numeric envelope above
        # the preregistered gate) are STRICTLY rejected from GPU production
        # admission until the semantic-quality review passes (FA03). Failure
        # to load/validate the artifact fails the whole hook (fail-closed to
        # MinerU CPU defaults), never a silent GPU admission.
        import json as _json

        _policy_path = os.environ.get("FIN012_POLICY_ARTIFACT") or str(
            pathlib.Path(os.environ.get("MINERU_HOME", "."))
            / "policy" / "TUNING_POLICY_DECISION.json")

        def _load_policy():
            p = pathlib.Path(_policy_path)
            raw = p.read_bytes()
            import hashlib as _hl
            sha = _hl.sha256(raw).hexdigest()
            pin = p.with_suffix(".sha256")
            if pin.exists():
                want = pin.read_text(encoding="utf-8").strip()
                if sha != want:
                    raise RuntimeError(
                        f"policy artifact sha mismatch at {p} "
                        f"({sha[:16]}.. != pin {want[:16]}..)")
            d = _json.loads(raw.decode("utf-8"))
            cells = {}
            for dec in d.get("decisions", []):
                if isinstance(dec.get("bucket"), list):
                    cells[(dec["model"], tuple(dec["bucket"]))] = dec["verdict"]
            return sha, cells

        _policy_sha, _policy_cells = _load_policy()
        _REVIEW = "REVIEW_FLAGGED_SKIP_BENCHMARK_OFFLINE"
        _VALID = {"FULL_BENCHMARK_OFFLINE", "SKIP_BENCHMARK_OFFLINE",
                  "SKIP_BENCHMARK_ON_DEMAND", "REUSE_EXISTING_QUALIFIED_CACHE"}

        def _model_review_pending(name):
            v = [v for (m, _b), v in _policy_cells.items() if m == name]
            return bool(v) and all(x == _REVIEW for x in v)

        def _model_name(kind, model_path):
            p = str(model_path).lower().replace("\\", "/")
            if "unet" in p:
                return "table_unet"
            if "table_cls" in p or "lchnet" in p:
                return "table_cls"
            if "slanet" in p:
                return "slanet"
            if "_rec_infer" in p or kind == "ocr_rec":
                return "ocr_rec"
            if "_det_infer" in p:
                return "seal_det" if "seal" in p else "ocr_det"
            if kind in ("ocr_det", "seal_det"):
                return kind
            return "table_cls" if kind == "table" else kind

        _review_models = sorted(
            m for m in {"ocr_rec", "table_cls", "table_unet", "ocr_det", "seal_det"}
            if _model_review_pending(m))
        _log(f"policy matrix {_policy_sha[:16]}.. loaded "
             f"({len(_policy_cells)} cells); review-pending models -> CPU: "
             f"{_review_models or 'none'}")

        from mineru.model.runtime import onnx as _mo

        def _create(model_path, **kwargs):
            kind = kwargs.get("model_kind") or ""
            sopt = kwargs.get("sess_options") or _ort.SessionOptions()
            if kind in _EP_KINDS:
                name = _model_name(kind, model_path)
                if name in _review_models:
                    s = _ort.InferenceSession(str(model_path), sopt,
                                              providers=["CPUExecutionProvider"])
                    why = (f"policy matrix { _policy_sha[:8] }: {name} "
                           "REVIEW_FLAGGED (FA02 strict production rejection)")
                    _STATUS["routes"].append(
                        (str(model_path)[-44:], kind, "CPUExecutionProvider",
                         f"explicit: {why}"))
                    _log(f"{kind} ({name}): CPU explicit ({why})")
                    return s
                sopt.add_provider_for_devices(
                    [_dev], {"cache_dir": _cache_dir})
                s = _ort.InferenceSession(str(model_path), sopt)
                _STATUS["routes"].append(
                    (str(model_path)[-44:], kind, "AMDGPUExecutionProvider+cache_dir",
                     s.get_providers()[0]))
                _log(f"{kind}: {s.get_providers()[0]} (cache_dir on)")
                return s
            s = _ort.InferenceSession(str(model_path), sopt,
                                      providers=["CPUExecutionProvider"])
            why = _BLOCKED.get(kind, "not in the FIN01.2 admission set")
            _STATUS["routes"].append(
                (str(model_path)[-44:], kind, "CPUExecutionProvider", f"explicit: {why}"))
            _log(f"{kind}: CPU explicit ({why})")
            return s

        _mo.create_ort_session = _create
        _mo.table_ort_session = (lambda model_path, **kw: _create(
            model_path, **{**kw, "model_kind": kw.get("model_kind") or "table"}))

        # ---- det resize snap (OPTIONAL, OFF by default) -------------------
        # F03.4 box agreement (F03_BOX_AGREEMENT.json): the /128 round-up
        # preserves detection COUNTS exactly and shifts boxes <= ~3px, but it
        # FAILS the preregistered IoU>=0.90@90% box-preservation gate
        # (70% matched). Mission rule "preserve original OCR geometry" wins:
        # default is upstream /32 semantics; the persistent MIGraphX cache
        # alone removes the per-crop compile pathology (one-time compile per
        # shape per machine). The snap stays available for disclosed
        # throughput scenarios via FIN012_DET_SNAP_128=1.
        try:
            from mineru.model._internal.pytorchocr.data.imaug import operators as _ops

            _shape_log = os.environ.get("FIN012_DET_SHAPE_LOG", "")
            _snap_enabled = os.environ.get("FIN012_DET_SNAP_128") == "1"

            def _bucketed_type0(self, img):
                """Upstream resize_image_type0 semantics with /128 round-up
                (instead of /32 round-to-nearest): identical limit rules and
                ratio contract (resize_dim / src_dim), bounded shape
                vocabulary for the persistent MIGraphX cache."""
                import math
                limit_side_len = self.limit_side_len
                h, w, _c = img.shape
                if self.limit_type == "max":
                    if max(h, w) > limit_side_len:
                        ratio = float(limit_side_len) / (h if h > w else w)
                    else:
                        ratio = 1.0
                elif self.limit_type == "min":
                    if min(h, w) < limit_side_len:
                        ratio = float(limit_side_len) / (h if h < w else w)
                    else:
                        ratio = 1.0
                elif self.limit_type == "resize_long":
                    ratio = float(limit_side_len) / max(h, w)
                else:
                    raise Exception("not support limit type")
                resize_h = int(h * ratio)
                resize_w = int(w * ratio)
                if max(resize_h, resize_w) > self.max_side_limit:
                    ratio = float(self.max_side_limit) / max(resize_h, resize_w)
                    resize_h = int(resize_h * ratio)
                    resize_w = int(resize_w * ratio)
                resize_h = max(math.ceil(resize_h / 128) * 128, 128)
                resize_w = max(math.ceil(resize_w / 128) * 128, 128)
                try:
                    if int(resize_w) <= 0 or int(resize_h) <= 0:
                        return None, (None, None)
                    img = _ops.resize_image(img, (int(resize_w), int(resize_h)))
                except Exception:
                    return None, (None, None)
                ratio_h = resize_h / float(h)
                ratio_w = resize_w / float(w)
                if _shape_log:
                    try:
                        with open(_shape_log, "a", encoding="utf-8") as _fh:
                            _fh.write(f"{h},{w},{resize_h},{resize_w}\n")
                    except Exception:
                        pass
                return img, [ratio_h, ratio_w]

            if _snap_enabled:
                _ops.DetResizeForTest.resize_image_type0 = _bucketed_type0
                _log("det /128 snap ENABLED (FIN012_DET_SNAP_128=1; box drift "
                     "<=3px disclosed - F03_BOX_AGREEMENT.json)")
            else:
                _log("det /128 snap disabled: upstream /32 geometry preserved "
                     "(default; F03.4 verdict)")
        except Exception as _e:  # bucket snap is best-effort; cache still bounds cost
            _log(f"det bucket snap unavailable ({_e!r}); cache_dir still active")

        _STATUS["active"] = True
        _log(f"hook active; EP {_ep.name}; cache {_cache_dir}")
    except Exception as _exc:  # noqa: BLE001
        print(f"[fin012-amdgpu] HOOK FAILED (fail-closed to MinerU defaults): "
              f"{_exc!r}", flush=True)


if os.environ.get("FIN012_AMDGPU_ROUTE") == "1":
    activate()
