"""World registry: builds task worlds from frozen roster cases."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from .procurement import ProcurementWorld
from . import procurement_tasks

DOMAINS = {"procurement": ProcurementWorld}
WORLD_ROOT = Path(__file__).resolve().parents[1] / "ij_h2"


def roster_digest() -> str:
    payload = json.dumps(
        {"dev": procurement_tasks.CASES, "holdout": procurement_tasks.HOLDOUT},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_case(case: dict, language: str, seed: int = 73001):
    """Instantiate a world for one case in one language (deterministic)."""
    spec = copy.deepcopy(case)
    spec["language"] = language
    domain = spec.get("domain", "procurement")
    cls = DOMAINS[domain]
    return cls(spec, seed)


def all_cases() -> list[dict]:
    return list(procurement_tasks.CASES)


def holdout_cases() -> list[dict]:
    return list(procurement_tasks.HOLDOUT)


def case_world_digest(case: dict) -> str:
    payload = json.dumps(case["world"], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
