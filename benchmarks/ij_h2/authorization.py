"""IJ-H2 pre-dispatch authorization controller (fail-closed).

Mirrors the proven IJ-NANO N03-B4 pattern: physical dispatch requires an
ExecutionAuthorization whose qualifying_class is "EAE", whose checksum
verifies, and whose scope matches the run request exactly (dataset
digest, roster digest, EAE revision, primitives, protocols, models).
The authoritative revocation state is re-checked before EVERY dispatch.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from eval_assurance.compat import execution_authorization as ea  # noqa: E402

CONTRACT_MODULE = "eval_assurance.compat.execution_authorization"


class AuthorizationError(RuntimeError):
    """Fail-closed refusal (never silently downgraded)."""


@dataclass(frozen=True)
class RunRequest:
    experiment_id: str
    dataset_digest: str
    roster_digest: str
    primitives: frozenset
    protocols: frozenset
    models: frozenset
    eae_revision: str
    auth_level: str = "AUTH-2"


class EAEExecutionAuthorizationProvider:
    """Issues from the live EAE registration in THIS process (process-local)."""

    def __init__(self, pinned_revision: str, contract_module: str = CONTRACT_MODULE):
        if contract_module != CONTRACT_MODULE or pinned_revision != ea.EAE_CONTRACT_REVISION:
            raise AuthorizationError("EAE contract revision mismatch")
        self.pinned_revision = pinned_revision

    def issue_execution_authorization(self, request: RunRequest):
        auth = ea.issue_execution_authorization(
            experiment_id=request.experiment_id,
            dataset_digest=request.dataset_digest,
            roster_digest=request.roster_digest,
            primitives=sorted(request.primitives),
            protocols=sorted(request.protocols),
            models=sorted(request.models),
            auth_level=request.auth_level,
            eae_revision=request.eae_revision,
        )
        if auth.qualifying_class != "EAE" or not auth.checksum_valid():
            raise AuthorizationError("issued authorization failed gate checks")
        return auth

    def revoke(self, certificate_ref: str) -> None:
        ea.revoke_certificate(certificate_ref)

    def recheck(self, auth) -> None:
        """Re-verify checksum + authoritative revocation before a dispatch."""
        if auth.qualifying_class != "EAE":
            raise AuthorizationError("non-EAE authorization class")
        if not auth.checksum_valid():
            raise AuthorizationError("authorization checksum failed")
        state = ea.authoritative_state()
        if state.is_revoked(auth.certificate_ref):
            raise AuthorizationError(
                f"certificate {auth.certificate_ref} revoked authoritatively")


def validate_against(auth, request: RunRequest) -> None:
    def _missing(granted, wanted):
        return sorted(set(wanted) - set(granted))

    scope = getattr(auth, "scope", {}) or {}
    if auth.experiment_id != request.experiment_id:
        raise AuthorizationError("experiment mismatch")
    if auth.dataset_digest != request.dataset_digest:
        raise AuthorizationError("dataset digest mismatch")
    if auth.roster_digest != request.roster_digest:
        raise AuthorizationError("roster digest mismatch")
    if _missing(scope.get("primitives", []), request.primitives):
        raise AuthorizationError(f"primitives not granted: {_missing(scope.get('primitives', []), request.primitives)}")
    if _missing(scope.get("protocols", []), request.protocols):
        raise AuthorizationError(f"protocols not granted: {_missing(scope.get('protocols', []), request.protocols)}")
    if _missing(scope.get("models", []), request.models):
        raise AuthorizationError(f"models not granted: {_missing(scope.get('models', []), request.models)}")
    if auth.eae_revision != request.eae_revision:
        raise AuthorizationError("eae revision mismatch")
    if getattr(auth, "auth_level", request.auth_level) != request.auth_level:
        raise AuthorizationError("auth level mismatch")


class DispatchLedger:
    """Pre-dispatch authorization check + bounded dispatch accounting."""

    def __init__(self, provider: EAEExecutionAuthorizationProvider, auth, request: RunRequest,
                 max_dispatches: int):
        self.provider = provider
        self.auth = auth
        self.request = request
        self.max_dispatches = max_dispatches
        self.dispatched = 0
        self.rows: list[dict] = []

    def authorize_dispatch(self, slot: dict) -> None:
        if self.dispatched >= self.max_dispatches:
            raise AuthorizationError("dispatch limit exhausted")
        self.provider.recheck(self.auth)
        validate_against(self.auth, self.request)
        self.dispatched += 1
        self.rows.append({"n": self.dispatched, "slot": slot})

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"experiment": self.request.experiment_id,
                        "max_dispatches": self.max_dispatches,
                        "dispatched": self.dispatched,
                        "checksum": self.auth.checksum,
                        "rows": self.rows}, indent=1, ensure_ascii=False),
            encoding="utf-8")
