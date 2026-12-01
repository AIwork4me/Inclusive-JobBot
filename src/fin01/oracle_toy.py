"""A minimal, deliberately independent reference evaluator for FIN01 smoke fixtures.

This is NOT the production Deterministic Financial Engine and it must never be imported
by one. Its only job is to answer, for a handful of synthetic ledger-first cases, the
question "does the declared contract actually determine a unique answer?". If the
fixtures and this evaluator disagree, one of them is wrong and the blueprint is not yet
executable.

Rules encoded here are the ones the FIN01 rule registry claims to be deterministic:
  M04 requires delivery evidence; an absent delivery is UNKNOWN, not zero.
  M02 counts an invoice identity once and applies signed reversals.
  M09 is matched cost; without inventory evidence the margin is unavailable.
  M08 splits payable from carryforward.
  a zero denominator yields UNAVAILABLE, never 0 and never an exception.
"""
from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

MONEY = Decimal("0.01")
RATIO = Decimal("0.0001")
UNAVAILABLE = None


def money(value) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)


def ratio(num: Decimal | None, den: Decimal | None) -> Decimal | None:
    if num is None or den is None or den == 0:
        return UNAVAILABLE
    return (num / den).quantize(RATIO, rounding=ROUND_HALF_UP)


def evaluate(case: dict[str, Any]) -> dict[str, Any]:
    """Return metric_id -> {value, status} for one synthetic case."""
    facts = case["facts"]
    period = case["period"]
    rate = Decimal(str(case["vat_rate"]))
    out: dict[str, Any] = {}

    def put(mid, value, status="VERIFIED"):
        out[mid] = {"value": value, "status": status}

    # M01 contract value: signed amendments applied to the base value
    base = Decimal(str(facts["contract_value"]))
    for amt in facts.get("amendments", []):
        base += Decimal(str(amt))
    put("M01", money(base))

    # M02 invoiced sales: one count per identity, reversals are negative amounts
    seen: set[str] = set()
    total = Decimal("0")
    for inv in facts.get("invoices", []):
        key = inv["identity"]
        if key in seen:
            continue
        seen.add(key)
        if inv.get("period", period) != period:
            continue
        total += Decimal(str(inv["net"]))
    put("M02", money(total))

    # M03 cash collected: only allocated receipts count
    cash = sum((Decimal(str(r["allocated"])) for r in facts.get("receipts", [])
                if r.get("period", period) == period), Decimal("0"))
    put("M03", money(cash))

    # M04 recognised revenue: needs accepted delivery inside the period
    if facts.get("revenue_established_zero"):
        put("M04", money(0))
    else:
        delivered = [d for d in facts.get("deliveries", [])
                     if d.get("accepted") and d.get("period", period) == period]
        if not delivered:
            put("M04", UNAVAILABLE, "MISSING_EVIDENCE")
        else:
            put("M04", money(sum((Decimal(str(d["net"])) for d in delivered), Decimal("0"))))

    # M05 taxable sales mirrors established revenue for domestic taxable goods
    put("M05", out["M04"]["value"], out["M04"]["status"])

    # M06 output VAT on taxable sales
    if out["M05"]["value"] is None:
        put("M06", UNAVAILABLE, "MISSING_EVIDENCE")
    else:
        put("M06", money(out["M05"]["value"] * rate))

    # M07 deductible input VAT; loan-service interest is excluded by regulation
    in_total = Decimal("0")
    for inv in facts.get("input_invoices", []):
        if inv.get("loan_service"):
            continue
        in_total += Decimal(str(inv["vat"]))
    put("M07", money(in_total))

    # M08 payable and carryforward are distinct
    if out["M06"]["value"] is None:
        put("M08", UNAVAILABLE, "MISSING_EVIDENCE")
    else:
        net_vat = out["M06"]["value"] - out["M07"]["value"]
        if net_vat >= 0:
            put("M08", money(net_vat))
        else:
            put("M08", UNAVAILABLE, "NO_PAYABLE_CARRYFORWARD")

    # M09 matched cost
    if facts.get("cogs") is None or out["M04"]["value"] is None:
        put("M09", UNAVAILABLE, "MISSING_EVIDENCE")
    else:
        put("M09", money(facts["cogs"]))

    # M10 gross profit and margin
    if out["M04"]["value"] is None or out["M09"]["value"] is None:
        put("M10", UNAVAILABLE, "MISSING_EVIDENCE")
        out["M10_MARGIN"] = {"value": UNAVAILABLE, "status": "MISSING_EVIDENCE"}
    else:
        gp = out["M04"]["value"] - out["M09"]["value"]
        put("M10", money(gp))
        out["M10_MARGIN"] = {"value": ratio(gp, out["M04"]["value"]),
                             "status": "VERIFIED" if out["M04"]["value"] else "UNAVAILABLE"}

    # M11 profit before tax
    if out["M10"]["value"] is None:
        put("M11", UNAVAILABLE, "MISSING_EVIDENCE")
    else:
        put("M11", money(out["M10"]["value"] - Decimal(str(facts.get("operating_expenses", 0)))))

    # M12 net profit, with tax expense supplied rather than derived from a headline rate
    if out["M11"]["value"] is None or facts.get("income_tax_expense") is None:
        put("M12", UNAVAILABLE, "MISSING_EVIDENCE")
    else:
        put("M12", money(out["M11"]["value"] - Decimal(str(facts["income_tax_expense"]))))

    # M13 receivables
    ar = Decimal(str(facts.get("opening_ar", 0))) + out["M02"]["value"] - out["M03"]["value"]
    put("M13", money(ar))
    return out
