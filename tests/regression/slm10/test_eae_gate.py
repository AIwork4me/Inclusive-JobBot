"""Integrated CPU negative controls for the EAE consumer gate.

Every control exercises the actual Gate object against real released-record,
roster, manifest, revocation and ledger files on disk. No authorization object
is mocked; each refusal path must raise AuthorizationDenied and leave the
persistent ledger usable for the next genuine admission.
"""

import os
from hashlib import sha256
import json
import subprocess
import sys

import pytest

from evaluation.aeve.runtime import ROOT, canonical

from benchmarks.slm10.eae_gate import AuthorizationDenied, Gate, authorization_checksum

MODULES = {name: sha256(name.encode()).hexdigest()
           for name in ("ggml-base.dll", "ggml-cpu.dll", "ggml-vulkan.dll", "llama.dll")}
RUNTIME = {"engine_build": "b12359-ij00test", "modules_sha256": MODULES, "attention": "off",
           "environment": {"GGML_VK_DISABLE_COOPMAT": "1"}, "context_tokens": 8192,
           "cache_policy": {"cache_ram": 0, "ctx_checkpoints": 0, "request_cache": False},
           "seed": 7107, "temperature": 0}
PROFILES = {"C4": {"filename": "LFM3-1.7B-Q8_0.gguf", "sha256": "a" * 64},
            "C5": {"filename": "HA-P-merged-Q8_0.gguf", "sha256": "b" * 64}}
TASKS = [{"public": {"case_id": f"task-{index:03d}", "language": "en" if index % 2 else "zh"}}
         for index in range(4)]
STABILITY = ["task-000", "task-001"]
CERTIFICATES = {"active": {"certificate_id": "cert-active", "certificate_sha256": "f" * 64},
                "supporting": [{"certificate_id": "cert-sup", "certificate_sha256": "e" * 64}]}
BUDGETS = {"max_model_calls": 2, "max_tool_calls": 2, "max_completion_tokens": 768}
CEILINGS = {"sdk_episodes": 8, "provider_dispatches": 6}


def write_roster(tmp):
    (tmp / "roster.json").write_bytes(canonical(
        {"tasks": TASKS, "stability_task_ids": STABILITY}))


def fixture(tmp, *, scope="S2", kind="initial", checksum=None, roster_digest=None, budgets=None,
            ceilings=None, certificates=None, revocation_entries=(), **overrides):
    write_roster(tmp)
    revocation_path = tmp / "revocation.json"
    revocation_path.write_bytes(canonical(list(revocation_entries)))
    record = {
        "schema_version": "eae.release/1", "release_id": "rel-001", "authority_pr": 13,
        "scope_id": scope, "scope_kind": kind,
        "roster_sha256": roster_digest or sha256((tmp / "roster.json").read_bytes()).hexdigest(),
        "stability_roster_sha256": sha256(canonical(STABILITY)).hexdigest(),
        "profiles": PROFILES, "runtime": RUNTIME, "budgets": budgets or BUDGETS,
        "ceilings": ceilings or CEILINGS, "certificates": certificates or CERTIFICATES,
        "revocation_snapshot_sha256": sha256(revocation_path.read_bytes()).hexdigest(),
        "canaries": [{"id": "numeric-identity", "critical": True},
                     {"id": "semantic-probe", "critical": False}],
    } | overrides
    record["authorization_checksum"] = checksum or authorization_checksum(record)
    (tmp / "release.json").write_bytes(canonical(record))
    (tmp / "runtime.json").write_bytes(canonical(RUNTIME))
    (tmp / "weights.json").write_bytes(canonical(PROFILES))
    return revocation_path


def gate(tmp, *, ledger="ledger.jsonl", **kwargs):
    revocation_path = fixture(tmp, **kwargs)
    return Gate(tmp / "release.json", tmp / "roster.json", tmp / "runtime.json",
                tmp / "weights.json", tmp / ledger, revocation_path)


@pytest.fixture(autouse=True)
def roster(tmp_path):
    write_roster(tmp_path)
    return tmp_path


def test_missing_or_corrupt_release_refuses(tmp_path):
    fixture(tmp_path)
    handle = Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
                  tmp_path / "weights.json", tmp_path / "ok.jsonl", tmp_path / "revocation.json")
    handle.admit_episode("C4", "task-000", "zh", 0, "ep-0")
    (tmp_path / "release.json").unlink()
    with pytest.raises(AuthorizationDenied, match="unavailable"):
        Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
             tmp_path / "weights.json", tmp_path / "a.jsonl", tmp_path / "revocation.json")
    write_roster(tmp_path)
    (tmp_path / "release.json").write_bytes(b"{broken")
    with pytest.raises(Exception):
        Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
             tmp_path / "weights.json", tmp_path / "b.jsonl", tmp_path / "revocation.json")


