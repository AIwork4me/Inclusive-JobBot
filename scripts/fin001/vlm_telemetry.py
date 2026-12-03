#!/usr/bin/env python3
"""C03 — VLM request telemetry helpers (order v1.1 §C03).

Fixes the gen_tok_s = 190000000.0 class of artifacts. Root cause in the old
collectors: decode throughput was ESTIMATED as

    completion_tokens / (dt - prompt_tokens * 0.0007)

i.e. wall time minus a HARDCODED assumed prefill rate. On a prompt-cache hit
the real prefill cost is ~0, the subtraction goes negative, max(..., 1e-6)
clamps the denominator, and ~190 tokens / 1e-6 s = 1.9e8 tok/s.

Rules enforced here (order §C03):
- high-precision monotonic timer + independent wall-clock cross-check;
- raw server timing (llama.cpp ``timings`` object) is the ONLY source for
  phase-level throughput (prompt / prediction), when present;
- when server timings are absent the phase throughput is reported as null
  with an explicit reason — never estimated, never clamped, never cached-hit
  conflation;
- end-to-end figures are labeled e2e_* so they can never masquerade as
  per-phase speeds;
- one timer self-test per process (repetition-based, real busy-wait) is
  exposed for collectors to embed in their evidence.
"""
from __future__ import annotations

import time
from typing import Any, Callable

# A request cannot complete in under this window; sub-ms dt is timer noise
# and dividing by it fabricates ~1e8 tok/s class artifacts (C03 rule: no
# division by near-zero timing values).
MIN_MEASURABLE_S = 0.001


# llama.cpp OAI-compatible responses carry several timings shapes across
# builds; accept all known ones, use none speculatively.
def _server_ms(timings: dict[str, Any]) -> tuple[float | None, float | None]:
    ms = timings.get("timings_ms") or {}
    prompt_ms = ms.get("prompt_ms", timings.get("prompt_ms"))
    pred_ms = ms.get("prediction_ms", timings.get("predicted_ms"))
    try:
        return (float(prompt_ms) if prompt_ms is not None else None,
                float(pred_ms) if pred_ms is not None else None)
    except (TypeError, ValueError):
        return None, None


def telemetry_fields(resp: dict[str, Any], t0_mono: float,
                     t0_wall: float) -> dict[str, Any]:
    """Standard telemetry block for one completed request.

    Call with t0_mono=time.perf_counter() and t0_wall=time.time() taken
    immediately before sending; resp is the parsed JSON response.
    """
    dt_mono = time.perf_counter() - t0_mono
    dt_wall = time.time() - t0_wall
    u = resp.get("usage", {}) or {}
    ptoks = u.get("prompt_tokens", 0) or 0
    ctoks = u.get("completion_tokens", 0) or 0
    cached = ((u.get("prompt_tokens_details") or {}).get("cached_tokens"))
    timings = resp.get("timings") or {}
    prompt_ms, pred_ms = _server_ms(timings) if timings else (None, None)

    out: dict[str, Any] = {
        "latency_s": round(dt_mono, 3),
        "wall_crosscheck_s": round(dt_wall, 3),
        "clock_agreement_ms": round(abs(dt_mono - dt_wall) * 1000, 3),
        "prompt_tokens": ptoks,
        "completion_tokens": ctoks,
        "cached_prompt_tokens": cached,   # None => not exposed by this build
        "server_timings": timings or None,
    }
    if dt_mono >= MIN_MEASURABLE_S and (ptoks + ctoks):
        out["e2e_tok_s"] = round((ptoks + ctoks) / dt_mono, 1)
    else:
        out["e2e_tok_s"] = None
        if dt_mono < MIN_MEASURABLE_S:
            out["e2e_tok_s_unavailable_reason"] = (
                f"dt {dt_mono*1e6:.1f}us below {MIN_MEASURABLE_S}s measurable floor")

    # Phase throughput: server-reported ms only. No estimates, no clamping.
    if prompt_ms is not None and prompt_ms > 0:
        out["prompt_tok_s"] = round(ptoks / (prompt_ms / 1000.0), 1)
    else:
        out["prompt_tok_s"] = None
        out["prompt_tok_s_unavailable_reason"] = (
            "server prompt_ms absent" if not timings
            else "server prompt_ms not parseable/zero")
    if pred_ms is not None and pred_ms > 0 and ctoks:
        out["gen_tok_s"] = round(ctoks / (pred_ms / 1000.0), 1)
    else:
        out["gen_tok_s"] = None
        out["gen_tok_s_unavailable_reason"] = (
            "server predicted_ms absent; wall-time estimate removed by C03 "
            "(cache-hit conflates prefill/decode; hardcoded prefill-rate "
            "estimates are forbidden)")
    return out


def timer_selftest(samples: int = 5, target_s: float = 0.05) -> dict[str, Any]:
    """Repetition-based validation that both clocks measure real time."""
    rows = []
    for _ in range(samples):
        t0m, t0w = time.perf_counter(), time.time()
        while time.perf_counter() - t0m < target_s:
            pass
        dm, dw = time.perf_counter() - t0m, time.time() - t0w
        rows.append(round(abs(dm - dw) * 1000, 3))
    return {
        "samples": samples,
        "target_s": target_s,
        "max_abs_mono_wall_disagreement_ms": max(rows),
        "verdict": "PASS" if max(rows) < 50.0 else "FAIL",
    }


def timed_request(send: Callable[[], dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run a request callable; return (resp, telemetry_fields(...))."""
    t0m, t0w = time.perf_counter(), time.time()
    resp = send()
    return resp, telemetry_fields(resp, t0m, t0w)
