"""FIN01.2 F06.3: FIN-001 deterministic quality-tier selection policy.

A conservative, versioned REFERENCE routing baseline (deterministic research
baseline - explicitly NOT Harness2 optimization). Implements the mission
ladder:

1. trusted native structured financial data (when available and valid) first;
2. flash for supported native formats, discovery and rapid preview;
3. basic when its independently validated capability covers the required
   document task;
4. standard as the DEFAULT formal parsing tier for financial PDFs/images
   requiring comprehensive evidence;
5. advanced only on: standard evidence-check failure, unresolved complex
   layout, explicitly required chart/image interpretation, or an approved
   policy request;
6. unresolved required evidence -> REVIEW_REQUIRED (never a silent skip).

Hard rules enforced here:
- never downgrade a caller-requested tier silently (only the documented
  escalation ladder moves requests UP, and only on recorded triggers);
- every decision carries a reason chain (routing reason, initial request,
  executed tiers, upgrade trigger, evidence deficiency, page scope);
- conflicting financial values across tiers are never merged - the policy
  flags CONFLICT for adjudication, keeping per-tier provenance intact.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

POLICY_VERSION = "fin012-tier-policy/1"

TIERS = ("flash", "basic", "standard", "advanced")
_TIER_RANK = {t: i for i, t in enumerate(TIERS)}

# Escalation triggers (mission F06.3 item 5)
TRIGGER_STANDARD_EVIDENCE_FAIL = "standard_evidence_check_failed"
TRIGGER_COMPLEX_LAYOUT = "complex_layout_unresolved"
TRIGGER_CHART_IMAGE_REQUIRED = "chart_or_image_interpretation_required"
TRIGGER_APPROVED_POLICY = "approved_policy_request"

_ALLOWED_TRIGGERS = {
    TRIGGER_STANDARD_EVIDENCE_FAIL, TRIGGER_COMPLEX_LAYOUT,
    TRIGGER_CHART_IMAGE_REQUIRED, TRIGGER_APPROVED_POLICY}


class TierPolicyError(ValueError):
    pass


@dataclass
class DocumentFacts:
    """Inputs the policy is allowed to consider (deterministic subset)."""
    format_class: str            # native_structured | digital_pdf | scanned_image |
                                 # office_native | plain_text | unknown
    task_requires_comprehensive_evidence: bool = False
    task_requires_chart_interpretation: bool = False
    task_requires_formula_fidelity: bool = False
    task_is_discovery_or_preview: bool = False
    basic_capability_validated_for_task: bool = False
    native_data_valid: bool = False


@dataclass
class TierDecision:
    policy_version: str
    route: str                    # NATIVE_ROUTE | <tier> | REVIEW_REQUIRED
    reason_code: str
    reason_chain: list[str] = field(default_factory=list)
    page_scope: str = "full"      # full | targeted:<pages> when upstream supports

    def as_dict(self) -> dict:
        return {"policy_version": self.policy_version, "route": self.route,
                "reason_code": self.reason_code,
                "reason_chain": list(self.reason_chain),
                "page_scope": self.page_scope}


def select_tier(facts: DocumentFacts) -> TierDecision:
    chain: list[str] = []
    if facts.format_class == "native_structured":
        if facts.native_data_valid:
            chain.append("valid native structured financial data preferred (ladder 1)")
            return TierDecision(POLICY_VERSION, "NATIVE_ROUTE",
                                "native_valid", chain)
        chain.append("native structured data present but NOT valid -> fall through")
    if facts.task_is_discovery_or_preview or facts.format_class == "office_native":
        chain.append("discovery/preview or supported native format -> flash (ladder 2)")
        return TierDecision(POLICY_VERSION, "flash", "discovery_or_native_format",
                            chain)
    if (facts.format_class in ("digital_pdf", "scanned_image")
            and not facts.task_requires_comprehensive_evidence
            and facts.basic_capability_validated_for_task):
        chain.append("basic capability independently validated for the task (ladder 3)")
        return TierDecision(POLICY_VERSION, "basic", "basic_validated_coverage",
                            chain)
    if facts.task_requires_comprehensive_evidence or \
            facts.task_requires_formula_fidelity:
        chain.append("comprehensive evidence/formula fidelity required -> "
                     "standard default formal tier (ladder 4)")
        return TierDecision(POLICY_VERSION, "standard", "standard_default",
                            chain)
    if facts.format_class == "plain_text":
        chain.append("plain text follows the document-library indexing path")
        return TierDecision(POLICY_VERSION, "NATIVE_ROUTE", "plain_text_path",
                            chain)
    # unknown/underspecified: conservative default is the formal tier
    chain.append("format/task underspecified -> conservative standard default")
    return TierDecision(POLICY_VERSION, "standard", "conservative_default", chain)


def escalate(current_tier: str, trigger: str,
             evidence_deficiency: str,
             page_scope_supported: bool,
             affected_pages: Optional[list[int]] = None) -> TierDecision:
    """Escalation ladder step 5. Only documented triggers may escalate; the
    result is REVIEW_REQUIRED at the ceiling, never a silent skip or a
    downgrade."""
    if current_tier not in _TIER_RANK:
        raise TierPolicyError(f"unknown current tier {current_tier!r}")
    if trigger not in _ALLOWED_TRIGGERS:
        raise TierPolicyError(f"escalation trigger {trigger!r} not allowed")
    if not evidence_deficiency:
        raise TierPolicyError("escalation requires a recorded evidence deficiency")
    chain = [f"escalation trigger: {trigger}",
             f"evidence deficiency: {evidence_deficiency}"]
    scope = "full"
    if page_scope_supported and affected_pages:
        scope = "targeted:" + ",".join(str(p) for p in affected_pages)
        chain.append(f"targeted escalation on pages {affected_pages} "
                     "(compare affected pages first)")
    rank = _TIER_RANK[current_tier]
    if rank >= _TIER_RANK["advanced"]:
        chain.append("already at ceiling; required evidence unresolved")
        return TierDecision(POLICY_VERSION, "REVIEW_REQUIRED",
                            "ceiling_unresolved", chain, scope)
    nxt = TIERS[rank + 1]
    chain.append(f"upgrade {current_tier} -> {nxt}")
    return TierDecision(POLICY_VERSION, nxt, f"escalated:{trigger}", chain, scope)


def reconcile_tier_values(per_tier_values: dict[str, str]) -> dict:
    """Conflicting financial values across tiers are NEVER merged: every
    accepted value keeps its exact source/tier provenance; conflicts are
    flagged for adjudication."""
    distinct = {v for v in per_tier_values.values()}
    if len(distinct) <= 1:
        return {"status": "AGREEMENT",
                "value": next(iter(distinct)) if distinct else None,
                "provenance": dict(per_tier_values)}
    return {"status": "CONFLICT", "values": dict(per_tier_values),
            "adjudication": "REVIEW_REQUIRED - no merging"}


def guard_requested_tier(requested: str, allowed_ceiling: str = "advanced") -> str:
    """A requested tier is honoured as-is or rejected - never silently
    downgraded or substituted."""
    if requested not in _TIER_RANK:
        raise TierPolicyError(f"unknown requested tier {requested!r}")
    if _TIER_RANK[requested] > _TIER_RANK[allowed_ceiling]:
        raise TierPolicyError(
            f"requested tier {requested!r} exceeds service ceiling {allowed_ceiling!r}")
    return requested
