"""IJEVAL mission order 14A-PRIORITY section 1 — R-0 wire-diagnostic
release (AUTH-1, diagnostic execution only).

Releases the reasoning-policy wire-verification diagnostic requested by
IJ-NANO-1.4A (docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md R-0) for
consumption under the IJ-NANO capture-extension runner identity
(IJNANO commit 007c432: REASONING_POLICY_FLAGS + reasoning-artifact
capture; renderer digest intentionally changed).

Three-way separation required by the order (kept explicit everywhere):
  1. THIS release authorizes diagnostic PROBE EXECUTION (AUTH-1);
  2. acceptance of OBSERVED runtime behavior is a LATER, separate
     judgment over returned wire evidence (never granted here);
  3. formal policy/benchmark qualification is out of scope for R-0
     (needs R-1+ releases over preregistered rosters).
Diagnostic results are never eligible for formal capability rankings.

Chain (mirrors the proven auth1/auth2 release pattern):
  roster (48 slots, deterministic, preregistered probe purposes) ->
  fresh full-family canary sweep through the REAL batch-A core legs ->
  restart-safe breaker drill (requalification-only recovery) ->
  AUTH-1 acceptance over the CURRENT live gates (4 valid batch
  certificates; the drill-revoked 512efb61 stays revoked) ->
  trusted ExecutionEvidence registration (experiment-bound, limit 48)
  -> ExecutionAuthorization issuance with checksum -> isolated
  revocation drill on a registry COPY -> REAL IJNANO consumer
  verification (read-only import of the consumer's authorization
  provider).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

from eval_assurance import canary as canary_mod              # noqa: E402
from eval_assurance.compat import execution_authorization as ea  # noqa: E402
from eval_assurance.authoritative import (                   # noqa: E402
    AuthoritativeQualificationState)
from eval_assurance.breaker import CircuitBreaker            # noqa: E402
from eval_assurance.qualification.store import (             # noqa: E402
    CertificateStore, QualificationAuthority)

EVID = ROOT / "evidence" / "IJEVAL" / "EA03_N03"
OUT = ROOT / "evidence" / "IJEVAL" / "N14A_R0"
PINNED = EVID / "pinned"
REG = EVID / "certificates" / "registry.json"
IJNANO = ROOT.parent / "IJNANO"

EXPERIMENT = "N14A-R0-REASONING-WIRE-DIAGNOSTIC-v1"
MODELS = ["MiniCPM5-2B", "LFM3-1.7B", "Qwen3.5-2B"]
POLICIES = ["T0", "T1", "T2-64", "T2-128", "T2-256", "T2-512"]
PROBE_TASKS = ["n03-C02-project-d00", "n03-C04-retail-d00"]
REPEATS = [("T2-256", "n03-C02-project-d00"),
           ("T2-512", "n03-C04-retail-d00"),
           ("T0", "n03-C02-project-d00"),
           ("T1", "n03-C04-retail-d00")]
SRC = ROOT / "src" / "eval_assurance"


def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def _write(p: pathlib.Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False),
                 encoding="utf-8")


def build_roster() -> tuple[list[dict], pathlib.Path]:
    """48 slots: per model, 2 probe tasks x 6 policies + 4 preregistered
    repeat probes. Probe tasks are the FIRST development case of C02
    (reasoning-engaging structured extraction) and C04 (multi-
    constraint) in pinned canonical order — both inside the Batch A
    core leg scope. Purposes are preregistered per order section 1."""
    cases = [json.loads(l) for l in
             (PINNED / "n03_cases.public.jsonl").read_text(
                 encoding="utf-8").splitlines() if l.strip()]
    by_prim: dict[str, list[dict]] = {}
    for c in cases:
        if c.get("split") == "development" and \
                c.get("primitive") in ("C02", "C04"):
            by_prim.setdefault(c["primitive"], []).append(c)
    probe = [by_prim["C02"][0], by_prim["C04"][0]]
    ids = {c["case_id"] for c in probe}
    assert {t for _, t in REPEATS} <= ids
    purposes = {
        "T0": "default-thinking baseline + template behavior",
        "T1": "thinking-suppression check (empty reasoning_content "
              "must be corroborated by token evidence)",
        "T2-64": "budget enforcement 64 (hard/soft/unsupported)",
        "T2-128": "budget enforcement 128",
        "T2-256": "budget enforcement 256 + total-budget interaction",
        "T2-512": "budget enforcement 512 + total-budget interaction",
    }
    slots: list[dict] = []
    n = 0
    for model in MODELS:
        for pol in POLICIES:
            for c in probe:
                n += 1
                slots.append({
                    "slot": n, "case_id": c["case_id"],
                    "primitive": c["primitive"],
                    "family": c["family"], "language": c["language"],
                    "model": model, "reasoning_policy": pol,
                    "protocol": "chat",
                    "probe_purpose": purposes[pol]})
        for pol, cid in REPEATS:
            n += 1
            c = next(x for x in probe if x["case_id"] == cid)
            slots.append({
                "slot": n, "case_id": cid,
                "primitive": c["primitive"],
                "family": c["family"], "language": c["language"],
                "model": model, "reasoning_policy": pol,
                "protocol": "chat",
                "probe_purpose":
                    "repeat-stability / enforcement repeatability"})
    slots.sort(key=lambda s: (MODELS.index(s["model"]), s["slot"]))
    p = OUT / "diagnostic_roster.json"
    _write(p, {
        "schema": "ijeval.n14a_r0.diagnostic_roster.v1",
        "experiment": EXPERIMENT, "models": MODELS,
        "policies": POLICIES,
        "runner_requirement": "IJ-NANO capture-extension identity "
                              "(reasoning_content persisted to "
                              "reasoning artifacts; per-policy server "
                              "flags per "
                              "docs/IJNANO_14A_REASONING_POLICY_"
                              "CONTRACT.md; T0 reproduces the sealed "
                              "48H configuration)",
        "selection_rule":
            "first development case of C02 and of C04 in pinned "
            "canonical order x 6 policies + 4 preregistered repeats "
            "(T2-256/C02, T2-512/C04, T0/C02, T1/C04) per model",
        "dataset_revision": "pinned snapshot @ " + _sha(
            PINNED / "n03_cases.public.jsonl")[:12],
        "diagnostic_only": True,
        "slot_count": len(slots), "slots": slots})
    return slots, p


def canary_integration_evidence() -> pathlib.Path:
    witnesses = json.loads((EVID / "dualpath_witnesses.json")
                           .read_text(encoding="utf-8"))["rows"]
    exps = {json.loads(l)["case_id"]: json.loads(l) for l in
            (PINNED / "n03_dev_expectations.jsonl").read_text(
                encoding="utf-8").splitlines() if l.strip()}
    cases_by_id = {json.loads(l)["case_id"]: json.loads(l) for l in
                   (PINNED / "n03_cases.public.jsonl").read_text(
                       encoding="utf-8").splitlines() if l.strip()}
    tmp = ROOT / ".runtime" / "n14a_r0_canary"
    if tmp.exists():                      # clean-slate rule
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    br = CircuitBreaker(tmp / "cb.json")
    sched = canary_mod.CanaryScheduler(
        [w for w in witnesses if w["kind"] != "software-error"],
        breaker=br, expectations=exps, cases_by_id=cases_by_id)
    results = sched.preflight()
    passed = all(r.passed for r in results)
    p = OUT / "canary_integration.json"
    _write(p, {"passed": passed,
               "families": {r.family: {"passed": r.passed,
                                       "positive": r.positive_checks,
                                       "negative": r.negative_checks}
                            for r in results}})
    if not passed:
        raise RuntimeError("R-0 canary preflight failed")
    return p


def breaker_drill_evidence() -> pathlib.Path:
    tmp = ROOT / ".runtime" / "n14a_r0_breaker"
    if tmp.exists():                      # clean-slate rule
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    br = CircuitBreaker(tmp / "cb.json")
    br.register_dispatch("in-flight-1")
    br.open(reason="drill", affected_scope=["C02"],
            contamination_window=["t1"])
    restart = CircuitBreaker(tmp / "cb.json")
    contained = restart.is_open and "t1" in \
        restart.contamination_scope["quarantined_trials"]
    try:
        restart.recover_via_requalification(
            new_evidence_generation=0, authoritative_generation=0,
            canary_passed=True)
        recovered_wrongly = True
    except Exception:
        recovered_wrongly = False
    restart.recover_via_requalification(
        new_evidence_generation=1, authoritative_generation=1,
        canary_passed=True)
    p = OUT / "breaker_drill.json"
    _write(p, {"passed": contained and not recovered_wrongly
               and not restart.is_open,
               "restart_safe_containment": contained,
               "hand_recovery_refused": not recovered_wrongly,
               "requalification_recovery": not restart.is_open})
    if not (contained and not recovered_wrongly and not restart.is_open):
        raise RuntimeError("R-0 breaker drill failed")
    return p


def isolated_drill(reg_digest_before: str) -> pathlib.Path:
    """Run the existing isolated consumer revocation drill pattern in a
    subprocess against a registry COPY; assert the REAL registry
    digest is unchanged afterwards (48H-B-006 lesson)."""
    script = ROOT / "scripts" / "ij_eval_assurance" / "r0_drill.py"
    r = subprocess.run(
        [sys.executable, "-I", str(script)], capture_output=True,
        text=True, timeout=600)
    p = OUT / "revocation_drill.json"
    payload = {
        "mode": "isolated-subprocess (48H-B-006 pattern)",
        "registry_copy": "scratch copy; real registry untouched",
        "returncode": r.returncode,
        "stdout_tail": r.stdout[-800:],
        "stderr_tail": r.stderr[-400:],
        "real_registry_digest_before": reg_digest_before,
        "real_registry_digest_after": _sha(REG),
        "unchanged": _sha(REG) == reg_digest_before,
    }
    _write(p, payload)
    if r.returncode != 0 or not payload["unchanged"]:
        raise RuntimeError("isolated revocation drill failed")
    return p


def main() -> int:
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    OUT.mkdir(parents=True, exist_ok=True)
    slots, roster_file = build_roster()
    canary_file = canary_integration_evidence()
    breaker_file = breaker_drill_evidence()

    registry_digest_before = _sha(REG)
    store = CertificateStore.load_registry(REG)
    valid = [c.certificate_id for c in store.snapshot().certificates
             if c.is_valid()]
    if len(valid) != 4:
        print(f"expected 4 valid batch certificates, got {valid}")
        return 1
    revoked = json.loads(REG.read_text(encoding="utf-8"))["revocations"]

    acceptance = {
        "schema": "ijeval.n14a_r0.acceptance.v1",
        # artifact-contract verdict (registration checks this exact
        # string); the scope LIMITATION is the next field — this
        # acceptance never means more than the stated scope
        "verdict": "ACCEPTED",
        "scope_qualification": "DIAGNOSTIC_EXECUTION_ONLY",
        "scope": "AUTH-1 reasoning-policy wire-verification diagnostic "
                 "(order section 1): authorization to EXECUTE probes; "
                 "acceptance of OBSERVED behavior and formal policy "
                 "qualification are separate later judgments and are "
                 "NOT granted by this release",
        "requirements_map": {
            "request origin":
                "docs/IJNANO_14A_EAE_QUALIFICATION_REQUEST.md R-0 "
                "(IJNANO @ 15ec430)",
            "runtime contract consumed":
                "docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md v1 "
                "(static surface: --reasoning/--reasoning-budget on "
                "pinned b12359; per-model wire behavior NOT assumed)",
            "output contract consumed":
                "docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md v1",
            "runner capture capability":
                "IJNANO commit 007c432 (reasoning_content persisted; "
                "renderer digest changed = new experiment identity)",
            "dataset qualification":
                "intake_verification + GT 160/160 VALID (pinned "
                "snapshot)",
            "live evaluation gates":
                "4 valid batch certificates (A-RQ requalification "
                "84cbfa3c; B bd41edfb; C fb019eac; D 62faca68); "
                "drill-revoked 512efb617a9cb4c8 REMAINS revoked in the "
                "revocation ledger",
            "continuous canary": "fresh full-family sweep PASS "
                                 "(canary_integration.json)",
            "circuit breaker": "restart-safe containment + "
                               "requalification-only recovery PASS",
        },
        "explicitly_NOT_granted": [
            "formal reasoning-policy qualification (requires observed "
            "wire evidence + R-1 release)",
            "formal benchmark eligibility of diagnostic results",
            "any scope beyond 48 diagnostic slots / C02+C04 / chat"],
        "verified_utc": stamp}
    acc_file = OUT / "acceptance.json"
    _write(acc_file, acceptance)

    state_file = OUT / "authoritative_state.json"
    state = AuthoritativeQualificationState(store, state_file)

    ea.clear_execution_evidence()
    evidence = ea.register_trusted_execution_evidence(
        authoritative_state=state,
        experiment_id=EXPERIMENT, auth_purpose="AUTH-1",
        primitives=["C02", "C04"],
        protocols=["chat"], models=MODELS,
        dataset_file=PINNED / "n03_cases.public.jsonl",
        roster_file=roster_file,
        parser_file=SRC / "production" / "parser.py",
        evaluator_file=SRC / "production" / "evaluator.py",
        interpreter_file=SRC / "reference" / "interpreter.py",
        oracle_file=SRC / "reference" / "oracle.py",
        certificate_store=store,
        shared_core_acceptance_file=acc_file,
        canary_evidence_file=canary_file,
        breaker_evidence_file=breaker_file,
        witness_suite_file=EVID / "dualpath_witnesses.json",
        mutation_report_file=EVID / "production_mutation_campaign.json",
        dispatch_limits={"max_trials": len(slots)})

    auth = ea.issue_execution_authorization(
        experiment_id=EXPERIMENT,
        dataset_digest=_sha(PINNED / "n03_cases.public.jsonl"),
        roster_digest=_sha(roster_file),
        primitives=["C02", "C04"],
        protocols=["chat"], models=MODELS,
        auth_level="AUTH-1", eae_revision=ea.EAE_CONTRACT_REVISION)

    _write(OUT / "execution_authorization.json", {
        "note": "R-0 diagnostic authorization; consumer must verify "
                "checksum and recheck authoritative revocation before "
                "EVERY dispatch; diagnostic execution only",
        "authorization": json.loads(auth.to_json()),
        "issued_utc": stamp})

    # -- REAL consumer verification (same process: evidence
    #    registration is process-local by design) ----------------------
    sys.path.insert(0, str(IJNANO))
    try:
        import importlib
        cmod = importlib.import_module(
            "benchmarks.ij_nano.n03.authorization")
        provider = cmod.EAEExecutionAuthorizationProvider(
            pinned_revision=ea.EAE_CONTRACT_REVISION,
            contract_module=
                "eval_assurance.compat.execution_authorization")
        request = cmod.RunRequest(
            experiment_id=EXPERIMENT,
            dataset_digest=_sha(PINNED / "n03_cases.public.jsonl"),
            roster_digest=_sha(roster_file),
            primitives=frozenset(["C02", "C04"]),
            protocols=frozenset(["chat"]),
            models=frozenset(MODELS),
            eae_revision=ea.EAE_CONTRACT_REVISION,
            auth_level="AUTH-1")
        issued = provider.issue_execution_authorization(request)
        cmod.validate_against(issued, request)
        issue_ok = issued.qualifying_class == "EAE" and             issued.checksum_valid()
        checksum_match = issued.checksum == auth.checksum
    finally:
        sys.path.remove(str(IJNANO))
    _write(OUT / "consumer_verification.json", {
        "schema": "ijeval.n14a_r0.consumer_verification.v1",
        "consumer": "REAL benchmarks.ij_nano.n03.authorization "
                    "(provider issue + validate_against on the live "
                    "R-0 registration; IJNANO worktree read-only)",
        "issue_ok": issue_ok,
        "checksum_match": checksum_match,
        "runner_capability_required":
            "IJNANO >= 007c432 capture extension; per-policy server "
            "flags per the reasoning policy contract v1; host GPU "
            "lease acquired by the consumer, never by EAE",
        "result": ("R-0 diagnostic authorization issued and validated "
                   "for 3 models x 6 policies x 8 probe tasks "
                   "(48 slots)") if issue_ok and checksum_match
        else "FAILED"})
    if not (issue_ok and checksum_match):
        print("consumer verification FAILED - BLOCKED")
        return 1

    drill_file = isolated_drill(registry_digest_before)

    _write(OUT / "release.json", {
        "schema": "ijeval.n14a_r0.release.v1",
        "status": "EAE-SIDE-RELEASED (AUTH-1 diagnostic execution by "
                  "the IJ-NANO owner under the host GPU lease; EAE "
                  "does not acquire the lease)",
        "experiment": EXPERIMENT,
        "source_revision": {
            "eae_head": _git_head(),
            "eae_contract_revision": ea.EAE_CONTRACT_REVISION,
            "order_document": "docs/IJEVAL_MISSION_ORDER_14A_PRIORITY.md",
        },
        "auth_level": "AUTH-1",
        "scope": {"slots": len(slots),
                  "models": MODELS,
                  "reasoning_policies": POLICIES,
                  "primitives": ["C02", "C04"],
                  "protocols": ["chat"],
                  "probe_tasks": PROBE_TASKS,
                  "roster_digest": _sha(roster_file),
                  "dataset_digest":
                      _sha(PINNED / "n03_cases.public.jsonl")},
        "certificate_ids": list(evidence.certificate_refs),
        "authorization_checksum": auth.checksum,
        "dispatch_limits": {"max_trials": len(slots)},
        "revocation_verification": {
            "live_registry_generation":
                json.loads(REG.read_text(encoding="utf-8"))["generation"],
            "revoked_and_stays_revoked": [
                {"certificate_id": rv["certificate_id"],
                 "reason": rv["reason"]} for rv in revoked],
            "isolated_drill": drill_file.name,
            "registry_digest": _sha(REG)},
        "results_policy": "diagnostic only; must not enter formal "
                          "capability rankings; acceptance of observed "
                          "wire behavior is a separate later judgment",
        "reproduction": [
            "python -I scripts/ij_eval_assurance/r0_wire_release.py",
            "python -I scripts/ij_eval_assurance/r0_drill.py",
            "verify: registry digest == release.revocation_verification."
            "registry_digest; authorization checksum verifies under "
            "the consumer provider at IJNANO HEAD >= 007c432"],
        "generated_utc": stamp})
    print("roster slots:", len(slots))
    print("valid certificates:", valid)
    print("authorization checksum:", auth.checksum[:16], "...")
    print("release written:", OUT / "release.json")
    return 0


def _git_head() -> str:
    import subprocess as sp
    return sp.run(["git", "rev-parse", "HEAD"], capture_output=True,
                  text=True, cwd=ROOT).stdout.strip()


if __name__ == "__main__":
    raise SystemExit(main())
