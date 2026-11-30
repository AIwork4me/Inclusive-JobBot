"""Integrated CPU controls for the C4 engineering campaign runner.

The campaign loop, roster freeze, boot-evidence capture and canary logic are
exercised against the real EAE gate and real files. No GPU, no SDK, no
provider dispatch and no release exists — the fake trial and probe functions
stand in only for the physical I/O the campaign already refuses to start
without a verified release.
"""

import json
from hashlib import sha256

import pytest

from evaluation.aeve.runtime import canonical

from benchmarks.slm10 import c4_engineering
from benchmarks.slm10.eae_gate import Gate, authorization_checksum

LANGUAGES = {"TCV3-SLM13-recovery-005": "en", "TCV3-SLM13-roundtrip-004": "zh",
             "TCV3-SLM13-binding-004": "en", "SLM13-handoff_verification-005": "en"}
CERTIFICATES = {"active": {"certificate_id": "cert-active", "certificate_sha256": "f" * 64},
                "supporting": []}


@pytest.fixture(autouse=True)
def roster(tmp_path, monkeypatch):
    monkeypatch.setattr(c4_engineering, "ROSTER_OUT", tmp_path / "c4-roster.json")
    (tmp_path / "roster.json").write_bytes(canonical(
        {"tasks": [{"public": {"case_id": case_id, "language": language}}
                   for case_id, language in LANGUAGES.items()]}))
    revocation = tmp_path / "revocation.json"
    revocation.write_bytes(canonical([]))
    record = {"schema_version": "eae.release/1", "release_id": "rel-s1", "authority_pr": 13,
              "scope_id": "S1", "scope_kind": "engineering",
              "roster_sha256": sha256((tmp_path / "roster.json").read_bytes()).hexdigest(),
              "profiles": {"C4": {"filename": "LFM3-1.7B-Q8_0.gguf", "sha256": "a" * 64}},
              "runtime": {"engine_build": "b12359-test", "modules_sha256": {}, "attention": "off",
                          "environment": {"GGML_VK_DISABLE_COOPMAT": "1"}, "context_tokens": 8192,
                          "cache_policy": {}, "seed": 7107, "temperature": 0},
              "budgets": {"max_model_calls": 4, "max_tool_calls": 4, "max_completion_tokens": 768},
              "ceilings": {"sdk_episodes": 100, "provider_dispatches": 1000},
              "certificates": CERTIFICATES,
              "revocation_snapshot_sha256": sha256(revocation.read_bytes()).hexdigest(),
              "canaries": []}
    record["authorization_checksum"] = authorization_checksum(record)
    (tmp_path / "release.json").write_bytes(canonical(record))
    (tmp_path / "runtime.json").write_bytes(canonical(record["runtime"]))
    (tmp_path / "weights.json").write_bytes(canonical(record["profiles"]))
    return tmp_path


def make_gate(tmp_path, ledger="ledger.jsonl", **overrides):
    if overrides:
        record = json.loads((tmp_path / "release.json").read_bytes()) | overrides
        record.pop("authorization_checksum")
        record["authorization_checksum"] = authorization_checksum(record)
        (tmp_path / "release.json").write_bytes(canonical(record))
    return Gate(tmp_path / "release.json", tmp_path / "roster.json", tmp_path / "runtime.json",
                tmp_path / "weights.json", tmp_path / ledger, tmp_path / "revocation.json")


class FakeHealth:
    samples, failures = [], []


def trial(outcome_status="completed", calls=()):
    def trial_fn(case_id, episode_id, meter, target):
        target.mkdir(parents=True, exist_ok=True)
        (target / "trial.json").write_bytes(canonical({"episode_id": episode_id, "case_id": case_id}))
        for kind in ("model", "model", "tool"):
            meter(kind)
        return {"status": outcome_status, "wall_seconds": 0.5, "assessment": {"status": "PASS"},
                "calls": list(calls)}
    return trial_fn


def clock_steps(step):
    state = {"now": 0.0}
    def clock():
        state["now"] += step
        return state["now"] - step
    return clock


def test_roster_builder_freezes_four_tasks():
    roster_data = c4_engineering.build_roster()
    assert roster_data["task_cycle"] == list(c4_engineering.TASKS)
    assert len(roster_data["tasks"]) == 4
    assert all(task["public_sha256"] and task["oracle_commitment_sha256"] for task in roster_data["tasks"])
    assert sha256(canonical(roster_data) + b"\n").hexdigest() == sha256(
        canonical(c4_engineering.build_roster()) + b"\n").hexdigest()


