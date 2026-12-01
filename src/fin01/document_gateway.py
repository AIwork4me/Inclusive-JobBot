"""FIN01.1 B06: provider-neutral Document Intelligence Gateway contract.

Typed surface required by spec v0.4.0 section 1.1:

    finance.documents.find    -> doclib file/document discovery
    finance.documents.parse   -> doclib ensure_parse (tier policy)
    finance.documents.search  -> doclib search over parsed content
    finance.documents.read    -> doclib get_doc_content / read_content with
                                 locators and bounded continuation
    finance.documents.inspect -> per-page/block structured evidence
    finance.documents.status  -> doclib list/parse status

The gateway is provider-neutral: names are normalized, upstream mappings are
recorded per call, and every evidence locator binds the seven-tuple the spec
demands (original digest, parse artifact id/version, engine version, tier,
page/block path, exact quoted value, context). Locator validation and the
adversarial controls (C03) live here so they run against ANY provider.

Local-only: transport must be 127.0.0.1/UDS; remote URLs are rejected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol

LOCATOR_RE = re.compile(
    r"^doc:(?P<short_id>[0-9a-fA-F]+)/tier:(?P<tier>flash|basic|standard|advanced)"
    r"(?:/page:(?P<page>\d+))?(?:/block:(?P<block>\d+))?(?:/char:(?P<char>\d+))?$"
)

ALLOWED_HOSTS = ("127.0.0.1", "localhost", "::1")


class GatewayError(Exception):
    """Structured error; never a silent fallback."""

    def __init__(self, code: str, message: str, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "retryable": self.retryable}


@dataclass(frozen=True)
class Locator:
    short_id: str
    tier: str
    page: int | None = None
    block: int | None = None
    char: int | None = None

    @classmethod
    def parse(cls, value: str) -> "Locator":
        m = LOCATOR_RE.fullmatch(value or "")
        if not m:
            raise GatewayError("INVALID_LOCATOR",
                               f"locator {value!r} does not match doc:<id>/tier:<t>[/page:N][/block:N][/char:N]")
        return cls(m["short_id"], m["tier"],
                   int(m["page"]) if m["page"] else None,
                   int(m["block"]) if m["block"] else None,
                   int(m["char"]) if m["char"] else None)

    def page_scoped(self) -> bool:
        return self.page is not None

    def block_scoped(self) -> bool:
        return self.block is not None


@dataclass
class EvidenceBinding:
    """The seven-tuple every returned evidence locator must carry."""
    original_document_sha256: str
    parse_artifact_id: str
    engine_version: str
    tier: str
    locator: str
    quoted_value: str
    context: str = ""
    extras: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> list[str]:
        problems = []
        if not re.fullmatch(r"[0-9a-f]{64}", self.original_document_sha256 or ""):
            problems.append("original_document_sha256 must be a 64-hex digest")
        if not self.parse_artifact_id:
            problems.append("parse_artifact_id missing (stale/unbound parse)")
        if not self.engine_version:
            problems.append("engine_version missing")
        loc = Locator.parse(self.locator)  # raises INVALID_LOCATOR if malformed
        if loc.tier != self.tier:
            problems.append("locator tier != binding tier")
        if not self.quoted_value:
            problems.append("quoted_value empty (a locator must quote the exact source value)")
        return problems


class Transport(Protocol):
    """Provider-neutral transport; implementations talk to the local doclib."""

    def call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]: ...


class LocalOnlyGuard:
    """Rejects non-local endpoints before any request is sent."""

    def __init__(self, host: str, port: int, uds: bool = False):
        if not uds and host not in ALLOWED_HOSTS:
            raise GatewayError("REMOTE_FORBIDDEN",
                               f"transport host {host!r} is not local-only; remote document "
                               "services are disabled by the declared profile")
        self.host, self.port, self.uds = host, port, uds


class DocumentGateway:
    """Typed finance.documents.* surface over a local provider."""

    def __init__(self, transport: Transport, engine_version: str):
        self._t = transport
        self.engine_version = engine_version
        self._upstream_map: dict[str, str] = {}

    def _record(self, tool: str, upstream: str) -> None:
        self._upstream_map.setdefault(tool, upstream)

    @property
    def upstream_mappings(self) -> dict[str, str]:
        return dict(self._upstream_map)

    def find(self, query: str, *, limit: int = 10) -> list[dict[str, Any]]:
        self._record("finance.documents.find", "doclib find/list_files")
        return self._t.call("find", {"query": query, "limit": limit})["results"]

    def parse(self, path: str, *, tier: str = "basic") -> dict[str, Any]:
        if tier not in ("flash", "basic", "standard", "advanced"):
            raise GatewayError("INVALID_TIER", f"unknown tier {tier!r}")
        self._record("finance.documents.parse", "doclib ensure_parse")
        return self._t.call("ensure_parse", {"path": path, "tier": tier})

    def search(self, query: str, *, tier: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
        self._record("finance.documents.search", "doclib search")
        return self._t.call("search", {"query": query, "tier": tier, "limit": limit})["results"]

    def read(self, locator: str, *, after: str | None = None, limit: int = 4000) -> dict[str, Any]:
        loc = Locator.parse(locator)
        if after:
            Locator.parse(after)  # both cursors must be valid
        self._record("finance.documents.read", "doclib get_doc_content/read_content")
        out = self._t.call("read", {"locator": locator, "after": after, "limit": limit})
        if not out.get("content") and not out.get("next_cursor"):
            raise GatewayError("TRUNCATED_OR_EMPTY",
                               "read returned neither content nor a continuation cursor")
        if out.get("truncated") is True and not out.get("next_cursor"):
            raise GatewayError("TRUNCATION_WITHOUT_CURSOR",
                               "truncated read must expose a continuation cursor")
        return out

    def inspect(self, locator: str) -> dict[str, Any]:
        loc = Locator.parse(locator)
        if not loc.block_scoped():
            raise GatewayError("LOCATOR_NOT_BLOCK_SCOPED",
                               "inspect requires a block-scoped locator")
        self._record("finance.documents.inspect", "doclib get_doc_content(block)")
        return self._t.call("inspect", {"locator": locator})

    def status(self, doc: str | None = None) -> dict[str, Any]:
        self._record("finance.documents.status", "doclib list docs/parses")
        return self._t.call("status", {"doc": doc})

    def bind_evidence(self, original_sha256: str, parse_artifact_id: str,
                      locator: str, quoted: str, context: str = "") -> EvidenceBinding:
        loc = Locator.parse(locator)
        return EvidenceBinding(original_sha256, parse_artifact_id, self.engine_version,
                               loc.tier, locator, quoted, context)
