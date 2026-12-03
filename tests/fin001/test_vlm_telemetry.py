"""C03 telemetry integrity tests (order v1.1 §C03).

Reproduces the gen_tok_s=190000000.0 artifact class red, then pins the fixed
behavior: phase throughput comes ONLY from server-reported timings; wall-time
estimates and near-zero clamping are gone; cache hits are never conflated into
decode throughput; both clocks are cross-checked by repetition.
"""

import pathlib
import sys
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "fin001"))

import vlm_telemetry as vt  # noqa: E402


def fields(usage=None, timings=None, dt=1.2):
    resp = {"usage": usage or {}, "choices": [{"message": {"content": "x"}}]}
    if timings:
        resp["timings"] = timings
    return vt.telemetry_fields(resp, time.perf_counter() - dt, time.time() - dt)


class TelemetryIntegrityTests(unittest.TestCase):
    def test_old_formula_reproduces_the_artifact(self):
        # red: the exact mechanism behind 190000000.0
        old = 190 / max(1.2 - 6217 * 0.0007, 1e-6)
        self.assertEqual(old, 190000000.0)

    def test_no_server_timings_yields_null_not_fabrication(self):
        f = fields({"prompt_tokens": 6217, "completion_tokens": 190})
        self.assertIsNone(f["gen_tok_s"])
        self.assertIn("absent", f["gen_tok_s_unavailable_reason"])
        self.assertIsNotNone(f["e2e_tok_s"])  # end-to-end is still reportable

    def test_server_timings_drive_phase_throughput(self):
        f = fields({"prompt_tokens": 6217, "completion_tokens": 190},
                   {"timings_ms": {"prompt_ms": 240.0, "prediction_ms": 820.0}},
                   dt=1.06)
        self.assertAlmostEqual(f["gen_tok_s"], 190 / 0.82, delta=0.5)
        self.assertAlmostEqual(f["prompt_tok_s"], 6217 / 0.24, delta=5.0)

    def test_flat_timings_shape_supported(self):
        f = fields({"prompt_tokens": 10, "completion_tokens": 5},
                   {"prompt_ms": 100.0, "predicted_ms": 50.0})
        self.assertAlmostEqual(f["gen_tok_s"], 100.0, delta=0.1)

    def test_full_cache_hit_never_conflated(self):
        f = fields({"prompt_tokens": 6217, "completion_tokens": 190,
                    "prompt_tokens_details": {"cached_tokens": 6217}}, dt=0.9)
        self.assertIsNone(f["gen_tok_s"])
        self.assertEqual(f["cached_prompt_tokens"], 6217)

    def test_zero_duration_is_safe(self):
        f = fields({"prompt_tokens": 5, "completion_tokens": 5}, dt=0.0)
        self.assertIn(f["e2e_tok_s"], (None, 0))

    def test_clocks_cross_checked(self):
        st = vt.timer_selftest(samples=3, target_s=0.02)
        self.assertEqual(st["verdict"], "PASS")
        self.assertLess(st["max_abs_mono_wall_disagreement_ms"], 50.0)

    def test_timed_request_wrapper(self):
        resp, f = vt.timed_request(lambda: {"usage": {"prompt_tokens": 3,
                                                      "completion_tokens": 2},
                                            "choices": [{"message": {"content": "y"}}]})
        self.assertIn("latency_s", f)
        self.assertGreaterEqual(f["latency_s"], 0.0)


if __name__ == "__main__":
    unittest.main()