def test_checksum_and_roster_tamper_refuse(tmp_path):
    with pytest.raises(AuthorizationDenied, match="checksum"):
        gate(tmp_path, checksum="0" * 64, ledger="a.jsonl")
    write_roster(tmp_path)
    with pytest.raises(AuthorizationDenied, match="roster digest"):
        gate(tmp_path, roster_digest="1" * 64, ledger="b.jsonl")


def test_runtime_and_weight_manifest_mismatch_refuses(tmp_path):
    fixture(tmp_path)
    (tmp_path / "runtime.json").write_bytes(canonical(RUNTIME | {"seed": 42}))
    with pytest.raises(AuthorizationDenied, match="runtime manifest"):
        Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
             tmp_path / "weights.json", tmp_path / "a.jsonl", tmp_path / "revocation.json")
    write_roster(tmp_path)
    (tmp_path / "runtime.json").write_bytes(canonical(RUNTIME))
    (tmp_path / "weights.json").write_bytes(canonical({"C4": PROFILES["C4"]}))
    with pytest.raises(AuthorizationDenied, match="weight manifest"):
        Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
             tmp_path / "weights.json", tmp_path / "b.jsonl", tmp_path / "revocation.json")


def test_revocation_snapshot_binding_and_revokes(tmp_path):
    fixture(tmp_path, revocation_entries=[{"certificate_id": "unrelated"}])
    (tmp_path / "revocation.json").write_bytes(canonical([]))
    with pytest.raises(AuthorizationDenied, match="revocation snapshot digest"):
        Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
             tmp_path / "weights.json", tmp_path / "a.jsonl", tmp_path / "revocation.json")
    for index, entries in enumerate(([{"certificate_id": "cert-active"}], [{"certificate_id": "cert-sup"}])):
        write_roster(tmp_path)
        with pytest.raises(AuthorizationDenied, match="revoked a bound certificate"):
            gate(tmp_path, revocation_entries=entries, ledger=f"revoked-{index}.jsonl")


def test_release_id_cannot_rebind_existing_ledger(tmp_path):
    gate(tmp_path, ledger="bound.jsonl")
    with pytest.raises(AuthorizationDenied, match="ledger belongs to a different release"):
        gate(tmp_path, ledger="bound.jsonl", revocation_entries=[{"certificate_id":"unrelated"}])


def test_roster_language_profile_membership(tmp_path):
    handle = gate(tmp_path, ledger="a.jsonl")
    with pytest.raises(AuthorizationDenied, match="outside the released roster"):
        handle.admit_episode("C4", "task-999", "en", 0, "e1")
    with pytest.raises(AuthorizationDenied, match="language"):
        handle.admit_episode("C4", "task-000", "en", 0, "e2")
    with pytest.raises(AuthorizationDenied, match="outside the release"):
        handle.admit_episode("C9", "task-000", "zh", 0, "e3")
    handle.admit_episode("C4", "task-000", "zh", 0, "e4")


def test_per_kind_episode_budgets(tmp_path):
    handle = gate(tmp_path, ledger="a.jsonl")
    token = handle.admit_episode("C5", "task-001", "en", 0, "ep-1")
    assert [handle.admit_dispatch(token, "model") for _ in range(2)] == [1, 2]
    with pytest.raises(AuthorizationDenied, match="model-call episode budget"):
        handle.admit_dispatch(token, "model")
    with pytest.raises(AuthorizationDenied, match="unknown dispatch kind"):
        handle.admit_dispatch(token, "gpu")
    assert [handle.admit_dispatch(token, "tool") for _ in range(2)] == [3, 4]
    with pytest.raises(AuthorizationDenied, match="tool-call episode budget"):
        handle.admit_dispatch(token, "tool")
    handle.record_episode(token, "completed", "d" * 64)
    with pytest.raises(AuthorizationDenied, match="authorized, unclosed"):
        handle.admit_dispatch(token, "model")
    with pytest.raises(AuthorizationDenied, match="already used"):
        handle.admit_episode("C5", "task-001", "en", 0, "ep-1")
    with pytest.raises(AuthorizationDenied, match="already closed"):
        handle.record_episode(token, "completed", "d" * 64)
    fresh = handle.admit_episode("C5", "task-001", "en", 1, "ep-2")
    with pytest.raises(AuthorizationDenied, match="missing or malformed"):
        handle.record_episode(fresh, "completed", "")


