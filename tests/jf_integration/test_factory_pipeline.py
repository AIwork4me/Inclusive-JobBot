"""Combined CPU witness; never formal evaluation or physical qualification."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / "src"))
from eval_assurance.reservation import ReservationLedger, ReservationDenied, release_manifest
from eval_assurance.contracts import (EvaluationResult, EvaluationStatus,
    ExecutionStatus, ParserStatus, SemanticVerdict, QualificationStatus, PublicationEligibility)
from eval_assurance.qualification import CertificateStore
from eval_assurance.statistics import aggregate_semantic, publish_report
from eval_assurance.compat.execution_authorization import clear_execution_evidence, issue_execution_authorization, AuthorizationError
from jobbot_factory.package import JobPackage
from jobbot_factory.workflow import SyntheticApproval, TrustedTool, execute_cpu
from jobbot_factory.harness import baseline, compile_evidence, propose_deterministic, apply_patches, compile_harness


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()


class PipelineTests(unittest.TestCase):
    def test_candidate_workflow_and_publication_refusal(self):
        p = JobPackage.load((ROOT / "examples/job_packages/procurement_reference.json").read_text(encoding="utf-8"))
        # Immutable source artifact and typed projection from a synthetic public episode.
        events = [{"turn":1,"kind":"sku_not_found"},{"turn":2,"kind":"terminal"}]
        packet = compile_evidence(p,events,digest(events))
        b = baseline(p)
        improved, receipt = apply_patches(p,b,packet,propose_deterministic(b,packet))
        self.assertTrue(receipt.effective)
        compiled = compile_harness(p,improved)
        self.assertEqual(compiled["bundle_sha256"],improved.sha256)
        self.assertEqual(compiled["bundle"]["package_sha256"],p.sha256)
        # Bind the candidate artifact to the reservation; this is not authority.
        slot = {"slot_id":"synthetic-1","task_id":"procurement","language":"en",
                "arm":"CPU","stage":"execute","model":"scripted",
                "weights_sha256":"a"*64,"adapter_sha256":"b"*64,
                "runtime_sha256":"c"*64,"harness_sha256":compiled["bundle_sha256"],
                "repeat":0,"seed":0}
        manifest = release_manifest("d"*64,"factory-cpu",1,[slot])
        lookup_contract = {"id":"lookup","permission":"inventory.read","effect":"read",
                           "approval":False,"arguments":{"sku":"string"},
                           "returns":{"sku":"string","available":"integer"}}
        draft_contract = {"id":"prepare","permission":"draft.create","effect":"write",
                          "approval":True,"arguments":{"sku":"string","quantity":"integer","available":"integer"},
                          "returns":{"draft_id":"string"}}
        def lookup(_, args, store):
            return {"sku":args["sku"],"available":10}
        def draft(_, args, store):
            store["draft"] = {"sku":args["sku"],"quantity":args["quantity"]}
            return {"draft_id":"draft-1"}
        tools = {"lookup":TrustedTool.bind(lookup_contract,lookup),
                 "prepare":TrustedTool.bind(draft_contract,draft)}
        with tempfile.TemporaryDirectory() as d:
            ledger = ReservationLedger.provision(Path(d)/"ledger.sqlite",manifest)
            self.assertEqual(ledger.reserve(slot)["scope"],"ACCOUNTING_ONLY")
            result = execute_cpu(p,{"sku":"BOLT","quantity":3},tools,
                {"inventory.read","draft.create"},
                [SyntheticApproval(p.sha256,"cpu-run","draft",{"sku":"BOLT","quantity":3,"available":10})],
                "cpu-run")
            # Independent expected final state, not the handler's success bit.
            correct = result["status"]=="COMPLETED" and result["state"]=={"draft":{"sku":"BOLT","quantity":3}}
            self.assertTrue(correct)
            ledger.finish(slot["slot_id"],"completed",digest(result))
            self.assertEqual(ledger.snapshot()[0]["evidence_sha256"],digest(result))
            with self.assertRaises(ReservationDenied):
                ledger.reserve(slot)
        rec = EvaluationResult(execution_status=ExecutionStatus.EXECUTED,
            evaluation_status=EvaluationStatus.VALID,parser_status=ParserStatus.PARSE_OK,
            semantic_verdict=SemanticVerdict.CORRECT if correct else SemanticVerdict.INCORRECT,
            qualification=QualificationStatus.UNQUALIFIED,publication=PublicationEligibility.BLOCKED,
            provenance={"experiment_id":"factory-cpu","trial_id":"synthetic-1","task_id":"procurement",
                        "model":"scripted","dataset_id":"synthetic","parser_version":"cpu-1",
                        "evaluator_version":"independent-fixture-1"})
        store = CertificateStore()
        report = aggregate_semantic([rec],certificates=store,planned_roster=["synthetic-1"])
        self.assertEqual(report.qualified_eligible,0)
        self.assertFalse(report.formal_publication.startswith("ALLOWED"))
        with self.assertRaises(RuntimeError):
            publish_report(report,store)
        clear_execution_evidence()
        with self.assertRaises(AuthorizationError):
            issue_execution_authorization(experiment_id="factory-cpu",dataset_digest="a"*64,
                roster_digest="b"*64,primitives=["C01"],protocols=["chat"],models=["scripted"],
                auth_level="AUTH-1",eae_revision="candidate")