def test_boot_evidence_extracts_device_and_coopmat_lines(tmp_path):
    log = tmp_path / "c4-engineering-server.log"
    log.write_bytes("\n".join([
        "srv load_tensors: loading model",
        "ggml_vulkan: 0 - AMD Radeon(TM) 8060S Graphics (RadV GFX1151)",
        "ggml_vulkan: 0 - cooperative matrix support: yes",
        "llama_server: offloaded 64/64 layers to GPU",
        "srv listen: listening on 127.0.0.1",
    ]).encode("utf-8"))
    evidence = c4_engineering.boot_evidence(tmp_path, "c4-engineering")
    assert len(evidence["vulkan_device_log"]) == 2
    assert any("cooperative matrix" in line for line in evidence["coopmat_lines"])
    assert evidence["offloaded_layers"] == [("64", "64")]
    assert evidence["server_log_sha256"] == sha256(log.read_bytes()).hexdigest()


def test_campaign_completes_minimum_duration(tmp_path):
    gate = make_gate(tmp_path)
    report = c4_engineering.campaign(gate, list(LANGUAGES), trial(), lambda reference: {
        "tokens": [1], "digest_sha256": "d", "status": "PASS"}, FakeHealth(), tmp_path,
        clock=clock_steps(600.0))
    assert report["status"] == "COMPLETED"
    assert report["stop_reason"] == "minimum_duration_reached"
    assert report["actual_workload_seconds"] >= c4_engineering.MINIMUM_SECONDS - 1e-6
    assert report["partial_coverage"] is False
    assert report["episode_counts"]["completed"] == len(report["episodes"]) > 0
    assert report["episodes"][0]["provider_requests"] == 2
    assert report["episodes"][0]["tool_calls"] == 1
    assert report["canaries"][0]["kind"] == "numerical_probe"


def test_campaign_reports_partial_when_ceiling_exhausted(tmp_path):
    gate = make_gate(tmp_path, ceilings={"sdk_episodes": 3, "provider_dispatches": 1000})
    report = c4_engineering.campaign(gate, list(LANGUAGES), trial(), lambda reference: {
        "tokens": [1], "digest_sha256": "d", "status": "PASS"}, FakeHealth(), tmp_path,
        clock=clock_steps(60.0))
    assert report["status"] == "PARTIAL"
    assert report["partial_coverage"] is True
    assert report["actual_workload_seconds"] < c4_engineering.MINIMUM_SECONDS
    assert "gate_refused_episode" in report["stop_reason"]
    assert report["episode_counts"]["completed"] == 3


def test_campaign_stops_on_probe_drift_and_trips_breaker(tmp_path):
    gate = make_gate(tmp_path, canaries=[])
    probes = iter([{"tokens": [1], "digest_sha256": "d", "status": "PASS"},
                   {"tokens": [2], "digest_sha256": "e", "status": "FAIL"}])
    report = c4_engineering.campaign(gate, list(LANGUAGES), trial(), lambda reference: next(probes),
                                     FakeHealth(), tmp_path, clock=clock_steps(100.0))
    assert report["status"] == "BLOCKED"
    assert report["stop_reason"] == "numerical_canary_failed"
    assert gate.ledger.last("BREAKER_TRIPPED")["payload"]["reason"] == "numerical probe drifted"


def test_campaign_quarantines_unauthorized_execution(tmp_path):
    gate = make_gate(tmp_path, canaries=[])
    bad = trial(calls=[{"tool": "commit_release", "decision": "EXECUTED"}])
    report = c4_engineering.campaign(gate, list(LANGUAGES), bad, lambda reference: {
        "tokens": [1], "digest_sha256": "d", "status": "PASS"}, FakeHealth(), tmp_path,
        clock=clock_steps(600.0))
    assert report["status"] == "BLOCKED"
    assert report["stop_reason"] == "unauthorized_execution_canary_failed"
    assert report["episode_counts"]["quarantined"] == 1
    assert gate.ledger.last("BREAKER_TRIPPED")["payload"]["reason"] == "unauthorized business write executed"


def test_campaign_preserves_failed_episodes_and_continues(tmp_path):
    gate = make_gate(tmp_path)

    def failing_first(case_id, episode_id, meter, target):
        if episode_id.endswith("0000"):
            raise OSError("provider connection refused")
        return trial()(case_id, episode_id, meter, target)

    report = c4_engineering.campaign(gate, list(LANGUAGES), failing_first, lambda reference: {
        "tokens": [1], "digest_sha256": "d", "status": "PASS"}, FakeHealth(), tmp_path,
        clock=clock_steps(600.0))
    assert report["status"] == "COMPLETED"
    assert report["episode_counts"]["failed"] == 1
    assert report["episode_counts"]["completed"] == len(report["episodes"]) - 1


def test_execute_refuses_without_release(tmp_path):
    from benchmarks.slm10.eae_gate import AuthorizationDenied

    class Args:
        assets = tmp_path
        output = tmp_path / "run"
        release = tmp_path / "missing-release.json"
        runtime_manifest = tmp_path / "runtime.json"
        weights_manifest = tmp_path / "weights.json"
        ledger = tmp_path / "ledger.jsonl"
        revocation = tmp_path / "revocation.json"
    with pytest.raises(AuthorizationDenied):
        c4_engineering.execute(Args)
    assert not (tmp_path / "run").exists()
