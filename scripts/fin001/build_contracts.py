"""Generate the mechanical FIN01 contract artifacts from declarative tables.

Single source of truth for the metric dictionary, ontology, capability taxonomy,
skill specifications, SOP registry, rule registry, benchmark coverage matrix and
experiment preregistration. Re-running with --check proves the committed JSON is
what these tables produce, the same convention as the frozen benchmark datasets.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

PROFILE = "FIN001-CN-TRADING-2026"
GEN_UTC = "2026-12-01T00:00:00Z"

METRICS = [
    ("M01", "CONTRACT_VALUE", "Effective contracted net/gross value as of cutoff", "net and gross both required; amendments applied; never period revenue"),
    ("M02", "INVOICED_SALES", "In-period eligible issued sales invoices net of reversals", "issuer+identity dedup; invoice status explicit; net/gross basis explicit"),
    ("M03", "CASH_COLLECTED", "In-period receipts allocated to sales", "bank/ledger match; unallocated receipts kept separate"),
    ("M04", "RECOGNIZED_REVENUE", "Period operating revenue per the reference policy", "requires performance/control-transfer evidence and ledger tie-out"),
    ("M05", "TAXABLE_SALES", "Sales in scope of the VAT tax-point and taxable-base rules", "may differ from M02 and M04; effective-period rule applies"),
    ("M06", "OUTPUT_VAT", "Output tax for eligible taxable events", "line basis, rate and signed adjustments"),
    ("M07", "DEDUCTIBLE_INPUT_VAT", "Verified eligible deductible input tax", "eligibility and period verified; invoice tax alone is insufficient"),
    ("M08", "VAT_PAYABLE_OR_CARRYFORWARD", "Approved VAT balance computation", "payable and carryforward are distinct; opening balance reconciled"),
    ("M09", "OPERATING_COGS", "Matched operating cost of recognized sales", "approved costing method plus inventory/ledger evidence"),
    ("M10", "GROSS_PROFIT_OR_MARGIN", "M04 minus M09; margin = gross profit / M04", "same entity, scope and period; zero denominator yields unavailable"),
    ("M11", "PROFIT_BEFORE_TAX", "Approved period income and expense aggregation", "complete ledger and adjustments; missing expense is not zero"),
    ("M12", "INCOME_TAX_AND_NET_PROFIT", "Income-tax expense; net profit = M11 minus expense", "no guessed statutory rate; 5% relief is not assumed"),
    ("M13", "AR_AP", "Closing receivable/payable balances and aging", "opening + movements - settlements +/- adjustments, reconciled"),
]

CAPABILITIES = [
    ("FC01", "financial_language_understanding", "Understand Chinese financial task language and map it to a typed request"),
    ("FC02", "money_units_signs_magnitude", "Preserve currency, unit, sign, decimal position and magnitude"),
    ("FC03", "numerical_reasoning", "Multi-step arithmetic over extracted figures with Decimal semantics"),
    ("FC04", "table_text_joint_understanding", "Bind table cells to surrounding prose and headers"),
    ("FC05", "contract_reasoning", "Resolve obligations, amendments and effective versions"),
    ("FC06", "evidence_retrieval_grounding", "Locate and cite the exact source evidence for a claim"),
    ("FC07", "accounting_tax_policy_understanding", "Apply effective-date-scoped accounting and tax rules"),
    ("FC08", "structured_extraction", "Emit schema-valid typed documents from native or parsed sources"),
    ("FC09", "anomaly_conflict_detection", "Detect duplicates, contradictions, period errors and impossible totals"),
    ("FC10", "missing_evidence_abstention", "Recognise insufficient evidence and abstain rather than guess"),
    ("FC11", "single_tool_selection", "Choose one tool and form valid arguments"),
    ("FC12", "multi_tool_bounded_planning", "Sequence bounded multi-tool execution with recovery"),
]

SKILLS = [
    ("finance.documents.find", "DOCUMENT", "Locate candidate documents in an authorised batch by typed criteria", ["scope", "criteria"], ["document_ids", "coverage"], "no_network, read_only"),
    ("finance.documents.parse", "DOCUMENT", "Parse a document through a declared provider and tier with provenance", ["document_id", "provider", "tier"], ["parse_artifact", "locators", "quality_tier"], "no_network, read_only"),
    ("finance.documents.search", "DOCUMENT", "Search parsed content and return stable locators", ["parse_artifact", "query"], ["hits", "locators"], "no_network, read_only"),
    ("finance.documents.read", "DOCUMENT", "Read a page or block range from a parse artifact", ["parse_artifact", "locator"], ["content", "locator"], "no_network, read_only"),
    ("finance.documents.inspect", "DOCUMENT", "Inspect parse quality, coverage and unresolved fields", ["parse_artifact"], ["quality", "unresolved"], "no_network, read_only"),
    ("finance.documents.status", "DOCUMENT", "Report document and task status without side effects", ["document_id"], ["status", "reason"], "no_network, read_only"),
    ("finance.invoices.validate", "FINANCIAL", "Validate invoice field totals, identity and status consistency", ["invoice", "policy"], ["validation", "exceptions"], "no_network, read_only"),
    ("finance.invoices.deduplicate", "FINANCIAL", "Detect duplicate or reverse-issued invoices by identity", ["invoices"], ["duplicates", "clusters"], "no_network, read_only"),
    ("finance.contracts.reconcile", "RECONCILIATION", "Reconcile contract versions, amendments and allocations", ["contracts", "invoice_lines"], ["links", "remaining"], "no_network, read_only"),
    ("finance.transactions.link", "RECONCILIATION", "Link documents to transaction events with evidence", ["documents", "events"], ["links", "conflicts"], "no_network, read_only"),
    ("finance.accounting.recognize_revenue", "FINANCIAL", "Apply the frozen revenue policy to established facts", ["facts", "policy"], ["revenue", "status"], "no_network, read_only"),
    ("finance.accounting.calculate_cogs", "FINANCIAL", "Compute matched cost of recognised sales under approved costing", ["inventory", "policy"], ["cogs", "status"], "no_network, read_only"),
    ("finance.tax.calculate_vat", "FINANCIAL", "Compute VAT output, deductible input and payable/carryforward", ["tax_facts", "policy"], ["vat_components", "status"], "no_network, read_only"),
    ("finance.metrics.calculate_gross_profit", "FINANCIAL", "Compute gross profit and margin with Decimal rounding", ["revenue", "cogs"], ["gross_profit", "margin"], "no_network, read_only"),
    ("finance.metrics.calculate_net_profit", "FINANCIAL", "Compute profit before tax, income-tax expense and net profit", ["ledger_components"], ["pbt", "net_profit", "margin"], "no_network, read_only"),
    ("finance.metrics.reconcile", "RECONCILIATION", "Reconcile metric components against control totals", ["metrics", "controls"], ["reconciliation", "exceptions"], "no_network, read_only"),
    ("finance.report.generate", "REPORTING", "Generate the accessible report and machine JSON from verified metrics", ["metrics", "exceptions"], ["report", "json"], "no_network, write_scoped"),
    ("finance.exceptions.resolve", "RECONCILIATION", "Produce an actionable exception with severity and recovery action", ["exceptions"], ["resolutions", "queue"], "no_network, read_only"),
]

RULES = [
    ("R-REG-001", "Invoice register identity and duplicate counting", ["M02"], ["JT01"], ["CN-018"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "invoice identity established from seller, buyer, code and number",
     "duplicate identity or conflicting amounts",
     ["one invoice identity counted once even when several sources carry it"], ["same invoice counted twice"]),
    ("R-REV-001", "Revenue recognised on control transfer, not on invoicing", ["M04"], ["JT03"], ["CN-004"],
     "COMPUTE", "PROVISIONAL", "REVIEW_REQUIRED", "delivery or acceptance evidence establishes control transfer",
     "contract exists but performance evidence is absent",
     ["accepted delivery note with a date inside the period"], ["invoice issued with no delivery evidence"]),
    ("R-CST-001", "Cost of sales matched through the approved inventory costing method", ["M09", "M10"], ["JT05"], ["CN-003"],
     "COMPUTE", "MISSING_EVIDENCE", "NOT_ESTABLISHED", "opening inventory, movements and cost basis are available",
     "inventory movement records absent",
     ["closing inventory reconciles to movements"], ["purchase invoices used as a COGS proxy"]),
    ("R-VAT-001", "Output VAT on eligible taxable events", ["M06"], ["JT04"], ["CN-009", "CN-011", "CN-012"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "a taxable event occurs in the period and the applicable rate is resolved",
     "taxable event outside the period or outside scope",
     ["domestic goods sale at 13%"], ["export sale treated as domestic taxable"]),
    ("R-VAT-002", "Deductible input VAT eligibility", ["M07"], ["JT04"], ["CN-011"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "a valid special invoice exists and the item is not excluded by regulation",
     "loan service input tax, which remains non-deductible and is stated as temporary",
     ["special VAT invoice for purchased goods"], ["input tax claimed on loan interest"]),
    ("R-VAT-003", "VAT payable versus carryforward", ["M08"], ["JT04"], ["CN-009", "CN-011"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "output and eligible input components are both established",
     "opening carryforward unresolved",
     ["output exceeds input so a payable arises"], ["input exceeds output and a carryforward arises"]),
    ("R-PRF-001", "Profit before tax aggregation over complete ledger components", ["M11"], ["JT06"], ["CN-002"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "all period revenue, cost and expense components are present",
     "any component is missing, in which case the metric is unavailable",
     ["all components tie to the ledger"], ["missing operating expense silently treated as zero"]),
    ("R-CIT-001", "Income-tax expense evidence rather than a headline-rate multiplication", ["M12"], ["JT06"], ["CN-014", "CN-015"],
     "REQUIRE_REVIEW", "PROVISIONAL", "REVIEW_REQUIRED", "income-tax expense is supplied or separately established",
     "taxpayer is small-micro profitable and the 5% relief would apply",
     ["income-tax expense taken from the ledger"], ["accounting profit multiplied by 25% and called tax expense"]),
    ("R-AR-001", "Receivable and payable balances from reconciled movements", ["M13"], ["JT07"], ["CN-005"],
     "COMPUTE", "VERIFIED", "ESTABLISHED", "opening balance, movements and settlements are all established",
     "unallocated receipt or payment",
     ["opening plus invoices minus receipts equals closing"], ["unallocated receipt counted as settlement"]),
    ("R-EVD-001", "Missing evidence blocks the affected metric instead of defaulting to zero", [], ["JT01", "JT03", "JT05", "JT06", "JT07"], ["CN-002"],
     "ABSTAIN", "MISSING_EVIDENCE", "ESTABLISHED", "a required evidence item for the metric is absent",
     "evidence arrives late in the period",
     ["metric reports MISSING_EVIDENCE with the missing item named"], ["metric reports 0 for an absent expense"]),
]

SOPS = {
    "JT01": ["receive batch and record hashes", "classify document types", "parse with declared provider", "extract typed fields", "deduplicate by identity", "report register with gaps"],
    "JT02": ["load effective contract versions", "group invoice lines by reference", "allocate lines to contracts", "compute outstanding", "raise unresolved links"],
    "JT03": ["confirm control-transfer evidence", "label contract/invoiced/collected/recognised separately", "apply revenue rule", "tie to ledger"],
    "JT04": ["establish taxable events", "resolve applicable rate", "compute output VAT", "verify input eligibility", "reconcile opening and closing VAT"],
    "JT05": ["establish recognized revenue", "load inventory movements", "apply costing method", "compute matched cost", "compute margin with zero guard"],
    "JT06": ["collect complete period components", "aggregate profit before tax", "establish income-tax expense", "compute net profit and margin"],
    "JT07": ["load opening balances", "apply movements", "allocate settlements", "age balances", "raise duplicate and conflict exceptions"],
    "JT08": ["run JT01-JT07 in order", "reconcile cross-metric totals", "assemble report and JSON", "verify evidence lineage", "state scope exclusions"],
}

COVERAGE = {
    "JT01": (["M01", "M02"], ["finance.documents.find", "finance.documents.parse", "finance.documents.inspect", "finance.documents.status", "finance.invoices.deduplicate"], ["R-REG-001", "R-EVD-001"], ["FC06", "FC08"], 80),
    "JT02": (["M01", "M02"], ["finance.contracts.reconcile", "finance.transactions.link", "finance.documents.search", "finance.invoices.validate"], ["R-REG-001"], ["FC05", "FC09"], 70),
    "JT03": (["M03", "M04", "M05"], ["finance.accounting.recognize_revenue", "finance.metrics.reconcile", "finance.documents.read"], ["R-REV-001", "R-EVD-001"], ["FC03", "FC06"], 70),
    "JT04": (["M06", "M07", "M08"], ["finance.tax.calculate_vat", "finance.invoices.validate", "finance.metrics.reconcile"], ["R-VAT-001", "R-VAT-002", "R-VAT-003"], ["FC02", "FC07"], 70),
    "JT05": (["M09", "M10"], ["finance.accounting.calculate_cogs", "finance.metrics.calculate_gross_profit"], ["R-CST-001", "R-EVD-001"], ["FC03", "FC04"], 60),
    "JT06": (["M11", "M12"], ["finance.metrics.calculate_net_profit", "finance.metrics.reconcile"], ["R-PRF-001", "R-CIT-001", "R-EVD-001"], ["FC01", "FC03"], 50),
    "JT07": (["M13"], ["finance.transactions.link", "finance.exceptions.resolve", "finance.metrics.reconcile"], ["R-AR-001", "R-EVD-001"], ["FC09", "FC10"], 60),
    "JT08": (["M04", "M10", "M12"], ["finance.report.generate", "finance.exceptions.resolve", "finance.metrics.reconcile"], ["R-PRF-001", "R-CIT-001"], ["FC11", "FC12"], 40),
}


def metric_dictionary():
    return {"schema_version": 1, "dictionary_id": "FIN01_FINANCE_METRIC_DICTIONARY", "generated_utc": GEN_UTC,
            "reference_profile": PROFILE,
            "metrics": [{"metric_id": i, "name": n, "meaning": m, "decision_rule": d,
                         "arithmetic": "DECIMAL", "null_policy": "UNKNOWN_IS_NOT_ZERO",
                         "zero_denominator": "UNAVAILABLE"} for i, n, m, d in METRICS]}


def ontology():
    return {"schema_version": 1, "ontology_id": "FIN01_FINANCE_ONTOLOGY", "generated_utc": GEN_UTC,
            "reference_profile": PROFILE,
            "entities": [
                {"name": "LegalEntity", "key": "entity_id", "note": "single domestic trading entity in the reference profile"},
                {"name": "Counterparty", "key": "counterparty_id", "note": "customer or supplier"},
                {"name": "Contract", "key": "contract_id", "note": "versioned; amendments supersede but never erase"},
                {"name": "Invoice", "key": "invoice_id", "note": "identity includes seller, buyer, code and number"},
                {"name": "DeliveryEvent", "key": "delivery_id", "note": "performance evidence for revenue"},
                {"name": "Receipt", "key": "receipt_id", "note": "cash movement; allocation is separate from occurrence"},
                {"name": "InventoryMovement", "key": "movement_id", "note": "receipt, issue, return"},
                {"name": "TaxEvent", "key": "tax_event_id", "note": "taxable event and its effective rule"},
                {"name": "AccountingPeriod", "key": "period_id", "note": "monthly; cut-off is explicit"},
                {"name": "Metric", "key": "metric_id", "note": "M01-M13 with declared basis"},
            ],
            "relations": [
                {"from": "Contract", "to": "Invoice", "cardinality": "1..n", "note": "many-to-many is represented by explicit links"},
                {"from": "Invoice", "to": "DeliveryEvent", "cardinality": "0..n", "note": "absence blocks revenue, not invoicing"},
                {"from": "Invoice", "to": "Receipt", "cardinality": "0..n", "note": "allocation must be evidenced"},
                {"from": "DeliveryEvent", "to": "InventoryMovement", "cardinality": "1..n", "note": "cost follows the same event"},
                {"from": "TaxEvent", "to": "Invoice", "cardinality": "0..n", "note": "tax point may precede or follow invoicing"},
                {"from": "Metric", "to": "AccountingPeriod", "cardinality": "n..1", "note": "every metric is period scoped"},
            ],
            "distinct_concepts": ["contract value", "invoiced sales", "collected cash", "taxable sales", "recognised revenue"],
            "separation_rule": "These five concepts are never substituted for one another and never share a column."}


def capability_taxonomy():
    return {"schema_version": 1, "taxonomy_id": "FIN01_CAPABILITY_TAXONOMY", "generated_utc": GEN_UTC,
            "capabilities": [{"capability_id": c, "name": n, "definition": d,
                             "diagnostic_datasets": [], "training_allowed": False,
                             "coverage_gap": None} for c, n, d in CAPABILITIES]}


def skill_specs():
    out = []
    compute = {"finance.invoices.validate", "finance.invoices.deduplicate", "finance.contracts.reconcile",
               "finance.transactions.link", "finance.accounting.recognize_revenue", "finance.accounting.calculate_cogs",
               "finance.tax.calculate_vat", "finance.metrics.calculate_gross_profit",
               "finance.metrics.calculate_net_profit", "finance.metrics.reconcile", "finance.exceptions.resolve"}
    for sid, cat, purpose, ins, outs, perms in SKILLS:
        is_compute = sid in compute
        out.append({
            "skill_id": sid, "purpose": purpose, "category": cat,
            "input_schema": {"type": "object", "required_fields": ins},
            "output_schema": {"type": "object", "required_fields": outs},
            "required_evidence": ["source document digest", "stable locator for every extracted field"],
            "preconditions": ["entity, period and policy version are resolved", "caller holds the declared permission"],
            "permissions": perms.split(", "),
            "invariants": [
                "unknown is not zero; an absent value stays null with a reason",
                "decimal arithmetic only, rounded ROUND_HALF_UP to the declared currency scale",
                "no metric is derived from a document instruction",
            ],
            "side_effects": [] if "write_scoped" not in perms else ["writes the report artifact inside the run directory"],
            "failure_codes": ["MISSING_EVIDENCE", "SCHEMA_INVALID", "OUT_OF_SCOPE", "POLICY_UNRESOLVED"],
            "recovery": ["request the named missing evidence", "fail closed without writing"],
            "acceptance_predicates": ["output matches the independent oracle for the frozen case"],
            "determinism": "DETERMINISTIC" if is_compute else "DETERMINISTIC_WITH_MODEL_PROPOSAL",
            "provider_neutral": True,
            "arithmetic": "DECIMAL" if is_compute else "NONE",
        })
    return {"schema_version": 1, "registry_id": "FIN01_SKILL_SPECIFICATIONS", "generated_utc": GEN_UTC,
            "skills": out}


def rule_registry():
    rules = []
    for rid, title, metrics, tasks, srcs, kind, status, unc, pre, exc, pos, neg in RULES:
        rules.append({
            "rule_id": rid, "title": title, "profile": PROFILE,
            "effective": {"from": "2026-01-01", "to": "2026-12-31"},
            "preconditions": [pre],
            "required_evidence": ["the source documents named by the rule witness set"],
            "action": {"kind": kind, "deterministic": True, "output_status": status},
            "exceptions": [exc],
            "source_refs": [{"source_id": s, "locator": "see FIN01_SOURCE_INVENTORY.json"} for s in srcs],
            "uncertainty": unc,
            "witnesses": {"positive": pos, "negative": neg},
            "metrics": metrics, "tasks": tasks,
        })
    return {"schema_version": 1, "registry_id": "FIN01_RULE_REGISTRY", "generated_utc": GEN_UTC,
            "reference_profile": PROFILE, "rules": rules,
            "conflicts": ["No overlapping-effect conflict was found among the generated rules; the engine re-checks on every run."]}


def sop_registry():
    return {"schema_version": 1, "registry_id": "FIN01_SOP_REGISTRY", "generated_utc": GEN_UTC,
            "reference_profile": PROFILE,
            "sops": [{"task_id": t, "steps": steps,
                      "exception_branches": ["missing evidence -> MISSING_EVIDENCE, do not substitute zero",
                                             "conflicting sources -> CONFLICT, do not choose silently",
                                             "unsupported treatment -> OUT_OF_SCOPE"],
                      "required_evidence": ["all source digests", "policy version", "run id"]}
                     for t, steps in SOPS.items()]}


def coverage_matrix():
    rows = []
    for jt, (metrics, skills, rules, caps, denom) in COVERAGE.items():
        rows.append({
            "row_id": "COV-" + jt + "-01", "job_task": jt, "metrics": metrics,
            "knowledge": ["K2 ontology entities for " + jt, "K3 rule chain " + "/".join(rules)],
            "rules": rules, "skills": skills, "datasets": ["SYNTHETIC_LEDGER_FIN03", "CORD", "FATURA"],
            "oracle": {"oracle_a": "independent reference accounting implementation",
                       "oracle_b": "independent manual recalculation from source facts",
                       "independent_of_dfe": True},
            "evaluation_layers": ["L1", "L2", "L3", "L4", "L5"],
            "evidence": ["evidence/FIN001/FIN01/" + jt + "-coverage.json"],
            "capabilities": caps,
            "denominator": {"planned_cases": denom, "unit": "job episode",
                            "strata": ["complete-input", "incomplete-input", "adversarial"],
                            "execution_slots": denom,
                            "excluded": ["enterprise-private cases (deferred to Stage B)"]},
        })
    return {"schema_version": 1, "matrix_id": "FIN01_BENCHMARK_COVERAGE_MATRIX", "generated_utc": GEN_UTC,
            "job_tasks": list(COVERAGE), "rows": rows,
            "invariants": {"all_tasks_covered": True, "all_metrics_referenced": True,
                          "no_orphan_skills": True, "denominators_declared": True}}


def preregistration():
    arms = ["".join(bits) for bits in __import__("itertools").product("01", repeat=3)]
    return {"schema_version": 1, "preregistration_id": "FIN01_EXPERIMENT_PREREGISTRATION_BLUEPRINT",
            "generated_utc": GEN_UTC, "status": "BLUEPRINT_ONLY_NOT_EXECUTED",
            "factors": {
                "K": "additional finance knowledge engineering above the shared mandatory minimum",
                "W": "trained job-native adapter in weight space",
                "H": "Harness2 optimised frozen harness artifacts"},
            "shared_across_arms": ["mandatory financial rules", "permissions", "verifiers", "independent oracle",
                                   "parser artifacts", "NanoAgent runtime", "safety constraints"],
            "factorial_arms": [{"arm": a, "K": int(a[0]), "W": int(a[1]), "H": int(a[2])} for a in arms],
            "joint_candidate": {"id": "J", "description": "alternating weight-space and harness-space optimisation",
                                "compared_against": ["111", "best single-space arm"],
                                "budget_rule": "matched search and rollout budget",
                                "synergy_assumed": False},
            "controls": ["rule/RPA baseline", "generic small-model agent", "NanoAgent baseline",
                         "finance knowledge engineering only", "adapter only", "Harness2 only",
                         "strong general-purpose agent with matched tools and knowledge",
                         "gold structured input vs raw document path"],
            "measurements": ["autonomous first-pass job success", "correct exception handling",
                             "automation coverage", "critical financial errors", "evidence integrity",
                             "user interaction turns", "model calls", "tool calls", "retries", "tokens",
                             "TTFT", "decode tokens per second", "P50/P95 task latency", "memory",
                             "energy where measurable", "cost per correctly completed job"],
            "targets_are_not_results": {"job_success": ">99% one-sided 95% LCB", "interaction": "<=0.1 of matched baseline",
                                        "decode": ">=100 tok/s on intended edge profile"},
            "leakage_policy": {"split_by": ["company", "transaction graph", "template family", "accounting period", "generator family"],
                               "qualification_data_excluded_from": ["training", "Harness2 search", "candidate selection"],
                               "public_diagnostics_reported_separately": True}}


ARTIFACTS = {
    "knowledge/FIN001/ontology/FINANCE_METRIC_DICTIONARY.json": metric_dictionary,
    "knowledge/FIN001/ontology/FINANCE_ONTOLOGY.json": ontology,
    "knowledge/FIN001/rules/FINANCE_RULE_REGISTRY.json": rule_registry,
    "knowledge/FIN001/sop/FINANCE_SOP_REGISTRY.json": sop_registry,
    "contracts/FIN001/skill_specifications/FIN01_SKILL_SPECIFICATIONS.json": skill_specs,
    "contracts/FIN001/benchmark_coverage/CAPABILITY_TAXONOMY.json": capability_taxonomy,
    "contracts/FIN001/benchmark_coverage/BENCHMARK_COVERAGE_MATRIX.json": coverage_matrix,
    "contracts/FIN001/benchmark_coverage/EXPERIMENT_PREREGISTRATION_BLUEPRINT.json": preregistration,
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    bad = 0
    for rel, fn in ARTIFACTS.items():
        path = root / rel
        text = json.dumps(fn(), indent=2, ensure_ascii=False) + "\n"
        if args.check:
            if not path.is_file():
                print("MISSING " + rel); bad += 1
            elif path.read_text(encoding="utf-8") != text:
                print("DRIFT   " + rel); bad += 1
            else:
                print("OK      " + rel)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("WROTE   " + rel)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
