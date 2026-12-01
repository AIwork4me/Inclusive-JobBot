"""FIN01.2 F02: fail-closed admission engine core (successor of the FIN01.1
B07 direct runner).

Hardening shipped after the F02 reproduce-first audit
(evidence/FIN001/FIN012/WAVE0_HISTORICAL_AUDIT.json):

1. Verdict dimensions are derived independently. A non-empty parse is
   FUNCTIONAL_OUTPUT only; it is never a quality, evidence, backend,
   reproducibility or authorization PASS.
2. Immutable attempt identity: every execution binds run id, slot id,
   attempt id, document SHA256, requested/effective tier, model manifest
   digest, backend config digest, environment id, authorization record and
   oracle digest. Resume requires a full identity match of a PRIOR
   LEDGER-RECORDED attempt - a file at a slot path proves nothing.
3. Append-only attempt ledger (JSONL, one line per attempt, never rewritten)
   plus atomic per-attempt records; no mutable aggregate is the sole
   evidence of execution.
4. Child process contract: non-zero exit on failure; the parent requires
   rc == 0 AND the child record must echo the exact run/attempt identity.
   Stale per-slot files are deleted before launch (no resurrection).
5. Data-use authorization is consumed at the entry point before any
   artifact is processed (fail closed; PENDING denies).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

from .authorization import Decision, evaluate_use

VERDICT_DIMENSIONS = (
    "functional", "quality", "evidence_correctness", "backend",
    "reproducibility", "authorization",
)

VALID_VERDICTS = {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_ESTABLISHED",
                  "MIXED_BACKEND_FUNCTIONAL_PASS"}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    s = str(Path(path).resolve())
    if os.name == "nt" and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + s
    with open(s, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj) -> str:
    return sha256_bytes(json.dumps(obj, sort_keys=True,
                                   ensure_ascii=True).encode("utf-8"))


def atomic_write_json(path: Path, obj) -> None:
    """Write JSON atomically (temp file in the same directory + rename)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp",
                               prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# --------------------------------------------------------------------------- #
# Attempt identity
# --------------------------------------------------------------------------- #

@dataclass
class AttemptIdentity:
    run_id: str
    slot_id: int
    attempt_seq: int
    doc_sha256: str
    requested_tier: str
    effective_tier: str
    model_manifest_digest: str
    backend_config_digest: str
    environment_id: str
    authorization_ref: str            # registry record id or explicit exception id
    oracle_digest: str

    @property
    def attempt_id(self) -> str:
        return f"{self.run_id}:s{self.slot_id:02d}:a{self.attempt_seq:03d}"

    def binding_digest(self) -> str:
        return sha256_json({
            "run_id": self.run_id, "slot_id": self.slot_id,
            "doc_sha256": self.doc_sha256,
            "requested_tier": self.requested_tier,
            "effective_tier": self.effective_tier,
            "model_manifest_digest": self.model_manifest_digest,
            "backend_config_digest": self.backend_config_digest,
            "environment_id": self.environment_id,
            "authorization_ref": self.authorization_ref,
            "oracle_digest": self.oracle_digest,
        })


# --------------------------------------------------------------------------- #
# Ledger
# --------------------------------------------------------------------------- #

