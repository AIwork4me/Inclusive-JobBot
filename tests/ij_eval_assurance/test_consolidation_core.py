"""CPU-only isolation and negative controls for the extracted EAE candidate."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from eval_assurance.breaker import CircuitBreaker, CircuitBreakerOpen
from eval_assurance.compat import execution_authorization as ea


class IsolatedCoreTest(unittest.TestCase):
    def setUp(self):
        ea.clear_execution_evidence()
        self.addCleanup(ea.clear_execution_evidence)

    def test_empty_registry_refuses_physical_dispatch(self):
        with self.assertRaises(ea.AuthorizationError):
            ea.issue_execution_authorization(
                experiment_id="synthetic", dataset_digest="a" * 64,
                roster_digest="b" * 64, primitives=["C01"],
                protocols=["chat"], models=["synthetic"],
                auth_level="AUTH-1", eae_revision="candidate")

    def test_report_is_not_execution_evidence(self):
        with self.assertRaises(ea.AuthorizationError):
            ea.register_execution_evidence({"formal_publication": "ALLOWED"})

    def test_direct_authorization_constructor_refused(self):
        with self.assertRaises(PermissionError):
            ea.ExecutionAuthorization()

    def test_breaker_persists_open_state_and_refuses_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "breaker.json"
            b = CircuitBreaker(p)
            b.register_dispatch("trial-1")
            b.open(reason="synthetic injected fault", affected_scope=["C01"])
            with self.assertRaises(CircuitBreakerOpen):
                b.may_dispatch("trial-2")
            with self.assertRaises(CircuitBreakerOpen):
                CircuitBreaker(p).may_dispatch("trial-2")
            self.assertIn("trial-1", json.loads(p.read_text(encoding="utf-8"))["quarantined_trials"])

    def test_breaker_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "breaker.json"
            b = CircuitBreaker(p)
            b.open(reason="synthetic")
            state = json.loads(p.read_text(encoding="utf-8"))
            state["state"] = "CLOSED"
            p.write_text(json.dumps(state), encoding="utf-8")
            with self.assertRaises(CircuitBreakerOpen):
                CircuitBreaker(p)
