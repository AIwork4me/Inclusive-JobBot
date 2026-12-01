"""FIN01.2 F02 admission runner (successor of FIN01.1 b07_admission_direct).

Fail-closed hardening (see src/fin01/admission.py docstring):

* data-use authorization gate BEFORE any artifact is processed
  (BLOCKED_AUTHORIZATION slots keep their denominator place);
* immutable attempt identity (run/slot/attempt, doc SHA256, tiers, model
  manifest digest, backend config digest, environment id, authorization
  reference, oracle digest) with append-only ledger;
* per-attempt record files (never slot-number-only paths), stale files
  deleted before launch, atomic writes everywhere;
* child contract enforced: rc == 0 AND identity echo match AND functional
  status, else FAIL regardless of any file content;
* independent verdict dimensions; aggregates recomputed from the ledger,
  never mutated in place;
* resume only via ledger identity match (a reused prior result is labelled
  REUSED, never counted as a new physical execution).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from fin01.admission import (  # noqa: E402
    AttemptIdentity, AttemptLedger, AttemptVerdicts, OracleContract,
    atomic_write_json, check_artifact_authorization, derive_backend_verdict,
    evaluate_against_oracle, reusable_prior_attempt, sha256_file, sha256_json,
    summary_verdict, utc_now)

ROSTER_DEFAULT = REPO / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json"
AUTHZ_DEFAULT = REPO / "contracts/FIN001/authorization/DATA_USE_AUTHORIZATION_REGISTRY.json"
ORACLE_DEFAULT = REPO / "datasets/FIN001/fin012/ORACLE_FIN012_DEV.json"
EV_DIR = REPO / "evidence/FIN001/FIN012"
VENV_PY = REPO / ".runtime/mineru/venv/Scripts/python.exe"
CHILD_SCRIPT = pathlib.Path(__file__).parent / "f02_child_parse.py"

ENV = {
    "FIN011_AMDGPU_ROUTE": "1",
    "MINERU_MODEL_SOURCE": "huggingface",
    "HF_ENDPOINT": "https://hf-mirror.com",
    "MINERU_MODEL_BASE_DIR": str(REPO / ".runtime/mineru/models"),
    "MINERU_HOME": str(REPO / ".runtime/mineru/home"),
    "MINERU_DEVICE_MODE": "cpu",
    "MINERU_MODEL_SMALL_BACKEND": "onnx",
    "MINERU_TABLE_DEVICE": "cpu",
    "PATH": os.environ.get("PATH", ""),
    "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    "USERPROFILE": os.environ.get("USERPROFILE", ""),
}

PURPOSE = "internal_research_evaluation"


def _display_path(p) -> str:
    """Repo-relative when possible; otherwise redacted (no user paths in
    evidence)."""
    p = pathlib.Path(p)
    try:
        return str(p.resolve().relative_to(REPO)).replace("\\", "/")
    except ValueError:
        return "<path>"


def load_oracles(path: pathlib.Path) -> dict[int, OracleContract]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for rec in data.get("slots", []):
        out[int(rec["slot_id"])] = OracleContract(
            slot_id=int(rec["slot_id"]), expected=rec.get("expected") or {},
            source=rec.get("source") or "unspecified",
            independent_of_candidate=bool(rec.get("independent_of_candidate", True)))
    return out


def run_attempt(run_id: str, slot_id: int, doc: dict, roster_dir: pathlib.Path,
                child_script: pathlib.Path, attempts_dir: pathlib.Path,
                ledger: AttemptLedger, authz_registry: pathlib.Path,
                oracle: "OracleContract | None", environment_id: str,
                model_manifest_digest: str, timeout_s: int = 720,
                venv_py: "pathlib.Path | None" = None,
                python_exe: "str | None" = None) -> dict:
    """Execute (or reuse) one slot attempt and return the attempt record.

    python_exe overrides venv_py for engine tests (fake child)."""
    rel = doc["path"]
    artifact = (REPO / rel).resolve()
    native = doc.get("parse_route") == "NATIVE_XML"
    tier = "flash" if native else "basic"

    # ---- dataset identity from the roster path ----------------------------
    parts = pathlib.PurePosixPath(rel.replace("\\", "/")).parts
    dataset_id = ""
    if "raw" in parts:
        i = parts.index("raw")
        if i + 1 < len(parts):
            dataset_id = parts[i + 1]
    elif "official" in parts:
        i = parts.index("official")
        if i + 1 < len(parts):
            dataset_id = parts[i + 1]
    elif "dev_docs" in parts and "synthetic" in parts:
        dataset_id = "synthetic"

    # ---- roster digest cross-check (tamper detection) ---------------------
    doc_sha = sha256_file(artifact)
    roster_sha = doc.get("sha256")
    digest_mismatch = bool(roster_sha and roster_sha != doc_sha)

    # ---- authorization FIRST (fail closed) --------------------------------
    authz_ref = "none"
    authz_verdict = "BLOCKED_AUTHORIZATION"
    authz_reasons: list[str] = []
    if dataset_id == "synthetic":
        # independently authorized synthetic fixtures: governed by the
        # synthetic-fixture policy record, not the public-dataset registry
        authz_ref = "SYNTHETIC_FIXTURES_POLICY"
        authz_verdict = "AUTHORIZED"
    elif dataset_id:
        decision = check_artifact_authorization(authz_registry, artifact,
                                                dataset_id, PURPOSE)
        if decision.allowed:
            authz_ref = f"registry:{dataset_id}"
            authz_verdict = "AUTHORIZED"
        else:
            authz_reasons = list(decision.reasons)
            authz_ref = f"registry:{dataset_id}:denied"
    else:
        authz_reasons = ["slot declares no dataset identity"]

    if digest_mismatch:
        authz_verdict = "BLOCKED_AUTHORIZATION"
        authz_reasons = (authz_reasons or []) + [
            f"artifact digest {doc_sha[:12]}... does not match frozen roster sha256 "
            f"{str(roster_sha)[:12]}..."]
    ident = AttemptIdentity(
        run_id=run_id, slot_id=slot_id, attempt_seq=1,
        doc_sha256=doc_sha, requested_tier=tier, effective_tier=tier,
        model_manifest_digest=model_manifest_digest,
        backend_config_digest=sha256_json({k: ENV.get(k) for k in sorted(
            ("FIN011_AMDGPU_ROUTE", "MINERU_DEVICE_MODE",
             "MINERU_MODEL_SMALL_BACKEND", "MINERU_TABLE_DEVICE"))}),
        environment_id=environment_id,
        authorization_ref=authz_ref,
        oracle_digest=oracle.digest() if oracle else
        sha256_json({"absent": True}))

    slot_dir = attempts_dir / f"run_{run_id}" / f"slot_{slot_id:02d}"
    out_json = slot_dir / f"attempt_{ident.attempt_seq:03d}.json"

    record = {
        "run_id": run_id, "slot_id": slot_id, "kind": doc.get("kind"),
        "stratum": doc.get("stratum"), "path": _display_path(artifact),
        "tier": tier,
        "attempt_id": ident.attempt_id,
        "binding_digest": ident.binding_digest(),
        "doc_sha256": doc_sha,
        "authorization": {"verdict": authz_verdict, "ref": authz_ref,
                          "reasons": authz_reasons[:6]},
        "child_returncode": None, "identity_echo_ok": False,
        "verdicts": {},
    }

    if authz_verdict != "AUTHORIZED":
        record["verdicts"] = AttemptVerdicts(
            functional="NOT_RUN",
            authorization="BLOCKED_AUTHORIZATION").as_dict()
        record["summary"] = "BLOCKED_AUTHORIZATION"
        ledger.append(record)
        return record

    # ---- resume ONLY via ledger identity match ----------------------------
    prior = reusable_prior_attempt(ledger, ident)
    if prior is not None:
        reused = dict(prior)
        reused["reused"] = True
        reused["reused_from_attempt"] = prior.get("attempt_id")
        return reused

    # ---- fresh execution ---------------------------------------------------
    if out_json.exists():
        out_json.unlink()          # stale-resurrection guard
    slot_dir.mkdir(parents=True, exist_ok=True)
    exe = python_exe or str(venv_py or VENV_PY)
    try:
        proc = subprocess.run(
            [exe, "-u", str(child_script), str(artifact), tier,
             str(out_json), run_id, ident.attempt_id],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=timeout_s, env=ENV, cwd=str(REPO))
        record["child_returncode"] = proc.returncode
    except subprocess.TimeoutExpired:
        record["child_returncode"] = None
        record["error"] = f"child timeout {timeout_s}s"
    except Exception as exc:  # noqa: BLE001
        record["error"] = (type(exc).__name__ + ": " + str(exc))[:200]

    child: dict = {}
    if out_json.is_file():
        try:
            child = json.loads(out_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            record["error"] = (record.get("error", "") +
                               " child output unparseable").strip()
    echo_ok = (child.get("run_id") == run_id
               and child.get("attempt_id") == ident.attempt_id)
    record["identity_echo_ok"] = echo_ok
    record["child_status"] = child.get("status")
    record["child"] = {k: child.get(k) for k in
                       ("pages", "blocks", "middle_chars", "seconds",
                        "native_check", "error")}
    record["backend_receipts"] = {"raw": child.get("backend_profile")}

    rc_ok = record["child_returncode"] == 0
    func = ("FUNCTIONAL_OUTPUT"
            if rc_ok and echo_ok and child.get("status") in
            ("PASS", "FUNCTIONAL_OUTPUT")
            else ("FAIL_CHILD_RC" if not rc_ok else
                  "FAIL_IDENTITY_ECHO" if not echo_ok else
                  f"FAIL_{child.get('status', 'NO_OUTPUT')}"))
    quality, findings = evaluate_against_oracle(child, oracle)
    verdicts = AttemptVerdicts(
        functional=func,
        quality=quality,
        evidence_correctness=("PASS" if quality == "PASS" and
                              (oracle.expected.get("critical_fields")
                               or oracle.expected.get("required_evidence"))
                              else ("FAIL" if quality == "FAIL" else "NOT_ESTABLISHED"))
        if oracle else "NOT_ESTABLISHED",
        backend=("NATIVE_CPU" if native else derive_backend_verdict(None)),
        reproducibility="NOT_ESTABLISHED",   # single attempt; F08 measures
        authorization="AUTHORIZED")
    record["verdicts"] = verdicts.as_dict()
    record["oracle_findings"] = findings[:40]
    record["summary"] = summary_verdict(verdicts)
    ledger.append(record)
    atomic_write_json(slot_dir / "attempt_record.json", record)
    return record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="FIN01.2 F02 admission runner")
    ap.add_argument("--roster", default=str(ROSTER_DEFAULT))
    ap.add_argument("--authz-registry", default=str(AUTHZ_DEFAULT))
    ap.add_argument("--oracle", default=str(ORACLE_DEFAULT))
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--limit", type=int, default=0,
                    help="run only the first N slots (0 = all)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    run_id = args.run_id or ("FIN012-F02-" +
                             dt.datetime.now().strftime("%Y%m%dT%H%M%SZ"))
    roster = json.loads(pathlib.Path(args.roster).read_text(encoding="utf-8"))
    oracles = load_oracles(pathlib.Path(args.oracle))
    ledger = AttemptLedger(EV_DIR / "ledger" / "ATTEMPT_LEDGER.jsonl")
    attempts_dir = EV_DIR / "attempts"

    environment_id = "F00_ENVIRONMENT_LOCK.json (see fin012 evidence)"
    model_manifest_digest = "MINERU-4.2.3-models (manifest digest pending F03 pinning)"

    docs = roster["documents"]
    if args.limit:
        docs = docs[:args.limit]
    records = []
    for i, doc in enumerate(docs, 1):
        rec = run_attempt(run_id, i, doc, pathlib.Path(args.roster).parent,
                          CHILD_SCRIPT, attempts_dir, ledger,
                          pathlib.Path(args.authz_registry),
                          oracles.get(i), environment_id,
                          model_manifest_digest)
        records.append(rec)
        print(f"[{i:02d}] {rec['summary']:>32s} {doc.get('kind',''):22s} "
              f"{str(rec.get('error',''))[:40]}", flush=True)

    # aggregate recomputed FROM THE LEDGER for this run
    entries = [e for e in ledger.entries() if e.get("run_id") == run_id]
    counts = {
        "allocated": len(docs),
        "attempted": sum(1 for e in entries if e.get("verdicts", {}).get(
            "functional") not in ("NOT_RUN", None)),
        "functional_output": sum(1 for e in entries if e.get("verdicts", {}).get(
            "functional") == "FUNCTIONAL_OUTPUT"),
        "quality_pass": sum(1 for e in entries if e.get("verdicts", {}).get(
            "quality") == "PASS"),
        "quality_not_established": sum(1 for e in entries if e.get("verdicts", {}).get(
            "quality") == "NOT_ESTABLISHED"),
        "blocked_authorization": sum(1 for e in entries if e.get("verdicts", {}).get(
            "authorization") == "BLOCKED_AUTHORIZATION"),
        "failed": sum(1 for e in entries if str(e.get("verdicts", {}).get(
            "functional", "")).startswith("FAIL")),
    }
    out_path = pathlib.Path(args.out) if args.out else (
        EV_DIR / "attempts" / f"run_{run_id}" / "AGGREGATE.json")
    atomic_write_json(out_path, {
        "schema_version": 1,
        "artifact_id": "FIN012_F02_ADMISSION_RUN",
        "run_id": run_id,
        "generated_utc": utc_now(),
        "roster_ref": _display_path(pathlib.Path(args.roster)),
        "counts": counts,
        "records": [{k: r.get(k) for k in
                     ("slot_id", "attempt_id", "binding_digest", "doc_sha256",
                      "summary", "verdicts", "authorization", "error")}
                    for r in records],
        "ledger": "evidence/FIN001/FIN012/ledger/ATTEMPT_LEDGER.jsonl (append-only; authoritative)",
    })
    print("COUNTS:", counts)
    print("WROTE", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
