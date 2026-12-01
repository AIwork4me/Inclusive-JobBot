"""Minimal valid FIN01 artifacts used as a baseline by the invariant tests.

Every factory returns a document that satisfies the whole invariant set. Tests
break exactly one property and assert that the matching finding appears, which
is what makes the negative tests meaningful: a mutation that is not detected
means the check is not doing its job.
"""

from __future__ import annotations

import copy
from typing import Any

# Non-degenerate hex digests: the invariant engine rejects a digest whose bytes are
# all identical, because that is a placeholder rather than a real hash.
SHA_A = "3f1c9a4e7b2d5086" * 4
SHA_B = "c7e2b91d4a6f0352" * 4
PROFILE = "FIN001-CN-TRADING-2026"


def dataset(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "dataset_id": "CORD",
        "name": "CORD receipt dataset",
        "maintainer": "Clova AI Research",
        "source_url": "https://github.com/clovaai/cord",
        "primary_evidence_urls": ["https://github.com/clovaai/cord/blob/master/LICENSE"],
        "license": {
            "code": "MIT",
            "name": "MIT License",
            "url": "https://github.com/clovaai/cord/blob/master/LICENSE",
            "verified": True,
            "covers_annotations": True,
            "covers_underlying_documents": False,
            "commercial_use": "ALLOWED",
            "evidence_quote": "Permission is hereby granted, free of charge (excerpt, fixture)",
        },
        "allowed_uses": {
            "internal_research_evaluation": "ALLOWED",
            "commercial_oriented_evaluation": "ALLOWED",
            "sft": "ALLOWED",
            "rl_harness_adapter": "ALLOWED",
            "harness2_optimization": "ALLOWED",
            "public_product_demonstration": "ALLOWED",
            "derivative_model_distribution": "ALLOWED",
            "raw_dataset_redistribution": "ALLOWED",
        },
        "admission_state": "ADMITTED",
        "artifacts": [{"url": "https://example.org/cord.zip", "sha256": SHA_A, "bytes": 100, "file_count": 2, "split": "train"}],
        "splits": ["train"],
        "privacy": {
            "contains_personal_data": False,
            "contains_business_confidential": False,
            "risk": "LOW",
            "controls": ["annotations only"],
        },
        "contamination": {"risk": "LOW", "public_leaderboard_exposure": True, "notes": "fixture"},
        "reviewer": {"role": "data reviewer", "identity": "REVIEWER_PLACEHOLDER", "independent_of_author": True},
        "decision_date": "2026-12-01",
        "rationale": "Fixture rationale long enough to satisfy the minimum length rule.",
    }
    base.update(over)
    return base


def admission_registry(datasets: list[dict[str, Any]] | None = None, **over: Any) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schema_version": 1,
        "registry_id": "FIN01_DATASET_ADMISSION_REGISTRY",
        "generated_utc": "2026-12-01T00:00:00Z",
        "review_status": "DRAFT_READY",
        "datasets": datasets if datasets is not None else [dataset()],
    }
    doc.update(over)
    return doc


def manifest_entry(registry_doc: dict[str, Any] | None = None, **over: Any) -> dict[str, Any]:
    ds = (registry_doc or admission_registry())["datasets"][0]
    art = ds["artifacts"][0]
    base: dict[str, Any] = {
        "dataset_id": ds["dataset_id"],
        "admission_state": ds["admission_state"],
        "source_url": ds["source_url"],
        "release": "fixture-1.0",
        "split": "train",
        "verified": True,
        "storage": "LOCAL_OUTSIDE_GIT",
        "artifacts": [{"url": art["url"], "path": "raw/cord.zip", "sha256": art["sha256"],
                       "bytes": art["bytes"], "file_count": art["file_count"], "status": "VERIFIED"}],
    }
    base.update(over)
    return base


def dataset_manifest(entries: list[dict[str, Any]] | None = None, **over: Any) -> dict[str, Any]:
    entries = entries if entries is not None else [manifest_entry()]
    arts = [a for e in entries for a in e["artifacts"]]
    doc: dict[str, Any] = {
        "schema_version": 1,
        "manifest_id": "FIN01_DATASET_MANIFEST",
        "generated_utc": "2026-12-01T00:00:00Z",
        "acquisition_run": {
            "run_id": "ACQ-FIXTURE",
            "host_role": "research workstation",
            "os": "Windows 11",
            "python": "3.12",
            "script": "scripts/fin001/acquire.py",
            "script_sha256": SHA_B,
        },
        "totals": {
            "entries": len(entries),
            "artifacts": len(arts),
            "bytes": sum(a["bytes"] for a in arts),
            "verified": len([a for a in arts if a["status"] == "VERIFIED"]),
            "failed": 0,
        },
        "entries": entries,
    }
    doc.update(over)
    return doc


