"""B07 child: parse ONE document in this fresh process (direct engine)."""

import json
import os
import pathlib
import sys
import time
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

REPO = pathlib.Path(__file__).resolve().parents[2]


def main() -> int:
    doc_path, tier, out_json = sys.argv[1], sys.argv[2], sys.argv[3]
    p = pathlib.Path(doc_path)
    rec: dict = {"path": doc_path, "tier": tier}
    try:
        t0 = time.perf_counter()
        if doc_path.endswith(".xml"):
            from fin01.voucher_validation import check_instance
            r = check_instance(p)
            rec["native_check"] = r.as_dict()
            rec["status"] = "PASS" if r.ok else "FAIL_NATIVE"
        else:
            from mineru.backend.analyze import doc_analyze
            raw = p.read_bytes()
            suffix = p.suffix.lstrip(".").lower() or "pdf"
            if suffix in ("jpg", "jpeg", "png", "bmp"):
                # images enter the pipeline wrapped as single-page PDFs
                # (upstream pattern: PDFDocument.from_image)
                from docvortex.document.pdf import PDFDocument
                raw = PDFDocument.from_image(raw).bytes
                suffix = "pdf"
            middle, _model = doc_analyze(
                raw,
                effort=("medium" if tier == "basic" else "flash"),
                file_suffix=suffix)
            mj = middle.model_dump() if hasattr(middle, "model_dump") else dict(middle)
            pages = mj.get("pages") or []
            pages = pages if isinstance(pages, list) else []
            blocks = sum(len(pg.get("blocks") or []) if isinstance(pg, dict) else 1
                         for pg in pages)
            chars = len(json.dumps(mj, default=str))
            rec.update(pages=len(pages), blocks=blocks, middle_chars=chars)
            rec["status"] = "PASS" if (rec["pages"] > 0 and chars > 50) else "FAIL_EMPTY"
        rec["seconds"] = round(time.perf_counter() - t0, 2)
    except Exception as exc:  # noqa: BLE001
        rec["status"] = "ERROR"
        rec["error"] = ((type(exc).__name__ + ": " + str(exc))
                        .replace(str(REPO), "<repo>")
                        .replace(os.environ.get("USERPROFILE", "###"), "<home>"))[:300]
        rec["traceback_tail"] = traceback.format_exc()[-500:].replace(str(REPO), "<repo>")
    pathlib.Path(out_json).write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    print(rec.get("status"), rec.get("seconds"), rec.get("pages"), rec.get("blocks"),
          str(rec.get("error", ""))[:60])
    return 0


if __name__ == "__main__":
    main()
