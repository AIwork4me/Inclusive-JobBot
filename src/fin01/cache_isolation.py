"""FIN01.2 F06.4: tier/cache identity binding and isolation.

Cache identity binds: original document digest, MinerU release/source
identity, requested + effective tier, page range, model digests, backend
profile, parse configuration. Two parse results may share a cache entry
ONLY when their full identities match; anything else is a different entry
(or an invalid reuse, which this module detects).

Mission validation scenarios (all covered by tests):
* Flash result cannot masquerade as Standard (tier mismatch);
* Basic result cannot masquerade as Advanced;
* a changed source invalidates prior locators (digest mismatch);
* a changed model/backend requires requalification;
* a cached partial page range cannot satisfy a full-document request;
* an Advanced locator cannot resolve against an unrelated Basic artifact.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Optional

TIERS = ("flash", "basic", "standard", "advanced")


def _digest(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


@dataclass(frozen=True)
class ParseIdentity:
    doc_sha256: str
    engine: str                    # e.g. "mineru-4.2.3"
    requested_tier: str
    effective_tier: str
    page_range: tuple[Optional[int], Optional[int]]   # (None, None) = full
    model_digests: dict
    backend_profile: dict
    parse_config: dict

    def cache_key(self) -> str:
        return _digest({
            "doc": self.doc_sha256, "engine": self.engine,
            "requested_tier": self.requested_tier,
            "effective_tier": self.effective_tier,
            "page_from": self.page_range[0], "page_to": self.page_range[1],
            "models": self.model_digests, "backend": self.backend_profile,
            "config": self.parse_config})

    def covers_pages(self, needed: tuple[Optional[int], Optional[int]]) -> bool:
        """A cached FULL-document entry satisfies any subrange request; a
        partial entry never satisfies a fuller request."""
        cf, ct = self.page_range
        nf, nt = needed
        if cf is None and ct is None:
            return True
        if nf is None or nt is None:
            return False               # full request, partial cache
        return cf <= nf and nt <= ct


class TierMismatchError(ValueError):
    pass


class StaleCacheError(ValueError):
    pass


@dataclass
class Locator:
    doc_sha256: str
    tier: str
    page: int
    block: Optional[int] = None

    def render(self) -> str:
        s = f"doc:{self.doc_sha256[:12]}/tier:{self.tier}/page:{self.page}"
        if self.block is not None:
            s += f"/block:{self.block}"
        return s


def validate_reuse(cached: ParseIdentity, requested: ParseIdentity) -> None:
    """Raise on any invalid reuse; silent-valid reuse otherwise."""
    if cached.doc_sha256 != requested.doc_sha256:
        raise StaleCacheError(
            "cache entry belongs to a different source document "
            f"({cached.doc_sha256[:12]} != {requested.doc_sha256[:12]})")
    if cached.effective_tier != requested.effective_tier:
        raise TierMismatchError(
            f"cache tier {cached.effective_tier!r} cannot serve a "
            f"{requested.effective_tier!r} request")
    if cached.engine != requested.engine:
        raise StaleCacheError("engine identity changed")
    if cached.model_digests != requested.model_digests:
        raise StaleCacheError("model digests changed - requalification required")
    if cached.backend_profile != requested.backend_profile:
        raise StaleCacheError("backend profile changed - requalification required")
    if not cached.covers_pages(requested.page_range):
        raise StaleCacheError(
            "cached partial page range cannot satisfy the requested range")


def locator_resolves(loc: Locator, artifact: ParseIdentity) -> bool:
    """An Advanced locator cannot resolve against an unrelated Basic
    artifact; a locator only resolves against its own identity."""
    return (loc.doc_sha256 == artifact.doc_sha256
            and loc.tier == artifact.effective_tier)