def source(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "source_id": "MOF-001",
        "issuing_authority": "Ministry of Finance",
        "title": "Enterprise Accounting Standard No.14 Revenue",
        "doc_number": "Cai Kuai [2017] No.22",
        "published_date": "2017-07-05",
        "effective_from": "2021-01-01",
        "effective_to": None,
        "superseded_by": None,
        "jurisdiction": "CN",
        "url": "https://www.mof.gov.cn/",
        "evidence_level": "E1",
        "fetched": True,
        "evidence_quote": "fixture quote",
        "review_status": "DRAFT_READY",
        "applicability": {"reference_profile": PROFILE, "regime": "GENERAL_VAT_TAXPAYER_CN_2026", "notes": "fixture"},
    }
    base.update(over)
    return base


def source_inventory(sources: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "registry_id": "FIN01_SOURCE_INVENTORY",
        "generated_utc": "2026-12-01T00:00:00Z",
        "sources": sources if sources is not None else [source()],
    }


def reference_policy(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "policy_id": "FIN01_REFERENCE_POLICY",
        "reference_profile": PROFILE,
        "effective": {"from": "2026-01-01", "to": "2026-12-31"},
        "rounding": {"currency_scale": 2, "mode": "ROUND_HALF_UP", "ratio_scale": 4},
        "source_refs": [{"source_id": "MOF-001"}],
        "review_status": "DRAFT_READY",
        "reviewer": {"role": "research reviewer", "identity": "PLACEHOLDER", "independent_of_author": False},
    }
    base.update(over)
    return base


def metric_dictionary() -> dict[str, Any]:
    names = {
        "M01": "CONTRACT_VALUE", "M02": "INVOICED_SALES", "M03": "CASH_COLLECTED",
        "M04": "RECOGNIZED_REVENUE", "M05": "TAXABLE_SALES", "M06": "OUTPUT_VAT",
        "M07": "DEDUCTIBLE_INPUT_VAT", "M08": "VAT_PAYABLE_OR_CARRYFORWARD", "M09": "OPERATING_COGS",
        "M10": "GROSS_PROFIT_OR_MARGIN", "M11": "PROFIT_BEFORE_TAX", "M12": "INCOME_TAX_AND_NET_PROFIT",
        "M13": "AR_AP",
    }
    return {
        "schema_version": 1,
        "dictionary_id": "FIN01_FINANCE_METRIC_DICTIONARY",
        "metrics": [{"metric_id": k, "name": v} for k, v in sorted(names.items())],
    }


def rule(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "rule_id": "R-REV-001",
        "title": "Recognize revenue on control transfer",
        "profile": PROFILE,
        "effective": {"from": "2021-01-01", "to": None},
        "preconditions": ["delivery or acceptance evidence exists"],
        "required_evidence": ["accepted delivery note"],
        "action": {"kind": "COMPUTE", "deterministic": True, "output_status": "VERIFIED"},
        "exceptions": ["no acceptance evidence"],
        "source_refs": [{"source_id": "MOF-001", "locator": "CAS14 art.4", "quote": "fixture"}],
        "uncertainty": "ESTABLISHED",
        "witnesses": {"positive": ["delivered and accepted"], "negative": ["contract only"]},
        "metrics": ["M04"],
        "tasks": ["JT03"],
    }
    base.update(over)
    return base


def rule_registry(rules: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "registry_id": "FIN01_RULE_REGISTRY",
        "generated_utc": "2026-12-01T00:00:00Z",
        "reference_profile": PROFILE,
        "rules": rules if rules is not None else [rule()],
    }


