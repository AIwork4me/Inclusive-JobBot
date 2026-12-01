"""Mechanical invariants for the FIN01 research foundation.

Design rules:

* A check never mutates its input and never "fixes" an artifact.
* A missing prerequisite is an ERROR, not a skip.
* Fail-closed: an artifact that cannot prove a property does not get the
  property. In particular, absence of a GPU execution witness can never be
  read as success.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any, Iterable, Sequence

ERROR = "ERROR"
WARNING = "WARNING"

CANONICAL_SKILLS: tuple[str, ...] = (
    "finance.documents.find",
    "finance.documents.parse",
    "finance.documents.search",
    "finance.documents.read",
    "finance.documents.inspect",
    "finance.documents.status",
    "finance.invoices.validate",
    "finance.invoices.deduplicate",
    "finance.contracts.reconcile",
    "finance.transactions.link",
    "finance.accounting.recognize_revenue",
    "finance.accounting.calculate_cogs",
    "finance.tax.calculate_vat",
    "finance.metrics.calculate_gross_profit",
    "finance.metrics.calculate_net_profit",
    "finance.metrics.reconcile",
    "finance.report.generate",
    "finance.exceptions.resolve",
)

CANONICAL_METRICS: tuple[str, ...] = tuple(f"M{i:02d}" for i in range(1, 14))
CANONICAL_TASKS: tuple[str, ...] = tuple(f"JT{i:02d}" for i in range(1, 9))
CANONICAL_CAPABILITIES: tuple[str, ...] = tuple(f"FC{i:02d}" for i in range(1, 13))

#: Allowed-use keys, in the order used by every FIN01 admission record.
USE_KEYS: tuple[str, ...] = (
    "internal_research_evaluation",
    "commercial_oriented_evaluation",
    "sft",
    "rl_harness_adapter",
    "harness2_optimization",
    "public_product_demonstration",
    "derivative_model_distribution",
    "raw_dataset_redistribution",
)

#: Uses that move data or model artifacts beyond internal research custody.
COMMERCIAL_USES: tuple[str, ...] = (
    "commercial_oriented_evaluation",
    "sft",
    "rl_harness_adapter",
    "derivative_model_distribution",
    "raw_dataset_redistribution",
)

NON_COMMERCIAL_LICENSES = ("CC-BY-NC-4.0", "CC-BY-NC-SA-4.0")


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    where: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def _err(code: str, where: str, message: str) -> Finding:
    return Finding(code, ERROR, where, message)


def _warn(code: str, where: str, message: str) -> Finding:
    return Finding(code, WARNING, where, message)


def _errors(findings: Iterable[Finding]) -> list[Finding]:
    return [f for f in findings if f.severity == ERROR]


def _overlap(a_from: str, a_to: str | None, b_from: str, b_to: str | None) -> bool:
    """Half-open date ranges overlap check on ISO YYYY-MM-DD strings."""
    a_end = a_to or "9999-12-31"
    b_end = b_to or "9999-12-31"
    return a_from <= b_end and b_from <= a_end


# --------------------------------------------------------------------------- #
# Dataset admission
# --------------------------------------------------------------------------- #
def validate_admission_registry(registry: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    datasets = registry.get("datasets")
    if not isinstance(datasets, list):
        return [_err("FIN01-ADM-000", "admission_registry", "datasets must be a list")]

    seen: dict[str, int] = {}
    for idx, ds in enumerate(datasets):
        where = f"datasets[{idx}]"
        did = ds.get("dataset_id", f"<missing:{idx}>")
        if did in seen:
            findings.append(_err("FIN01-ADM-001", where, f"duplicate dataset_id {did!r} (first at index {seen[did]})"))
        seen[did] = idx

        lic = ds.get("license", {}) or {}
        state = ds.get("admission_state")
        uses = ds.get("allowed_uses", {}) or {}
        missing_uses = [k for k in USE_KEYS if k not in uses]
        if missing_uses:
            findings.append(_err("FIN01-ADM-011", where, f"{did}: allowed_uses missing keys {missing_uses}"))

        if state == "ADMITTED":
            if not lic.get("verified"):
                findings.append(_err("FIN01-ADM-002", where, f"{did}: ADMITTED with unverified license"))
            if lic.get("commercial_use") in (None, "UNKNOWN"):
                findings.append(
                    _err("FIN01-ADM-003", where,
                         f"{did}: ADMITTED while commercial_use is {lic.get('commercial_use')!r}; "
                         "unknown permission is not approval"))
            if not ds.get("artifacts"):
                findings.append(_err("FIN01-ADM-004", where, f"{did}: ADMITTED with no bound artifact digest"))
            if uses.get("internal_research_evaluation") in ("PROHIBITED", None):
                findings.append(
                    _err("FIN01-ADM-006", where,
                         f"{did}: ADMITTED but internal_research_evaluation is "
                         f"{uses.get('internal_research_evaluation')!r}"))

        if lic.get("code") in NON_COMMERCIAL_LICENSES:
            if lic.get("commercial_use") == "ALLOWED":
                findings.append(
                    _err("FIN01-ADM-005", where,
                         f"{did}: non-commercial license {lic.get('code')} declared commercially allowed"))
            for key in COMMERCIAL_USES:
                if uses.get(key) == "ALLOWED":
                    findings.append(
                        _err("FIN01-ADM-005", where,
                             f"{did}: non-commercial license {lic.get('code')} allows {key}; quarantine it instead"))

        if state == "REJECTED":
            allowed = [k for k, v in uses.items() if v == "ALLOWED"]
            if allowed:
                findings.append(_err("FIN01-ADM-007", where, f"{did}: REJECTED but still allows {allowed}"))

        if state in ("QUARANTINED", "RESTRICTED"):
            for key in ("sft", "rl_harness_adapter", "derivative_model_distribution", "raw_dataset_redistribution"):
                if uses.get(key) == "ALLOWED":
                    findings.append(
                        _err("FIN01-ADM-008", where,
                             f"{did}: state {state} must not allow {key}"))

        privacy = ds.get("privacy", {}) or {}
        if privacy.get("risk") in ("HIGH", "MEDIUM") and not privacy.get("controls"):
            findings.append(
                _err("FIN01-ADM-009", where,
                     f"{did}: privacy risk {privacy.get('risk')} with no declared controls"))

    if registry.get("review_status") == "INDEPENDENTLY_REVIEWED":
        for ds in datasets:
            if ds.get("admission_state") == "ADMITTED":
                reviewer = ds.get("reviewer", {}) or {}
                if not reviewer.get("independent_of_author"):
                    findings.append(
                        _err("FIN01-ADM-010", f"dataset:{ds.get('dataset_id')}",
                             "registry claims independent review but an ADMITTED dataset lacks an "
                             "independent reviewer record"))
    return findings


def validate_dataset_manifest(manifest: dict[str, Any], registry: dict[str, Any] | None) -> list[Finding]:
    findings: list[Finding] = []
    entries = manifest.get("entries") or []
    reg = {d.get("dataset_id"): d for d in (registry or {}).get("datasets", [])}

    totals = manifest.get("totals", {}) or {}
    n_artifacts = sum(len(e.get("artifacts") or []) for e in entries)
    n_bytes = sum(a.get("bytes", 0) or 0 for e in entries for a in (e.get("artifacts") or []))
    n_verified = sum(1 for e in entries for a in (e.get("artifacts") or []) if a.get("status") == "VERIFIED")
    if totals.get("entries") not in (None, len(entries)):
        findings.append(_err("FIN01-MAN-003", "totals.entries",
                             f"declared {totals.get('entries')} entries, found {len(entries)}"))
    if totals.get("artifacts") not in (None, n_artifacts):
        findings.append(_err("FIN01-MAN-003", "totals.artifacts",
                             f"declared {totals.get('artifacts')} artifacts, found {n_artifacts}"))
    if totals.get("bytes") not in (None, n_bytes):
        findings.append(_err("FIN01-MAN-003", "totals.bytes",
                             f"declared {totals.get('bytes')} bytes, found {n_bytes}"))
    if totals.get("verified") not in (None, n_verified):
        findings.append(_err("FIN01-MAN-003", "totals.verified",
                             f"declared {totals.get('verified')} verified, found {n_verified}"))

    seen_by_dataset: dict[str, set[str]] = {}
    for idx, entry in enumerate(entries):
        where = f"entries[{idx}]"
        did = entry.get("dataset_id")
        if registry is not None and did not in reg:
            findings.append(_err("FIN01-MAN-006", where, f"dataset {did!r} missing from admission registry"))
        elif did in reg and reg[did].get("admission_state") != entry.get("admission_state"):
            findings.append(
                _err("FIN01-MAN-001", where,
                     f"{did}: manifest state {entry.get('admission_state')!r} != registry state "
                     f"{reg[did].get('admission_state')!r}"))

        hashes = seen_by_dataset.setdefault(str(did), set())
        for a in entry.get("artifacts") or []:
            sha = a.get("sha256")
            if sha in hashes:
                findings.append(_err("FIN01-MAN-007", where, f"{did}: duplicate artifact digest {sha}"))
            if sha:
                hashes.add(sha)
            if entry.get("verified") and a.get("status") == "VERIFIED" and not sha:
                findings.append(_err("FIN01-MAN-004", where, f"{did}: artifact marked VERIFIED without sha256"))

        if did in reg:
            declared = {
                (x.get("url"), x.get("sha256"))
                for x in (reg[did].get("artifacts") or [])
                if x.get("sha256")
            }
            for a in entry.get("artifacts") or []:
                if a.get("status") == "VERIFIED" and (a.get("url"), a.get("sha256")) not in declared:
                    findings.append(
                        _err("FIN01-MAN-002", f"{where}/{a.get('url')}",
                             f"{did}: acquired artifact digest/url pair not bound in the admission registry"))

        if entry.get("storage") == "TRACKED_SAMPLE_ONLY" and did in reg:
            risk = (reg[did].get("privacy") or {}).get("risk")
            if risk in ("HIGH", "MEDIUM"):
                findings.append(
                    _err("FIN01-MAN-005", where,
                         f"{did}: sample tracked in git while privacy risk is {risk}"))
    return findings


# --------------------------------------------------------------------------- #
# Knowledge
# --------------------------------------------------------------------------- #
def validate_knowledge_sources(inventory: dict[str, Any], policy: dict[str, Any] | None = None) -> list[Finding]:
    findings: list[Finding] = []
    sources = inventory.get("sources") or []
    by_id: dict[str, dict[str, Any]] = {}
    profile = (policy or {}).get("reference_profile")

    for idx, src in enumerate(sources):
        where = f"sources[{idx}]"
        sid = src.get("source_id")
        if sid in by_id:
            findings.append(_err("FIN01-KNW-001", where, f"duplicate source_id {sid!r}"))
        if sid:
            by_id[sid] = src

        frm = src.get("effective_from")
        to = src.get("effective_to")
        if frm and to and to < frm:
            findings.append(_err("FIN01-KNW-002", where, f"{sid}: effective_to {to} precedes effective_from {frm}"))

        if not src.get("fetched") and src.get("review_status") in ("INDEPENDENTLY_REVIEWED", "DRAFT_READY"):
            findings.append(
                _err("FIN01-KNW-003", where,
                     f"{sid}: review_status {src.get('review_status')} while fetched=false"))

        if src.get("evidence_level") == "E5" and src.get("review_status") == "INDEPENDENTLY_REVIEWED":
            findings.append(
                _err("FIN01-KNW-004", where,
                     f"{sid}: E5 AI-generated material cannot be independently reviewed as authoritative"))

        if profile and (src.get("applicability") or {}).get("reference_profile") not in (profile, "ALL"):
            findings.append(
                _err("FIN01-KNW-006", where,
                     f"{sid}: applicability profile {((src.get('applicability') or {}).get('reference_profile'))!r} "
                     f"!= reference policy profile {profile!r}"))

    for src in sources:
        sup = src.get("superseded_by")
        if sup and sup not in by_id:
            findings.append(
                _err("FIN01-KNW-005", f"source:{src.get('source_id')}",
                     f"superseded_by {sup!r} does not exist in the inventory"))
        if sup and sup in by_id and src.get("effective_to"):
            new_from = by_id[sup].get("effective_from")
            if new_from and new_from < src.get("effective_to"):
                findings.append(
                    _err("FIN01-KNW-007", f"source:{src.get('source_id')}",
                         f"successor {sup} starts {new_from} before this source ends {src.get('effective_to')}; "
                         "overlapping validity makes applicability ambiguous"))
    return findings


def validate_rule_registry(rules_doc: dict[str, Any], sources: dict[str, Any] | None,
                           metrics_doc: dict[str, Any] | None) -> list[Finding]:
    findings: list[Finding] = []
    rules = rules_doc.get("rules") or []
    src_by_id = {s.get("source_id"): s for s in (sources or {}).get("sources", [])}
    metric_ids = _metric_ids(metrics_doc)

    for idx, rule in enumerate(rules):
        where = f"rules[{idx}]"
        rid = rule.get("rule_id")
        refs = rule.get("source_refs") or []
        for ref in refs:
            sid = ref.get("source_id")
            if sid not in src_by_id:
                findings.append(_err("FIN01-RUL-001", where, f"{rid}: source_ref {sid!r} not in source inventory"))

        declared_metrics = rule.get("metrics") or []
        for mid in declared_metrics:
            if metric_ids and mid not in metric_ids:
                findings.append(_err("FIN01-RUL-002", where, f"{rid}: unknown metric {mid!r}"))

        if rule.get("uncertainty") == "ESTABLISHED":
            levels = {src_by_id.get(r.get("source_id"), {}).get("evidence_level") for r in refs}
            if not levels or levels - {"E1", "E2"}:
                findings.append(
                    _err("FIN01-RUL-003", where,
                         f"{rid}: uncertainty ESTABLISHED requires E1/E2 sources only, found {sorted(x for x in levels if x)}"))

        if rule.get("uncertainty") in ("REVIEW_REQUIRED", "NOT_ESTABLISHED") and rule.get("action", {}).get("output_status") == "VERIFIED":
            findings.append(
                _err("FIN01-RUL-005", where,
                     f"{rid}: uncertainty {rule.get('uncertainty')} cannot emit VERIFIED output"))

    for i, a in enumerate(rules):
        for b in rules[i + 1:]:
            if a.get("profile") != b.get("profile"):
                continue
            shared = set(a.get("metrics") or []) & set(b.get("metrics") or [])
            if not shared:
                continue
            ea, eb = a.get("effective") or {}, b.get("effective") or {}
            if not _overlap(ea.get("from", "0000-01-01"), ea.get("to"), eb.get("from", "0000-01-01"), eb.get("to")):
                continue
            act_a = (a.get("action") or {}).get("kind")
            act_b = (b.get("action") or {}).get("kind")
            st_a = (a.get("action") or {}).get("output_status")
            st_b = (b.get("action") or {}).get("output_status")
            if act_a != act_b or st_a != st_b:
                findings.append(
                    _err("FIN01-RUL-004", f"{a.get('rule_id')}|{b.get('rule_id')}",
                         f"conflicting rules for metrics {sorted(shared)} over an overlapping effective window: "
                         f"{act_a}/{st_a} vs {act_b}/{st_b}"))
    return findings


def _metric_ids(metrics_doc: dict[str, Any] | None) -> set[str]:
    if not metrics_doc:
        return set(CANONICAL_METRICS)
    metrics = metrics_doc.get("metrics") or []
    ids = {m.get("metric_id") for m in metrics if m.get("metric_id")}
    return ids or set(CANONICAL_METRICS)


# --------------------------------------------------------------------------- #
# Skills
# --------------------------------------------------------------------------- #
def validate_skill_specifications(doc: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    skills = doc.get("skills") or []
    by_id: dict[str, dict[str, Any]] = {}
    for idx, sk in enumerate(skills):
        sid = sk.get("skill_id")
        if sid in by_id:
            findings.append(_err("FIN01-SKL-002", f"skills[{idx}]", f"duplicate skill_id {sid!r}"))
        if sid:
            by_id[sid] = sk

    missing = [s for s in CANONICAL_SKILLS if s not in by_id]
    if missing:
        findings.append(_err("FIN01-SKL-001", "skills", f"missing canonical skills: {missing}"))

    for sid, sk in by_id.items():
        if sk.get("determinism") == "NON_DETERMINISTIC_EXCLUDED_FROM_AUTHORITY":
            findings.append(
                _err("FIN01-SKL-006", f"skill:{sid}",
                     "a non-deterministic skill cannot be an authority-bearing financial tool"))
        is_compute = any(part in sid for part in ("calculate", "reconcile", "recognize_revenue", "link", "validate"))
        if is_compute and sk.get("arithmetic") != "DECIMAL":
            findings.append(
                _err("FIN01-SKL-003", f"skill:{sid}",
                     "financial computation skill must declare DECIMAL arithmetic"))
        if is_compute:
            text = " ".join(sk.get("invariants") or []).lower()
            if "zero" not in text:
                findings.append(_err("FIN01-SKL-004", f"skill:{sid}",
                                     "computation invariants must state that unknown is not zero"))
            if "round" not in text and "decimal" not in text:
                findings.append(_err("FIN01-SKL-004", f"skill:{sid}",
                                     "computation invariants must state an explicit rounding rule"))
        codes = sk.get("failure_codes") or []
        if not codes:
            findings.append(_err("FIN01-SKL-005", f"skill:{sid}", "no failure codes declared"))
        elif not any("MISSING" in c or "EVIDENCE" in c for c in codes):
            findings.append(_err("FIN01-SKL-005", f"skill:{sid}",
                                 "no failure code covers missing evidence"))
        perms = " ".join(sk.get("permissions") or []).lower()
        if "network" not in perms and "no_network" not in perms:
            findings.append(_warn("FIN01-SKL-007", f"skill:{sid}",
                                  "permissions do not state a network policy"))
    return findings


# --------------------------------------------------------------------------- #
# Coverage / evaluation
# --------------------------------------------------------------------------- #
def validate_coverage_matrix(doc: dict[str, Any], rules_doc: dict[str, Any] | None,
                             metrics_doc: dict[str, Any] | None) -> list[Finding]:
    findings: list[Finding] = []
    rows = doc.get("rows") or []
    metric_ids = _metric_ids(metrics_doc)
    rule_ids = {r.get("rule_id") for r in (rules_doc or {}).get("rules", [])}
    skill_ids = set(CANONICAL_SKILLS)

    covered_tasks = {r.get("job_task") for r in rows}
    for jt in CANONICAL_TASKS:
        if jt not in covered_tasks:
            findings.append(_err("FIN01-COV-001", "coverage", f"job task {jt} has no coverage row"))

    referenced_metrics: set[str] = set()
    referenced_skills: set[str] = set()
    for idx, row in enumerate(rows):
        where = f"rows[{idx}]"
        referenced_metrics.update(row.get("metrics") or [])
        referenced_skills.update(row.get("skills") or [])
        for rid in row.get("rules") or []:
            if rule_ids and rid not in rule_ids:
                findings.append(_err("FIN01-COV-004", where, f"unknown rule {rid!r}"))
        for sid in row.get("skills") or []:
            if sid not in skill_ids:
                findings.append(_err("FIN01-COV-007", where, f"unknown skill {sid!r}"))
        oracle = row.get("oracle") or {}
        if oracle.get("independent_of_dfe") is not True:
            findings.append(_err("FIN01-COV-005", where, "oracle not declared independent of the DFE"))
        denom = row.get("denominator") or {}
        if not isinstance(denom.get("planned_cases"), int) or denom.get("planned_cases", 0) <= 0:
            findings.append(_err("FIN01-COV-006", where, "no positive planned denominator"))
        if "L5" not in (row.get("evaluation_layers") or []):
            findings.append(_err("FIN01-COV-008", where, "row has no L5 business-outcome evaluation layer"))
        for cap in row.get("capabilities") or []:
            if cap not in CANONICAL_CAPABILITIES:
                findings.append(_err("FIN01-COV-009", where, f"unknown capability {cap!r}"))

    for mid in CANONICAL_METRICS:
        if metric_ids and mid not in referenced_metrics:
            findings.append(_err("FIN01-COV-002", "coverage", f"metric {mid} is never referenced by any job task"))

    orphans = sorted(skill_ids - referenced_skills)
    if orphans:
        findings.append(_err("FIN01-COV-003", "coverage", f"skills not used by any job task: {orphans}"))

    for cap in CANONICAL_CAPABILITIES:
        if not any(cap in (r.get("capabilities") or []) for r in rows):
            findings.append(_err("FIN01-COV-010", "coverage", f"capability {cap} has no coverage row"))
    return findings


# --------------------------------------------------------------------------- #
# Hardware admission (fail-closed)
# --------------------------------------------------------------------------- #
REQUIRED_CONTROLS = tuple(f"NC-{i:02d}" for i in range(1, 13))

#: Verdict keys that must be derived from component records, mapped to the
#: component_id prefixes that constitute that family's evidence. A summary
#: verdict is a claim; the components are the proof.
VERDICT_FAMILIES: dict[str, tuple[str, ...]] = {
    "rocm_runtime": ("torch.",),
    "mineru_small_models": ("mineru.small_models",),
    "mineru_vlm": ("mineru.vlm",),
    "mineru_pipeline": ("mineru.pipeline",),
    "paddleocr_learned": ("paddleocr.learned",),
    "paddleocr_vlm": ("paddleocr.vlm",),
    "paddleocr_pipeline": ("paddleocr.pipeline",),
    "native_parsing": ("native.",),
}

#: Component families that produce document output and therefore owe a valid
#: source locator for every PASS.
DOCUMENT_PIPELINE_PREFIXES: tuple[str, ...] = ("mineru.", "paddleocr.", "native.")


def validate_hw_evidence(doc: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    release = doc.get("release") or {}
    if release.get("version") != "10.2.0":
        findings.append(_err("FIN01-HW-001", "release.version",
                             f"release version {release.get('version')!r} is not 10.2.0"))
    if release.get("is_nightly") is not False or release.get("channel") != "STABLE":
        findings.append(_err("FIN01-HW-001", "release.channel",
                             "only the official stable ROCm 10.2.0 channel may be admitted"))

    gpu = doc.get("gpu") or {}
    if gpu.get("matches_required_target") is not True:
        findings.append(_err("FIN01-HW-002", "gpu", "host GPU does not match the required gfx1100 target"))
    if gpu.get("gfx_target") != "gfx1100":
        findings.append(_err("FIN01-HW-002", "gpu.gfx_target",
                             f"gfx target {gpu.get('gfx_target')!r} is not gfx1100"))

    integrity = doc.get("evidence_integrity") or {}
    for flag, code in (("remote_inference_used", "FIN01-HW-008"),
                       ("synthetic_telemetry", "FIN01-HW-009"),
                       ("stale_cache_used", "FIN01-HW-010"),
                       ("bound_to_run_id", "FIN01-HW-011")):
        if integrity.get(flag) is not (False if flag != "bound_to_run_id" else True):
            findings.append(_err(code, f"evidence_integrity.{flag}",
                                 f"{flag} must be {not flag.endswith('bound_to_run_id')} for admissible evidence"))

    any_pass = False
    run_id = doc.get("run_id")
    seen_component_ids: dict[str, int] = {}
    family_verdicts: dict[str, list[tuple[str, str | None]]] = {k: [] for k in VERDICT_FAMILIES}
    for idx, comp in enumerate(doc.get("components") or []):
        where = f"components[{idx}]"
        cid = comp.get("component_id")
        backend = comp.get("backend")
        verdict = comp.get("verdict")
        if cid in seen_component_ids:
            findings.append(
                _err("FIN01-HW-016", where,
                     f"duplicate component_id {cid!r} (first at index {seen_component_ids[cid]}); "
                     "conflicting component identities are not admissible"))
        elif cid:
            seen_component_ids[cid] = idx
        if verdict == "PASS":
            any_pass = True
        if cid:
            for key, prefixes in VERDICT_FAMILIES.items():
                if str(cid).startswith(prefixes):
                    family_verdicts[key].append((str(cid), verdict))
                    break
        witnesses = [w for w in (comp.get("gpu_execution_witness") or []) if w.get("kind") != "NONE"]
        if backend == "ROCm_HIP" and verdict == "PASS" and not witnesses:
            findings.append(
                _err("FIN01-HW-003", where,
                     f"{cid}: ROCm_HIP PASS with no GPU execution witness"))
        if backend not in ("ROCm_HIP",) and witnesses:
            findings.append(
                _err("FIN01-HW-004", where,
                     f"{cid}: witness claims GPU execution while backend is {backend!r}"))
        if comp.get("is_learned_model") and verdict == "PASS" and backend != "ROCm_HIP":
            findings.append(
                _err("FIN01-HW-005", where,
                     f"{cid}: learned model passed admission on backend {backend!r}; "
                     "CPU/DirectML/Vulkan/ONNX-CPU execution cannot pass ROCm admission"))
        if comp.get("is_learned_model") and verdict == "PASS":
            for w in witnesses:
                if w.get("run_id") != run_id:
                    findings.append(
                        _err("FIN01-HW-021", where,
                             f"{cid}: GPU execution witness {w.get('kind')!r} is not bound to this "
                             f"run ({run_id!r}); a witness from another run is not evidence here"))
        if verdict == "PASS" and comp.get("output_schema_valid") is not True:
            findings.append(
                _err("FIN01-HW-012", where,
                     f"{cid}: PASS without output_schema_valid=True; absence of the check is not "
                     "a passed check"))
        if (verdict == "PASS" and cid and str(cid).startswith(DOCUMENT_PIPELINE_PREFIXES)
                and comp.get("locator_valid") is not True):
            findings.append(
                _err("FIN01-HW-020", where,
                     f"{cid}: document-pipeline PASS without locator_valid=True; source locators "
                     "must be validated, not assumed"))

        # Digest binding: a PASS (or any declared learned model) must name the exact
        # model artifact and input it ran. Degenerate digests are a placeholder, not
        # evidence, so they are rejected rather than accepted as "present".
        if verdict == "PASS":
            labels = ["input_digest"]
            if comp.get("is_learned_model"):
                labels.append("model_artifact_sha256")
            for label in labels:
                value = comp.get(label)
                if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
                    findings.append(_err("FIN01-HW-015", where,
                                         f"{cid}: {label} is not a 64-character lowercase hex digest"))
                elif len(set(value)) == 1:
                    findings.append(_err("FIN01-HW-015", where,
                                         f"{cid}: {label} is a degenerate placeholder digest"))

    host = doc.get("host") or {}
    if any_pass and host.get("machine_owner_authorization") != "GRANTED":
        findings.append(_err("FIN01-HW-007", "host.machine_owner_authorization",
                             "physical PASS recorded without recorded machine-owner authorization"))

    controls = doc.get("controls") or []
    present = {c.get("control_id") for c in controls}
    missing = [c for c in REQUIRED_CONTROLS if c not in present]
    if missing:
        findings.append(_err("FIN01-HW-006", "controls", f"missing negative controls: {missing}"))
    for idx, ctl in enumerate(controls):
        where = f"controls[{idx}]"
        if ctl.get("verdict") != "PASS":
            findings.append(
                _err("FIN01-HW-017", where,
                     f"negative control {ctl.get('control_id')!r} present by id but its outcome is "
                     f"{ctl.get('verdict')!r}; presence is not a passed control"))
        expected = str(ctl.get("expected") or "")
        observed = str(ctl.get("observed") or "")
        if "reject" in expected.lower() and observed.lower().startswith("accepted"):
            findings.append(
                _err("FIN01-HW-017", where,
                     f"negative control {ctl.get('control_id')!r} expected rejection but observed "
                     f"{observed!r}; the attack was accepted"))

    # Summary verdicts must be derived from component records, never trusted
    # as free-standing strings.
    verdicts = doc.get("verdicts") or {}
    for key, _prefixes in VERDICT_FAMILIES.items():
        if verdicts.get(key) != "PASS":
            continue
        fam = family_verdicts[key]
        if not fam:
            findings.append(
                _err("FIN01-HW-018", f"verdicts.{key}",
                     "PASS claimed with no component records in this family; a summary string is "
                     "not component evidence"))
            continue
        blocked = [cid for cid, v in fam if v in ("BLOCKED", "FAIL")]
        if blocked:
            findings.append(
                _err("FIN01-HW-018", f"verdicts.{key}",
                     f"PASS claimed while family components are BLOCKED/FAIL: {blocked}"))
        elif not any(v == "PASS" for _cid, v in fam):
            findings.append(
                _err("FIN01-HW-018", f"verdicts.{key}",
                     f"PASS claimed but no family component passed: {[(c, v) for c, v in fam]}"))

    required_for_go = ("rocm_runtime", "mineru_small_models", "mineru_vlm", "mineru_pipeline",
                       "paddleocr_learned", "paddleocr_vlm", "paddleocr_pipeline")
    combined = verdicts.get("combined")
    if combined == "FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_GO":
        not_pass = [k for k in required_for_go if verdicts.get(k) != "PASS"]
        if not_pass:
            findings.append(
                _err("FIN01-HW-013", "verdicts.combined",
                     f"combined GO claimed while {not_pass} are not PASS"))
        driver = (doc.get("host") or {}).get("driver_compliance") or {}
        if (driver.get("matches_official_requirement") is not True
                or not driver.get("required_adrenalin_release")
                or not driver.get("installed_driver_version")):
            findings.append(
                _err("FIN01-HW-022", "host.driver_compliance",
                     "combined GO claimed without declared compliance with the officially required "
                     "driver; an unverified driver state cannot support full qualification"))
        if any(f.severity == ERROR for f in findings):
            findings.append(
                _err("FIN01-HW-014", "verdicts.combined",
                     "combined GO claimed while component-level admission evidence has errors"))
    return findings


def validate_reference_policy(policy: dict[str, Any], sources: dict[str, Any] | None) -> list[Finding]:
    findings: list[Finding] = []
    if not policy.get("reference_profile"):
        findings.append(_err("FIN01-POL-001", "reference_policy", "no reference_profile declared"))
    eff = policy.get("effective") or {}
    if not eff.get("from"):
        findings.append(_err("FIN01-POL-002", "reference_policy.effective", "no effective_from"))
    if eff.get("from") and eff.get("to") and eff.get("to") < eff.get("from"):
        findings.append(_err("FIN01-POL-002", "reference_policy.effective", "effective_to precedes effective_from"))
    if not policy.get("rounding"):
        findings.append(_err("FIN01-POL-003", "reference_policy", "no rounding rules declared"))

    src_by_id = {s.get("source_id"): s for s in (sources or {}).get("sources", [])}
    for idx, ref in enumerate(policy.get("source_refs") or []):
        sid = ref.get("source_id")
        where = f"reference_policy.source_refs[{idx}]"
        if sid not in src_by_id:
            findings.append(_err("FIN01-POL-004", where, f"source {sid!r} not in source inventory"))
            continue
        src = src_by_id[sid]
        src_from = src.get("effective_from")
        src_to = src.get("effective_to")
        if eff.get("from") and src_from and src_from > eff.get("from"):
            findings.append(
                _err("FIN01-POL-005", where,
                     f"source {sid} takes effect {src_from} after the policy reference period starts {eff.get('from')}"))
        if src_to and eff.get("to") and src_to < eff.get("to"):
            findings.append(
                _warn("FIN01-POL-005", where,
                      f"source {sid} ends {src_to} before the policy reference period ends {eff.get('to')}"))

    if policy.get("review_status") == "INDEPENDENTLY_REVIEWED":
        reviewer = policy.get("reviewer") or {}
        if not reviewer.get("independent_of_author"):
            findings.append(
                _err("FIN01-POL-006", "reference_policy.reviewer",
                     "policy claims independent review without an independent reviewer record"))
    return findings
