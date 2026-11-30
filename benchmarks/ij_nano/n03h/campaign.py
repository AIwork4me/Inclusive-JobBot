"""IJ-NANO-48H persistent campaign controller (order section 13).

Extends the N03 runner family — no second incompatible runner. The
controller owns: admission evidence, authorization (per block, recheck
per dispatch), balanced-block execution with model rotation, continuous
canaries + persistent circuit breaker, dispatch limits, crash-safe
exact resume, dual-path evaluation, sealing and analysis.

Classification discipline is inherited from the pinned EAE dualpath:
software/integrity buckets never enter model statistics; canary
controls are never benchmark trials.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import time

from benchmarks.ij_nano.n03.authorization import (
    RunRequest, validate_against)
from benchmarks.ij_nano.n03h import eae as eae_mod
from benchmarks.ij_nano.n03h.dispatch import (
    BLOCKED, DispatchBudgetExhausted, DispatchLedger, EVALUATED,
    FAILED, PLANNED, RESERVED, RESPONSE_RECEIVED, UNCERTAIN)
from benchmarks.ij_nano.n03h.transport import (
    ChatTransport, renderer_digest, runtime_identity_digest)
from benchmarks.ij_nano.n03h.wire import (
    CAPTURE_IMPLEMENT_ID, field_state, state_text)

ROOT = eae_mod.ROOT
RUNS = ROOT / "runs" / "n03h"
WEIGHTS = {
    "MiniCPM5-2B":
        "models/MiniCPM5-2B-GGUF/MiniCPM5-2B-Q8_0.gguf",
    "LFM3-1.7B":
        "models/ij_sdk/LFM3-1.7B-GGUF/LFM3-1.7B-Q8_0.gguf",
    "Qwen3.5-2B":
        "models/ij_sdk/Qwen3.5-2B-GGUF/Qwen3.5-2B-Q8_0.gguf",
}
MODEL_SLOTS = ["MiniCPM5-2B", "LFM3-1.7B", "Qwen3.5-2B"]

#: versioned trial-identity contract (R0-D03, order section 6):
#: scopes listed here consume released slot-level rosters whose slots
#: carry per-slot reasoning policies / repeat identities; their trial
#: identities bind the released slot number (v2). Historical scopes
#: keep the legacy case|model|protocol identity so sealed evidence,
#: artifacts and resume state are never re-keyed.
IDENTITY_V2_SCOPES = {"AUTH-1-R0"}
EXPERIMENT_IDENTITY_VERSION = "v2"

#: released per-slot transport cache (R-0 sequence revisits configs for
#: repeat slots; two resident servers fit 24 GB with large margin)
TRANSPORT_LRU = 2

#: adapter weight configurations (AUTH-2W): base weights + fixed F16
#: LoRA GGUF, isolated server process per configuration
LFM3_BASE = "models/ij_sdk/LFM3-1.7B-GGUF/LFM3-1.7B-Q8_0.gguf"
ADAPTER_CONFIGS = {
    "LFM3-1.7B+W1_pi": ("W1_pi", "pi"),
    "LFM3-1.7B+W2_opencode": ("W2_opencode", "opencode"),
    "LFM3-1.7B+W3_hermes": ("W3_hermes", "hermes"),
}


class PlanIntegrityError(RuntimeError):
    """Planned execution membership diverges from the released roster
    (R0-D01 acceptance: exact equality required)."""


class TransportMismatch(RuntimeError):
    """A transport's actual runtime identity does not match the slot's
    authorized configuration; dispatch fails closed (R0-D02)."""


def trial_identity_digest(
        experiment_version: str, experiment_id: str, roster_digest: str,
        slot, case_id: str, model: str, reasoning_policy: str,
        repeat_index: int, seed: int, capture_id: str, evaluator_id: str,
        generation_budget: int, protocol: str, weights_sha: str,
        runtime_sha: str, backend: str, renderer: str, sampling: dict,
        adapter_sha: str | None = None, schema_id: str | None = None,
        grammar_id: str | None = None) -> str:
    """R0-D03 canonical trial identity: stable serialization over every
    identity-bearing parameter; changing any one of them moves the
    digest (no incidental dict ordering, no human-readable labels)."""
    material = [
        experiment_version, experiment_id, roster_digest, slot, case_id,
        model, reasoning_policy, repeat_index, seed, capture_id,
        evaluator_id, generation_budget, protocol, weights_sha,
        runtime_sha, backend, renderer, sampling, adapter_sha,
        schema_id, grammar_id]
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False,
                      default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def resolve_model(model: str, weights_root: pathlib.Path) -> dict:
    """Resolve a roster model identity to base weights (+ optional
    fixed-adapter LoRA file) under the weights root."""
    if model in ADAPTER_CONFIGS:
        _, slug = ADAPTER_CONFIGS[model]
        return {"base": (weights_root / LFM3_BASE).resolve(),
                "lora": (ROOT / "models" / "adapters" /
                         f"LFM3-1.7B-harbor-{slug}-lora-F16.gguf")}
    return {"base": (weights_root / WEIGHTS[model]).resolve(),
            "lora": None}
BLOCK_CASES = 20          # balanced matched block (order section 13.3)
CONSECUTIVE_TRANSPORT_BREAK = 3

SOFTWARE_CLASSES = {"PARSER_SOFTWARE_ERROR", "EVALUATOR_SOFTWARE_ERROR",
                    "NOT_EVALUABLE", "DUPLICATE_TRIAL", "MISSING_EVIDENCE",
                    "TRANSPORT_FAILURE"}
MODEL_CLASSES = {"CORRECT", "INCORRECT", "INVALID_OUTPUT", "EMPTY_OUTPUT"}


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Campaign:
    def __init__(self, scope: str, workdir: pathlib.Path | None = None,
                 weights_root: pathlib.Path | None = None,
                 port_base: int = 8230,
                 reasoning_policy: str | None = None):
        self.scope = scope
        sc = eae_mod.SCOPES[scope]
        self.experiment_id = sc["experiment_id"]
        #: campaign-global policy is a FALLBACK for legacy single-policy
        #: rosters only; slot-direct rosters carry the released per-slot
        #: policy and the CLI value must not contradict it (R0-D02)
        self.reasoning_policy = reasoning_policy
        self.identity_version = ("v2" if scope in IDENTITY_V2_SCOPES
                                 else "legacy")
        self.workdir = workdir or (RUNS / self.experiment_id)
        self.weights_root = pathlib.Path(weights_root) if weights_root \
            else (ROOT.parent / "IJSDK")
        self.port_base = port_base
        self.workdir.mkdir(parents=True, exist_ok=True)
        (self.workdir / "server").mkdir(exist_ok=True)
        self._eae = None

        ev_root = (eae_mod._pin_paths(sc["pin_rev"])["pin"]
                   / "evidence" / "IJEVAL")
        roster_file = ev_root / sc["roster_name"]
        roster = json.loads(roster_file.read_text(encoding="utf-8"))
        self.roster_slots = roster["slots"]
        self.roster_digest = eae_mod.sha256_file(roster_file)
        self.dispatch_budget = len(self.roster_slots)
        # released dispatch limits: R-0 has max_trials only — NO retry
        # allowance (order section 8: "A retry is not free")
        self.retry_allowance = int((roster.get("dispatch_limits")
                                    or {}).get("max_retries_per_slot", 0))
        self._weight_sha_cache: dict[str, str] = {}
        self.dispatch_ledger: DispatchLedger | None = None
        self.state = self._load_state()
        # containment state is always live (restart-safe breaker), even
        # before any authorization exists. A workdir without a breaker
        # file is a CLEAN SLATE (order §15); an existing file is
        # reloaded (never silently discarded).
        _Breaker = eae_mod.import_pin_module(
            "eval_assurance.breaker",
            rev=sc["pin_rev"]).CircuitBreaker
        self.breaker = _Breaker(self.workdir / "cb.json")
        if (self.workdir / "cb.json").is_file():
            self.breaker.reload()

    @property
    def eae(self):
        """Lazy trusted-EAE bootstrap: admission/plan/status need no
        authorization; run/seal/verify trigger the fail-closed path."""
        if self._eae is None:
            self._eae = eae_mod.bootstrap(self.scope)
            if self.identity_version == "v2":
                # R0-D03: released-slot-aware dual-path identity
                from benchmarks.ij_nano.n03h.session_b import \
                    SlotAwareDualPathSession
                self.session = SlotAwareDualPathSession(self.workdir)
            else:
                from benchmarks.ij_nano.n03h.session_b import make_session
                self.session = make_session(self._eae["legs"],
                                            self.workdir)
            self.session.load()          # exact dual-path resume
            self.canary = self._eae["modules"]["canary"].CanaryScheduler(
                self._eae["witnesses"], breaker=self.breaker,
                expectations=self._eae["expectations"],
                cases_by_id=self._eae["cases_by_id"])
            legs = self._eae.get("canary_legs")
            if legs:
                self.canary.production_parser = legs["production_parser"]
                self.canary.production_evaluator =                     legs["production_evaluator"]
            if self._eae["legs"] == "multi":
                self._build_multi_canaries()
        return self._eae

    def _build_multi_canaries(self):
        """Adapter-atlas canaries: four per-batch schedulers through the
        REAL batch legs (the EAE adapter-scope qualification pattern).
        All four must stay healthy at every checkpoint."""
        import json as _json
        bt = self._eae
        canary_mod = bt["modules"]["canary"]
        rev = bt["pin_report"]["pin_rev"]
        ev_root = eae_mod._pin_paths(rev)["pin"] / "evidence" / "IJEVAL"
        witness_files = {
            "a": "EA03_N03/dualpath_witnesses.json",
            "b": "EA03_N03/dualpath_witnesses_batch_b.json",
            "c": "EA03_N03/dualpath_witnesses_batch_c.json",
            "d": "EA03_N03/dualpath_witnesses_batch_d.json",
        }
        scheds = {}
        for letter, rel in witness_files.items():
            witnesses = _json.loads(
                (ev_root / rel).read_text(encoding="utf-8"))["rows"]
            witnesses = [w for w in witnesses
                         if w["kind"] != "software-error"]
            sched = canary_mod.CanaryScheduler(
                witnesses, breaker=self.breaker,
                expectations=bt["expectations"],
                cases_by_id=bt["cases_by_id"])
            import importlib
            sfx = "" if letter == "a" else "_" + letter
            pmod = importlib.import_module(
                "eval_assurance.production.parser" + sfx)
            emod = importlib.import_module(
                "eval_assurance.production.evaluator" + sfx)
            evcls = getattr(emod, "ProductionEvaluator"
                            + (sfx[1].upper() if sfx else ""))
            sched.production_parser = pmod.parse_response
            sched.production_evaluator = evcls()
            scheds[letter] = sched

        class _MultiCanary:
            def __init__(self, scheds):
                self._scheds = scheds

            def _sweep(self, fn, *a, **kw):
                out = []
                for sched in self._scheds.values():
                    out.extend(fn(sched, *a, **kw) or [])
                return out

            def preflight(self):
                return self._sweep(lambda s: s.preflight())

            def run_canary_sweep(self):
                return self._sweep(lambda s: s.run_canary_sweep())

            def on_trial(self, tid):
                results = None
                for sched in self._scheds.values():
                    r = sched.on_trial(tid)
                    if r is not None:
                        results = (results or []) + r
                return results

            def after_resume(self):
                return self.run_canary_sweep()

            def before_seal(self):
                return self.run_canary_sweep()

            def before_publication(self):
                return self.run_canary_sweep()

        self.canary = _MultiCanary(scheds)

    # -- persistent controller state --------------------------------------
    def _state_path(self) -> pathlib.Path:
        return self.workdir / "campaign_state.json"

    def _load_state(self) -> dict:
        p = self._state_path()
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
        return {"scope": self.scope,
                "experiment_id": self.experiment_id,
                "identity_version": self.identity_version,
                "roster_digest": self.roster_digest,
                "capture_implement_id": CAPTURE_IMPLEMENT_ID,
                "physical_attempts": 0,
                "completed_trial_ids": [],
                "quarantine_transport": 0,
                "consecutive_transport_failures": 0,
                "blocks_done": 0,
                "created_utc": utc(),
                "paused": False}

    def _init_run_state(self, roster_digest: str | None = None) -> None:
        """Fresh campaign state + dispatch ledger for a run (kept out of
        __init__ so plan/status commands never create run state)."""
        if roster_digest is not None:
            self.state["roster_digest"] = roster_digest
        self.dispatch_ledger = DispatchLedger(
            self.workdir / "dispatch_ledger.json",
            limit=self.dispatch_budget)
        self.save()

    def _slot_states(self) -> dict:
        p = self.workdir / "slot_states.json"
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
        return {}

    def _set_slot_state(self, key: str, state: str,
                        detail: str | None = None) -> None:
        states = self._slot_states()
        prev = states.get(key, {}).get("state")
        states[key] = {"state": state, "updated_utc": utc(),
                       "previous": prev}
        if detail:
            states[key]["detail"] = str(detail)[:300]
        p = self.workdir / "slot_states.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(states, indent=1, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(p)

    def save(self) -> None:
        p = self._state_path()
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=1, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(p)
        session = getattr(self, "session", None)
        if session is not None:
            self.session.save()

    # -- roster -> balanced blocks (order 13.3 / R-0 order 4) -------------
    def _slot_direct(self) -> bool:
        """Slot-direct execution for released multi-policy rosters:
        every slot carries its own reasoning policy (and repeat
        identity via the released slot number). Detected from the
        released roster content itself — historical single-policy
        rosters never carry per-slot policies."""
        return any("reasoning_policy" in s for s in self.roster_slots)

    def _repeat_indices(self) -> dict[int, int]:
        """Deterministic repeat_index per released slot: nth occurrence
        of (case_id, model, reasoning_policy, protocol) in released
        roster order (primary = 1)."""
        seen: dict[tuple, int] = {}
        out = {}
        for s in self.roster_slots:
            k = (s["case_id"], s["model"], s.get("reasoning_policy"),
                 s.get("protocol"))
            seen[k] = seen.get(k, 0) + 1
            out[s["slot"]] = seen[k]
        return out

    def _planned_trial(self, s: dict) -> dict:
        """Full released slot identity + derived identity digest
        (R0-D01/R0-D03). Never drops a released field; never invents
        rows."""
        t = dict(s)
        t.setdefault("protocol", "chat")
        t["experiment_id"] = self.experiment_id
        t["roster_digest"] = self.roster_digest
        t["trial_key"] = self._trial_key(t)
        t["identity_digest"] = self._slot_identity_digest(s)
        return t

    def _slot_identity_digest(self, s: dict) -> str:
        reps = self._repeat_indices()
        return trial_identity_digest(
            experiment_version=self.identity_version,
            experiment_id=self.experiment_id,
            roster_digest=self.roster_digest,
            slot=s.get("slot"), case_id=s["case_id"], model=s["model"],
            reasoning_policy=s.get("reasoning_policy", "T0"),
            repeat_index=reps.get(s.get("slot"), 1), seed=42,
            capture_id=CAPTURE_IMPLEMENT_ID,
            evaluator_id=self._evaluator_identity(),
            generation_budget=1024, protocol=s.get("protocol", "chat"),
            weights_sha=self._weight_sha(s["model"]),
            runtime_sha=self._engine_identity()["exe_sha256"],
            backend="vulkan", renderer=renderer_digest(),
            sampling={"temperature": 0, "seed": 42},
            adapter_sha=self._lora_sha(s["model"]),
            schema_id=None, grammar_id=None)

    def _engine_identity(self) -> dict:
        if not hasattr(self, "_engine_identity_cache"):
            engine_dir = ROOT / "runtime" / "llama-cpp" / "vulkan"
            self._engine_identity_cache = {
                "exe_sha256": eae_mod.sha256_file(
                    engine_dir / "llama-server.exe")}
        return self._engine_identity_cache

    def _weight_sha(self, model: str) -> str:
        """SHA256 of the slot's base weights — hashed once per model,
        reused across its slots (also populated by admission())."""
        if model in self._weight_sha_cache:
            return self._weight_sha_cache[model]
        res = resolve_model(model, self.weights_root or
                            (ROOT.parent / "IJSDK"))
        digest = eae_mod.sha256_file(res["base"]) \
            if res["base"].is_file() else "WEIGHTS_ABSENT"
        self._weight_sha_cache[model] = digest
        return digest

    def _lora_sha(self, model: str) -> str | None:
        res = resolve_model(model, self.weights_root or
                            (ROOT.parent / "IJSDK"))
        if res["lora"] is None:
            return None
        return eae_mod.sha256_file(res["lora"]) \
            if res["lora"].is_file() else "ADAPTER_ABSENT"

    def _evaluator_identity(self) -> str:
        """Evaluator identity for the identity contract: the scope's
        pinned dual-path legs."""
        sc = eae_mod.SCOPES[self.scope]
        sfx = {"a": "", "b": "_b", "c": "_c", "d": "_d"}[sc["legs"]]
        ev = eae_mod._pin_paths(sc["pin_rev"])["src"] / "production" / \
            f"evaluator{sfx}.py"
        if ev.is_file():
            return f"evaluator{sfx}@{eae_mod.sha256_file(ev)[:16]}"
        return f"evaluator{sfx}@unavailable"

    def execution_plan(self) -> list[dict]:
        """Slot-direct for released multi-policy rosters (R0-D01): the
        released slots themselves are the execution rows, grouped into
        balanced blocks WITHOUT reconstruction — grouping may reorder,
        never remove, duplicate or introduce logical slots. Legacy
        single-policy rosters keep the balanced case-block rotation."""
        if self._slot_direct():
            trials = [self._planned_trial(s) for s in self.roster_slots]
            blocks = []
            for i in range(0, len(trials), BLOCK_CASES):
                blocks.append({"block": len(blocks),
                               "trials": trials[i:i + BLOCK_CASES]})
            self.plan_integrity_report(blocks)
            return blocks
        case_order: list[str] = []
        model_order: list[str] = []
        for s in self.roster_slots:
            if s["case_id"] not in case_order:
                case_order.append(s["case_id"])
            if s["model"] not in model_order:
                model_order.append(s["model"])
        blocks = []
        for i in range(0, len(case_order), BLOCK_CASES):
            chunk = case_order[i:i + BLOCK_CASES]
            blocks.append(
                {"block": len(blocks),
                 "trials": [{"case_id": c, "model": m, "protocol": "chat"}
                            for c in chunk for m in model_order]})
        return blocks

    def plan_integrity_report(self, plan: list[dict]) -> dict:
        """R0-D01 acceptance: exact equality between authorized roster
        membership and planned execution rows (slot ids, per-model and
        per-policy counts)."""
        released = {}
        for s in self.roster_slots:
            key = s.get("slot", f"{s['case_id']}|{s['model']}")
            released[key] = s
        planned = {}
        for b in plan:
            for t in b["trials"]:
                key = t.get("slot", f"{t['case_id']}|{t['model']}")
                if key in planned:
                    raise PlanIntegrityError(
                        f"duplicate planned row for slot {key!r}")
                planned[key] = t
        missing = sorted(set(released) - set(planned))
        extra = sorted(set(planned) - set(released))
        if missing or extra:
            raise PlanIntegrityError(
                f"plan/roster membership divergence: missing={missing[:5]} "
                f"extra={extra[:5]} (released {len(released)} vs planned "
                f"{len(planned)}; R-0 requires exact equality)")
        by_model: dict = {}
        for key, s in released.items():
            m = s["model"]
            p = s.get("reasoning_policy", "T0")
            by_model.setdefault(m, {})
            by_model[m][p] = by_model[m].get(p, 0) + 1
        return {"released_slots": len(released),
                "planned_rows": len(planned),
                "per_model_policy_counts": by_model,
                "equality": "EXACT"}

    # -- admission ----------------------------------------------------------
    @staticmethod
    def _gpu_identity_robust() -> dict:
        """gpu_identity with locale-tolerant decoding (the N02R helper's
        text=True reader can crash on non-UTF8 console output)."""
        import subprocess
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-CimInstance Win32_VideoController | Where-Object "
                 "{$_.Name -like '*AMD Radeon*'} | Select-Object -First 1 "
                 "| ConvertTo-Json"],
                capture_output=True, timeout=30)
            j = json.loads(r.stdout.decode("utf-8", "replace"))
            return {"name": j.get("Name"), "driver": j.get("DriverVersion"),
                    "pnp_device_id": j.get("PNPDeviceID")}
        except Exception as e:                    # noqa: BLE001
            return {"error": f"UNAVAILABLE: {str(e)[:120]}"}

    def admission(self) -> dict:
        gpu = self._gpu_identity_robust()
        engine_dir = ROOT / "runtime" / "llama-cpp" / "vulkan"
        engine = {
            "exe_sha256": eae_mod.sha256_file(
                engine_dir / "llama-server.exe"),
            "ggml_vulkan_dll_sha256": eae_mod.sha256_file(
                engine_dir / "ggml-vulkan.dll"),
        }
        weights = {}
        for model in self._model_order():
            res = resolve_model(model, self.weights_root)
            entry = {
                "base_path": res["base"].relative_to(
                    self.weights_root).as_posix()
                if str(res["base"]).startswith(str(self.weights_root))
                else str(res["base"].relative_to(ROOT)).replace("\\", "/"),
                "base_size": res["base"].stat().st_size
                if res["base"].is_file() else None,
                "base_sha256": eae_mod.sha256_file(res["base"])
                if res["base"].is_file() else None}
            if res["lora"] is not None:
                entry["lora_path"] = str(
                    res["lora"].relative_to(ROOT)).replace("\\", "/")
                entry["lora_size"] = res["lora"].stat().st_size                     if res["lora"].is_file() else None
                entry["lora_sha256"] = eae_mod.sha256_file(res["lora"])                     if res["lora"].is_file() else None
            weights[model] = entry
            if entry["base_sha256"]:
                # reused by slot identity digests (hash once per model)
                self._weight_sha_cache[model] = entry["base_sha256"]
        sc = eae_mod.SCOPES[self.scope]
        adm = {
            "schema": "ijnano.n03h.admission.v1",
            "experiment_id": self.experiment_id,
            "gpu": gpu,
            "engine": engine,
            "weights": weights,
            "chat_renderer_sha256": renderer_digest(),
            # R0-D07: verify THE SCOPE'S pin, not the module default —
            # admission must reconcile identities against the released
            # R-0 scope (pin 1bff10d), not an unrelated pin revision
            "eae_pin": eae_mod.verify_pin(sc["pin_rev"]),
            "roster_digest": self.roster_digest,
            "verified_utc": utc(),
        }
        (self.workdir / "admission.json").write_text(
            json.dumps(adm, indent=1, ensure_ascii=False), encoding="utf-8")
        return adm

    # -- physical admission probe (order section 3.1; NO trials) ----------
    def admission_probe(self) -> dict:
        """Start each model server briefly under the GPU lease, capture
        health/netstat ownership/offload/template fingerprint/metrics
        availability, then stop. This is runtime admission evidence —
        no benchmark trial is dispatched and no model output is
        recorded as evidence."""
        probe = {"schema": "ijnano.n03h.admission_probe.v1",
                 "experiment_id": self.experiment_id,
                 "probed_utc": utc(), "models": {}}
        for model in self._model_order():
            res = resolve_model(model, self.weights_root)
            if not res["base"].is_file():
                probe["models"][model] = {"status": "WEIGHTS_MISSING"}
                continue
            port = self.port_base + self._model_order().index(model)
            tr = ChatTransport(model, res["base"], port,
                               self.workdir / "server" / model,
                               lora_file=res["lora"])
            try:
                info = tr.start()
                probe["models"][model] = {
                    "status": "OK",
                    "health": info["health"],
                    "offload": info.get("offload"),
                    "template_fingerprint": info["template_fingerprint"],
                }
            except Exception as e:                  # noqa: BLE001
                probe["models"][model] = {"status": "FAILED",
                                          "error": str(e)[:400]}
                try:
                    tr.stop()
                except Exception:                   # noqa: BLE001
                    pass
                continue
            try:
                import urllib.request
                with urllib.request.urlopen(tr.base + "/metrics",
                                            timeout=10) as r:
                    probe["models"][model]["metrics_endpoint"] = \
                        "OK" if r.status == 200 else f"HTTP {r.status}"
            except Exception as e:                  # noqa: BLE001
                probe["models"][model]["metrics_endpoint"] = \
                    f"NOT_CAPTURED ({str(e)[:80]})"
            tr.stop()
        (self.workdir / "admission_probe.json").write_text(
            json.dumps(probe, indent=1, ensure_ascii=False),
            encoding="utf-8")
        return probe

    # -- authorization ------------------------------------------------------
    def request(self) -> RunRequest:
        ident = self.eae["identity"]
        return RunRequest(
            experiment_id=ident["experiment_id"],
            dataset_digest=ident["dataset_digest"],
            roster_digest=ident["roster_digest"],
            primitives=frozenset(ident["primitives"]),
            protocols=frozenset(ident["protocols"]),
            models=frozenset(ident["models"]),
            eae_revision=ident["eae_revision"],
            auth_level=ident["auth_level"])

    def authorize_block(self) -> dict:
        auth = self.eae["gate"].authorize_physical(self.request())
        validate_against(auth, self.request())
        binding = getattr(auth, "experiment_id", None) or \
            (getattr(auth, "payload", {}) or {}).get("experiment_binding")
        return {"authorization_checksum": auth.checksum,
                "auth_level": auth.auth_level,
                "experiment_binding": binding,
                "granted_utc": utc()}

    # -- resume integrity (order section 9 / R0-D06) ----------------------
    def resume_integrity_check(self) -> dict:
        """Fail-closed resume verification: roster digest, experiment
        identity, capture identity, dispatch-ledger reconciliation,
        dual-path artifact hashes and remaining-budget consistency.
        Refuses to continue on any divergence."""
        st = self.state
        problems: list[str] = []
        notes: list[str] = []
        if st.get("roster_digest") not in (None, self.roster_digest):
            problems.append(
                f"roster digest drifted: state {st.get('roster_digest')[:12]}…"
                f" != release {self.roster_digest[:12]}…")
        if st.get("experiment_id") not in (None, self.experiment_id):
            problems.append("experiment id changed in workdir")
        if st.get("identity_version") not in (None, self.identity_version):
            problems.append("identity version changed in workdir")
        if st.get("capture_implement_id") not in (
                None, CAPTURE_IMPLEMENT_ID):
            problems.append(
                "capture implementation changed: historical artifacts "
                "are not reusable under the new capture identity")
        if self.dispatch_ledger is not None:
            recon = self.dispatch_ledger.resume_reconcile()
            notes: list[str] = []
            if recon["uncertain"]:
                # reconciliation, not refusal: the uncertain slots keep
                # their disposition; remaining work continues (order §9)
                notes.append(
                    f"{recon['uncertain']} dispatched intent(s) without "
                    "recorded response reconciled UNCERTAIN; their slots "
                    "keep that disposition (no silent redispatch)")
            # the ledger is the authoritative per-attempt record (it is
            # persisted at every state change; the state counter is
            # only persisted at block boundaries) — reconcile the
            # counter to it, never silently the other way
            voided = sum(1 for r in self.dispatch_ledger.intents()
                         if r["state"] == "VOID")
            expected = (self.dispatch_ledger.physical_attempts()
                        - voided)
            if st.get("physical_attempts") != expected:
                st["physical_attempts"] = expected
                st["physical_attempts_reconciled_utc"] = utc()
            # contamination guard: an UNCERTAIN slot must never be
            # credited as completed
            for r in self.dispatch_ledger.intents():
                if r["state"] == UNCERTAIN and \
                        r["slot_key"] in st.get("completed_trial_ids",
                                                []):
                    problems.append(
                        f"uncertain dispatch credited as completed: "
                        f"{r['slot_key']} (contamination refused)")
        session = getattr(self, "session", None)
        if session is not None:
            problems.extend(self.session.verify())
        if problems:
            raise RuntimeError("resume integrity check FAILED: " +
                               "; ".join(problems))
        return {"roster_digest": self.roster_digest,
                "experiment_id": self.experiment_id,
                "reconciliation_notes": notes,
                "resumed_utc": utc(), "checked": True}

    # -- core loop ------------------------------------------------------------
    def run(self, max_blocks: int | None = None) -> dict:
        self.eae                      # fail-closed bootstrap FIRST
        if self.dispatch_ledger is None:
            self._init_run_state()
        self.resume_integrity_check()
        plan = self.execution_plan()
        # preflight canaries (fail-closed)
        results = self.canary.preflight()
        self._require_healthy(results, "preflight")
        blocks_run = 0
        transports: dict[str, ChatTransport] = {}
        try:
            for block in plan:
                if self.state.get("paused"):
                    break
                if max_blocks is not None and blocks_run >= max_blocks:
                    break
                if all(self._trial_key(t) in
                       self.state["completed_trial_ids"]
                       for t in block["trials"]):
                    self.state["blocks_done"] = max(
                        self.state["blocks_done"], block["block"] + 1)
                    continue                  # exact resume
                self._run_block(block, transports)
                blocks_run += 1
                self.state["blocks_done"] = max(
                    self.state["blocks_done"], block["block"] + 1)
                self._sample_server_health(transports)
                self.save()
        finally:
            for tr in transports.values():
                tr.stop()
        return self.analyze()

    def _model_order(self) -> list[str]:
        order: list[str] = []
        for s in self.roster_slots:
            if s["model"] not in order:
                order.append(s["model"])
        return order

    def _trial_key(self, t: dict) -> str:
        """Collision-resistant slot identity (R0-D03): the released
        slot number joins case|model|protocol under the v2 identity
        contract, so policies and repeats never collide. Historical
        (legacy) scopes keep the original 3-component key."""
        if getattr(self, "identity_version", "legacy") == "v2":
            slot = t.get("slot")
            if slot is not None:
                return (f"{t['case_id']}|{t['model']}|{t['protocol']}"
                        f"|slot{slot}")
        return f"{t['case_id']}|{t['model']}|{t['protocol']}"

    # -- transport binding (order section 5 / R0-D02) ----------------------
    def _slot_transport_identity(self, s: dict) -> str:
        return runtime_identity_digest(
            model=s["model"],
            weights_sha=self._weight_sha(s["model"]),
            reasoning_policy=s.get("reasoning_policy", "T0"),
            lora_sha=self._lora_sha(s["model"]),
            engine_exe_sha=self._engine_identity()["exe_sha256"],
            backend="vulkan",
            reasoning_budget=int(s["reasoning_policy"][3:])
            if s.get("reasoning_policy", "T0").startswith("T2-") else None,
            generation_budget=1024)

    def _bind_transport(self, slot: dict, transport) -> None:
        """Fail-closed pre-dispatch binding: the transport's ACTUAL
        recorded identity must equal the slot's authorized runtime
        identity. Never dispatch on a mismatched server (order section
        5 acceptance: negative controls refuse before physical
        dispatch)."""
        want = self._slot_transport_identity(slot)
        got = transport.identity_digest()
        if want != got:
            raise TransportMismatch(
                f"slot {slot.get('slot')} "
                f"({slot['case_id']}|{slot['model']}|"
                f"{slot.get('reasoning_policy')}) requires runtime "
                f"identity {want[:16]}… but transport carries "
                f"{got[:16]}… (policy={transport.reasoning_policy}, "
                f"model={getattr(transport, 'alias', '?')}); "
                "dispatch refused")

    def _ensure_transport(self, slot: dict,
                          transports: dict) -> ChatTransport:
        """Transport registry keyed by full runtime identity (not model
        identity): a T0 server is never reused for T1 (R0-D02)."""
        want = self._slot_transport_identity(slot)
        tr = transports.get(want)
        if tr is not None:
            self._bind_transport(slot, tr)
            return tr
        # LRU eviction: never keep more servers than the GPU admits
        while len(transports) >= TRANSPORT_LRU:
            oldest_key = next(iter(transports))
            transports.pop(oldest_key).stop()
        tr = self._start_transport_for_slot(slot)
        self._bind_transport(slot, tr)
        transports[want] = tr
        return tr

    def _start_transport_for_slot(self, slot: dict) -> ChatTransport:
        """Start a server bound to THIS slot's released policy (order
        section 5: server-level reasoning controls require a compatible
        server process)."""
        res = resolve_model(slot["model"], self.weights_root)
        policy = slot.get("reasoning_policy", "T0")
        if self.reasoning_policy is not None and \
                self.reasoning_policy != policy:
            raise TransportMismatch(
                f"roster slot policy {policy!r} contradicts the "
                f"campaign fallback policy "
                f"{self.reasoning_policy!r} (per-slot binding wins; "
                "check the --reasoning-policy flag)")
        port = self.port_base + len(getattr(self, "_ports_used", []))
        self._ports_used = getattr(self, "_ports_used", []) + [port]
        tr = ChatTransport(slot["model"], res["base"], port,
                           self.workdir / "server" /
                           f"{slot['model']}-{policy}",
                           lora_file=res["lora"],
                           reasoning_policy=policy)
        tr.weights_sha = self._weight_sha(slot["model"])
        tr.lora_sha = self._lora_sha(slot["model"])
        tr.engine_exe_sha = self._engine_identity()["exe_sha256"]
        info = tr.start()
        sdir = self.workdir / "server" / f"{slot['model']}-{policy}"
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "session.json").write_text(
            json.dumps({"started_utc": utc(), "slot": slot.get("slot"),
                        "reasoning_policy": policy,
                        "launch_flags": tr.launch_flags(), **info},
                       indent=1, ensure_ascii=False), encoding="utf-8")
        offload = (info.get("offload") or "")
        if "/24GB" not in str(info) and "offloaded" not in offload:
            raise RuntimeError(f"no GPU offload evidence for "
                               f"{slot['model']}: {offload!r}")
        return tr

    def _run_block(self, block: dict,
                   transports: dict[str, ChatTransport]) -> None:
        block_auth = self.authorize_block()
        results_path = self.workdir / "results.jsonl"
        self._current_block = block["block"]
        for t in block["trials"]:
            self._execute_slot(t, transports, results_path, block_auth)

    def _execute_slot(self, slot: dict,
                      transports: dict[str, ChatTransport] | None = None,
                      results_path: pathlib.Path | None = None,
                      block_auth: dict | None = None,
                      outcome_only: bool = False) -> dict:
        """Authorized, ledgered, single-dispatch-path slot execution
        (order section 8): authorization + revocation recheck, roster
        membership, identity binding, atomic budget reservation,
        persisted dispatch intent, ONE physical request (retry only
        within an explicit released allowance), honest disposition."""
        tid = self._trial_key(slot)
        if tid in self.state["completed_trial_ids"]:
            return {"disposition": "COMPLETED", "trial_id": tid}
        if transports is None:
            transports = {}
        if results_path is None:
            results_path = self.workdir / "results.jsonl"
        # Offline crash recovery (order sections 9 / 60): a slot whose
        # dispatch was RESPONSE_RECEIVED but whose completion was
        # persisted nowhere is completed FROM THE PRESERVED WIRE
        # ARTIFACT — zero new physical dispatches, never a duplicate
        # allowance, never a silent re-run. If no artifact exists, the
        # normal (authorized) dispatch path proceeds.
        if self.dispatch_ledger is not None and \
                self.dispatch_ledger.slot_disposition(tid) == \
                RESPONSE_RECEIVED:
            recovered = self._recover_from_wire_artifact(
                slot, tid, results_path)
            if recovered is not None:
                return {"disposition": "EVALUATED_RECOVERED",
                        "trial_id": tid}
        self.breaker.may_dispatch(tid)
        # 1-4: authorization, membership, identity, revocation — recheck
        # before EVERY physical dispatch
        auth = self.eae["gate"].authorize_physical(self.request())
        validate_against(auth, self.request())
        self.eae["provider"].recheck(auth)
        self._set_slot_state(tid, "AUTHORIZED")
        # 5: remaining budget + atomic reservation + persisted intent
        intent = self.dispatch_ledger.reserve(tid, purpose="benchmark")
        self.state["physical_attempts"] += 1
        self._set_slot_state(tid, RESERVED)
        # 6: transport binding BEFORE send
        try:
            transport = self._ensure_transport(slot, transports)
        except Exception as e:                 # noqa: BLE001
            self.dispatch_ledger.record(intent, "FAILED",
                                        detail=f"transport binding: {e}")
            self._set_slot_state(tid, BLOCKED, detail=str(e)[:200])
            self._append_result(results_path, self._slot_row(
                slot, tid, "TRANSPORT_FAILURE", {}, block_auth,
                intent=intent, disposition="BLOCKED"))
            self.breaker.complete_dispatch(tid)
            return {"disposition": "BLOCKED", "trial_id": tid,
                    "intent": intent}
        case = self.eae["cases_by_id"][slot["case_id"]]
        expectation = self.eae["expectations"].get(slot["case_id"])
        # 7-8: persist DISPATCHED marker, then send ONE request
        self.dispatch_ledger.begin_send(intent)
        self._set_slot_state(tid, "DISPATCHED")
        try:
            content, telemetry = transport.submit(case)
        except Exception as e:                 # noqa: BLE001
            # The request may have reached the server (timeout after
            # send): UNCERTAIN, never "not executed"; its allowance
            # stays consumed and the slot keeps this disposition (R-0
            # provides NO retry allowance — recovery needs separate
            # authorization)
            self.dispatch_ledger.record(intent, "UNCERTAIN",
                                        detail=str(e))
            self.state["quarantine_transport"] += 1
            self.state["consecutive_transport_failures"] += 1
            self.session.quarantine.append(
                {"trial_id": tid, "reason": UNCERTAIN})
            self._append_result(results_path, self._slot_row(
                slot, tid, "TRANSPORT_FAILURE", {"transport_error":
                                                 str(e)[:300]},
                block_auth, intent=intent, disposition=UNCERTAIN))
            self.breaker.complete_dispatch(tid)
            self._set_slot_state(tid, UNCERTAIN)
            if self.state["consecutive_transport_failures"] >= \
                    CONSECUTIVE_TRANSPORT_BREAK:
                self.breaker.open(
                    reason="consecutive transport failures",
                    affected_scope=self.experiment_id)
                raise RuntimeError(
                    "circuit breaker opened: transport failures")
            disposition = UNCERTAIN if outcome_only else None
            return {"disposition": UNCERTAIN, "trial_id": tid,
                    "intent": intent}
        self.state["consecutive_transport_failures"] = 0
        self.dispatch_ledger.record(intent, RESPONSE_RECEIVED)
        self._set_slot_state(tid, RESPONSE_RECEIVED)
        self.breaker.register_dispatch(tid)
        # wire artifact: raw request + raw response, lossless, then the
        # row copy is stripped (order section 7 acceptance)
        wire_note = self._persist_wire(tid, slot, telemetry)
        reasoning_note = self._persist_reasoning(
            tid, slot["model"], slot.get("protocol", "chat"),
            slot["case_id"], telemetry)
        if getattr(self, "session", None) is None:
            self.state["completed_trial_ids"].append(tid)
            self._set_slot_state(tid, EVALUATED)
            if outcome_only:
                return {"disposition": RESPONSE_RECEIVED,
                        "trial_id": tid, "intent": intent}
        result = self.session.run_trial(
            case, expectation, content, model=slot["model"],
            protocol=slot.get("protocol", "chat"),
            slot=slot.get("slot")
            if self.identity_version == "v2" else None)
        self.breaker.complete_dispatch(tid)
        self.state["completed_trial_ids"].append(tid)
        self._set_slot_state(tid, EVALUATED)
        self._append_result(results_path, self._slot_row(
            slot, tid, result.classification, telemetry, block_auth,
            intent=intent, disposition=EVALUATED,
            production=result.production_verdict,
            reference=result.reference_verdict,
            typed_match=result.typed_match,
            extra={**wire_note, **reasoning_note}))
        canaries = self.canary.on_trial(tid)
        if canaries is not None:
            self._require_healthy(canaries, f"post-{tid}")
        return {"disposition": EVALUATED, "trial_id": tid,
                "intent": intent,
                "classification": result.classification}

    def _recover_from_wire_artifact(self, slot: dict, tid: str,
                                    results_path: pathlib.Path) -> dict | None:
        """Complete a RESPONSE_RECEIVED slot from its preserved wire
        artifact (order section 60: offline evidence recovery — the
        raw response exists; re-running physical inference would be
        unnecessary and would duplicate a consumed allowance)."""
        wdir = self.workdir / "artifacts_wire"
        if not wdir.is_dir():
            return None
        candidates = sorted(wdir.glob("*.json"))
        content = None
        wire_digest = None
        intent = None
        for w in candidates:
            try:
                blob = json.loads(w.read_text(encoding="utf-8"))
            except Exception:            # noqa: BLE001
                continue
            if blob.get("trial_id") != tid:
                continue
            raw_response = blob.get("raw_response") or {}
            choices = raw_response.get("choices") or [{}]
            message = choices[0].get("message") or {}
            state = field_state(message, "content")
            content = state_text(state, message, "content")
            if content is None:
                content = ""
            wire_digest = hashlib.sha256(
                w.read_bytes()).hexdigest()
            break
        if wire_digest is None:
            return None                  # no preserved artifact
        for r in self.dispatch_ledger.intents():
            if r["slot_key"] == tid and r["state"] == RESPONSE_RECEIVED:
                intent = r["intent_id"]
                break
        case = self.eae["cases_by_id"][slot["case_id"]]
        expectation = self.eae["expectations"].get(slot["case_id"])
        result = self.session.run_trial(
            case, expectation, content, model=slot["model"],
            protocol=slot.get("protocol", "chat"),
            slot=slot.get("slot") if self.identity_version == "v2"
            else None)
        self.breaker.complete_dispatch(tid)
        self.state["completed_trial_ids"].append(tid)
        self._set_slot_state(tid, EVALUATED)
        self._append_result(results_path, {
            "trial_id": tid, "slot": slot.get("slot"),
            "model": slot["model"], "case_id": slot["case_id"],
            "protocol": slot.get("protocol", "chat"),
            "reasoning_policy": slot.get("reasoning_policy", "T0"),
            "probe_purpose": slot.get("probe_purpose"),
            "identity_digest": slot.get("identity_digest"),
            "classification": result.classification,
            "disposition": "EVALUATED_RECOVERED",
            "recovered_from_wire_artifact": True,
            "wire_artifact_sha256": wire_digest,
            "dispatch_intent": intent,
            "telemetry": {},
            "physical_attempts": self.state["physical_attempts"],
            "authorization": None,
            "block": getattr(self, "_current_block", None),
            "production": result.production_verdict,
            "reference": result.reference_verdict,
            "typed_match": result.typed_match})
        canaries = self.canary.on_trial(tid)
        if canaries is not None:
            self._require_healthy(canaries, f"post-recovery-{tid}")
        return {"classification": result.classification}

    def _slot_row(self, slot: dict, tid: str, classification: str,
                  telemetry: dict, block_auth: dict | None,
                  intent: str | None = None, disposition: str = "",
                  production=None, reference=None, typed_match=None,
                  extra: dict | None = None) -> dict:
        """Complete per-slot result row: released identity + evaluated
        outcome + dispatch ledger reference + authorization reference."""
        row = {
            "trial_id": tid, "slot": slot.get("slot"),
            "model": slot["model"], "case_id": slot["case_id"],
            "protocol": slot.get("protocol", "chat"),
            "reasoning_policy": slot.get("reasoning_policy", "T0"),
            "probe_purpose": slot.get("probe_purpose"),
            "identity_digest": slot.get("identity_digest"),
            "classification": classification,
            "disposition": disposition,
            "dispatch_intent": intent,
            "telemetry": telemetry,
            "block": getattr(self, "_current_block", None),
            "authorization": (block_auth or {}).get(
                "authorization_checksum"),
            "physical_attempts": self.state["physical_attempts"],
        }
        if production is not None:
            row["production"] = production
            row["reference"] = reference
            row["typed_match"] = typed_match
        if extra:
            row.update(extra)
        return row

    def _persist_wire(self, tid: str, slot: dict,
                      telemetry: dict) -> dict:
        """R0-D04: move the raw wire evidence (complete request +
        complete response) out of the row into a content-addressed
        artifact; the row keeps the digest and the field states."""
        raw_request = telemetry.pop("raw_request", None)
        raw_response = telemetry.pop("raw_response", None)
        if raw_request is None and raw_response is None:
            return {}
        blob = json.dumps({
            "trial_id": tid, "slot": slot.get("slot"),
            "case_id": slot["case_id"], "model": slot["model"],
            "reasoning_policy": slot.get("reasoning_policy", "T0"),
            "raw_request": raw_request, "raw_response": raw_response,
        }, ensure_ascii=False, sort_keys=True).encode("utf-8")
        digest = hashlib.sha256(blob).hexdigest()
        wdir = self.workdir / "artifacts_wire"
        wdir.mkdir(exist_ok=True)
        (wdir / f"{digest[:24]}.json").write_text(
            blob.decode("utf-8"), encoding="utf-8")
        return {"wire_artifact_sha256": digest}

    def _sample_server_health(self, transports: dict) -> None:
        """Best-effort server-health telemetry between blocks (order
        §12.3/§16): llama-server /metrics when the endpoint answers;
        unavailable telemetry is recorded NOT_CAPTURED, never zero."""
        row = {"sampled_utc": utc(), "servers": {}}
        for model, tr in transports.items():
            if not tr.started:
                continue
            try:
                import urllib.request
                with urllib.request.urlopen(tr.base + "/metrics",
                                            timeout=10) as r:
                    text = r.read().decode("utf-8", "replace")
                keep = {}
                for line in text.splitlines():
                    if line.startswith(("#", "llamacpp:prompt")):
                        continue
                    if line.startswith("llamacpp:"):
                        keep[line.split("{")[0]] = line.rsplit(" ", 1)[-1]
                row["servers"][model] = keep
            except Exception as e:               # noqa: BLE001
                row["servers"][model] = {"metrics": "NOT_CAPTURED",
                                         "error": str(e)[:120]}
        if row["servers"]:
            with open(self.workdir / "server_health.jsonl", "a",
                      encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _require_healthy(self, results, where: str) -> None:
        failed = [r for r in results if not r.passed]
        if failed:
            self.breaker.open(
                reason=f"canary failure at {where}",
                affected_scope=self.experiment_id)
            raise RuntimeError(
                f"canary failure at {where}: "
                f"{[(f.family, f.positive_checks, f.negative_checks) for f in failed]}")

    def _persist_reasoning(self, tid: str, model: str, protocol: str,
                           case_id: str, telemetry: dict) -> dict:
        """14A capture extension: move the raw reasoning channel out of
        telemetry into a content-addressed reasoning artifact; return
        the annotation fields for the result row. Reasoning is
        supplementary evidence — the production leg never sees it."""
        raw = telemetry.pop("reasoning_content", None)
        if not raw:
            return {}
        blob = json.dumps({"case_id": case_id, "model": model,
                           "protocol": protocol,
                           "reasoning_content": raw},
                          ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(blob).hexdigest()
        rdir = self.workdir / "artifacts_reasoning"
        rdir.mkdir(exist_ok=True)
        (rdir / f"{digest[:24]}.json").write_text(
            blob.decode("utf-8"), encoding="utf-8")
        return {"reasoning_artifact_sha256": digest}

    def _append_result(self, path: pathlib.Path, row: dict) -> None:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # -- analysis / sealing ---------------------------------------------------
    def analyze(self) -> dict:
        counts: dict[str, int] = {}
        by_model: dict[str, dict[str, int]] = {}
        by_primitive: dict[str, dict[str, int]] = {}
        rows = []
        p = self.workdir / "results.jsonl"
        if p.is_file():
            rows = [json.loads(l) for l in
                    p.read_text(encoding="utf-8").splitlines() if l.strip()]
        for r in rows:
            c = r["classification"]
            counts[c] = counts.get(c, 0) + 1
            by_model.setdefault(r["model"], {})
            by_model[r["model"]][c] = by_model[r["model"]].get(c, 0) + 1
            prim = r.get("primitive") or "?"
            by_primitive.setdefault(prim, {})
            by_primitive[prim][c] = by_primitive[prim].get(c, 0) + 1
        model_eval = sum(counts.get(c, 0) for c in MODEL_CLASSES)
        software = sum(counts.get(c, 0) for c in SOFTWARE_CLASSES)
        planned = len(self.roster_slots)
        session = getattr(self, "session", None)
        states = self._slot_states()
        state_counts: dict[str, int] = {}
        for st in states.values():
            state_counts[st["state"]] = \
                state_counts.get(st["state"], 0) + 1
        ledger = self.dispatch_ledger
        return {
            "experiment_id": self.experiment_id,
            "scope": self.scope,
            "identity_version": self.identity_version,
            "roster_digest": self.roster_digest,
            "planned_slots": planned,
            "physical_attempts": self.state["physical_attempts"],
            "ledger_attempts": ledger.physical_attempts()
            if ledger else None,
            "ledger_uncertain": sum(
                1 for r in ledger.intents()
                if r["state"] == UNCERTAIN) if ledger else None,
            "dispatch_budget": self.dispatch_budget,
            "retry_allowance": self.retry_allowance,
            "recorded_trials": len(rows),
            "slot_states": state_counts,
            "counts": counts,
            "by_model": by_model,
            "by_primitive": by_primitive,
            "model_evaluable_outcomes": model_eval,
            "software_or_unresolvable": software,
            "quarantined": len(self.session.quarantine) if session
            else self.state.get("quarantine_transport", 0),
            "canary_controls": len(session.canary_controls) if session
            else None,
            "breaker_open": bool(self.breaker.is_open),
            "analyzed_utc": utc(),
        }

    def seal(self) -> dict:
        if bool(self.breaker.is_open):
            return {"sealed": False,
                    "reason": "breaker open; evidence preserved unsealed"}
        canaries = self.canary.before_seal()
        self._require_healthy(canaries, "before_seal")
        problems = self.verify()
        # R-0 disposition accounting: every released slot must carry an
        # explicit disposition at seal time — no silent NOT_RUN
        # (order section 56 / nominal accounting rules)
        states = self._slot_states()
        unresolved = [k for k, st in states.items()
                      if st["state"] in (PLANNED, RESERVED)]
        if unresolved:
            problems.append(
                f"{len(unresolved)} slot(s) unresolved at seal time: "
                f"{unresolved[:5]}")
        digest = eae_mod.sha256_file(self.workdir / "results.jsonl") \
            if (self.workdir / "results.jsonl").is_file() else ""
        seal = {
            "schema": "ijnano.n03h.seal.v1",
            "experiment_id": self.experiment_id,
            "roster_digest": self.roster_digest,
            "capture_implement_id": CAPTURE_IMPLEMENT_ID,
            "results_sha256": digest,
            "trials": len(self.state["completed_trial_ids"]),
            "physical_attempts": self.state["physical_attempts"],
            "slot_dispositions": {k: st["state"]
                                  for k, st in states.items()},
            "integrity_problems": problems,
            "sealed_utc": utc(),
        }
        (self.workdir / "seal.json").write_text(
            json.dumps(seal, indent=1, ensure_ascii=False),
            encoding="utf-8")
        return seal

    def verify(self) -> list[str]:
        """Independent offline replay of every recorded trial through the
        preserved dual-path artifacts (no transport), plus the dual-path
        artifact re-hash (tamper/absence detection)."""
        self.eae                      # fail-closed bootstrap first
        problems = self.session.verify()
        p = self.workdir / "results.jsonl"
        if not p.is_file():
            return problems
        rows = [json.loads(l) for l in
                p.read_text(encoding="utf-8").splitlines() if l.strip()]
        for r in rows:
            if r["classification"] == "TRANSPORT_FAILURE":
                continue
            tid = r["trial_id"]
            if tid not in self.session.trials:
                problems.append(f"{tid}: not in dual-path store")
                continue
            case = self.eae["cases_by_id"].get(r["case_id"])
            expectation = self.eae["expectations"].get(r["case_id"])
            protocol = r.get("protocol") or r["trial_id"].rsplit("|", 1)[1]
            slot = r.get("slot") if self.identity_version == "v2" \
                else None
            rep = self.session.replay(case, expectation, r["model"],
                                      protocol, slot=slot)
            if not rep["matches_recorded"]:
                problems.append(f"{tid}: replay mismatch "
                                f"{rep['replay_classification']} != "
                                f"{rep['recorded_classification']}")
        return problems


def main() -> int:
    ap = argparse.ArgumentParser("n03h campaign controller")
    ap.add_argument("command",
                    choices=["plan", "status", "admission",
                             "admission-probe", "run", "resume-check",
                             "analyze", "seal", "verify", "pause"])
    ap.add_argument("--scope", default="AUTH-1",
                    choices=["AUTH-1", "AUTH-2", "AUTH-2B", "AUTH-2C",
                             "AUTH-2D", "AUTH-2A-RQ", "AUTH-2W",
                             "AUTH-1-R0"])
    ap.add_argument("--workdir", default=None)
    ap.add_argument("--weights-root", default=None)
    ap.add_argument("--max-blocks", type=int, default=None)
    ap.add_argument("--reasoning-policy", default=None,
                    choices=["T0", "T1", "T2-64", "T2-128", "T2-256",
                             "T2-512"],
                    help="LEGACY single-policy scopes only (T0 "
                         "reproduces the sealed 48H configuration). "
                         "Slot-direct scopes (AUTH-1-R0) take the "
                         "released per-slot policy and refuse a "
                         "contradicting flag.")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    camp = Campaign(args.scope,
                    pathlib.Path(args.workdir) if args.workdir else None,
                    pathlib.Path(args.weights_root)
                    if args.weights_root else None,
                    reasoning_policy=args.reasoning_policy)
    if args.command == "plan":
        plan = camp.execution_plan()
        out = {"blocks": [
            {"block": b["block"], "trials": len(b["trials"])}
            for b in plan]}
        if camp._slot_direct():
            out["integrity"] = camp.plan_integrity_report(plan)
    elif args.command == "status":
        out = {"state": camp.state,
               "analysis": camp.analyze()}
    elif args.command == "admission":
        out = camp.admission()
    elif args.command == "admission-probe":
        from benchmarks.root_cause.gpu_lease import physical_gpu
        with physical_gpu():        # host-wide GPU lease (N00R)
            out = {"admission": camp.admission(),
                   "probe": camp.admission_probe()}
    elif args.command == "run":
        from benchmarks.root_cause.gpu_lease import physical_gpu
        with physical_gpu():            # host-wide GPU lease (N00R)
            camp.admission()
            out = camp.run(args.max_blocks)
            out["seal"] = camp.seal()
    elif args.command == "resume-check":
        camp.eae                        # fail-closed bootstrap first
        if camp.dispatch_ledger is None:
            camp._init_run_state()
        out = camp.resume_integrity_check()
    elif args.command == "analyze":
        out = camp.analyze()
    elif args.command == "verify":
        out = {"problems": camp.verify()}
    elif args.command == "pause":
        camp.state["paused"] = True
        camp.state["pause_reason"] = "operator pause"
        camp.save()
        out = {"paused": True}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