SKILL_TABLE = [
    ("finance.documents.find", "DOCUMENT", False),
    ("finance.documents.parse", "DOCUMENT", False),
    ("finance.documents.search", "DOCUMENT", False),
    ("finance.documents.read", "DOCUMENT", False),
    ("finance.documents.inspect", "DOCUMENT", False),
    ("finance.documents.status", "DOCUMENT", False),
    ("finance.invoices.validate", "FINANCIAL", True),
    ("finance.invoices.deduplicate", "FINANCIAL", True),
    ("finance.contracts.reconcile", "RECONCILIATION", True),
    ("finance.transactions.link", "RECONCILIATION", True),
    ("finance.accounting.recognize_revenue", "FINANCIAL", True),
    ("finance.accounting.calculate_cogs", "FINANCIAL", True),
    ("finance.tax.calculate_vat", "FINANCIAL", True),
    ("finance.metrics.calculate_gross_profit", "FINANCIAL", True),
    ("finance.metrics.calculate_net_profit", "FINANCIAL", True),
    ("finance.metrics.reconcile", "RECONCILIATION", True),
    ("finance.report.generate", "REPORTING", False),
    ("finance.exceptions.resolve", "RECONCILIATION", True),
]


def skill(skill_id: str, category: str, compute: bool, **over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "skill_id": skill_id,
        "purpose": "Provider neutral fixture skill used to exercise the FIN01 invariant engine.",
        "category": category,
        "input_schema": {"type": "object", "required_fields": ["entity_id"]},
        "output_schema": {"type": "object", "required_fields": ["status"]},
        "required_evidence": ["source document digest"],
        "preconditions": ["scope authorised"],
        "permissions": ["no_network", "read_only"],
        "invariants": [
            "unknown is not zero; absent evidence never becomes a numeric zero",
            "decimal arithmetic only, rounded ROUND_HALF_UP to the declared scale",
        ],
        "side_effects": [],
        "failure_codes": ["MISSING_EVIDENCE", "SCHEMA_INVALID"],
        "recovery": ["request the missing evidence"],
        "acceptance_predicates": ["output matches the independent oracle"],
        "determinism": "DETERMINISTIC" if compute else "DETERMINISTIC_WITH_MODEL_PROPOSAL",
        "provider_neutral": True,
        "arithmetic": "DECIMAL" if compute else "NONE",
        "tasks": ["JT01"],
        "metrics": [],
    }
    base.update(over)
    return base


