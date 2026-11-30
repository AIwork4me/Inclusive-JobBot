"""Physical chat-protocol transport for the 48H campaign.

Reuses the qualified N02R ``ServerSession`` (same pinned llama.cpp
b12359 Vulkan engine, same launch flags, netstat socket-PID ownership,
GPU offload evidence). The canonical chat renderer below is FROZEN for
the whole campaign: prompt bytes are a pure function of the frozen
public payloads, so the renderer digest is part of the experiment
identity. The ACTUAL provider request is captured per trial (the
65,535-vs-768 effective-limit mismatch stays a permanent regression
control: configured values are never trusted alone).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import time
import urllib.request

from benchmarks.ij_nano.n02r.controller_v2 import ServerSession, post_json
from benchmarks.ij_nano.n03h.wire import (
    CAPTURE_IMPLEMENT_ID, field_state, response_state, state_text)

ROOT = pathlib.Path(__file__).resolve().parents[3]

# frozen sampling identity (matches the qualified N02R decoding identity)
SAMPLING = {"temperature": 0, "seed": 42, "max_tokens": 1024}
CONTEXT_FLAGS = ["-c", "8192", "-ngl", "99", "--jinja",
                 "--cache-reuse", "256", "--metrics"]
REQUEST_TIMEOUT_S = 600

# IJ-NANO-14A reasoning-policy surface (order section 9-11; see
# docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md). Flag strings verified
# against `llama-server --help` of the pinned b12359 binary on
# 2026-11-30. T0 reproduces the sealed 48H server configuration
# exactly (no explicit reasoning flags -> template defaults).
REASONING_POLICY_FLAGS = {
    "T0": [],
    "T1": ["--reasoning", "off"],
    "T2-64": ["--reasoning-budget", "64"],
    "T2-128": ["--reasoning-budget", "128"],
    "T2-256": ["--reasoning-budget", "256"],
    "T2-512": ["--reasoning-budget", "512"],
}


def render_chat_user_content(case: dict) -> str:
    """Canonical, deterministic chat rendering of a public payload.

    Payload keys keep their frozen insertion order; ``instruction``
    always renders last as the task line. Catalogs render as
    ``- id: description`` lines. This function is campaign-frozen; its
    source digest is recorded in every run manifest."""
    pp = case.get("public_payload") or {}
    lines: list[str] = []
    for key, value in pp.items():
        if key == "instruction":
            continue
        if isinstance(value, dict):
            lines.append(f"{key}:")
            for k, v in value.items():
                lines.append(f"- {k}: {v}")
        elif isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"- {item}")
        else:
            lines.append(f"{key}: {value}")
    instruction = pp.get("instruction")
    if instruction:
        lines.append("")
        lines.append(f"Task: {instruction}")
    return "\n".join(lines)


def renderer_digest() -> str:
    src = pathlib.Path(__file__).read_bytes()
    return hashlib.sha256(src).hexdigest()


def runtime_identity_digest(model: str, weights_sha: str,
                            reasoning_policy: str,
                            lora_sha: str | None = None,
                            engine_exe_sha: str | None = None,
                            backend: str = "vulkan",
                            chat_template: str | None = None,
                            reasoning_budget: int | None = None,
                            generation_budget: int = 1024,
                            context: dict | None = None,
                            sampling: dict | None = None,
                            protocol: str = "chat",
                            schema_id: str | None = None) -> str:
    """R0-D02 transport identity: a canonical digest over EVERY
    runtime-relevant parameter. Two transports may be shared only when
    this digest is equal (model, weights, adapter, binary, backend,
    template, reasoning mode/budget, generation budget, context,
    sampling, protocol, schema). Server-level reasoning controls make
    policy-mismatched sharing a physical misconfiguration, so the
    policy is part of the identity, and _bind_transport refuses any
    mismatch before dispatch."""
    material = {
        "model": model, "weights_sha256": weights_sha,
        "lora_sha256": lora_sha, "engine_exe_sha256": engine_exe_sha,
        "backend": backend, "chat_template": chat_template,
        "reasoning_policy": reasoning_policy,
        "reasoning_budget": reasoning_budget,
        "generation_budget": generation_budget,
        "context": context or {"n_ctx": 8192, "ngl": 99,
                               "cache_reuse": 256},
        "sampling": sampling or dict(SAMPLING),
        "protocol": protocol, "schema_id": schema_id,
        "renderer_sha256": renderer_digest(),
    }
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ChatTransport:
    """One llama-server per model (fixed configuration, isolated
    process). ``submit`` renders the canonical prompt, POSTs the actual
    request, and returns (content, telemetry)."""

    def __init__(self, model_alias: str, weights_path: pathlib.Path,
                 port: int, workdir: pathlib.Path,
                 lora_file: pathlib.Path | None = None,
                 reasoning_policy: str = "T0"):
        self.alias = model_alias
        self.lora_file = lora_file
        if reasoning_policy not in REASONING_POLICY_FLAGS:
            raise ValueError(
                f"unknown reasoning policy {reasoning_policy!r}; "
                f"expected one of {sorted(REASONING_POLICY_FLAGS)}")
        self.reasoning_policy = reasoning_policy
        self.weights_path = pathlib.Path(weights_path)
        flags = list(CONTEXT_FLAGS) + \
            list(REASONING_POLICY_FLAGS[reasoning_policy])
        if lora_file is not None:
            # fixed-adapter isolated server process (order section 4.2)
            flags += ["--lora", str(lora_file)]
        self.profile_flags = list(flags)
        self.session = ServerSession(
            backend="vulkan", model=str(weights_path), alias=model_alias,
            port=port, workdir=workdir, profile_flags=flags)
        self.base = f"http://127.0.0.1:{port}"
        self.started = False
        #: actual identity inputs; the campaign binds these from the
        #: admission evidence (hashed once per model) before dispatch
        self.weights_sha: str | None = None
        self.lora_sha: str | None = None
        self.engine_exe_sha: str | None = None

    def launch_flags(self) -> list[str]:
        """The ACTUAL server launch flags of the bound process (not the
        configured request alone)."""
        session = getattr(self, "session", None)
        if session is not None:
            return list(getattr(session, "profile_flags",
                                getattr(self, "profile_flags", [])))
        return list(getattr(self, "profile_flags", []))

    def identity_digest(self) -> str:
        """R0-D02 runtime identity digest of THIS transport, computed
        from its actual recorded configuration."""
        return runtime_identity_digest(
            model=self.alias, weights_sha=self.weights_sha or "",
            reasoning_policy=self.reasoning_policy,
            lora_sha=self.lora_sha,
            engine_exe_sha=self.engine_exe_sha,
            backend="vulkan",
            reasoning_budget=int(self.reasoning_policy[3:])
            if self.reasoning_policy.startswith("T2-") else None,
            generation_budget=SAMPLING["max_tokens"])

    def start(self, deadline_s: float = 600.0) -> dict:
        self.session.start()
        health = self.session.wait_ready(time.time() + deadline_s)
        self.started = True
        return {"health": health,
                "offload": self.session.offload_line(),
                "lora_active": bool(self.lora_file),
                "template_fingerprint":
                    self.session.template_fingerprint(self.base)}

    def stop(self) -> None:
        self.session.stop()
        self.started = False

    def submit(self, case: dict) -> tuple[str, dict]:
        """One physical provider request with lossless wire capture
        (R0-D04): the complete raw request and complete raw response
        are preserved; every extracted field carries an explicit state;
        missing telemetry is never replaced by zero."""
        content = render_chat_user_content(case)
        request = {
            "messages": [{"role": "user", "content": content}],
            "temperature": SAMPLING["temperature"],
            "seed": SAMPLING["seed"],
            "max_tokens": SAMPLING["max_tokens"],
            "cache_prompt": True,
        }
        t0 = time.perf_counter()
        j = post_json(self.base, "/v1/chat/completions", request,
                      timeout=REQUEST_TIMEOUT_S)
        latency_s = time.perf_counter() - t0
        choices = j.get("choices")
        choice = (choices or [{}])[0]
        message = choice.get("message")
        usage = j.get("usage") or {}
        # R0-D04: explicit field states — absence, null, empty and
        # non-empty are distinct wire facts, never collapsed by
        # ``or ""``. Reasoning text is carried under "reasoning_content"
        # for the campaign layer's content-addressed artifact (as since
        # 007c432) and only when the field actually holds a string.
        r_state = field_state(message, "reasoning_content")
        c_state = field_state(message, "content")
        reasoning_content = state_text(r_state, message,
                                       "reasoning_content") or ""
        final_content = state_text(c_state, message, "content") or ""
        details = usage.get("completion_tokens_details") or {}
        telemetry = {
            "capture_implement_id": CAPTURE_IMPLEMENT_ID,
            "actual_provider_request": {
                "temperature": request["temperature"],
                "seed": request["seed"],
                "max_tokens": request["max_tokens"],
                "cache_prompt": request["cache_prompt"],
                "n_ctx": 8192,
                "reasoning_policy": self.reasoning_policy,
            },
            "launch_flags": self.launch_flags(),
            "prompt_sha256": hashlib.sha256(
                content.encode("utf-8")).hexdigest(),
            "prompt_chars": len(content),
            "completion_tokens": usage.get("completion_tokens"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "reasoning_policy": self.reasoning_policy,
            "reasoning_field_state": r_state,
            "content_field_state": c_state,
            "response_state": response_state(choices,
                                             choice.get("finish_reason")),
            "reasoning_chars": len(reasoning_content),
            "reasoning_tokens_observable": details.get("reasoning_tokens"),
            "finish_reason": choice.get("finish_reason"),
            "raw_finish_reason_present": "finish_reason" in choice,
            "latency_s": round(latency_s, 3),
            "ttft_s": None,   # not captured on non-streaming endpoint
            # lossless raw wire evidence (campaign persists these into a
            # content-addressed wire artifact and strips the row copy)
            "raw_request": request,
            "raw_response": j,
        }
        if reasoning_content:
            telemetry["reasoning_content"] = reasoning_content
        return final_content, telemetry
