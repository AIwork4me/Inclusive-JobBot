"""Build the FIN01-04 corpus manifest, coverage table and canonical-document mapping.

Reads only what was really acquired under .runtime/fin001/raw and emits committed,
versioned metadata. No raw dataset content is copied into git.
"""
from __future__ import annotations
import datetime as dt, hashlib, json, sys
from pathlib import Path


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    raw = root / ".runtime/fin001/raw"
    man = json.loads((root / "datasets/FIN001/manifests/DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    pinned = {}
    for e in man["entries"]:
        for a in e["artifacts"]:
            if a["status"] == "VERIFIED":
                pinned[(e["dataset_id"], Path(a["path"]).name)] = a["sha256"]

    assets = []

    # ---- CUAD ----
    cuad_path = raw / "CUAD/extracted/CUADv1.json"
    cuad = json.loads(cuad_path.read_text(encoding="utf-8"))
    contracts = cuad.get("data") or []
    n_paras = n_qas = n_impossible = ctx_chars = 0
    for d in contracts:
        for p in d.get("paragraphs", []):
            n_paras += 1
            ctx_chars += len(p.get("context") or "")
            for q in p.get("qas", []):
                n_qas += 1
                if q.get("is_impossible"):
                    n_impossible += 1
    assets.append({
        "asset_id": "CUAD-CONTRACTS",
        "dataset_id": "CUAD",
        "document_type": "CONTRACT",
        "format": "JSON (SQuAD-style annotations over contract text)",
        "language": "en",
        "record_count": len(contracts),
        "annotation_count": n_qas,
        "characters": ctx_chars,
        "sha256": sha256_file(cuad_path),
        "pinned_source_sha256": pinned.get(("CUAD", "data.zip")),
        "labels": {"answerable": n_qas - n_impossible, "no_answer": n_impossible,
                   "clause_categories_present": False},
        "provenance_note": "Derived from data.zip by the acquisition script safe extractor; digest above is of the extracted annotation file, and the pinned digest is of the archive."})

    # ---- FinQA ----
    finqa_totals = {"records": 0, "with_program": 0, "with_answer_only": 0, "splits": {}}
    for split in ("train", "dev", "test", "private_test"):
        p = raw / "FINQA" / (split + ".json")
        if not p.is_file():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        with_prog = sum(1 for r in d if isinstance(r.get("qa"), dict) and r["qa"].get("program"))
        with_ans = sum(1 for r in d if isinstance(r.get("qa"), dict) and (r["qa"].get("answer") is not None))
        finqa_totals["records"] += len(d)
        finqa_totals["with_program"] += with_prog
        finqa_totals["with_answer_only"] += (with_ans - with_prog)
        finqa_totals["splits"][split] = {"records": len(d), "with_program": with_prog, "with_answer": with_ans,
                                        "labelled": with_ans == len(d), "sha256": sha256_file(p)}
    assets.append({
        "asset_id": "FINQA-QA",
        "dataset_id": "FINQA",
        "document_type": "FINANCIAL_STATEMENT_TABLE",
        "format": "JSON (question, table, program, gold evidence indices)",
        "language": "en",
        "record_count": finqa_totals["records"],
        "annotation_count": finqa_totals["with_program"],
        "sha256": None,
        "pinned_source_sha256": [v["sha256"] for v in finqa_totals["splits"].values()],
        "labels": {"with_executable_program": finqa_totals["with_program"],
                   "answer_only": finqa_totals["with_answer_only"],
                   "splits": finqa_totals["splits"]},
        "provenance_note": "per-split digests recorded; private_test carries questions without answers, so it is unlabelled and cannot serve as ground truth."})

    corpus = {
        "schema_version": 1,
        "corpus_id": "FIN01_FINANCE_DOCUMENT_CORPUS",
        "version": "0.1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "builder": "scripts/fin001/build_corpus.py",
        "admission_registry": "datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json",
        "policy": {"raw_data_location": ".runtime/fin001/raw (outside git)",
                   "committed_content": "metadata and statistics only",
                   "ground_truth_rule": "a value is ground truth only where the upstream annotation carries it; extracted values are never relabelled"},
        "assets": assets,
        "totals": {"assets": len(assets),
                   "documents": sum(a["record_count"] for a in assets if a["document_type"] != "FINANCIAL_STATEMENT_TABLE"),
                   "records": sum(a["record_count"] for a in assets)},
        "known_limits": [
            "Both assets are English. No Chinese document corpus was admitted.",
            "CUAD ships contract text with clause questions but this distribution has no clause_categories field, so clause labels are unavailable.",
            "FinQA private_test is unlabelled; it must not be used for scoring.",
            "Neither asset carries page images, bounding boxes or native XML, so no OCR or layout task can be built from them."]}
    out = root / "datasets/FIN001/corpus"
    out.mkdir(parents=True, exist_ok=True)
    (out / "CORPUS_MANIFEST.json").write_text(json.dumps(corpus, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    coverage = {
        "schema_version": 1, "corpus_id": corpus["corpus_id"], "version": "0.1.0",
        "generated_utc": corpus["generated_utc"],
        "categories": [
            {"category": "contracts", "status": "PRESENT", "documents": len(contracts), "source": "CUAD",
             "note": "English commercial contracts, text only, US-style."},
            {"category": "tables", "status": "PRESENT", "documents": finqa_totals["records"], "source": "FINQA",
             "note": "Financial tables with executable programs and gold evidence indices."},
            {"category": "financial_statements", "status": "PARTIAL", "documents": finqa_totals["records"], "source": "FINQA",
             "note": "Table extracts from filings, not complete statements."},
            {"category": "contract_amendments", "status": "ABSENT", "documents": 0, "source": None,
             "note": "No amendment-chain structure exists in the admitted data."},
            {"category": "invoices", "status": "ABSENT", "documents": 0, "source": None,
             "note": "No invoice corpus admitted; SCID is non-commercial and quarantined."},
            {"category": "receipts", "status": "ABSENT", "documents": 0, "source": None,
             "note": "No receipt corpus admitted."},
            {"category": "electronic_vouchers", "status": "ABSENT", "documents": 0, "source": None,
             "note": "Only the MOF standards documents are held, not instance data."},
            {"category": "bank_documents", "status": "ABSENT", "documents": 0, "source": None, "note": None},
            {"category": "scanned_complex_layout", "status": "ABSENT", "documents": 0, "source": None,
             "note": "No page images and no bounding boxes in any admitted asset."}],
        "summary": {"present": 2, "partial": 1, "absent": 6, "total_categories": 9}}
    (out / "CORPUS_COVERAGE.json").write_text(json.dumps(coverage, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    mapping = {
        "schema_version": 1, "generated_utc": corpus["generated_utc"],
        "target_contract": "Canonical Financial Document (FIN-001 v0.3.0 section 2, Professional skills and data contracts)",
        "field_status_values": ["AVAILABLE", "DERIVABLE", "PARTIAL", "NOT_AVAILABLE"],
        "mappings": [
            {"dataset_id": "CUAD", "document_type": "CONTRACT", "fields": {
                "document_identity": {"status": "DERIVABLE", "from": "data[i].title"},
                "page_or_block": {"status": "PARTIAL", "from": "paragraph index only; no page numbers"},
                "bounding_box": {"status": "NOT_AVAILABLE"},
                "native_xml_path": {"status": "NOT_AVAILABLE"},
                "raw_value": {"status": "AVAILABLE", "from": "answers[0].text with answers[0].answer_start offset"},
                "normalized_value": {"status": "DERIVABLE", "from": "span slicing of paragraphs[0].context"},
                "document_type": {"status": "AVAILABLE", "from": "dataset-level constant CONTRACT"},
                "table_and_field_labels": {"status": "NOT_AVAILABLE", "note": "clause_categories absent in this distribution"},
                "source_evidence": {"status": "AVAILABLE", "from": "character offset into the contract text"},
                "annotation_quality": {"status": "AVAILABLE", "from": "is_impossible flag distinguishes answerable from no-answer"},
                "unresolved_ambiguities": {"status": "AVAILABLE", "from": "is_impossible cases are deliberate negatives, not extraction failures"}}},
            {"dataset_id": "FINQA", "document_type": "FINANCIAL_STATEMENT_TABLE", "fields": {
                "document_identity": {"status": "DERIVABLE", "from": "id plus filename"},
                "page_or_block": {"status": "PARTIAL", "from": "ann_table_rows and ann_text_rows give row indices, not pages"},
                "bounding_box": {"status": "NOT_AVAILABLE"},
                "native_xml_path": {"status": "NOT_AVAILABLE"},
                "raw_value": {"status": "AVAILABLE", "from": "table cells plus the qa.answer string"},
                "normalized_value": {"status": "PARTIAL", "from": "answers are strings; numeric typing must be applied explicitly, never assumed"},
                "document_type": {"status": "AVAILABLE", "from": "dataset-level constant FINANCIAL_STATEMENT_TABLE"},
                "table_and_field_labels": {"status": "AVAILABLE", "from": "table_ori header row"},
                "source_evidence": {"status": "AVAILABLE", "from": "qa.gold_inds plus qa.program"},
                "annotation_quality": {"status": "AVAILABLE", "from": "qa.program and qa.exe_ans permit independent re-execution"},
                "unresolved_ambiguities": {"status": "AVAILABLE", "from": "private_test has no answers, so it is unlabelled"}}}],
    }
    (out / "CANONICAL_DOCUMENT_MAPPING.json").write_text(json.dumps(mapping, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("assets:", len(assets), "| CUAD contracts:", len(contracts), "qas:", n_qas, "impossible:", n_impossible)
    print("FinQA records:", finqa_totals["records"], "with program:", finqa_totals["with_program"])
    print("coverage: present=2 partial=1 absent=6")
    return 0


if __name__ == "__main__":
    sys.exit(main())