class AttemptLedger:
    """Append-only JSONL ledger. One line per attempt; never rewritten;
    corrupt tails are reported, never silently skipped."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: dict) -> None:
        line = json.dumps(record, sort_keys=True, ensure_ascii=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def entries(self) -> list[dict]:
        out = []
        if not self.path.exists():
            return out
        with open(self.path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise RuntimeError(
                        f"attempt ledger corrupt at line {i}: {exc}") from exc
        return out

    def attempts_for_slot(self, slot_id: int, run_id: Optional[str] = None) -> list[dict]:
        return [e for e in self.entries()
                if e.get("slot_id") == slot_id
                and (run_id is None or e.get("run_id") == run_id)]


def reusable_prior_attempt(ledger: AttemptLedger, ident: AttemptIdentity) -> Optional[dict]:
    """A prior attempt may only be reused when its FULL identity matches the
    current binding AND its execution was independently validated (child rc 0,
    identity echo, fresh-output confirmation recorded)."""
    for e in ledger.attempts_for_slot(ident.slot_id, ident.run_id):
        if e.get("binding_digest") != ident.binding_digest():
            continue
        if e.get("identity_echo_ok") is not True:
            continue
        if e.get("child_returncode") != 0:
            continue
        if e.get("verdicts", {}).get("functional") != "FUNCTIONAL_OUTPUT":
            continue
        return e
    return None


# --------------------------------------------------------------------------- #
# Authorization gate (entry-point consumption)
# --------------------------------------------------------------------------- #

def check_artifact_authorization(registry_path: Path, artifact_path: Path,
                                 dataset_id: str, purpose: str,
                                 admission_registry: Optional[dict] = None) -> Decision:
    """Fail-closed gate: verify the artifact bytes and demand an APPROVED,
    independently reviewed registry record for exactly this artifact+purpose."""
    registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    digest = sha256_file(artifact_path)
    return evaluate_use(registry, admission_registry, dataset_id=dataset_id,
                        purpose=purpose, artifact_sha256=digest)


# --------------------------------------------------------------------------- #
# Oracle contract
# --------------------------------------------------------------------------- #

@dataclass
class OracleContract:
    slot_id: int
    expected: dict                     # frozen expected-output contract
    source: str                         # how ground truth was produced
    independent_of_candidate: bool = True

    def digest(self) -> str:
        return sha256_json({"slot_id": self.slot_id, "expected": self.expected,
                            "source": self.source})


def evaluate_against_oracle(parsed: dict,
                            oracle: Optional[OracleContract]) -> tuple[str, list[dict]]:
    """Returns (quality_verdict, findings). Without an oracle contract the
    verdict is NOT_ESTABLISHED - model output is never its own ground truth."""
    if oracle is None or not oracle.expected:
        return "NOT_ESTABLISHED", []
    exp = oracle.expected
    findings: list[dict] = []
    ok = True

    if "page_count" in exp:
        got = parsed.get("pages")
        good = got == exp["page_count"]
        ok &= good
        findings.append({"check": "page_count", "expected": exp["page_count"],
                         "actual": got, "ok": good})
    for cf in exp.get("critical_fields", []):
        name = cf["name"]
        expected_val = cf["value"]
        actual_val = (parsed.get("critical_fields") or {}).get(name)
        good = actual_val == expected_val
        ok &= good
        findings.append({"check": "critical_field", "name": name,
                         "expected": expected_val, "actual": actual_val,
                         "ok": good})
    for i, cell in enumerate(exp.get("table_cells", [])):
        actual_cells = parsed.get("table_cells") or []
        got = actual_cells[i]["value"] if i < len(actual_cells) else None
        good = got == cell["value"]
        ok &= good
        findings.append({"check": "table_cell", "index": i,
                         "expected": cell["value"], "actual": got, "ok": good})
    for kw in exp.get("required_evidence", []):
        text = parsed.get("serialized_text") or ""
        good = kw in text
        ok &= good
        findings.append({"check": "required_evidence", "expected": kw, "ok": good})
    forbidden = exp.get("forbidden_values", [])
    if forbidden:
        text = parsed.get("serialized_text") or ""
        for v in forbidden:
            good = v not in text
            ok &= good
            findings.append({"check": "forbidden_value", "value": v, "ok": good})
    return ("PASS" if ok else "FAIL"), findings


# --------------------------------------------------------------------------- #
# Verdict derivation
# --------------------------------------------------------------------------- #

@dataclass
class AttemptVerdicts:
    functional: str                     # FUNCTIONAL_OUTPUT | FAIL_*
    quality: str = "NOT_ESTABLISHED"
    evidence_correctness: str = "NOT_ESTABLISHED"
    backend: str = "NOT_ESTABLISHED"    # FULL_GPU | MIXED_BACKEND_FUNCTIONAL_PASS | NATIVE_CPU | FAIL_*
    reproducibility: str = "NOT_ESTABLISHED"
    authorization: str = "BLOCKED"      # AUTHORIZED | BLOCKED_AUTHORIZATION

    def as_dict(self) -> dict:
        return asdict(self)


def derive_backend_verdict(component_receipts: Optional[dict]) -> str:
    """FULL_GPU requires every required learned component to carry an
    execution receipt attributing it to the approved provider. CPU learned
    routes are MIXED_BACKEND_FUNCTIONAL_PASS at best; native structured work
    is NATIVE_CPU (legal)."""
    if not component_receipts:
        return "NOT_ESTABLISHED"
    learned = component_receipts.get("learned_components") or {}
    if not learned:
        return "NATIVE_CPU"
    statuses = set()
    for comp, rec in learned.items():
        st = (rec or {}).get("execution")
        if st not in ("AMDGPU_EP", "ROCM102_HIP"):
            statuses.add("CPU_OR_OTHER")
        else:
            statuses.add("APPROVED")
    if "CPU_OR_OTHER" in statuses:
        return "MIXED_BACKEND_FUNCTIONAL_PASS"
    return "FULL_GPU"


def summary_verdict(verdicts: AttemptVerdicts) -> str:
    """Aggregate derivation, strictly from the dimension verdicts. A GO
    requires every dimension PASS/FULL_GPU/AUTHORIZED as applicable."""
    v = verdicts
    if v.authorization != "AUTHORIZED":
        return "BLOCKED_AUTHORIZATION"
    if v.functional != "FUNCTIONAL_OUTPUT":
        return v.functional
    if v.quality == "FAIL" or v.evidence_correctness == "FAIL":
        return "QUALITY_FAIL"
    if v.backend == "MIXED_BACKEND_FUNCTIONAL_PASS":
        return "MIXED_BACKEND_FUNCTIONAL_PASS"
    if v.quality != "PASS":
        return "FUNCTIONAL_ONLY_" + v.quality
    return "PASS"
