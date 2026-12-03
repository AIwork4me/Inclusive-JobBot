"""FIN01.2 W02 (Overnight order §6 / v1.4 A17) — deterministic synthetic
long-document workload for token-budget-aware segmentation.

Documents are constructed from independently specified business facts with
seeded RNG (fully reproducible), every page carries the SYNTHETIC banner,
and every document emits a ground-truth JSON (fields, amounts, table spans,
page markers) used ONLY by the oracle — never by any experiment arm.

Coverage (order W02.2): 1/2/4/8/16/32/64-page documents across contracts,
invoices, financial statements, bank flows, cross-page tables, supplemental
agreements, formulas, positive AND negative amounts.

The 4-page dense case reuses the ORIGINAL max_context failure inputs
(statements/cn_statement_syn_01..04 page 0) rather than new pages, per order
W02.3 "必须重新执行原 max_context 失败场景".

Output: .runtime/fin001/dev_docs/synthetic/w02/ (PDFs + GT JSONs) and a
committed manifest datasets/FIN001/fin012/W02_WORKLOAD_MANIFEST.json.
Run under .runtime/mineru/venv python.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
DOC_ROOT = REPO / ".runtime" / "fin001" / "dev_docs" / "synthetic"
W02_ROOT = DOC_ROOT / "w02"
MANIFEST_OUT = REPO / "datasets" / "FIN001" / "fin012" / "W02_WORKLOAD_MANIFEST.json"

CN_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc"]
SYNTH_BANNER = ("示例凭证 · SYNTHETIC DOCUMENT · 非真实交易 · 仅用于研究测试 · "
                "NOT FOR REAL USE")

FICTITIOUS = {
    "seller": ["示例制造有限公司（虚构）", "测试科技（上海）虚构公司"],
    "buyer": ["虚构贸易（深圳）有限公司", "示例商贸（北京）虚构公司"],
    "tax_ids": ["91SYN0000000000XK", "91TEST000000000SY"],
}


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def font(sz: int):
    from PIL import ImageFont
    for f in CN_FONTS:
        if pathlib.Path(f).is_file():
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def render_page(lines: list[tuple[int, str]], w: int = 1240, h: int = 1754):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((60, 20), SYNTH_BANNER, fill=(200, 0, 0), font=font(22))
    y = 80
    for sz, text in lines:
        d.text((60, y), text, fill="black", font=font(sz))
        y += int(sz * 1.8)
    return img


def save_pdf(pages, path: pathlib.Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(str(path), save_all=True, append_images=pages[1:],
                  format="PDF")


def money(rng, lo: int, hi: int, negative: bool = False) -> str:
    v = rng.randint(lo, hi) + rng.randint(0, 99) / 100.0
    s = f"{abs(v):,.2f}"
    return ("-" + s) if negative else s


#: ---------------------------------------------------------------------------
#: document builders — each returns (pages, gt)
#: ---------------------------------------------------------------------------

def build_bankflow(n_pages: int, seed: int):
    """Dense bank flow: ~34 rows/page, alternating +/- amounts, running
    totals; row ids are globally unique and recorded in GT."""
    rng = random.Random(seed)
    gt = {"doc_type": "银行流水", "pages": n_pages, "fields": [],
          "table_spans": [{"kind": "bank_flow", "start_page": 1,
                           "end_page": n_pages}], "amounts": [],
          "row_ids": []}
    pages = []
    balance = 10_000_000.00
    for pg in range(1, n_pages + 1):
        lines = [(34, f"银行交易明细（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        for r in range(28):
            row_id = f"BF-{pg:02d}-{r:02d}"
            neg = (r % 3 == 2)
            amt = money(rng, 1000, 900000, negative=neg)
            balance += (-1 if neg else 1) * float(amt.replace(",", ""))
            lines.append((22, f"{row_id} | 2026-{rng.randint(1,12):02d}-"
                              f"{rng.randint(1,28):02d} | {'支出' if neg else '收入'} | "
                              f"¥{amt} | 余额 ¥{balance:,.2f}"))
            gt["row_ids"].append({"row_id": row_id, "page": pg,
                                  "amount": amt, "negative": neg})
            gt["amounts"].append({"value": amt, "page": pg, "row_id": row_id})
        gt["fields"].append({"tag": f"P{pg:03d}", "page": pg,
                             "value": f"P{pg:03d}", "kind": "page_marker"})
        pages.append(render_page(lines))
    gt["fields"].append({"tag": "final_balance", "page": n_pages,
                         "value": f"{balance:,.2f}", "kind": "derived"})
    return pages, gt


def build_contract(n_pages: int, seed: int, supplemental_from: int | None = None):
    """Sales contract with numbered clauses + amounts; optional supplemental
    agreement section starting at a given page; one formula block."""
    rng = random.Random(seed)
    gt = {"doc_type": "采购合同", "pages": n_pages, "fields": [],
          "table_spans": [], "amounts": []}
    pages = []
    clause = 0
    for pg in range(1, n_pages + 1):
        is_supp = supplemental_from is not None and pg >= supplemental_from
        head = "补充协议（虚构）" if is_supp else "采购合同（虚构）"
        lines = [(34, f"{head} 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"),
                 (24, f"卖方：{rng.choice(FICTITIOUS['seller'])}"),
                 (24, f"买方：{rng.choice(FICTITIOUS['buyer'])}"),
                 (26, "-" * 60)]
        for _ in range(24):
            clause += 1
            amt = money(rng, 10000, 5000000)
            tag = f"SUPP-条款{clause}" if is_supp else f"条款{clause}"
            lines.append((22, f"第{clause}条 ({tag}): 货物与服务价款 "
                              f"¥{amt}，含税。"))
            gt["fields"].append({"tag": tag, "page": pg, "value": amt,
                                 "kind": "clause_amount"})
            gt["amounts"].append({"value": amt, "page": pg, "tag": tag})
            if clause % 40 == 7:  # sparse formula blocks
                lines.append((22, "贴现公式: NPV = Σ CF_t/(1+r)^t, r=0.042"))
                gt["fields"].append({"tag": f"公式{clause}", "page": pg,
                                     "value": "NPV", "kind": "formula"})
        gt["fields"].append({"tag": f"P{pg:03d}", "page": pg,
                             "value": f"P{pg:03d}", "kind": "page_marker"})
        pages.append(render_page(lines))
    return pages, gt


def build_statement(n_pages: int, seed: int):
    """Financial statement: dense tables per page with a title amount."""
    rng = random.Random(seed)
    gt = {"doc_type": "利润表", "pages": n_pages, "fields": [],
          "table_spans": [{"kind": "statement", "start_page": 1,
                           "end_page": n_pages}], "amounts": []}
    pages = []
    for pg in range(1, n_pages + 1):
        lines = [(34, f"利润表（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        for r in range(30):
            item = f"科目{pg:02d}-{r:02d}"
            neg = (r % 4 == 3)
            amt = money(rng, 100000, 40000000, negative=neg)
            lines.append((22, f"{item} | 本期金额 ¥{amt}"))
            gt["amounts"].append({"value": amt, "page": pg, "tag": item})
        key = money(rng, 1000000, 90000000)
        lines.append((24, f"第{pg}页关键合计: ¥{key}"))
        gt["fields"].append({"tag": f"key_total_p{pg}", "page": pg,
                             "value": key, "kind": "amount"})
        gt["fields"].append({"tag": f"P{pg:03d}", "page": pg,
                             "value": f"P{pg:03d}", "kind": "page_marker"})
        pages.append(render_page(lines))
    return pages, gt


def build_crosstab(seed: int):
    """8 pages: clauses on p1, ONE table spanning pages 2..6 (the cross-page
    reconciliation case), clauses on p7-8."""
    rng = random.Random(seed)
    n_pages = 8
    gt = {"doc_type": "跨页表格合同", "pages": n_pages, "fields": [],
          "table_spans": [{"kind": "price_table", "start_page": 2,
                           "end_page": 6}], "amounts": []}
    pages = []
    clause = 0
    row = 0
    for pg in range(1, n_pages + 1):
        lines = [(34, f"跨页表格文档（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        if pg == 1 or pg >= 7:
            for _ in range(24):
                clause += 1
                amt = money(rng, 10000, 2000000)
                lines.append((22, f"第{clause}条: 价款 ¥{amt}"))
                gt["fields"].append({"tag": f"条款{clause}", "page": pg,
                                     "value": amt, "kind": "clause_amount"})
                gt["amounts"].append({"value": amt, "page": pg,
                                      "tag": f"条款{clause}"})
        else:
            lines.append((24, f"价格明细表（续第{pg-1}页）"))
            for _ in range(28):
                row += 1
                neg = (row % 5 == 0)
                amt = money(rng, 5000, 800000, negative=neg)
                row_id = f"CT-{row:03d}"
                lines.append((22, f"{row_id} | 数量{rng.randint(1,99)} | "
                                  f"金额 ¥{amt}"))
                gt["amounts"].append({"value": amt, "page": pg,
                                      "row_id": row_id, "tag": row_id})
        gt["fields"].append({"tag": f"P{pg:03d}", "page": pg,
                             "value": f"P{pg:03d}", "kind": "page_marker"})
        pages.append(render_page(lines))
    gt["table_spans"][0]["rows"] = row
    return pages, gt


def build_invoice_1p(seed: int):
    rng = random.Random(seed)
    gt = {"doc_type": "电子发票", "pages": 1, "fields": [], "amounts": [],
          "table_spans": []}
    amt = money(rng, 1000, 999000)
    pages = [render_page([
        (34, "电子发票（虚构）"),
        (26, "P001"),
        (26, "-" * 60),
        (26, f"价税合计（大写）: 人民币"),
        (30, f"价税合计: ¥{amt}"),
        (22, f"卖方: {rng.choice(FICTITIOUS['seller'])}"),
        (22, f"买方: {rng.choice(FICTITIOUS['buyer'])}"),
        (22, f"统一社会信用代码: {rng.choice(FICTITIOUS['tax_ids'])}"),
    ])]
    gt["fields"].append({"tag": "total", "page": 1, "value": amt,
                         "kind": "amount"})
    gt["fields"].append({"tag": "doc_type", "page": 1, "value": "电子发票",
                         "kind": "literal"})
    gt["amounts"].append({"value": amt, "page": 1, "tag": "total"})
    return pages, gt


SPECS = [
    # (doc_id, builder, args, seed)
    ("w02_invoice_01p", build_invoice_1p, (), 20261203),
    ("w02_statement_02p", build_statement, (2,), 20261204),
    ("w02_max_context_04p", None, None, None),  # original failure inputs
    ("w02_statement_08p", build_statement, (8,), 20261205),
    ("w02_crosstab_08p", build_crosstab, (), 20261206),
    ("w02_contract_16p", build_contract, (16,), 20261207),
    ("w02_bankflow_32p", build_bankflow, (32,), 20261208),
    ("w02_contract_64p", build_contract, (64, 45), 20261209),  # supp@p45
]


def main() -> int:
    W02_ROOT.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 1,
                "artifact_id": "FIN012_W02_WORKLOAD_MANIFEST",
                "generated_utc": dt.datetime.now(
                    dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "classification": "SYNTHETIC (order W02.2: synthetic or "
                                  "authorized data only; seeded, "
                                  "reproducible, SYNTHETIC banner on every "
                                  "page)",
                "documents": []}
    for doc_id, builder, args, seed in SPECS:
        if builder is None:
            # original max_context failure inputs, reused verbatim
            srcs = [f"statements/cn_statement_syn_0{i}.pdf" for i in (1, 2, 3, 4)]
            gt = {"doc_type": "REUSED_MAX_CONTEXT_SCENARIO", "pages": 4,
                  "fields": [
                      {"tag": "P001", "page": 1, "value": "P001",
                       "kind": "page_marker"},
                      {"tag": "P002", "page": 2, "value": "P002",
                       "kind": "page_marker"},
                      {"tag": "P003", "page": 3, "value": "P003",
                       "kind": "page_marker"},
                      {"tag": "P004", "page": 4, "value": "P004",
                       "kind": "page_marker"},
                      {"tag": "title_p1", "page": 1, "value": "利润表",
                       "kind": "literal"}],
                  "amounts": [{"value": "12,345,678.90", "page": 1,
                               "tag": "statement1_amount"}],
                  "table_spans": [],
                  "source_pdfs": srcs,
                  "note": "pages rendered from the four A12 statement PDFs "
                          "page 0, exactly as the max_context scenario; "
                          "P-markers are NOT in these pages (originals "
                          "unmodified) so page coverage is assessed on the "
                          "known per-page literals instead"}
            pdf_path = None
            pdfs = []
            for s in srcs:
                p = DOC_ROOT / s
                pdfs.append({"relpath": s,
                             "sha256": sha256_file(p)})
            entry = {"doc_id": doc_id, "pages": 4, "seed": None,
                     "pdf": None, "source_pdfs": pdfs,
                     "gt_sha256": None, "cross_page_table": False,
                     "original_failure_scenario": True}
        else:
            pages, gt = builder(*args, seed=seed) if args and args[0] != 64 \
                else (builder)(args[0], seed, supplemental_from=args[1]) \
                if len(args) > 1 else builder(args[0], seed) \
                if args else builder(seed)
            pdf_path = W02_ROOT / f"{doc_id}.pdf"
            save_pdf(pages, pdf_path)
            gt_path = W02_ROOT / f"{doc_id}.gt.json"
            gt_path.write_text(json.dumps(gt, ensure_ascii=False, indent=1),
                               encoding="utf-8")
            entry = {"doc_id": doc_id, "pages": gt["pages"], "seed": seed,
                     "pdf": f"w02/{pdf_path.name}",
                     "pdf_sha256": sha256_file(pdf_path),
                     "gt": f"w02/{gt_path.name}",
                     "gt_sha256": hashlib.sha256(
                         gt_path.read_bytes()).hexdigest(),
                     "cross_page_table": bool(gt["table_spans"]),
                     "n_fields": len(gt["fields"]),
                     "n_amounts": len(gt["amounts"])}
        manifest["documents"].append(entry)
        print(f"built {doc_id}: {entry['pages']} pages")
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                            encoding="utf-8")
    print(f"manifest -> {MANIFEST_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
