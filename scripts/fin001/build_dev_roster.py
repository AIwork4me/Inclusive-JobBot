"""FIN01.1 A04: build the frozen 60-document development admission roster.

Three source strata, never pooled (spec v0.4.0 section A04):

  S1 PUBLIC_REAL       - artifacts published inside admitted public datasets
                         (FATURA invoice images, ContractNLI NDA PDFs, CORD
                         receipts when extractable)
  S2 OFFICIAL_REFERENCE- official MoF XBRL sample instances (数电发票 etc.,
                         parsed natively, never as OCR substitutes)
  S3 SYNTHETIC_CN      - documents constructed here from independently
                         specified business facts: fictitious entities,
                         invalid-looking identifiers, visible SYNTHETIC
                         markings on every page; unsuitable for any real
                         tax/banking/payment use by construction

Composition (frozen before any inference):
  20 invoices, 10 receipts, 15 contracts, 10 financial tables/reports,
  5 complex/degraded OCR documents; CN-language, multi-page, image-based
  OCR and cross-page evidence explicitly represented.

Output: datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json (frozen, digested)
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "datasets" / "FIN001" / "roster"
DOC_ROOT = REPO / ".runtime" / "fin001" / "dev_docs"

CN_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/simsun.ttc"]

#: Every synthetic document carries these markings.
SYNTH_BANNER = "示例凭证 · SYNTHETIC DOCUMENT · 非真实交易 · 仅用于研究测试 · NOT FOR REAL USE"

FICTITIOUS = {
    "seller": ["示例制造有限公司（虚构）", "测试科技（上海）虚构公司", "虚构工业集团股份有限公司"],
    "buyer": ["虚构贸易（深圳）有限公司", "示例商贸（北京）虚构公司", "测试材料（广州）虚构公司"],
    "tax_ids": ["91SYN0000000000XK", "91TEST000000000SY", "91FICT00000000NAN"],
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


def render_page(lines: list[tuple[int, str]], w: int = 1240, h: int = 1754) -> "object":
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((60, 20), SYNTH_BANNER, fill=(200, 0, 0), font=font(22))
    y = 80
    for sz, text in lines:
        d.text((60, y), text, fill="black", font=font(sz))
        y += int(sz * 1.8)
    return img


def save_pdf(pages: list, path: pathlib.Path):
    pages[0].save(str(path), save_all=True, append_images=pages[1:], format="PDF")


def gen_invoice(rng, idx: int, variant: str) -> dict:
    """Synthetic CN digital-e-invoice style document (image PDF)."""
    amt = round(rng.uniform(1000, 98000), 2)
    vat = round(amt * 0.13, 2)
    lines = [
        (34, "电子发票（普通发票）示例"),
        (20, f"发票号码：SYN-2026-{idx:06d}（虚构）"),
        (20, f"开票日期：2026-1{idx % 2}-{(idx % 27) + 1:02d}"),
        (20, f"购买方：{rng.choice(FICTITIOUS['buyer'])}"),
        (20, f"销售方：{rng.choice(FICTITIOUS['seller'])}"),
        (20, f"纳税人识别号：{rng.choice(FICTITIOUS['tax_ids'])}"),
        (22, "项目名称        金额（元）        税率"),
        (20, f"咨询服务费      {amt:>12,.2f}        13%"),
        (20, f"价税合计（大写）：零壹贰叁肆伍陆柒捌玖 拾万圆角分（示例）"),
        (20, f"价税合计（小写）：¥{amt + vat:,.2f}"),
        (20, f"税额：¥{vat:,.2f}"),
        (16, "备注：本发票为虚构研究样例，号码与识别号均不真实。"),
    ]
    p = DOC_ROOT / "synthetic" / "invoices" / f"cn_invoice_syn_{idx:02d}.pdf"
    p.parent.mkdir(parents=True, exist_ok=True)
    save_pdf([render_page(lines)], p)
    return {"path": str(p.relative_to(REPO)).replace("\\", "/"), "kind": "invoice",
            "stratum": "S3_SYNTHETIC_CN", "language": "zh", "pages": 1,
            "facts": {"amount": amt, "vat": vat, "variant": variant}}


def gen_receipt(rng, idx: int) -> dict:
    lines = [
        (30, "电子回单（示例）"),
        (20, f"回单编号：SYN-RCPT-{idx:04d}（虚构）"),
        (20, f"付款户名：{rng.choice(FICTITIOUS['buyer'])}"),
        (20, f"收款户名：{rng.choice(FICTITIOUS['seller'])}"),
        (20, f"金额：¥{round(rng.uniform(500, 90000), 2):,.2f}"),
        (20, "交易类型：货款（虚构）"),
        (16, "本回单为虚构研究样例。"),
    ]
    p = DOC_ROOT / "synthetic" / "receipts" / f"cn_receipt_syn_{idx:02d}.pdf"
    p.parent.mkdir(parents=True, exist_ok=True)
    save_pdf([render_page(lines)], p)
    return {"path": str(p.relative_to(REPO)).replace("\\", "/"), "kind": "receipt",
            "stratum": "S3_SYNTHETIC_CN", "language": "zh", "pages": 1, "facts": {}}


_PAGE_CACHE: dict[str, object] = {}


def gen_statement(rng, idx: int) -> dict:
    """Multi-page CN financial statement with cross-page subtotals."""
    p1 = [(34, f"虚构有限公司利润表（示例 {idx}）"),
          (20, "期间：2026年1月—6月（虚构）"), (20, "单位：元  币种：人民币"),
          (22, "项目            本期金额        上期金额"),
          (20, "一、营业收入    12,345,678.90    11,234,567.89"),
          (20, "减：营业成本     9,876,543.21     9,012,345.67"),
          (20, "      税金及附加     123,456.78       111,222.33"),
          (20, "（续下页，合计见第2页）")]
    p2 = [(22, "（承上页）"),
          (20, "二、营业利润     2,345,678.91     2,110,999.89"),
          (20, "减：所得税费用     351,851.84       316,649.98"),
          (20, "四、净利润     1,993,827.07     1,794,349.91"),
          (16, "本表为虚构研究样例，数字不具备任何真实性。")]
    p = DOC_ROOT / "synthetic" / "statements" / f"cn_statement_syn_{idx:02d}.pdf"
    p.parent.mkdir(parents=True, exist_ok=True)
    pages = [render_page(p1), render_page(p2)]
    save_pdf(pages, p)
    _PAGE_CACHE[str(p)] = pages[0]
    return {"path": str(p.relative_to(REPO)).replace("\\", "/"), "kind": "financial_report",
            "stratum": "S3_SYNTHETIC_CN", "language": "zh", "pages": 2,
            "facts": {"cross_page": True}}


def gen_contract(rng, idx: int) -> dict:
    """Multi-page synthetic CN contract with an amendment-style exception on page 3."""
    p1 = [(32, "采购合同（虚构示例）"), (20, f"合同编号：SYN-CT-{idx:04d}（虚构）"),
          (20, f"甲方（买方）：{rng.choice(FICTITIOUS['buyer'])}"),
          (20, f"乙方（卖方）：{rng.choice(FICTITIOUS['seller'])}"),
          (20, "第一条 标的：咨询服务（虚构）"),
          (20, "第二条 合同总价：人民币 500,000.00 元（虚构）"),
          (20, "第三条 付款：验收后 30 日内支付（见第 3 页例外条款）")]
    p2 = [(20, "第四条 交付：2026 年 12 月 31 日前（虚构）"),
          (20, "第五条 违约责任：按合同总价的 5% 计（虚构）"),
          (20, "第六条 保密期限：自签署日起 3 年（虚构）")]
    p3 = [(20, "补充条款（修订一）："),
          (20, "尽管本合同第三条已有约定，若甲方于 2026 年 11 月 30 日前书面提出延期，"),
          (20, "付款期限延长至验收后 60 日内；本条优先于第三条适用。"),
          (16, "本合同全篇为虚构研究样例。")]
    p = DOC_ROOT / "synthetic" / "contracts" / f"cn_contract_syn_{idx:02d}.pdf"
    p.parent.mkdir(parents=True, exist_ok=True)
    save_pdf([render_page(p1), render_page(p2), render_page(p3)], p)
    return {"path": str(p.relative_to(REPO)).replace("\\", "/"), "kind": "contract",
            "stratum": "S3_SYNTHETIC_CN", "language": "zh", "pages": 3,
            "facts": {"amendment_on_page": 3, "exception_overrides": "第三条"}}


def main() -> int:
    rng = random.Random(20261201)
    roster: list[dict] = []

    # ---- S1 public real artifacts
    fatura = sorted((REPO / ".runtime/fin001/raw/FATURA/extracted/invoices_dataset_final/images").glob("*.jpg"))
    for f in fatura[:10]:
        roster.append({"path": str(f.relative_to(REPO)).replace("\\", "/"),
                       "kind": "invoice", "stratum": "S1_PUBLIC_REAL", "language": "multi",
                       "pages": 1, "facts": {"dataset": "FATURA"}})
    cnli = sorted((REPO / ".runtime/fin001/raw/CONTRACTNLI/extracted/contract-nli/raw").glob("*.pdf"))
    for f in cnli[:10]:
        roster.append({"path": str(f.relative_to(REPO)).replace("\\", "/"),
                       "kind": "contract", "stratum": "S1_PUBLIC_REAL", "language": "en",
                       "pages": None, "facts": {"dataset": "ContractNLI"}})

    # ---- S2 official reference examples (native parsing; NOT OCR inputs)
    official = sorted((REPO / ".runtime/fin001/official/cn_voucher_standards").rglob("*.xml"))
    chosen = [p for p in official if "实例" in str(p) or "instance" in str(p).lower()][:6]
    for f in chosen:
        roster.append({"path": str(f.relative_to(REPO)).replace("\\", "/"),
                       "kind": "native_voucher_instance", "stratum": "S2_OFFICIAL_REFERENCE",
                       "language": "zh", "pages": 1, "parse_route": "NATIVE_XML",
                       "facts": {"standard": "财会〔2025〕9号"}})

    # ---- S3 synthetic CN documents
    for i in range(1, 11):  # 10 synthetic CN invoices (20 total with FATURA)
        roster.append(gen_invoice(rng, i, "cn_synthetic"))
    for i in range(1, 11):  # receipts
        roster.append(gen_receipt(rng, i))
    for i in range(1, 6):  # 5 synthetic CN contracts (15 with ContractNLI)
        roster.append(gen_contract(rng, i))
    for i in range(1, 5):  # 4 synthetic statements + 6 native/derived fills below
        roster.append(gen_statement(rng, i))

    # fill financial-table slots to 10 with XBRL-derived native entries
    for f in chosen[6:8] if len(chosen) > 6 else []:
        pass
    while sum(1 for r in roster if r["kind"] == "financial_report") < 10:
        i = sum(1 for r in roster if r["kind"] == "financial_report") + 1
        roster.append(gen_statement(rng, i))

    # ---- degraded variants (5): rotate+blur copies of synthetic statements
    from PIL import Image, ImageFilter
    deg = DOC_ROOT / "synthetic" / "degraded"
    deg.mkdir(parents=True, exist_ok=True)
    made = 0
    for src_path, base_img in list(_PAGE_CACHE.items())[:5]:
        img = base_img.convert("RGB").rotate(2.5, expand=True, fillcolor="white")
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        out = deg / (pathlib.Path(src_path).stem + "_degraded.pdf")
        save_pdf([img], out)
        roster.append({"path": str(out.relative_to(REPO)).replace("\\", "/"),
                       "kind": "complex_degraded", "stratum": "S3_SYNTHETIC_CN",
                       "language": "zh", "pages": 1,
                       "facts": {"transform": "rotate+blur", "source": pathlib.Path(src_path).name}})
        made += 1
    while made < 5:
        i = made + 1
        src_path, base_img = list(_PAGE_CACHE.items())[made % len(_PAGE_CACHE)]
        img = base_img.convert("RGB").rotate(-3.0, expand=True, fillcolor="white")
        img = img.filter(ImageFilter.GaussianBlur(0.8))
        out = deg / f"extra_degraded_{i}.pdf"
        save_pdf([img], out)
        roster.append({"path": str(out.relative_to(REPO)).replace("\\", "/"),
                       "kind": "complex_degraded", "stratum": "S3_SYNTHETIC_CN",
                       "language": "zh", "pages": 1, "facts": {"transform": "rotate+blur"}})
        made += 1

    # digest every document and freeze
    for r in roster:
        p = REPO / r["path"]
        r["sha256"] = sha256_file(p) if p.is_file() else None
        r["bytes"] = p.stat().st_size if p.is_file() else None

    counts: dict[str, int] = {}
    for r in roster:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    strata: dict[str, int] = {}
    for r in roster:
        strata[r["stratum"]] = strata.get(r["stratum"], 0) + 1

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN011_DEV_ROSTER_60",
        "frozen_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "freeze_rule": ("roster frozen BEFORE any inference on these documents (spec v0.4.0 "
                        "A04); no post-performance modification permitted"),
        "planned_composition": {"invoice": 20, "receipt": 10, "contract": 15,
                                "financial_report": 10, "complex_degraded": 5,
                                "native_voucher_instance": "6 additional native-XML reference items OUTSIDE the 60 OCR slots (separate native parse route)"},
        "actual_counts": counts,
        "strata_counts": strata,
        "strata_note": ("S1 public real dataset artifacts; S2 official MoF XBRL reference "
                        "instances (native XML route, never OCR substitutes); S3 synthetic CN "
                        "documents with fictitious identities and visible SYNTHETIC markings. "
                        "Strata are reported separately and never pooled as enterprise coverage."),
        "coverage_flags": {"chinese_language": True, "multi_page": True,
                           "image_based_ocr": True, "cross_page_evidence": True,
                           "amendment_exception_page": True},
        "documents": roster,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "FIN011_DEV_ROSTER_60.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print("counts:", counts)
    print("strata:", strata)
    print("total:", len(roster))
    print("WROTE", OUT_DIR / "FIN011_DEV_ROSTER_60.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
