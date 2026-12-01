"""FIN01.2 F02 child: parse ONE document in this fresh process (hardened).

Contract (enforced by the F02 runner):

* argv: <doc_path> <tier> <out_json> <run_id> <attempt_id>
* the output record ECHOES run_id and attempt_id; the parent rejects any
  record whose echo does not match the attempt it launched;
* the record is written ATOMICALLY, only after parsing finished;
* the child exits NON-ZERO whenever its own status is not PASS-functional
  (the FIN01.1 child always exited 0, hiding failures in-band);
* output shape separates structural output (pages/blocks/chars) from quality
  (never claimed here), and records a backend profile receipt the parent
  digests into the attempt identity.
"""

import json
import os
import pathlib
import sys
import time
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

REPO = pathlib.Path(__file__).resolve().parents[2]


def _atomic_write(path: pathlib.Path, obj: dict) -> None:
    import tempfile
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def main() -> int:
    doc_path, tier, out_json, run_id, attempt_id = sys.argv[1:6]
    p = pathlib.Path(doc_path)
    display = doc_path
    try:
        display = str(p.resolve().relative_to(REPO)).replace("\\", "/")
    except ValueError:
        display = "<external artifact>"
    rec: dict = {"path": display, "tier": tier,
                 "run_id": run_id, "attempt_id": attempt_id,
                 "backend_profile": {
                     "FIN011_AMDGPU_ROUTE": os.environ.get("FIN011_AMDGPU_ROUTE", ""),
                     "MINERU_DEVICE_MODE": os.environ.get("MINERU_DEVICE_MODE", ""),
                     "MINERU_MODEL_SMALL_BACKEND": os.environ.get("MINERU_MODEL_SMALL_BACKEND", ""),
                     "MINERU_TABLE_DEVICE": os.environ.get("MINERU_TABLE_DEVICE", ""),
                 }}
    status = "ERROR"
    try:
        t0 = time.perf_counter()
        if doc_path.endswith(".xml"):
            from fin01.voucher_validation import check_instance
            r = check_instance(p)
            rec["native_check"] = r.as_dict()
            rec["pages"] = 1
            status = "PASS" if r.ok else "FAIL_NATIVE"
        else:
            from mineru.backend.analyze import doc_analyze
            raw = p.read_bytes()
            suffix = p.suffix.lstrip(".").lower() or "pdf"
            if suffix in ("jpg", "jpeg", "png", "bmp"):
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
            # Structural output only. Non-empty output is FUNCTIONAL_OUTPUT;
            # quality/evidence verdicts belong to the parent + oracle.
            status = "FUNCTIONAL_OUTPUT" if (rec["pages"] > 0 and chars > 0) \
                else "FAIL_EMPTY"
        rec["seconds"] = round(time.perf_counter() - t0, 2)
    except Exception as exc:  # noqa: BLE001
        status = "ERROR"
        rec["error"] = ((type(exc).__name__ + ": " + str(exc))
                        .replace(str(REPO), "<repo>")
                        .replace(os.environ.get("USERPROFILE", "###"), "<home>"))[:300]
        rec["traceback_tail"] = traceback.format_exc()[-500:].replace(str(REPO), "<repo>")
    finally:
        rec["status"] = status
        out = pathlib.Path(out_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(out, rec)
    print(status, rec.get("seconds"), rec.get("pages"), rec.get("blocks"),
          str(rec.get("error", ""))[:60])
    return 0 if status in ("PASS", "FUNCTIONAL_OUTPUT") else 1


if __name__ == "__main__":
    sys.exit(main())