def skill_registry(skills: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if skills is None:
        skills = [skill(sid, cat, comp) for sid, cat, comp in SKILL_TABLE]
    return {
        "schema_version": 1,
        "registry_id": "FIN01_SKILL_SPECIFICATIONS",
        "generated_utc": "2026-12-01T00:00:00Z",
        "skills": skills,
    }


COVERAGE_PLAN: dict[str, dict[str, Any]] = {
    "JT01": {"metrics": ["M02"],
             "skills": ["finance.documents.find", "finance.documents.parse", "finance.documents.inspect",
                        "finance.documents.status", "finance.invoices.deduplicate"],
             "rules": ["R-REG-001"], "capabilities": ["FC06", "FC08"]},
    "JT02": {"metrics": ["M01"],
             "skills": ["finance.contracts.reconcile", "finance.transactions.link",
                        "finance.documents.search", "finance.invoices.validate"],
             "rules": ["R-CON-001"], "capabilities": ["FC05", "FC09"]},
    "JT03": {"metrics": ["M03", "M04", "M05"],
             "skills": ["finance.accounting.recognize_revenue", "finance.metrics.reconcile",
                        "finance.documents.read"],
             "rules": ["R-REV-001"], "capabilities": ["FC03", "FC06"]},
    "JT04": {"metrics": ["M06", "M07", "M08"],
             "skills": ["finance.tax.calculate_vat", "finance.invoices.validate", "finance.metrics.reconcile"],
             "rules": ["R-VAT-001"], "capabilities": ["FC02", "FC07"]},
    "JT05": {"metrics": ["M09", "M10"],
             "skills": ["finance.accounting.calculate_cogs", "finance.metrics.calculate_gross_profit"],
             "rules": ["R-CST-001"], "capabilities": ["FC03", "FC04"]},
    "JT06": {"metrics": ["M11", "M12"],
             "skills": ["finance.metrics.calculate_net_profit", "finance.metrics.reconcile"],
             "rules": ["R-PRF-001"], "capabilities": ["FC01", "FC03"]},
    "JT07": {"metrics": ["M13"],
             "skills": ["finance.transactions.link", "finance.exceptions.resolve", "finance.metrics.reconcile"],
             "rules": ["R-AR-001"], "capabilities": ["FC09", "FC10"]},
    "JT08": {"metrics": ["M04", "M10", "M12"],
             "skills": ["finance.report.generate", "finance.exceptions.resolve", "finance.metrics.reconcile"],
             "rules": ["R-REV-001", "R-PRF-001"], "capabilities": ["FC11", "FC12"]},
}

RULE_TABLE = [
    ("R-REG-001", "Invoice register identity", ["M02"], ["JT01"]),
    ("R-CON-001", "Contract value aggregation", ["M01"], ["JT02"]),
    ("R-REV-001", "Revenue recognition", ["M03", "M04", "M05"], ["JT03"]),
    ("R-VAT-001", "VAT output and input", ["M06", "M07", "M08"], ["JT04"]),
    ("R-CST-001", "Costing and gross margin", ["M09", "M10"], ["JT05"]),
    ("R-PRF-001", "Profit aggregation", ["M11", "M12"], ["JT06"]),
    ("R-AR-001", "Receivables and payables", ["M13"], ["JT07"]),
]


def full_rule_registry() -> dict[str, Any]:
    return rule_registry([rule(rule_id=rid, title=title, metrics=metrics, tasks=tasks)
                          for rid, title, metrics, tasks in RULE_TABLE])


def coverage_row(job_task: str, **over: Any) -> dict[str, Any]:
    plan = COVERAGE_PLAN[job_task]
    base: dict[str, Any] = {
        "row_id": "COV-" + job_task + "-01",
        "job_task": job_task,
        "metrics": plan["metrics"],
        "knowledge": ["K3 rule chain for " + job_task],
        "rules": plan["rules"],
        "skills": plan["skills"],
        "datasets": ["CORD"],
        "oracle": {"oracle_a": "reference accounting implementation",
                   "oracle_b": "independent manual calculation",
                   "independent_of_dfe": True},
        "evaluation_layers": ["L1", "L2", "L3", "L4", "L5"],
        "evidence": ["evidence/FIN001/FIN01/" + job_task + ".json"],
        "capabilities": plan["capabilities"],
        "denominator": {"planned_cases": 10, "unit": "episode", "strata": ["complete-input"],
                        "execution_slots": 10},
    }
    base.update(over)
    return base


def coverage_matrix(rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if rows is None:
        rows = [coverage_row(jt) for jt in COVERAGE_PLAN]
    return {
        "schema_version": 1,
        "matrix_id": "FIN01_BENCHMARK_COVERAGE_MATRIX",
        "generated_utc": "2026-12-01T00:00:00Z",
        "job_tasks": list(COVERAGE_PLAN),
        "rows": rows,
        "invariants": {
            "all_tasks_covered": True,
            "all_metrics_referenced": True,
            "no_orphan_skills": True,
            "denominators_declared": True,
        },
    }


def hw_component(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "component_id": "torch.matmul.fp16",
        "engine": "TorchSanity",
        "pipeline": "rocm-sanity",
        "backend": "ROCm_HIP",
        "device": "AMD Radeon RX 7900 XTX",
        "is_learned_model": False,
        "tensor_device": "cuda:0",
        "gpu_execution_witness": [{"kind": "TORCH_TENSOR_DEVICE", "value": "cuda:0", "source": "torch sanity run"}],
        "model_artifact_sha256": SHA_A,
        "input_digest": SHA_B,
        "output_schema_valid": True,
        "locator_valid": True,
        "verdict": "PASS",
    }
    base.update(over)
    return base


#: Family components that back each summary verdict key in the GO fixture.
#: Every learned entry carries a run-bound witness so the fixture satisfies
#: the C00 witness-binding invariant honestly.
HW_GO_RUN_ID = "HW01-20261201T000000Z-abcdef"


def _learned_component(component_id: str, engine: str, pipeline: str, **over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "component_id": component_id,
        "engine": engine,
        "pipeline": pipeline,
        "backend": "ROCm_HIP",
        "device": "AMD Radeon RX 7900 XTX",
        "is_learned_model": True,
        "tensor_device": "cuda:0",
        "gpu_execution_witness": [
            {"kind": "PROFILER_KERNEL", "value": "hip kernel dispatch on gfx1100",
             "source": "in-process profiler", "run_id": HW_GO_RUN_ID},
            {"kind": "ENGINE_LOG_OFFLOAD", "value": "all layers offloaded",
             "source": "engine log", "run_id": HW_GO_RUN_ID},
        ],
        "model_artifact_sha256": SHA_A,
        "input_digest": SHA_B,
        "output_schema_valid": True,
        "locator_valid": True,
        "verdict": "PASS",
    }
    base.update(over)
    return base


def _go_components() -> list[dict[str, Any]]:
    return [
        hw_component(),
        _learned_component("mineru.small_models", "MinerU", "basic/standard small models"),
        _learned_component("mineru.vlm", "MinerU", "standard/advanced VLM"),
        _learned_component("mineru.pipeline", "MinerU", "document pipeline"),
        _learned_component("paddleocr.learned", "PaddleOCR", "layout + OCR"),
        _learned_component("paddleocr.vlm", "PaddleOCR", "PaddleOCR-VL 1.6"),
        _learned_component("paddleocr.pipeline", "PaddleOCR", "document pipeline"),
        {
            "component_id": "native.parsing",
            "engine": "Native",
            "pipeline": "native structured parsing",
            "backend": "NATIVE_XML",
            "device": "host CPU",
            "is_learned_model": False,
            "gpu_execution_witness": [],
            "input_digest": SHA_B,
            "output_schema_valid": True,
            "locator_valid": True,
            "verdict": "PASS",
        },
    ]


def hw_evidence(**over: Any) -> dict[str, Any]:
    controls = [
        {"control_id": "NC-%02d" % i, "description": "negative control %d" % i, "simulated": True,
         "expected": "rejected", "observed": "rejected", "verdict": "PASS"}
        for i in range(1, 13)
    ]
    base: dict[str, Any] = {
        "schema_version": 1,
        "run_id": HW_GO_RUN_ID,
        "created_utc": "2026-12-01T00:00:00Z",
        "host": {
            "os_caption": "Microsoft Windows 11 Pro",
            "os_build": "10.0.26300",
            "cpu": "Intel Core i7-13700K",
            "ram_bytes": 34115715072,
            "windows_powershell": "5.1.26100.9818",
            "amd_driver_version": "32.0.99999.9999",
            "machine_owner_authorization": "GRANTED",
            "driver_compliance": {
                "required_adrenalin_release": "RN-RAD-WIN-26-11-2",
                "installed_driver_version": "32.0.99999.9999",
                "matches_official_requirement": True,
                "official_source_url": "https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html",
            },
        },
        "release": {
            "product": "ROCm Core SDK",
            "version": "10.2.0",
            "channel": "STABLE",
            "provenance_urls": ["https://rocm.docs.amd.com/en/docs-10.2.0/install/rocm.html"],
            "is_nightly": False,
            "release_notes_date": "2026-11-18",
        },
        "runtime": {"python": "3.12.10", "isolation": "VENV_APPLICATION_LOCAL",
                    "packages": [{"name": "torch", "version": "2.15.0+rocm10.2.0", "sha256": SHA_A}],
                    "hip_runtime_dlls": [{"name": "amdhip64_7.dll", "sha256": SHA_B, "path_kind": "VENV_BUNDLED"}]},
        "gpu": {"marketing_name": "AMD Radeon RX 7900 XTX", "pci_id": "PCI\\VEN_1002&DEV_744C",
                "device_id": "744C", "gfx_target": "gfx1100", "vram_bytes": 25757220864,
                "matches_required_target": True, "required_target": "gfx1100", "hip_agent_name": "gfx1100"},
        "components": _go_components(),
        "controls": controls,
        "verdicts": {"rocm_runtime": "PASS", "mineru_small_models": "PASS", "mineru_vlm": "PASS",
                     "mineru_pipeline": "PASS", "paddleocr_learned": "PASS", "paddleocr_vlm": "PASS",
                     "paddleocr_pipeline": "PASS", "native_parsing": "PASS",
                     "combined": "FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_GO"},
        "evidence_integrity": {"bound_to_run_id": True, "input_digests_present": True,
                               "artifact_digests_present": True, "remote_inference_used": False,
                               "synthetic_telemetry": False, "stale_cache_used": False},
    }
    base.update(over)
    return deep(base)


def deep(value: Any) -> Any:
    return copy.deepcopy(value)