def test_cumulative_provider_ceiling_across_instances_and_processes(tmp_path):
    first = gate(tmp_path, ledger="shared.jsonl", budgets={"max_model_calls": 6, "max_tool_calls": 6,
                                                           "max_completion_tokens": 768})
    token = first.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    assert [first.admit_dispatch(token, "model") for _ in range(6)] == [1, 2, 3, 4, 5, 6]
    write_roster(tmp_path)
    second = gate(tmp_path, ledger="shared.jsonl", budgets={"max_model_calls": 6, "max_tool_calls": 6,
                                                            "max_completion_tokens": 768})
    with pytest.raises(AuthorizationDenied, match="provider_dispatches ceiling"):
        second.admit_dispatch(token, "model")
    write_roster(tmp_path)
    child = subprocess.run(
        [sys.executable, "-m", "benchmarks.slm10.eae_gate_child", str(tmp_path), "shared.jsonl",
         str(tmp_path / "revocation.json")], capture_output=True, text=True, cwd=ROOT,
        env={**os.environ, "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}"}, timeout=120)
    assert child.returncode == 1 and "provider_dispatches ceiling" in child.stderr


def test_ledger_tamper_refuses(tmp_path):
    handle = gate(tmp_path, ledger="a.jsonl")
    handle.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    path = tmp_path / "a.jsonl"
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    rows[1]["payload"]["case_id"] = "task-002"
    path.write_bytes(b"".join(canonical(row) + b"\n" for row in rows))
    write_roster(tmp_path)
    with pytest.raises(AuthorizationDenied, match="digest chain"):
        gate(tmp_path, ledger="a.jsonl")


def test_canaries_and_persistent_breaker(tmp_path):
    handle = gate(tmp_path, ledger="a.jsonl")
    with pytest.raises(AuthorizationDenied, match="outside the released canary set"):
        handle.record_canary("unknown", True)
    handle.record_canary("semantic-probe", False, "probe drift")
    handle.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    with pytest.raises(AuthorizationDenied, match="critical canary"):
        handle.record_canary("numeric-identity", False, "identity drift")
    write_roster(tmp_path)
    reopened = gate(tmp_path, ledger="a.jsonl")
    with pytest.raises(AuthorizationDenied, match="circuit breaker is open"):
        reopened.admit_episode("C4", "task-000", "zh", 1, "ep-2")
    tripped = reopened.ledger.last("BREAKER_TRIPPED")
    forged = {"schema_version": "eae.breaker-reset/1", "release_id": "rel-001",
              "reset_id": "reset-0", "tripped_digest": tripped["digest"],
              "certificate_id": "attacker", "certificate_sha256": "0" * 64}
    forged["authorization_checksum"] = authorization_checksum(forged)
    with pytest.raises(AuthorizationDenied, match="reset certificate identity"):
        reopened.authorized_reset(forged)
    wrong_trip = {"schema_version": "eae.breaker-reset/1", "release_id": "rel-001",
                  "reset_id": "reset-1", "tripped_digest": "9" * 64,
                  "certificate_id": "cert-active", "certificate_sha256": "f" * 64}
    wrong_trip["authorization_checksum"] = authorization_checksum(wrong_trip)
    with pytest.raises(AuthorizationDenied, match="reset breaker binding"):
        reopened.authorized_reset(wrong_trip)
    reset = {"schema_version": "eae.breaker-reset/1", "release_id": "rel-001", "reset_id": "reset-2",
             "tripped_digest": tripped["digest"], "certificate_id": "cert-active",
             "certificate_sha256": "f" * 64, "authority": "IJEVAL PR #13"}
    reset["authorization_checksum"] = authorization_checksum(reset)
    reopened.authorized_reset(reset)
    reopened.admit_episode("C4", "task-000", "zh", 1, "ep-2")
    with pytest.raises(AuthorizationDenied, match="critical canary"):
        reopened.record_canary("numeric-identity", False, "second failure")
    write_roster(tmp_path)
    replayed = gate(tmp_path, ledger="a.jsonl")
    second_trip = replayed.ledger.last("BREAKER_TRIPPED")
    stale = dict(reset) | {"tripped_digest": second_trip["digest"]}
    with pytest.raises(AuthorizationDenied, match="reset identifier was already used"):
        replayed.authorized_reset(stale)


def test_stability_scope_binds_subset(tmp_path):
    handle = gate(tmp_path, scope="S3", kind="stability", ledger="a.jsonl")
    handle.admit_episode("C4", "task-000", "zh", 0, "st-1")
    with pytest.raises(AuthorizationDenied, match="outside the released roster"):
        handle.admit_episode("C4", "task-002", "en", 0, "st-2")


