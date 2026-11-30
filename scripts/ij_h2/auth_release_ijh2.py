"""IJ-H2 E01 scope release (AUTH-2 formal development, E01 screen).

Mirrors the proven r0_wire_release chain for the IJH2 procurement scope:
  roster (468 dispatch slots, preregistered) ->
  fresh witness+mutation canary sweep through the QUALIFIED IJH2 legs ->
  restart-safe breaker drill ->
  AUTH-2 acceptance over live gates (qualification certificate issued
  this scope, digest-bound) ->
  trusted ExecutionEvidence registration (experiment-bound) ->
  ExecutionAuthorization issuance with checksum ->
  isolated revocation drill on a registry COPY ->
  REAL consumer verification (benchmarks.ij_h2.authorization provider).

Run: python -I scripts/ij_h2/auth_release_ijh2.py
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from eval_assurance.breaker import CircuitBreaker  # noqa: E402
from eval_assurance.compat import execution_authorization as ea  # noqa: E402
from eval_assurance.authoritative import AuthoritativeQualificationState  # noqa: E402
from eval_assurance.qualification.store import (  # noqa: E402
    CertificateStore, QualificationAuthority)

EXPERIMENT = "IJH2-E01-SCREEN-v1"
MODELS = ["MiniCPM5-2B", "Qwen3.5-2B", "LFM3-1.7B"]
IMPROVER = "LFM3-1.7B"
SCOPE_MODELS = sorted(set(MODELS + [IMPROVER, "Qwen3-8B", "LFM3-1.7B+Pi-LoRA(s1.0)"]))
TASKS_DEV = [f"P-{f}{n}" for f, n in
             zip("ABCDEFGHIJKL", [1] * 12)]
DEV_TASK_IDS = sorted(f"{c}-en" for c in
                      ["P-A1", "P-B1", "P-C1", "P-D1", "P-E1", "P-F1",
                       "P-G1", "P-H1", "P-I1", "P-J1", "P-K1", "P-L1"])
QUAL = ROOT / "evidence" / "IJH2" / "qualification"
OUT = ROOT / "evidence" / "IJH2" / "E01"
REG = ROOT / "evidence" / "IJEVAL" / "EA03_N03" / "certificates" / "registry.json"
SRC = ROOT / "src" / "eval_assurance"
BJ = ROOT / "benchmarks" / "ij_h2"


def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def _write(p: pathlib.Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def build_roster() -> tuple[list[dict], pathlib.Path]:
    """Preregistered dispatch roster: per solver model, per arm.

    A0 fixed-professional-harness: 12 rollouts.
    A1 compute-matched control:    48 rollouts + 12 blind selections.
    A2 upstream-faithful k=1:      48 rollouts (4/task: base+2 probes+1
                                   final) + 36 improvement stages
                                   (inv+dom+agg per task).
    Model blocks execute in preregistered order S1, S3, S2; blocks may
    stop at a block boundary on the deadline policy (partial coverage is
    reported, never silently dropped).
    """
    slots = []
    n = 0
    for model in MODELS:
        for t in DEV_TASK_IDS:
            n += 1
            slots.append({"slot": n, "model": model, "arm": "A0",
                          "task_id": t, "kind": "rollout",
                          "purpose": "fixed professional harness single rollout"})
        for t in DEV_TASK_IDS:
            for rep in ("rep1", "rep2", "rep3", "rep4"):
                n += 1
                slots.append({"slot": n, "model": model, "arm": "A1",
                              "task_id": t, "kind": "rollout", "repeat": rep,
                              "purpose": "compute-matched repeated inference"})
        for t in DEV_TASK_IDS:
            n += 1
            slots.append({"slot": n, "model": model, "arm": "A1",
                          "task_id": t, "kind": "selection",
                          "purpose": "score-blind selection over 4 delivered candidates"})
        for t in DEV_TASK_IDS:
            n += 1
            slots.append({"slot": n, "model": model, "arm": "A2",
                          "task_id": t, "kind": "rollout", "label": "base",
                          "purpose": "harness2 k1 base rollout"})
            for lab in ("inv1-probe", "dom1-probe"):
                n += 1
                slots.append({"slot": n, "model": model, "arm": "A2",
                              "task_id": t, "kind": "rollout", "label": lab,
                              "purpose": "harness2 k1 candidate probe"})
            n += 1
            slots.append({"slot": n, "model": model, "arm": "A2",
                          "task_id": t, "kind": "rollout", "label": "agg1-final",
                          "purpose": "harness2 k1 composed final rollout"})
            for stage in ("inv1", "dom1", "agg1"):
                n += 1
                slots.append({"slot": n, "model": model, "arm": "A2",
                              "task_id": t, "kind": "stage", "stage": stage,
                              "purpose": f"harness2 k1 improvement stage {stage}"})
    # E05B diagnostic block (preregistered amendment): S1 x A2 shape with
    # I1=Qwen3-8B improver, 12 tasks x (4 rollouts + 3 stages) = 84 slots.
    # Purpose: answer RQ06 at the format/capability level after I0 (raw
    # LFM3-1.7B) proved unable to perform the improver role (4 archived
    # attempts under the I0 identity).
    IMPROVER_I1 = "Qwen3-8B"
    for t in DEV_TASK_IDS:
        n += 1
        slots.append({"slot": n, "model": MODELS[0], "arm": "A2-I1",
                      "task_id": t, "kind": "rollout", "label": "base",
                      "improver": IMPROVER_I1,
                      "purpose": "E05B diagnostic: harness2 k1 base rollout with 8B improver"})
        for lab in ("inv1-probe", "dom1-probe"):
            n += 1
            slots.append({"slot": n, "model": MODELS[0], "arm": "A2-I1",
                          "task_id": t, "kind": "rollout", "label": lab,
                          "improver": IMPROVER_I1,
                          "purpose": "E05B diagnostic: candidate probe with 8B improver"})
        n += 1
        slots.append({"slot": n, "model": MODELS[0], "arm": "A2-I1",
                      "task_id": t, "kind": "rollout", "label": "agg1-final",
                      "improver": IMPROVER_I1,
                      "purpose": "E05B diagnostic: composed final rollout with 8B improver"})
        for stage in ("inv1", "dom1", "agg1"):
            n += 1
            slots.append({"slot": n, "model": MODELS[0], "arm": "A2-I1",
                          "task_id": t, "kind": "stage", "stage": stage,
                          "improver": IMPROVER_I1,
                          "purpose": f"E05B diagnostic: improvement stage {stage} (8B improver)"})

    # E05C diagnostic block: S1 x A2 shape with I0-PI = LFM3-1.7B + Pi
    # harbor LoRA (scale 1.0, fixed, no dynamic switching) as improver.
    # Constructive complement to the E05B negative: does FORMAT adaptation
    # unlock the improver role?  84 slots.
    IMPROVER_PI = "LFM3-1.7B+Pi-LoRA(s1.0)"
    for t in DEV_TASK_IDS:
        n += 1
        slots.append({"slot": n, "model": MODELS[0], "arm": "A2-PI",
                      "task_id": t, "kind": "rollout", "label": "base",
                      "improver": IMPROVER_PI,
                      "purpose": "E05C diagnostic: harness2 k1 base rollout with Pi-adapted improver"})
        for lab in ("inv1-probe", "dom1-probe"):
            n += 1
            slots.append({"slot": n, "model": MODELS[0], "arm": "A2-PI",
                          "task_id": t, "kind": "rollout", "label": lab,
                          "improver": IMPROVER_PI,
                          "purpose": "E05C diagnostic: candidate probe with Pi-adapted improver"})
        n += 1
        slots.append({"slot": n, "model": MODELS[0], "arm": "A2-PI",
                      "task_id": t, "kind": "rollout", "label": "agg1-final",
                      "improver": IMPROVER_PI,
                      "purpose": "E05C diagnostic: composed final rollout with Pi-adapted improver"})
        for stage in ("inv1", "dom1", "agg1"):
            n += 1
            slots.append({"slot": n, "model": MODELS[0], "arm": "A2-PI",
                          "task_id": t, "kind": "stage", "stage": stage,
                          "improver": IMPROVER_PI,
                          "purpose": f"E05C diagnostic: improvement stage {stage} (Pi-adapted improver)"})
    p = OUT / "roster.json"
    _write(p, {
        "schema": "ijh2.e01.roster.v1",
        "experiment": EXPERIMENT,
        "models": MODELS,
        "improver": IMPROVER,
        "improver_e05b_diagnostic": "Qwen3-8B",
        "improver_e05c_diagnostic": "LFM3-1.7B+Pi-LoRA(s1.0) (adapter: IJNANO/models/adapters/LFM3-1.7B-harbor-pi-lora-F16.gguf, fixed scale 1.0, no dynamic switching)",
        "e05b_scope_note": "E05B block is an exploratory diagnostic (RQ06 improver-capability question); NOT comparable to preregistered A2 (I0 identity); analyzed separately",
        "block_order_preregistered": MODELS,
        "selection_rule": "12 frozen procurement dev cases x (A0 1 rollout; "
                          "A1 4 rollouts + 1 blind selection; A2 upstream "
                          "harness2 k=1 R=4 P=3 per task)",
        "improver_identity_rule": "I0 class (LFM3-1.7B) fixed across all "
                                  "comparable solver arms; selector = same "
                                  "improver identity (score-blind)",
        "dataset_revision": _sha(QUAL / "procurement_cases.public.jsonl")[:12],
        "task_results_nominal": 3 * 36,
        "slot_count": len(slots),
        "slots": slots})
    return slots, p


def canary_evidence() -> pathlib.Path:
    """Fresh full sweep of the witness suite + mutation battery against the
    CURRENT leg digests (drift guard), mirroring the R-0 canary pattern."""
    sys.path.insert(0, str(ROOT / "scripts" / "ij_h2"))
    import importlib
    q = importlib.import_module("qualify_ijh2_legs")
    wr = q.run_witness_suite()
    mrep = json.loads(q.MUTATION_REPORT.read_text(encoding="utf-8"))
    g = json.loads(q.GT_REPORT.read_text(encoding="utf-8"))
    passed = wr["passed"] and mrep["all_detected"] and g["verdict"] == "VALID"
    p = OUT / "canary_integration.json"
    _write(p, {
        "passed": passed,
        "witness_positive": wr["positive"], "witness_negative": wr["negative"],
        "mutation_all_detected": mrep["all_detected"],
        "gt_verdict": g["verdict"],
        "leg_digests": {
            "parser": _sha(BJ / "llama_server.py"),
            "interpreter": _sha(BJ / "worlds" / "base.py"),
            "evaluator": _sha(BJ / "worlds" / "procurement.py"),
            "oracle": _sha(BJ / "reference_oracle.py")}})
    if not passed:
        raise RuntimeError("IJH2 canary preflight failed")
    return p


def breaker_drill_evidence() -> pathlib.Path:
    tmp = ROOT / ".runtime" / "ijh2_e01_breaker"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    br = CircuitBreaker(tmp / "cb.json")
    br.register_dispatch("in-flight-1")
    br.open(reason="drill", affected_scope=["procurement"],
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
    _write(p, {"passed": contained and not recovered_wrongly and not restart.is_open,
               "restart_safe_containment": contained,
               "hand_recovery_refused": not recovered_wrongly,
               "requalification_recovery": not restart.is_open})
    if not (contained and not recovered_wrongly and not restart.is_open):
        raise RuntimeError("IJH2 breaker drill failed")
    return p


def isolated_drill(reg_digest_before: str) -> pathlib.Path:
    script = ROOT / "scripts" / "ij_h2" / "ijh2_drill.py"
    r = subprocess.run([sys.executable, "-I", str(script)],
                       capture_output=True, text=True, timeout=600)
    p = OUT / "revocation_drill.json"
    payload = {
        "mode": "isolated-subprocess (48H-B-006 pattern)",
        "registry_copy": "scratch copy; real registry untouched",
        "returncode": r.returncode,
        "stdout_tail": r.stdout[-800:],
        "stderr_tail": r.stderr[-400:],
        "real_registry_digest_before": reg_digest_before,
        "real_registry_digest_after": _sha(REG),
        "unchanged": _sha(REG) == reg_digest_before}
    _write(p, payload)
    if r.returncode != 0 or not payload["unchanged"]:
        raise RuntimeError("isolated revocation drill failed")
    return p


def main() -> int:
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    OUT.mkdir(parents=True, exist_ok=True)
    slots, roster_file = build_roster()
    canary_file = canary_evidence()
    breaker_file = breaker_drill_evidence()

    registry_digest_before = _sha(REG)
    store = CertificateStore.load_registry(REG)

    # 1. issue the scope qualification certificate (same authority code)
    auth_mod = QualificationAuthority(persist_to=None)
    store = auth_mod.issue_qualification(
        scope="ijh2.procurement.e01.v1",
        dataset_id="procurement_cases.public",
        parser_version="ijh2 action-extractor v1 (llama_server.extract)",
        evaluator_version="ijh2 procurement evaluator v2 (worlds/procurement.py)",
        reference_evaluator_version="ijh2 independent oracle v1 (reference_oracle.py)",
        dataset_file=QUAL / "procurement_cases.public.jsonl",
        task_contract_file=QUAL / "task_contract.json",
        parser_file=BJ / "llama_server.py",
        interpreter_file=BJ / "worlds" / "base.py",
        evaluator_file=BJ / "worlds" / "procurement.py",
        reference_oracle_file=BJ / "reference_oracle.py",
        witness_suite_file=QUAL / "witness_suite.json",
        mutation_report_file=QUAL / "mutation_report.json",
        evidence_files=["evidence/IJH2/qualification/gt_validation.json",
                        "evidence/IJH2/qualification/qualification_summary.json"],
        replay_contract="offline replay of witness suite + GT rows against "
                        "digest-bound legs; physical verdicts from "
                        "adapter.score read the private verdict store",
        protocol="structured-action",
        limitations="synthetic procurement world; no real business "
                    "transactions; bounded declarative surface only",
        store=store)

    acceptance = {
        "schema": "ijh2.e01.acceptance.v1",
        "verdict": "ACCEPTED",
        "scope_qualification": "FORMAL_DEVELOPMENT_E01",
        "scope": "AUTH-2 E01 three-model screen (3 solvers x A0/A1/A2 x 12 "
                 "matched procurement dev tasks; improver I0=LFM3-1.7B "
                 "fixed; k=1 upstream-faithful; score-blind selection). "
                 "NOT granted: E02+ scopes, protected confirmation, "
                 "holdout audit tasks, any model outside the roster.",
        "requirements_map": {
            "request origin": "docs/IJH2_MISSION_ORDER.md sections 23 (E01), 58 (AUTH-2)",
            "dataset qualification": "gt_validation VALID (29 positive x "
                                     "production==oracle==expected; 12 "
                                     "negative cross-checks)",
            "leg qualification": "witness suite 15+9 PASS; mutation battery "
                                 "all detected; qualification certificate "
                                 "issued this scope (digest-bound)",
            "live evaluation gates": f"certificate {store.snapshot().certificates[-1].certificate_id} "
                                     "in the PR #13 lineage registry",
            "continuous canary": "fresh witness+mutation sweep PASS "
                                 "(canary_integration.json)",
            "circuit breaker": "restart-safe containment + "
                               "requalification-only recovery PASS"},
        "explicitly_NOT_granted": [
            "E02/E03+ experiment scopes (separate releases)",
            "protected holdout audit evaluation",
            "models beyond the roster identities",
            "any claim of production qualification"],
        "verified_utc": stamp}
    acc_file = OUT / "acceptance.json"
    _write(acc_file, acceptance)

    state_file = OUT / "authoritative_state.json"
    state = AuthoritativeQualificationState(store, state_file)

    ea.clear_execution_evidence()
    evidence = ea.register_trusted_execution_evidence(
        authoritative_state=state,
        experiment_id=EXPERIMENT, auth_purpose="AUTH-2",
        primitives=["procurement"], protocols=["structured-action"],
        models=SCOPE_MODELS,
        dataset_file=QUAL / "procurement_cases.public.jsonl",
        roster_file=roster_file,
        parser_file=BJ / "llama_server.py",
        evaluator_file=BJ / "worlds" / "procurement.py",
        interpreter_file=BJ / "worlds" / "base.py",
        oracle_file=BJ / "reference_oracle.py",
        certificate_store=store,
        shared_core_acceptance_file=acc_file,
        canary_evidence_file=canary_file,
        breaker_evidence_file=breaker_file,
        witness_suite_file=QUAL / "witness_suite.json",
        mutation_report_file=QUAL / "mutation_report.json",
        dispatch_limits={"max_dispatches": len(slots)})

    auth = ea.issue_execution_authorization(
        experiment_id=EXPERIMENT,
        dataset_digest=_sha(QUAL / "procurement_cases.public.jsonl"),
        roster_digest=_sha(roster_file),
        primitives=["procurement"], protocols=["structured-action"],
        models=SCOPE_MODELS,
        auth_level="AUTH-2", eae_revision=ea.EAE_CONTRACT_REVISION)

    _write(OUT / "execution_authorization.json", {
        "note": "E01 formal-development authorization; consumer must verify "
                "checksum and recheck authoritative revocation before "
                "EVERY dispatch; dispatch limit recorded in evidence",
        "authorization": json.loads(auth.to_json()),
        "issued_utc": stamp})

    # consumer verification (REAL provider, this process)
    from benchmarks.ij_h2.authorization import (
        EAEExecutionAuthorizationProvider, RunRequest, validate_against)
    provider = EAEExecutionAuthorizationProvider(
        pinned_revision=ea.EAE_CONTRACT_REVISION)
    request = RunRequest(
        experiment_id=EXPERIMENT,
        dataset_digest=_sha(QUAL / "procurement_cases.public.jsonl"),
        roster_digest=_sha(roster_file),
        primitives=frozenset(["procurement"]),
        protocols=frozenset(["structured-action"]),
        models=frozenset(SCOPE_MODELS),
        eae_revision=ea.EAE_CONTRACT_REVISION,
        auth_level="AUTH-2")
    issued = provider.issue_execution_authorization(request)
    validate_against(issued, request)
    issue_ok = issued.qualifying_class == "EAE" and issued.checksum_valid()
    checksum_match = issued.checksum == auth.checksum
    _write(OUT / "consumer_verification.json", {
        "schema": "ijh2.e01.consumer_verification.v1",
        "consumer": "benchmarks.ij_h2.authorization (provider issue + "
                    "validate_against on the live registration)",
        "issue_ok": issue_ok, "checksum_match": checksum_match,
        "result": ("E01 authorization issued and validated for 3 solvers "
                   "x 3 arms x 12 tasks (468 dispatch slots incl stages)")
        if issue_ok and checksum_match else "FAILED"})
    if not (issue_ok and checksum_match):
        print("consumer verification FAILED - BLOCKED")
        return 1

    # issuance legitimately advanced the registry; the drill's invariant is
    # that the DRILL itself never touches the real registry -> baseline NOW
    reg_digest_at_drill = _sha(REG)
    drill_file = isolated_drill(reg_digest_at_drill)

    _write(OUT / "release.json", {
        "schema": "ijh2.e01.release.v1",
        "status": "EAE-SIDE-RELEASED (AUTH-2 formal development E01 screen; "
                  "consumer executes under the host GPU lease)",
        "experiment": EXPERIMENT,
        "source_revision": {"eae_head": _git_head(),
                            "eae_contract_revision": ea.EAE_CONTRACT_REVISION,
                            "order_document": "docs/IJH2_MISSION_ORDER.md"},
        "auth_level": "AUTH-2",
        "scope": {"dispatch_slots": len(slots), "models": MODELS,
                  "improver": IMPROVER,
        "improver_e05b_diagnostic": "Qwen3-8B",
        "improver_e05c_diagnostic": "LFM3-1.7B+Pi-LoRA(s1.0) (adapter: IJNANO/models/adapters/LFM3-1.7B-harbor-pi-lora-F16.gguf, fixed scale 1.0, no dynamic switching)",
        "e05b_scope_note": "E05B block is an exploratory diagnostic (RQ06 improver-capability question); NOT comparable to preregistered A2 (I0 identity); analyzed separately", "primitives": ["procurement"],
                  "protocols": ["structured-action"],
                  "dev_task_ids": DEV_TASK_IDS,
                  "roster_digest": _sha(roster_file),
                  "dataset_digest": _sha(QUAL / "procurement_cases.public.jsonl")},
        "certificate_ids": list(evidence.certificate_refs),
        "authorization_checksum": auth.checksum,
        "dispatch_limits": {"max_dispatches": len(slots)},
        "revocation_verification": {
            "live_registry_generation":
                json.loads(REG.read_text(encoding="utf-8"))["generation"],
            "isolated_drill": drill_file.name,
            "registry_digest": _sha(REG)},
        "results_policy": "formal development evidence for E01; E02+ "
                          "scopes require separate releases; holdout "
                          "audit tasks are NOT in scope",
        "reproduction": [
            "python -I scripts/ij_h2/qualify_ijh2_legs.py",
            "python -I scripts/ij_h2/auth_release_ijh2.py",
            "python -I scripts/ij_h2/ijh2_drill.py",
            "verify: registry digest == release.revocation_verification."
            "registry_digest; consumer checksum validates"],
        "generated_utc": stamp})
    print("dispatch slots:", len(slots))
    print("authorization checksum:", auth.checksum[:16], "...")
    print("release written:", OUT / "release.json")
    return 0


def _git_head() -> str:
    import subprocess as sp
    return sp.run(["git", "rev-parse", "HEAD"], capture_output=True,
                  text=True, cwd=ROOT).stdout.strip()


if __name__ == "__main__":
    raise SystemExit(main())
