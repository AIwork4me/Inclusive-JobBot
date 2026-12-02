"""FIN01.2 F03.4: box-level agreement for the /128 resize snap (quality
impact of the shape-bucket vocabulary bound), through the REAL MinerU
TextDetectorONNX pre/post-processing on the AMDGPU EP.

Two passes over the same deterministic synthetic images in ONE process
(same session, same backend - isolates the snap effect):
  pass A: upstream /32 resize (original DetResizeForTest.resize_image_type0)
  pass B: FIN01.2 /128 round-up snap (the hook's replacement)
Metrics: detection count ratio, IoU-based box matching (greedy), max box
center shift in source pixels.

The hook must be active (FIN012_AMDGPU_ROUTE=1) so the session routes to the
EP with cache_dir; the snap is toggled directly on the operators class.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
MODEL = REPO / ".runtime/mineru/models/MinerU-4_models_onnx/OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx"
OUT_DIR = REPO / "evidence/FIN001/FIN012"

IOU_MATCH = 0.90          # boxes considered matched above this IoU
COUNT_RATIO_MIN = 0.90    # snap must retain >= 90% of upstream's boxes
MAX_CENTER_SHIFT_PX = 4.0


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def synth_image(h, w, seed):
    """Real-text fixture: PIL-rendered mixed Chinese/English lines with a
    Windows system font (deterministic per seed). The v0 pseudo-text
    produced almost no detections; real glyphs exercise the detector."""
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (w, h), (248, 248, 245))
    dr = ImageDraw.Draw(img)
    fonts = []
    for name in ("msyh.ttc", "simsun.ttc", "arial.ttf"):
        for cand in (pathlib.Path("C:/Windows/Fonts") / name,):
            if cand.exists():
                fonts.append(cand)
                break
    fp = fonts[0] if fonts else None
    zh = ["发票代码:", "发票号码:", "开户银行:", "合同金额:", "付款期限:", "验收标准:",
          "合计人民币:", "税率:", "购买方:", "销售方:", "备注:", "单价:"]
    en = ["Invoice No. ", "Amount ", "Date ", "Bank ", "Contract ", "Total "]
    y = int(h * 0.04)
    size = max(16, int(min(h, w) // 28))
    while y + size * 2 < h:
        f = ImageFont.truetype(str(fp), size) if fp else ImageFont.load_default()
        x = int(w * 0.05)
        while x < w * 0.92:
            tok = zh[int(rng.integers(0, len(zh)))] if rng.random() < 0.6 \
                else en[int(rng.integers(0, len(en)))]
            num = f"{rng.integers(1, 999999)}.{rng.integers(10, 99)}"
            text = tok + (num if rng.random() < 0.7 else "")
            dr.text((x, y), text, fill=(20, 20, 30), font=f)
            bb = dr.textbbox((x, y), text, font=f)
            x = bb[2] + int(rng.integers(8, 24))
        y += int(size * (1.8 + rng.random() * 0.9))
    return np.asarray(img)


def iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix = max(0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    ua = (ax1 - ax0) * (ay1 - ay0) + (bx1 - bx0) * (by1 - by0) - inter
    return inter / ua if ua > 0 else 0.0


def quad_to_aabb(q):
    pts = np.asarray(q, dtype=float).reshape(-1, 2)
    return (float(pts[:, 0].min()), float(pts[:, 1].min()),
            float(pts[:, 0].max()), float(pts[:, 1].max()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="3,11,42,101,777,2026")
    args = ap.parse_args()

    from mineru.model._internal.pytorchocr.data.imaug import operators as ops
    from mineru.model.ocr.pp_ocr_v6_onnx import TextDetectorONNX

    orig = ops.DetResizeForTest.resize_image_type0

    import fin01.mineru_hooks.fin012_amdgpu_hook as hook
    # hook file activates on import only via env; activate explicitly
    hook.activate()

    det = TextDetectorONNX(str(MODEL), model_kind="ocr_det")

    # the snap function the hook installed (or capture it)
    snap = ops.DetResizeForTest.resize_image_type0

    def run_pass(label):
        rows = []
        for seed in (int(s) for s in args.seeds.split(",")):
            rng = np.random.default_rng(seed * 31 + 7)
            img = synth_image(int(rng.integers(300, 2200)),
                              int(rng.integers(300, 2200)), seed)
            out = det.batch_predict([img])
            boxes_raw = out[0][0]
            boxes = np.asarray(boxes_raw) if boxes_raw is not None else np.zeros((0, 4, 2))
            rows.append({"seed": seed, "shape": list(img.shape[:2]),
                         "n_boxes": int(len(boxes))})
            rows[-1]["boxes"] = np.asarray(boxes).round(1).tolist()
        return rows

    # pass A: upstream /32
    ops.DetResizeForTest.resize_image_type0 = orig
    det.resize_op.resize_image_type0 = lambda im: orig(det.resize_op, im)
    pass_a = run_pass("upstream /32")

    # pass B: /128 snap (hook function)
    ops.DetResizeForTest.resize_image_type0 = snap
    det.resize_op.resize_image_type0 = lambda im: snap(det.resize_op, im)
    pass_b = run_pass("snap /128")

    report_rows = []
    for a, b in zip(pass_a, pass_b):
        ba = [quad_to_aabb(q) for q in a["boxes"]] if a["boxes"] else []
        bb = [quad_to_aabb(q) for q in b["boxes"]] if b["boxes"] else []
        matched, shifts, ious = 0, [], []
        for box in ba:
            best, best_iou = None, 0.0
            for cand in bb:
                v = iou(box, cand)
                if v > best_iou:
                    best, best_iou = cand, v
            if best is not None and best_iou >= IOU_MATCH:
                matched += 1
                ious.append(best_iou)
                ca = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
                cb = ((best[0] + best[2]) / 2, (best[1] + best[3]) / 2)
                shifts.append(((ca[0] - cb[0]) ** 2 + (ca[1] - cb[1]) ** 2) ** 0.5)
        ratio = matched / len(ba) if ba else (1.0 if not bb else 0.0)
        report_rows.append({
            "seed": a["seed"], "src": a["shape"],
            "n_upstream": len(ba), "n_snap": len(bb), "matched": matched,
            "match_ratio": round(ratio, 4),
            "iou_min": round(min(ious), 4) if ious else None,
            "max_center_shift_px": round(max(shifts), 2) if shifts else None,
        })
        print(report_rows[-1], flush=True)

    verdict = {
        "all_match_ratio_ok": all(r["match_ratio"] >= COUNT_RATIO_MIN or
                                  (r["n_upstream"] == 0 and r["n_snap"] == 0)
                                  for r in report_rows),
        "all_center_shift_ok": all(r["max_center_shift_px"] is None or
                                   r["max_center_shift_px"] <= MAX_CENTER_SHIFT_PX
                                   for r in report_rows),
    }
    rec = {
        "schema_version": 1,
        "artifact_id": "FIN012_F03_BOX_AGREEMENT",
        "generated_utc": utc_now(),
        "model": MODEL.name,
        "backend": "AMDGPU EP + cache_dir (hook active)",
        "comparison": "upstream /32 resize vs FIN01.2 /128 round-up snap",
        "thresholds": {"iou_match": IOU_MATCH, "count_ratio_min": COUNT_RATIO_MIN,
                       "max_center_shift_px": MAX_CENTER_SHIFT_PX},
        "rows": report_rows,
        "verdict": verdict,
    }
    out = OUT_DIR / "F03_BOX_AGREEMENT.json"
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("VERDICT:", verdict)
    print("WROTE", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
