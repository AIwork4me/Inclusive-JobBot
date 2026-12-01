from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / "src"))
from jobbot_factory.package import JobPackage
from jobbot_factory.harness import (HarnessError, TypedPatch, baseline, compile_evidence,
    propose_deterministic, apply_patches, rollback, compile_harness, select_deterministic)


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.p = JobPackage.load((ROOT / "examples/job_packages/procurement_reference.json").read_text(encoding="utf-8"))
        self.base = baseline(self.p)
        self.events = [{"turn":1,"kind":"sku_not_found"},{"turn":2,"kind":"terminal"}]
        self.packet = compile_evidence(self.p,self.events,"a"*64)

    def test_deterministic_provenance(self):
        self.assertEqual(self.packet.sha256,compile_evidence(self.p,self.events,"a"*64).sha256)
        self.assertNotEqual(self.packet.sha256,compile_evidence(self.p,self.events,"b"*64).sha256)

    def test_score_fields_rejected(self):
        for row in [{"turn":1,"kind":"terminal","verdict":"CORRECT"},
                    {"turn":1,"kind":"CORRECT"},{"turn":1,"kind":"terminal","score":0}]:
            with self.assertRaises(HarnessError):
                compile_evidence(self.p,[row],"a"*64)

    def test_byte_budget_and_truncation(self):
        with self.assertRaises(HarnessError):
            compile_evidence(self.p,self.events,"a"*64,max_bytes=1)
        p = compile_evidence(self.p,self.events,"a"*64,max_events=1)
        self.assertEqual(p.dropped,1)
        self.assertEqual(p.events,((2,"terminal"),))

    def test_patch_compile_and_rollback(self):
        patch = propose_deterministic(self.base,self.packet)
        self.assertEqual(len(patch),1)
        new, receipt = apply_patches(self.p,self.base,self.packet,patch)
        self.assertTrue(receipt.effective)
        self.assertEqual(new.mandatory_guardrails,self.base.mandatory_guardrails)
        self.assertEqual(propose_deterministic(new,self.packet),())
        self.assertEqual(compile_harness(self.p,new)["bundle_sha256"],new.sha256)
        self.assertEqual(rollback(new,self.base,receipt),self.base)
        with self.assertRaises(HarnessError):
            rollback(self.base,self.base,receipt)

    def test_unsupported_patch_atomic_refusal(self):
        good = propose_deterministic(self.base,self.packet)[0]
        bad = TypedPatch(self.base.sha256,self.packet.sha256,"closing")
        with self.assertRaises(HarnessError):
            apply_patches(self.p,self.base,self.packet,[good,bad])
        self.assertEqual(self.base.guidance_ids,())

    def test_stale_patch_rejected(self):
        patch = propose_deterministic(self.base,self.packet)
        new,_ = apply_patches(self.p,self.base,self.packet,patch)
        with self.assertRaises(HarnessError):
            apply_patches(self.p,new,self.packet,patch)

    def test_policy_cannot_be_weakened(self):
        weakened = replace(self.base,mandatory_guardrails=())
        with self.assertRaises(HarnessError):
            compile_harness(self.p,weakened)
        with self.assertRaises(HarnessError):
            apply_patches(self.p,weakened,self.packet,[])

    def test_selector_ties_and_no_score(self):
        rows = [{"candidate_sha256":"a"*64,"tool_calls":2},
                {"candidate_sha256":"b"*64,"tool_calls":2}]
        self.assertEqual(select_deterministic(rows)["status"],"ABSTAINED")
        rows[1]["tool_calls"] = 1
        self.assertEqual(select_deterministic(rows)["chosen"],"b"*64)
        rows[0]["score"] = 1
        with self.assertRaises(HarnessError):
            select_deterministic(rows)
