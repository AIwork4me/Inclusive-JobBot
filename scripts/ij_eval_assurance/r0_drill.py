"""Isolated R-0 consumer revocation drill (48H-B-006 pattern).

Runs in its OWN subprocess against a COPY of the combined registry.
Asserts that a revoked certificate cannot authorize, that hand-made
recovery is refused, and that requalification-only recovery works.
The real registry is never touched (digest asserted unchanged by the
caller, r0_wire_release.py).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

from eval_assurance.authoritative import (                   # noqa: E402
    AuthoritativeQualificationState)
from eval_assurance.breaker import CircuitBreaker            # noqa: E402
from eval_assurance.compat import execution_authorization as ea  # noqa: E402
from eval_assurance.qualification.store import (             # noqa: E402
    CertificateStore, QualificationAuthority)

REG = ROOT / "evidence" / "IJEVAL" / "EA03_N03" / "certificates" / \
    "registry.json"
EVID = ROOT / "evidence" / "IJEVAL" / "N14A_R0"


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="n14a_r0_drill_"))
    reg_copy = tmp / "registry.json"
    shutil.copy2(REG, reg_copy)
    store = CertificateStore.load_registry(reg_copy)
    authority = QualificationAuthority(persist_to=reg_copy)

    # 1. a revoked certificate must not be valid for authorization
    snapshot = store.snapshot().certificates
    revoked_ids = {rv["certificate_id"] for rv in
                   json.loads(REG.read_text(encoding="utf-8"))
                   ["revocations"]}
    revoked_certs = [c for c in snapshot
                     if c.certificate_id in revoked_ids]
    ok_revoked_invalid = bool(revoked_certs) and \
        all(not c.is_valid() for c in revoked_certs)

    # 2. hand-made recovery on an open breaker must be refused
    br = CircuitBreaker(tmp / "cb.json")
    br.register_dispatch("t")
    br.open(reason="drill", affected_scope=["C02"],
            contamination_window=["t"])
    br2 = CircuitBreaker(tmp / "cb.json")
    refused = False
    try:
        br2.recover_via_requalification(
            new_evidence_generation=0, authoritative_generation=0,
            canary_passed=True)
    except Exception:
        refused = True
    br2.recover_via_requalification(
        new_evidence_generation=1, authoritative_generation=1,
        canary_passed=True)

    # 3. evidence identity staleness: a changed evidence set must fail
    #    revalidation (digest-derived flags) — probe via a state whose
    #    registered file is mutated after registration
    state = AuthoritativeQualificationState(store, tmp / "auth.json")
    # probes with the exact artifact shapes the registration checks
    data = tmp / "probe_data.json"
    data.write_text(json.dumps({"rows": [1, 2, 3]}), encoding="utf-8")
    interp = tmp / "probe_interp.json"
    interp.write_text(json.dumps({"leg": "interpreter"}), encoding="utf-8")
    oracle_probe = tmp / "probe_oracle.json"
    oracle_probe.write_text(json.dumps({"leg": "oracle", "v": 1}),
                            encoding="utf-8")
    acc = tmp / "probe_acc.json"
    acc.write_text(json.dumps({"verdict": "ACCEPTED"}), encoding="utf-8")
    can = tmp / "probe_canary.json"
    can.write_text(json.dumps({"passed": True}), encoding="utf-8")
    brk = tmp / "probe_breaker.json"
    brk.write_text(json.dumps({"passed": True}), encoding="utf-8")
    wit = tmp / "probe_wit.json"
    wit.write_text(json.dumps({"summary": {"failed": 0}}), encoding="utf-8")
    mut = tmp / "probe_mut.json"
    mut.write_text(json.dumps({"summary": {"escapes": []}}),
                   encoding="utf-8")

    def _register():
        return ea.register_trusted_execution_evidence(
            authoritative_state=state,
            experiment_id="N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1",
            auth_purpose="AUTH-1", primitives=["C02", "C04"],
            protocols=["chat"], models=["MiniCPM5-2B"],
            dataset_file=data, roster_file=data,
            parser_file=data, evaluator_file=data,
            interpreter_file=interp, oracle_file=oracle_probe,
            certificate_store=store,
            shared_core_acceptance_file=acc,
            canary_evidence_file=can,
            breaker_evidence_file=brk,
            witness_suite_file=wit,
            mutation_report_file=mut,
            dispatch_limits={"max_trials": 1})

    ea.clear_execution_evidence()
    ev = _register()
    import hashlib as _h
    _dg = lambda f: _h.sha256(f.read_bytes()).hexdigest()
    auth_probe = ea.issue_execution_authorization(
        experiment_id="N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1",
        dataset_digest=_dg(data),
        roster_digest=_dg(data),
        primitives=["C02", "C04"], protocols=["chat"],
        models=["MiniCPM5-2B"], auth_level="AUTH-1",
        eae_revision=ea.EAE_CONTRACT_REVISION)
    # replace the registered evidence (changed bound file) ...
    oracle_probe.write_text(json.dumps({"leg": "oracle", "v": 2}),
                            encoding="utf-8")
    ea.clear_execution_evidence()
    _register()
    # ... then the OLD authorization must be refused as stale
    try:
        ea.recheck_execution_authorization(auth_probe)
        staleness_detected = False
    except Exception:
        staleness_detected = True
    _ = ev  # registered evidence object (identity kept alive)

    ok = ok_revoked_invalid and refused and staleness_detected and \
        not br2.is_open
    print(json.dumps({
        "revoked_cert_invalid": ok_revoked_invalid,
        "hand_recovery_refused": refused,
        "requalification_recovery": not br2.is_open,
        "evidence_staleness_detected": staleness_detected,
        "verdict": "PASS" if ok else "FAIL"}))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
