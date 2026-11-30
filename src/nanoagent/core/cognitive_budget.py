"""Adaptive Cognitive Budget Controller (IJ-NANO-1.4A, order 20-22).

Extends the NanoAgent Layer A budget stack (`budget.py`) with the
policy layer that selects a reasoning policy per task, using ONLY
inference-time observable information (order section 21). The input
contract is enforced structurally: :class:`PolicyObservables` has
exactly the permitted fields (slots) — hidden expected answers,
evaluator labels, future outcomes and protected confirmation records
have no channel into this controller.

The shipped selection is an UNTRAINED deterministic default. The real
policy table is tuned on development evidence (P3/P4) and must be
FROZEN (:meth:`freeze`) before any transfer-audit use (order section
22) — this module encodes that discipline structurally, not by
convention.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json

#: frozen policy vocabulary — must equal the benchmarks-side mapping in
#: benchmarks/ij_nano/n03h/transport.py REASONING_POLICY_FLAGS (guarded
#: by a witness test) per docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md
POLICY_VOCABULARY = ("T0", "T1", "T2-64", "T2-128", "T2-256", "T2-512")
GENERATION_BUDGETS = (1024, 2048, 4096)


@dataclasses.dataclass(frozen=True, slots=True)
class PolicyObservables:
    """Order section 21 input contract — EXACTLY these fields."""

    model_identity: str
    public_task_category: str
    output_representation: str
    input_length_tokens: int
    visible_constraint_count: int
    available_tool_count: int
    observable_dependency_depth: int
    prior_permitted_state: str
    resources_available: bool = True


@dataclasses.dataclass(frozen=True, slots=True)
class CognitivePolicy:
    reasoning_policy: str
    generation_budget: int = 1024
    output_representation: str = "native"
    policy_class: str = "B3"          # B0/B1/B2/B3 (order section 22)
    rationale_tag: str = "untrained-default"

    def __post_init__(self):
        if self.reasoning_policy not in POLICY_VOCABULARY:
            raise ValueError(
                f"reasoning policy {self.reasoning_policy!r} outside the "
                f"frozen vocabulary {POLICY_VOCABULARY}")
        if self.generation_budget not in GENERATION_BUDGETS:
            raise ValueError(
                f"generation budget {self.generation_budget} outside "
                f"{GENERATION_BUDGETS}")


def _reasoning_load(obs: PolicyObservables) -> int:
    """Cheap deterministic complexity score over observable inputs."""
    return (obs.observable_dependency_depth * 2 +
            obs.visible_constraint_count +
            (1 if obs.input_length_tokens > 1200 else 0) +
            (1 if obs.available_tool_count > 0 else 0))


class AdaptiveCognitiveBudgetController:
    """Pure policy selector; deterministic in its inputs.

    Development use: :meth:`select_for_development` (tuning evidence
    may flow back into ``set_policy_table``). Transfer-audit use:
    :meth:`select_for_transfer_audit` — requires a frozen table and
    never mutates it (order section 22 discipline, structurally).
    """

    identity = "nanoagent.core.cognitive_budget@1"

    def __init__(self):
        self._policy_table: dict[str, CognitivePolicy] = {}
        self._freeze_digest: str | None = None

    # -- tuning (development only) ----------------------------------------
    def set_policy_table(self, table: dict[str, CognitivePolicy]) -> None:
        if self._freeze_digest is not None:
            raise RuntimeError(
                "policy table is frozen; tuning after freeze is "
                "forbidden (order section 22)")
        for cat, pol in table.items():
            if not isinstance(pol, CognitivePolicy):
                raise TypeError(f"table[{cat!r}] is not a CognitivePolicy")
        self._policy_table = dict(table)

    def freeze(self) -> str:
        payload = json.dumps(
            {k: dataclasses.asdict(v)
             for k, v in sorted(self._policy_table.items())},
            sort_keys=True, ensure_ascii=False)
        self._freeze_digest = hashlib.sha256(
            payload.encode("utf-8")).hexdigest()
        return self._freeze_digest

    @property
    def freeze_digest(self) -> str | None:
        return self._freeze_digest

    # -- selection ---------------------------------------------------------
    def _default_policy(self, obs: PolicyObservables) -> CognitivePolicy:
        load = _reasoning_load(obs)
        if load == 0:
            return CognitivePolicy("T1", policy_class="B3",
                                   rationale_tag="untrained-default-low")
        if load <= 3:
            return CognitivePolicy("T2-64", policy_class="B3",
                                   rationale_tag="untrained-default-mid")
        return CognitivePolicy("T2-256", policy_class="B3",
                               rationale_tag="untrained-default-high")

    def _select(self, obs: PolicyObservables) -> CognitivePolicy:
        if not isinstance(obs, PolicyObservables):
            raise TypeError(
                "controller input must be PolicyObservables (order "
                "section 21): hidden answers, evaluator labels and "
                "future outcomes have no channel into this policy")
        pol = self._policy_table.get(obs.public_task_category)
        if pol is None:
            return self._default_policy(obs)
        return pol

    def select_for_development(self, obs: PolicyObservables) -> CognitivePolicy:
        return self._select(obs)

    def select_for_transfer_audit(self, obs: PolicyObservables) -> CognitivePolicy:
        if self._freeze_digest is None:
            raise RuntimeError(
                "transfer-audit selection requires a FROZEN policy "
                "table (order section 22)")
        return self._select(obs)
