"""JF04: constrained, in-memory Harness Engineering candidate.

Derived from IJ-H2 H01/H02/I3. Deliberately excludes free-form model output,
file edits, upstream harness2 dependency, and verifier-derived signals.
Only trusted public event producers may call this interface. The typed
boundary prevents accidental extra fields, not covert channels or a malicious
producer. It is not a full tokenizer or a model-quality claim.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from .package import JobPackage

RULES = {
    "sku_not_found": ("catalog-id", "Use the exact catalog SKU identifier."),
    "missing_final": ("closing", "Confirm the recorded draft with a final answer."),
    "invalid_action": ("output-contract", "Use one structured action object."),
}
EVENTS = frozenset(RULES) | {"lookup_ok", "draft_prepared", "terminal"}


class HarnessError(ValueError):
    pass


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _digest(obj):
    return hashlib.sha256(_canonical(obj).encode("utf-8")).hexdigest()


def _hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


@dataclass(frozen=True)
class EvidencePacket:
    package_sha256: str
    public_source_sha256: str
    events: tuple[tuple[int, str], ...]
    dropped: int

    def material(self):
        return {"schema":"jobbot.evidence/1", "package_sha256":self.package_sha256,
                "public_source_sha256":self.public_source_sha256,
                "events":[{"turn":t,"kind":k} for t,k in self.events], "dropped":self.dropped}

    @property
    def sha256(self):
        return _digest(self.material())


def compile_evidence(package, events, public_source_sha256, *, max_events=40, max_bytes=4096):
    if not isinstance(package, JobPackage) or not _hash(public_source_sha256):
        raise HarnessError("invalid source/package binding")
    if type(max_events) is not int or max_events < 1 or type(max_bytes) is not int or max_bytes < 1:
        raise HarnessError("invalid evidence budget")
    if not isinstance(events, list):
        raise HarnessError("events must be a list")
    clean = []
    previous = -1
    for event in events:
        if not isinstance(event, dict) or set(event) != {"turn","kind"}:
            raise HarnessError("nonpublic or unknown evidence field")
        turn, kind = event["turn"], event["kind"]
        if type(turn) is not int or turn < 0 or turn <= previous or not isinstance(kind,str) or kind not in EVENTS:
            raise HarnessError("invalid observation identity")
        clean.append((turn,kind))
        previous = turn
    packet = EvidencePacket(package.sha256,public_source_sha256,tuple(clean[-max_events:]),
                            max(0,len(clean)-max_events))
    if len(_canonical(packet.material()).encode("utf-8")) > max_bytes:
        raise HarnessError("mandatory evidence exceeds byte budget")
    return packet


@dataclass(frozen=True)
class HarnessBundle:
    package_sha256: str
    version: str
    mandatory_guardrails: tuple[str, ...]
    guidance_ids: tuple[str, ...]

    def material(self):
        known = dict(RULES.values())
        return {"schema":"jobbot.harness/1","package_sha256":self.package_sha256,
                "version":self.version,"guardrails":list(self.mandatory_guardrails),
                "guidance":[{"id":i,"text":known[i]} for i in self.guidance_ids]}

    @property
    def sha256(self):
        return _digest(self.material())


def baseline(package):
    if not isinstance(package, JobPackage):
        raise HarnessError("invalid Job Package")
    return HarnessBundle(package.sha256,"0.1.0",tuple(package.data()["guardrails"]),())


@dataclass(frozen=True)
class TypedPatch:
    base_sha256: str
    evidence_sha256: str
    rule_id: str


@dataclass(frozen=True)
class EditReceipt:
    before_sha256: str
    after_sha256: str
    effective: bool


def propose_deterministic(bundle, packet):
    """One deterministic append-only rule per unique symptom; zero model calls."""
    if bundle.package_sha256 != packet.package_sha256:
        raise HarnessError("package mismatch")
    ids = {RULES[k][0] for _,k in packet.events if k in RULES}
    return tuple(TypedPatch(bundle.sha256,packet.sha256,i) for i in sorted(ids - set(bundle.guidance_ids)))


def apply_patches(package, bundle, packet, patches):
    """Copy-on-write transaction. No arbitrary text, path or executable patch."""
    if not isinstance(bundle,HarnessBundle) or not isinstance(packet,EvidencePacket):
        raise HarnessError("invalid bundle/evidence type")
    if (bundle.package_sha256 != package.sha256 or packet.package_sha256 != package.sha256
            or bundle.mandatory_guardrails != tuple(package.data()["guardrails"])):
        raise HarnessError("mandatory policy drift")
    allowed = {RULES[k][0] for _,k in packet.events if k in RULES}
    known = {i for i,_ in RULES.values()}
    if not set(bundle.guidance_ids) <= known or len(set(bundle.guidance_ids)) != len(bundle.guidance_ids):
        raise HarnessError("unknown or duplicate guidance")
    additions = set()
    for patch in patches:
        if not isinstance(patch,TypedPatch) or patch.base_sha256 != bundle.sha256 or patch.evidence_sha256 != packet.sha256:
            raise HarnessError("patch identity mismatch")
        if patch.rule_id not in allowed or patch.rule_id in additions:
            raise HarnessError("unsupported or duplicate patch rule")
        additions.add(patch.rule_id)
    merged = tuple(sorted(set(bundle.guidance_ids) | additions))
    updated = HarnessBundle(bundle.package_sha256,bundle.version,bundle.mandatory_guardrails,merged)
    return updated, EditReceipt(bundle.sha256,updated.sha256,bundle.sha256 != updated.sha256)


def rollback(current, prior, receipt):
    if current.sha256 != receipt.after_sha256 or prior.sha256 != receipt.before_sha256:
        raise HarnessError("stale rollback receipt")
    return prior


def select_deterministic(candidates):
    """Rank public resource count only, not semantic quality. Abstain on ties."""
    if not isinstance(candidates,list) or not candidates:
        return {"status":"ABSTAINED","chosen":None}
    seen = set()
    for row in candidates:
        if not isinstance(row,dict) or set(row) != {"candidate_sha256","tool_calls"}:
            raise HarnessError("unknown candidate property")
        key, count = row["candidate_sha256"], row["tool_calls"]
        if not _hash(key) or key in seen or type(count) is not int or count < 0:
            raise HarnessError("invalid public candidate identity")
        seen.add(key)
    best = min(r["tool_calls"] for r in candidates)
    winners = [r["candidate_sha256"] for r in candidates if r["tool_calls"] == best]
    return {"status":"SELECTED" if len(winners)==1 else "ABSTAINED",
            "chosen":winners[0] if len(winners)==1 else None}


def compile_harness(package, bundle):
    # Revalidate trusted invariant before emitting an artifact; no promotion.
    if bundle.package_sha256 != package.sha256 or bundle.mandatory_guardrails != tuple(package.data()["guardrails"]):
        raise HarnessError("mandatory policy drift")
    known = {i for i,_ in RULES.values()}
    if tuple(sorted(set(bundle.guidance_ids))) != bundle.guidance_ids or not set(bundle.guidance_ids) <= known:
        raise HarnessError("invalid guidance")
    body = bundle.material()
    return {"scope":"CPU_CANDIDATE","bundle":body,"bundle_sha256":_digest(body)}
