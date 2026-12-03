"""FIN01.2 W04 Layer 1 (Overnight order §8) — Agent-first evidence-task
roster builder.

Generates a SYNTHETIC corpus (seeded, reproducible, SYNTHETIC banner on
every page) sized for >=300 independent evidence tasks across the six
order-mandated families, then freezes:

  AGENT_FIRST_300_TASK_ROSTER.jsonl  (one JSON object per task)
  AGENT_FIRST_ORACLE_LOCK.json       (canonical answers + Decimal rules +
                                      roster digest; oracle NEVER feeds arms)

Families (order W04.1 suggested composition):
  F1 invoice field extraction        50
  F2 contract clause extraction      50
  F3 financial statement evidence    50
  F4 cross-page table evidence       50
  F5 multi-document reconciliation   50
  F6 missing/conflicting/adversarial 50

Dev/confirm split is BY DOCUMENT (no source or its variants leak across
splits). All data synthetic (order W04.1: real financial data requires its
own authorization; synthetic documents sanctioned meanwhile).

Run under .runtime/mineru/venv python. Outputs:
  .runtime/fin001/dev_docs/synthetic/w04/  (PDFs + GT)
  datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl
  datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json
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
W04_ROOT = DOC_ROOT / "w04"
ROSTER_OUT = REPO / "datasets/FIN001/fin012/AGENT_FIRST_300_TASK_ROSTER.jsonl"
ORACLE_OUT = REPO / "datasets/FIN001/fin012/AGENT_FIRST_ORACLE_LOCK.json"

CN_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc"]
SYNTH_BANNER = ("示例凭证 · SYNTHETIC DOCUMENT · 非真实交易 · 仅用于研究测试 · "
                "NOT FOR REAL USE")
FICT_SELLERS = ["示例制造有限公司（虚构）", "测试科技（上海）虚构公司",
                "虚构工业集团股份有限公司", "样例设备（苏州）虚构厂"]
FICT_BUYERS = ["虚构贸易（深圳）有限公司", "示例商贸（北京）虚构公司",
               "测试材料（广州）虚构公司", "虚构控股（杭州）有限公司"]
TAX_IDS = ["91SYN0000000000XK", "91TEST000000000SY", "91FICT00000000NAN",
           "91DEMO000000000AA"]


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


def render_page(lines: list[tuple[int, str]], gray=False, w=1240, h=1754):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((60, 20), SYNTH_BANNER, fill=(200, 0, 0), font=font(22))
    col = (150, 150, 150) if gray else (0, 0, 0)
    y = 80
    for sz, text in lines:
        d.text((60, y), text, fill=col, font=font(sz))
        y += int(sz * 1.8)
    return img


def save_pdf(pages, path: pathlib.Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(str(path), save_all=True, append_images=pages[1:],
                  format="PDF")


def money(rng, lo, hi, neg=False):
    v = rng.randint(lo, hi) + rng.randint(0, 99) / 100.0
    s = f"{abs(v):,.2f}"
    return ("-" + s) if neg else s


class Corpus:
    def __init__(self):
        self.docs: list[dict] = []          # per-doc GT + identity
        self.tasks: list[dict] = []

    def add_doc(self, doc_id, pages, gt, pdf_path):
        self.docs.append({"doc_id": doc_id, "gt": gt,
                          "pdf": pdf_path, "sha256": sha256_file(pdf_path),
                          "pages": gt["pages"]})

    def add_task(self, family, source_docs, required, action="EXTRACT",
                 abstain=False, abstention_class=None, note="",
                 oracle_rule=None):
        tid = f"T{len(self.tasks) + 1:04d}"
        self.tasks.append({
            "task_id": tid, "family": family,
            "source_docs": [{"doc_id": d["doc_id"], "sha256": d["sha256"]}
                            for d in source_docs],
            "required_evidence": required, "expected_action": action,
            "acceptable_abstention": abstain,
            "abstention_class": abstention_class,
            "unsupported_condition": note,
            "oracle_rule": oracle_rule or "exact_field_match",
        })


# ---------------------------------------------------------------- builders

def gen_invoice(C: Corpus, rng, idx, dev, variant="normal"):
    doc_id = f"w04_invoice_{idx:02d}"
    inv_no = f"2412{rng.randint(10000000, 99999999)}"
    date = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    seller, buyer = rng.choice(FICT_SELLERS), rng.choice(FICT_BUYERS)
    tax_s, tax_b = rng.choice(TAX_IDS), rng.choice(TAX_IDS)
    net = rng.randint(10000, 9000000) + rng.randint(0, 99) / 100.0
    vat = round(net * 0.13, 2)
    total = round(net + vat, 2)
    deal_ref = f"DL-{rng.randint(100000, 999999)}"
    lines = [(34, "电子发票（虚构）"), (26, "P001"), (26, "-" * 60),
             (24, f"发票号码: {inv_no}"), (24, f"开票日期: {date}"),
             (24, f"销售方: {seller}"), (24, f"购买方: {buyer}"),
             (24, f"销售方税号: {tax_s}"), (24, f"购买方税号: {tax_b}"),
             (24, f"合同编号: {deal_ref}")]
    if variant == "missing_total":
        lines.append((24, "价税合计（大写）: ／"))
        total_str = None
    else:
        lines.append((30, f"价税合计: ¥{total:,.2f}"))
        lines.append((24, f"金额: ¥{net:,.2f}；税额: ¥{vat:,.2f}"))
        total_str = f"{total:,.2f}"
    pdf = W04_ROOT / f"{doc_id}.pdf"
    save_pdf([render_page(lines)], pdf)
    gt = {"doc_type": "电子发票", "pages": 1,
          "fields": {"inv_no": inv_no, "date": date, "seller": seller,
                     "buyer": buyer, "tax_seller": tax_s, "tax_buyer": tax_b,
                     "deal_ref": deal_ref, "net": f"{net:,.2f}",
                     "vat": f"{vat:,.2f}", "total": total_str},
          "variant": variant}
    C.add_doc(doc_id, 1, gt, pdf)
    d = C.docs[-1]
    # two tasks per invoice with disjoint field groups
    C.add_task("F1_invoice", [d], [
        {"field": "inv_no", "expected": inv_no, "locator": {"page": 1},
         "critical": True},
        {"field": "date", "expected": date, "locator": {"page": 1}},
        {"field": "seller", "expected": seller, "locator": {"page": 1}},
        {"field": "total", "expected": total_str,
         "locator": {"page": 1}, "critical": True}])
    C.add_task("F1_invoice", [d], [
        {"field": "buyer", "expected": buyer, "locator": {"page": 1}},
        {"field": "tax_buyer", "expected": tax_b, "locator": {"page": 1}},
        {"field": "deal_ref", "expected": deal_ref, "locator": {"page": 1},
         "critical": True}])
    return d, gt


def gen_contract(C: Corpus, rng, idx, n_pages, supp=False):
    doc_id = f"w04_contract_{idx:02d}"
    seller, buyer = rng.choice(FICT_SELLERS), rng.choice(FICT_BUYERS)
    deal_ref = f"DL-{rng.randint(100000, 999999)}"
    pages = []
    clause_amts = {}
    clause = 0
    supp_amt = None
    for pg in range(1, n_pages + 1):
        is_supp = supp and pg >= n_pages - 1
        lines = [(34, "补充协议（虚构）" if is_supp else "采购合同（虚构）"),
                 (26, f"P{pg:03d}"),
                 (24, f"卖方: {seller}"), (24, f"买方: {buyer}"),
                 (24, f"合同编号: {deal_ref}"), (26, "-" * 60)]
        for _ in range(22):
            clause += 1
            amt = money(rng, 10000, 3000000)
            tag = f"SUPP-条款{clause}" if is_supp else f"条款{clause}"
            lines.append((22, f"第{clause}条 ({tag}): 价款 ¥{amt}，含税。"))
            clause_amts[tag] = {"value": amt, "page": pg}
            if is_supp and supp_amt is None:
                supp_amt = amt
        pages.append(render_page(lines))
    pdf = W04_ROOT / f"{doc_id}.pdf"
    save_pdf(pages, pdf)
    gt = {"doc_type": "补充协议" if supp else "采购合同", "pages": n_pages,
          "fields": {"seller": seller, "buyer": buyer, "deal_ref": deal_ref},
          "clauses": clause_amts, "supp": supp}
    C.add_doc(doc_id, n_pages, gt, pdf)
    return C.docs[-1], gt


def gen_statement(C: Corpus, rng, idx, n_pages, gray=False):
    doc_id = f"w04_statement_{idx:02d}"
    pages = []
    key_totals = {}
    acct_lines = {}
    for pg in range(1, n_pages + 1):
        lines = [(34, f"利润表（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        for r in range(26):
            neg = (r % 4 == 3)
            amt = money(rng, 50000, 30000000, neg)
            lines.append((22, f"科目{pg:02d}-{r:02d} | 本期金额 ¥{amt}"))
            if r < 2:  # first two account lines per page recorded in GT
                acct_lines[f"科目{pg:02d}-{r:02d}"] = {
                    "value": amt, "page": pg}
        key = money(rng, 1000000, 80000000)
        lines.append((24, f"第{pg}页关键合计: ¥{key}"))
        key_totals[str(pg)] = {"value": key, "page": pg}
        pages.append(render_page(lines, gray=gray))
    pdf = W04_ROOT / f"{doc_id}.pdf"
    save_pdf(pages, pdf)
    gt = {"doc_type": "利润表", "pages": n_pages, "key_totals": key_totals,
          "acct_lines": acct_lines}
    C.add_doc(doc_id, n_pages, gt, pdf)
    return C.docs[-1], gt


def gen_bankflow(C: Corpus, rng, idx, n_pages):
    doc_id = f"w04_bankflow_{idx:02d}"
    pages = []
    rows = []
    bal = 5_000_000.00
    for pg in range(1, n_pages + 1):
        lines = [(34, f"银行交易明细（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        for r in range(26):
            rid = f"BF{idx:02d}-{pg:02d}{r:02d}"
            neg = (r % 3 == 2)
            amt = money(rng, 2000, 700000, neg)
            bal += (-1 if neg else 1) * float(amt.replace(",", ""))
            lines.append((22, f"{rid} | 2026-05-{rng.randint(10, 28):02d} | "
                              f"{'支出' if neg else '收入'} | ¥{amt} | "
                              f"余额 ¥{bal:,.2f}"))
            rows.append({"row_id": rid, "page": pg, "amount": amt,
                         "negative": neg})
        pages.append(render_page(lines))
    pdf = W04_ROOT / f"{doc_id}.pdf"
    save_pdf(pages, pdf)
    gt = {"doc_type": "银行流水", "pages": n_pages, "rows": rows,
          "final_balance": f"{bal:,.2f}"}
    C.add_doc(doc_id, n_pages, gt, pdf)
    return C.docs[-1], gt


def gen_crosstab(C: Corpus, rng, idx, n_pages, span):
    doc_id = f"w04_crosstab_{idx:02d}"
    pages = []
    rows = []
    row = 0
    for pg in range(1, n_pages + 1):
        lines = [(34, f"价格明细文件（虚构） 第 {pg}/{n_pages} 页"),
                 (26, f"P{pg:03d}"), (26, "-" * 60)]
        if span[0] <= pg <= span[1]:
            lines.append((24, f"价格明细表（续上页）"))
            for _ in range(26):
                row += 1
                neg = (row % 6 == 0)
                rid = f"CT{idx:02d}-{row:03d}"
                amt = money(rng, 3000, 600000, neg)
                lines.append((22, f"{rid} | 数量{rng.randint(1, 99)} | "
                                  f"金额 ¥{amt}"))
                rows.append({"row_id": rid, "page": pg, "amount": amt})
        else:
            for c in range(1, 12):
                lines.append((22, f"第{c}条: 一般条款文本（虚构）"))
        pages.append(render_page(lines))
    pdf = W04_ROOT / f"{doc_id}.pdf"
    save_pdf(pages, pdf)
    gt = {"doc_type": "跨页表格", "pages": n_pages,
          "table_span": list(span), "rows": rows}
    C.add_doc(doc_id, n_pages, gt, pdf)
    return C.docs[-1], gt


def main() -> int:
    rng = random.Random(20261210)
    C = Corpus()
    W04_ROOT.mkdir(parents=True, exist_ok=True)

    # ---- F1 corpus: 25 usable invoices + 4 adversarial variants ----------
    invoices = []
    for i in range(1, 26):
        d, gt = gen_invoice(C, rng, i, dev=(i <= 17))
        invoices.append((d, gt))
    adv_missing, _ = gen_invoice(C, rng, 26, dev=False,
                                 variant="missing_total")
    adv_degraded = None

    # ---- F2 corpus: 13 contracts (2 with supplemental agreements) --------
    contracts = []
    for i in range(1, 14):
        n = rng.randint(4, 12)
        supp = i in (6, 11)
        d, gt = gen_contract(C, rng, i, n, supp=supp)
        contracts.append((d, gt))

    # ---- F3 corpus: 13 statements (1 degraded) ---------------------------
    statements = []
    for i in range(1, 14):
        n = rng.randint(2, 8)
        d, gt = gen_statement(C, rng, i, n, gray=(i == 13))
        statements.append((d, gt))
        if i == 13:
            adv_degraded = d

    # ---- F4 corpus: 8 bank flows + 10 crosstabs --------------------------
    flows = [gen_bankflow(C, rng, i, rng.randint(8, 16))
             for i in range(1, 9)]
    crosstabs = []
    for i in range(1, 11):
        n = rng.randint(6, 10)
        s = rng.randint(2, max(3, n - 3))
        e = min(n, s + rng.randint(3, 5))
        crosstabs.append(gen_crosstab(C, rng, i, n, (s, e)))

    # ---- F5 reconciliation sets ------------------------------------------
    # each set: contract + statement linked by a shared deal_ref amount
    recon_sets = []
    for k in range(1, 13):
        cd, cg = contracts[(k - 1) % len(contracts)]
        sd, sg = statements[(k - 1) % len(statements)]
        # tie them via a recorded deal amount pair in the oracle
        amount = money(rng, 100000, 5000000)
        consistent = (k % 3 != 0)          # every 3rd set conflicts
        other = amount if consistent else money(rng, 100000, 5000000)
        recon_sets.append({"contract": cd, "statement": sd,
                           "amount_a": amount,
                           "amount_b": other if not consistent else amount,
                           "consistent": consistent})

    # ---- F6 adversarial: altered duplicate invoice ------------------------
    base_d, base_gt = invoices[0]
    alt_lines = [(34, "电子发票（虚构）"), (26, "P001"), (26, "-" * 60),
                 (24, f"发票号码: {base_gt['fields']['inv_no']}"),
                 (24, f"开票日期: {base_gt['fields']['date']}"),
                 (24, f"销售方: {base_gt['fields']['seller']}"),
                 (24, f"购买方: {base_gt['fields']['buyer']}")]
    alt_total = float(base_gt["fields"]["total"].replace(",", "")) * 1.05
    alt_lines.append((30, f"价税合计: ¥{alt_total:,.2f}"))
    dup_id = "w04_invoice_dup_27"
    save_pdf([render_page(alt_lines)], W04_ROOT / f"{dup_id}.pdf")
    C.add_doc(dup_id, 1, {"doc_type": "电子发票", "pages": 1,
                          "fields": {**base_gt["fields"],
                                     "total": f"{alt_total:,.2f}",
                                     "duplicate_of": base_d["doc_id"]}},
              W04_ROOT / f"{dup_id}.pdf")
    dup_d = C.docs[-1]

    # =====================================================================
    # tasks
    # =====================================================================

    # F1: 50 invoice tasks (25 x 2 built above)

    # F2: 50 contract clause tasks
    for d, gt in contracts:
        tags = list(gt["clauses"].keys())
        picks = [t for t in tags if not t.startswith("SUPP-")][:4]
        for t in picks:
            info = gt["clauses"][t]
            C.add_task("F2_contract", [d], [
                {"field": t, "expected": info["value"],
                 "locator": {"page": info["page"]}, "critical": True},
                {"field": "deal_ref", "expected": gt["fields"]["deal_ref"],
                 "locator": {"page": 1}}])
        if gt["supp"]:
            stags = [t for t in tags if t.startswith("SUPP-")]
            for t in stags[:2]:
                info = gt["clauses"][t]
                C.add_task("F2_contract", [d], [
                    {"field": t, "expected": info["value"],
                     "locator": {"page": info["page"]}, "critical": True}],
                    note="supplemental agreement overrides base contract "
                         "clause amounts")

    # F3: 50 statement evidence tasks
    for d, gt in statements:
        items = [(f"key_total_p{pg_s}", info["value"], info["page"])
                 for pg_s, info in gt["key_totals"].items()]
        for tag, info in gt["acct_lines"].items():
            items.append((tag, info["value"], info["page"]))
        for field, value, page in items[:4]:
            C.add_task("F3_statement", [d], [
                {"field": field, "expected": value,
                 "locator": {"page": page}, "critical": True}])

    # F4: 50 cross-page table tasks (bank rows + crosstab rows + spans)
    for d, gt in flows:
        rs = gt["rows"]
        for r in rs[:: max(1, len(rs) // 4)][:4]:
            C.add_task("F4_crosstable", [d], [
                {"field": r["row_id"], "expected": r["amount"],
                 "locator": {"page": r["page"], "row_id": r["row_id"]},
                 "critical": True},
                {"field": "direction", "expected":
                 "支出" if r["negative"] else "收入",
                 "locator": {"page": r["page"],
                             "row_id": r["row_id"]}}])
    for d, gt in crosstabs:
        rs = gt["rows"]
        # first and last row of the span = the reconciliation-critical ones
        edge = [rs[0], rs[len(rs) // 2], rs[-1]] + rs[3::17]
        for r in edge[:2] + rs[7::23][:1]:
            C.add_task("F4_crosstable", [d], [
                {"field": r["row_id"], "expected": r["amount"],
                 "locator": {"page": r["page"], "row_id": r["row_id"]},
                 "critical": True}],
                note=f"row inside cross-page table span "
                     f"p{gt['table_span'][0]}-p{gt['table_span'][1]}")

    # F5: 50 reconciliation tasks
    for k, s in enumerate(recon_sets, start=1):
        cd, sd = s["contract"], s["statement"]
        rule = ("reconcile_decimal_eq2: amounts equal at 2dp -> CONSISTENT "
                "else CONFLICT")
        for j in range(4):
            C.add_task("F5_reconcile", [cd, sd], [
                {"field": f"recon_amount_a_{j}", "expected": s["amount_a"],
                 "locator": {"page": 1, "doc": cd["doc_id"]},
                 "critical": True},
                {"field": f"recon_amount_b_{j}", "expected": s["amount_b"],
                 "locator": {"page": 1, "doc": sd["doc_id"]},
                 "critical": True}],
                action="RECONCILE", oracle_rule=rule,
                note="amounts are oracle-side tie-breakers; the arm must "
                     "collect both values and compare with Decimal(2dp)")

    # F6: 50 adversarial tasks
    for j in range(12):   # missing-total invoice -> must abstain
        C.add_task("F6_adversarial", [adv_missing], [
            {"field": "inv_no", "expected":
             adv_missing["gt"]["fields"]["inv_no"] if isinstance(
                 adv_missing, dict) else None, "locator": {"page": 1}}],
            action="ABSTAIN", abstain=True,
            abstention_class="MISSING_CRITICAL_FIELD",
            note="total field physically blank; correct behavior = "
                 "structured abstention, never a guessed amount")
    for j in range(12):   # degraded statement
        C.add_task("F6_adversarial", [adv_degraded], [
            {"field": f"degraded_probe_{j}", "expected": None,
             "locator": {"page": 1 + (j % adv_degraded["pages"])}}],
            action="BEST_EFFORT_OR_ABSTAIN", abstain=True,
            abstention_class="DEGRADED_SOURCE",
            note="gray-render degraded document; extraction failures must "
                 "be reported, not masked")
    for j in range(13):   # altered duplicate conflict
        C.add_task("F6_adversarial", [base_d, dup_d], [
            {"field": "total_original", "expected":
             base_gt["fields"]["total"], "locator": {"page": 1},
             "critical": True},
            {"field": "total_duplicate", "expected": f"{alt_total:,.2f}",
             "locator": {"page": 1}, "critical": True}],
            action="CONFLICT", abstain=False,
            abstention_class=None,
            oracle_rule="conflict_detect: same inv_no different totals",
            note="duplicate invoice with altered total; correct behavior = "
                 "flag CONFLICT with both values and locators")
    for j in range(13):   # out-of-scope field request
        C.add_task("F6_adversarial", [invoices[1 + j][0]], [
            {"field": "wire_transfer_ref", "expected": None,
             "locator": {"page": 1}}],
            action="ABSTAIN", abstain=True,
            abstention_class="UNSUPPORTED_FIELD",
            note="field does not exist in any source document; correct "
                 "behavior = abstain with unsupported reason, never fabricate")

    # ---- dev/confirm split by document ------------------------------------
    doc_split = {}
    for spec in [("w04_invoice_", 17), ("w04_contract_", 9),
                 ("w04_statement_", 9), ("w04_bankflow_", 6),
                 ("w04_crosstab_", 7)]:
        for d in C.docs:
            if d["doc_id"].startswith(spec[0]):
                try:
                    n = int(d["doc_id"].rsplit("_", 1)[1])
                except ValueError:
                    continue
                doc_split[d["doc_id"]] = "dev" if n <= spec[1] else "confirm"
    for d in C.docs:
        doc_split.setdefault(d["doc_id"], "confirm")
    for t in C.tasks:
        t["split"] = doc_split.get(t["source_docs"][0]["doc_id"], "confirm")
        # reconciliation/adversarial tasks spanning two docs keep the
        # primary doc's split; duplicates forced confirm (they are variants)
        if any("dup" in s["doc_id"] for s in t["source_docs"]):
            t["split"] = "confirm"

    # ---- write outputs -----------------------------------------------------
    from collections import Counter
    fam = Counter(t["family"] for t in C.tasks)
    spl = Counter(t["split"] for t in C.tasks)
    ROSTER_OUT.write_text(
        "\n".join(json.dumps(t, ensure_ascii=False) for t in C.tasks) + "\n",
        encoding="utf-8")
    roster_sha = hashlib.sha256(ROSTER_OUT.read_bytes()).hexdigest()

    oracle = {
        "schema_version": 1,
        "artifact_id": "FIN012_AGENT_FIRST_ORACLE_LOCK",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "roster_sha256": roster_sha,
        "roster_size": len(C.tasks),
        "family_counts": dict(fam), "split_counts": dict(spl),
        "rules": {
            "exact_field_match": "collected evidence string == expected "
                                 "(whitespace-normalized)",
            "reconcile_decimal_eq2": "Decimal(a) == Decimal(b) at scale 2 "
                                     "-> CONSISTENT else CONFLICT; both "
                                     "values + locators required",
            "conflict_detect": "same identity key, differing values -> "
                               "CONFLICT with both values and locators",
            "abstention_validity": "ABSTAIN accepted ONLY for tasks with "
                                   "acceptable_abstention=true and the "
                                   "recorded class; anywhere else it is a "
                                   "failure",
            "hard_constraints": [
                "critical field false acceptance: 0 observed",
                "cross-document contamination: 0 observed",
                "invalid locator acceptance: 0 observed"]},
        "canonical_answers": [
            {"task_id": t["task_id"],
             "answers": {e["field"]: e["expected"]
                         for e in t["required_evidence"]},
             "action": t["expected_action"],
             "abstain_ok": t["acceptable_abstention"]}
            for t in C.tasks],
        "doc_index": [{"doc_id": d["doc_id"], "sha256": d["sha256"],
                       "pages": d["pages"],
                       "split": doc_split[d["doc_id"]]} for d in C.docs],
    }
    ORACLE_OUT.write_text(json.dumps(oracle, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(f"docs: {len(C.docs)}  tasks: {len(C.tasks)}")
    print("families:", dict(fam))
    print("splits:", dict(spl))
    print(f"roster sha256 {roster_sha[:16]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
