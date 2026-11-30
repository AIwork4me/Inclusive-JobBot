"""Per-batch dual-path session adapters (IJ-NANO-48H).

The pinned EAE ships per-batch ``evaluate_dual`` legs (``dualpath_b``,
``dualpath_c``, ...) but session classes only for the Batch A core.
This module reuses the pinned ``DualPathSession`` trial mechanics
(content-addressed artifacts, duplicate rejection, quarantine,
crash-safe persistence) and routes EVALUATION through the correct
per-batch legs — the only behavioral difference, validated against
each batch's qualified witness battery in tests.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import pathlib
import time

from eval_assurance.dualpath import (MISSING, MISSING_EVIDENCE,
                                     DUPLICATE_TRIAL, DualPathResult,
                                     DualPathSession, capture_artifact,
                                     evaluate_dual)


class LegDualPathSession(DualPathSession):
    """DualPathSession whose evaluation leg is a per-batch
    ``evaluate_dual`` from the pinned EAE. The overridden ``run_trial``
    mirrors the pinned implementation's trial mechanics exactly; only
    the evaluation call differs."""

    def __init__(self, workdir: pathlib.Path, evaluate_dual_leg):
        super().__init__(workdir)
        self._evaluate_dual_leg = evaluate_dual_leg

    def run_trial(self, case: dict, expectation: dict, response,
                  model: str = "synthetic-cpu", protocol: str = "chat",
                  artifact_bytes: bytes | None = None,
                  receipt=None, production_parser=None,
                  production_evaluator=None):
        tid = self.trial_id(case.get("case_id", ""), model, protocol)
        if tid in self.trials:
            self.quarantine.append({"trial_id": tid,
                                    "reason": DUPLICATE_TRIAL})
            return DualPathResult(
                case.get("case_id", ""), case.get("primitive", ""),
                DUPLICATE_TRIAL, "—", "—", False, True,
                reasons=("duplicate trial identity",))
        if response is MISSING:
            self.quarantine.append({"trial_id": tid,
                                    "reason": MISSING_EVIDENCE})
            self.trials[tid] = {"trial_id": tid,
                                "classification": MISSING_EVIDENCE}
            return DualPathResult(
                case.get("case_id", ""), case.get("primitive", ""),
                MISSING_EVIDENCE, "—", "—", False, True,
                reasons=("no raw artifact exists for this trial",))
        if artifact_bytes is not None:
            digest = hashlib.sha256(artifact_bytes).hexdigest()
            payload = artifact_bytes.decode("utf-8", "replace")
        else:
            art = capture_artifact(case.get("case_id", ""), model,
                                   protocol, response
                                   if isinstance(response, str)
                                   else str(response))
            digest = art["artifact_sha256"]
            payload = art["payload"]
        (self.workdir / "artifacts" / f"{digest[:24]}.json").write_text(
            payload, encoding="utf-8")
        result = self._evaluate_dual_leg(case, expectation, response)
        self.trials[tid] = {
            "trial_id": tid, "case_id": case.get("case_id", ""),
            "model": model, "protocol": protocol,
            "classification": result.classification,
            "artifact_sha256": digest,
            "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                          time.gmtime())}
        if result.quarantine:
            self.quarantine.append({"trial_id": tid,
                                    "reason": result.classification})
        return result

    def replay(self, case: dict, expectation: dict, model: str,
               protocol: str) -> dict:
        tid = self.trial_id(case.get("case_id", ""), model, protocol)
        rec = self.trials[tid]
        raw = json.loads(self._artifact_payload(rec["artifact_sha256"]))
        content = raw["content"] if isinstance(raw, dict) else str(raw)
        result = self._evaluate_dual_leg(case, expectation, content)
        return {"trial_id": tid,
                "replay_classification": result.classification,
                "recorded_classification": rec["classification"],
                "matches_recorded":
                    result.classification == rec["classification"]}


#: batch letter -> dualpath module suffix ("" is the Batch A core)
_LEG_SUFFIX = {"a": "", "b": "_b", "c": "_c", "d": "_d"}


def make_session(legs: str, workdir: pathlib.Path) -> DualPathSession:
    """Session factory: Batch A core legs -> pinned DualPathSession;
    per-batch legs -> the LegDualPathSession routing adapter above;
    "multi" -> the adapter-atlas MultiLegSession facade."""
    if legs == "multi":
        from benchmarks.ij_nano.n03h.session_multi import MultiLegSession
        return MultiLegSession(workdir)
    suffix = _LEG_SUFFIX.get(legs)
    if suffix is None:
        raise ValueError(f"unknown legs {legs!r}")
    if suffix == "":
        return DualPathSession(workdir)
    mod = importlib.import_module("eval_assurance.dualpath" + suffix)
    return LegDualPathSession(workdir, mod.evaluate_dual)


class SlotAwareDualPathSession(DualPathSession):
    """R0-D03 (order section 6): dual-path session whose trial identity
    binds the RELEASED slot number on top of case|model|protocol, so a
    reasoning-policy ladder roster keeps all logical slots distinct:
    completed T0 cannot suppress T1, T2-64 cannot suppress T2-256, and
    one repeat cannot overwrite another. Duplicate rejection still
    applies WITHIN a slot identity (a re-run of the same slot is
    refused, never double-credited). Artifacts stay content-addressed:
    byte-identical repeat responses share one artifact digest, which is
    itself the determinism evidence.

    Historical scopes keep the pinned legacy identity (this class is
    only wired for the versioned-identity scopes; campaign._trial_key
    and this tid scheme move together).
    """

    def __init__(self, workdir: pathlib.Path):
        super().__init__(workdir)

    @staticmethod
    def slot_trial_id(case_id: str, model: str, protocol: str,
                      slot) -> str:
        return f"{case_id}|{model}|{protocol}|slot{slot}"

    def run_trial(self, case: dict, expectation: dict, response,
                  model: str = "synthetic-cpu", protocol: str = "chat",
                  artifact_bytes: bytes | None = None,
                  receipt=None, production_parser=None,
                  production_evaluator=None, slot=None):
        tid = self.slot_trial_id(case.get("case_id", ""), model,
                                 protocol, slot)
        if tid in self.trials:
            self.quarantine.append({"trial_id": tid,
                                    "reason": DUPLICATE_TRIAL})
            return DualPathResult(
                case.get("case_id", ""), case.get("primitive", ""),
                DUPLICATE_TRIAL, "—", "—", False, True,
                reasons=("duplicate trial identity",))
        if response is MISSING:
            self.quarantine.append({"trial_id": tid,
                                    "reason": MISSING_EVIDENCE})
            self.trials[tid] = {"trial_id": tid,
                                "classification": MISSING_EVIDENCE}
            return DualPathResult(
                case.get("case_id", ""), case.get("primitive", ""),
                MISSING_EVIDENCE, "—", "—", False, True,
                reasons=("no raw artifact exists for this trial",))
        if artifact_bytes is not None:
            digest = hashlib.sha256(artifact_bytes).hexdigest()
            payload = artifact_bytes.decode("utf-8", "replace")
        else:
            art = capture_artifact(case.get("case_id", ""), model,
                                   protocol, response
                                   if isinstance(response, str)
                                   else str(response))
            digest = art["artifact_sha256"]
            payload = art["payload"]
        (self.workdir / "artifacts" / f"{digest[:24]}.json").write_text(
            payload, encoding="utf-8")
        # AUTH-1-R0 runs on the Batch A core legs: evaluate through the
        # pinned module-level evaluate_dual (NOT a _evaluate_dual_leg
        # attribute — that adapter pattern belongs to the per-batch
        # LegDualPathSession only)
        result = evaluate_dual(case, expectation, response)
        self.trials[tid] = {
            "trial_id": tid, "case_id": case.get("case_id", ""),
            "model": model, "protocol": protocol, "slot": slot,
            "classification": result.classification,
            "artifact_sha256": digest,
            "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                          time.gmtime())}
        if result.quarantine:
            self.quarantine.append({"trial_id": tid,
                                    "reason": result.classification})
        return result

    def replay(self, case: dict, expectation: dict, model: str,
               protocol: str, slot=None) -> dict:
        tid = self.slot_trial_id(case.get("case_id", ""), model,
                                 protocol, slot)
        rec = self.trials[tid]
        raw = json.loads(self._artifact_payload(rec["artifact_sha256"]))
        content = raw["content"] if isinstance(raw, dict) else str(raw)
        result = evaluate_dual(case, expectation, content)
        return {"trial_id": tid,
                "replay_classification": result.classification,
                "recorded_classification": rec["classification"],
                "matches_recorded":
                    result.classification == rec["classification"]}


#: backwards-compatible alias (Batch B was the first adapter)
BatchBDualPathSession = LegDualPathSession