def test_safe_interruption_and_exact_resume(tmp_path):
    handle = gate(tmp_path, ledger="a.jsonl")
    token = handle.admit_episode("C5", "task-001", "en", 0, "ep-1")
    handle.admit_dispatch(token, "model")
    write_roster(tmp_path)
    resumed = gate(tmp_path, ledger="a.jsonl")
    assert resumed.admit_episode("C5", "task-001", "en", 0, "ep-1", resume=True) == token
    assert resumed.admit_dispatch(token, "model") == 2
    with pytest.raises(AuthorizationDenied, match="model-call episode budget"):
        resumed.admit_dispatch(token, "model")
    resumed.record_episode(token, "quarantined", "e" * 64)
    write_roster(tmp_path)
    closed = gate(tmp_path, ledger="a.jsonl")
    with pytest.raises(AuthorizationDenied, match="authorized, unclosed"):
        closed.admit_episode("C5", "task-001", "en", 0, "ep-1", resume=True)
    with pytest.raises(AuthorizationDenied, match="authorized, unclosed"):
        closed.admit_episode("C5", "task-001", "en", 3, "never", resume=True)


def test_stale_gate_cannot_exceed_ceiling(tmp_path):
    limits = {"sdk_episodes": 8, "provider_dispatches": 1}
    first = gate(tmp_path, ledger="stale.jsonl", ceilings=limits)
    token = first.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    stale = gate(tmp_path, ledger="stale.jsonl", ceilings=limits)
    assert first.admit_dispatch(token, "model") == 1
    with pytest.raises(AuthorizationDenied, match="provider_dispatches ceiling"):
        stale.admit_dispatch(token, "model")
    assert stale.ledger.count("PROVIDER_DISPATCH") == 1


def test_two_processes_contend_for_one_dispatch(tmp_path):
    limits = {"sdk_episodes": 8, "provider_dispatches": 1}
    first = gate(tmp_path, ledger="contended.jsonl", ceilings=limits)
    token = first.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    child = """
import sys
from pathlib import Path
from benchmarks.slm10.eae_gate import Gate, AuthorizationDenied
root = Path(sys.argv[1])
g = Gate(root/'release.json', root/'roster.json', root/'runtime.json',
         root/'weights.json', root/'contended.jsonl', root/'revocation.json')
print('READY', flush=True)
sys.stdin.readline()
try:
    g.admit_dispatch(sys.argv[2], 'model')
except AuthorizationDenied:
    print('DENIED', flush=True)
else:
    print('ADMITTED', flush=True)
"""
    from concurrent.futures import ThreadPoolExecutor
    children = []
    try:
        for _ in range(2):
            children.append(subprocess.Popen(
                [sys.executable, "-c", child, str(tmp_path), token],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, cwd=ROOT,
                env={**os.environ, "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}"}))
        with ThreadPoolExecutor(max_workers=2) as pool:
            try:
                ready = [pool.submit(proc.stdout.readline) for proc in children]
                assert [r.result(timeout=30).strip() for r in ready] == ["READY", "READY"]
                outcomes = [pool.submit(proc.communicate, "go\n", 30) for proc in children]
                results = [r.result(timeout=35) for r in outcomes]
            except BaseException:
                # Unblock pending pipe reads before executor shutdown.
                for proc in children:
                    if proc.poll() is None:
                        proc.kill()
                raise
        assert all(proc.returncode == 0 for proc in children), results
        assert sorted(out.strip() for out, _ in results) == ["ADMITTED", "DENIED"]
    finally:
        for proc in children:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
    latest = gate(tmp_path, ledger="contended.jsonl", ceilings=limits)
    assert latest.ledger.count("PROVIDER_DISPATCH") == 1


def test_second_breaker_trip_after_reset_refuses_stale_instance(tmp_path):
    first = gate(tmp_path, ledger="second-trip.jsonl")
    first.trip_breaker("first fault")
    tripped = first.ledger.last("BREAKER_TRIPPED")
    reset = {"schema_version": "eae.breaker-reset/1", "release_id": "rel-001",
             "reset_id": "reset-1", "tripped_digest": tripped["digest"],
             "certificate_id": "cert-active", "certificate_sha256": "f" * 64}
    reset["authorization_checksum"] = authorization_checksum(reset)
    first.authorized_reset(reset)
    token = first.admit_episode("C4", "task-000", "zh", 0, "ep-1")
    stale = gate(tmp_path, ledger="second-trip.jsonl")
    first.trip_breaker("second fault")
    with pytest.raises(AuthorizationDenied, match="circuit breaker is open"):
        stale.admit_dispatch(token, "model")
