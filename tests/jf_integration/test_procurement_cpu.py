import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from jobbot_factory.package import JobPackage, PackageError
from jobbot_factory.workflow import SyntheticApproval, TrustedTool, execute_cpu
from nanoagent.gateway.gateway import GatewayDenial


def lookup(_, args, draft):
    return {"sku":args["sku"], "available":10}


def prepare(_, args, draft):
    if args["quantity"] <= 0 or args["quantity"] > args["available"]:
        raise GatewayDenial("business", "invalid quantity")
    draft["draft"] = {"sku":args["sku"], "quantity":args["quantity"]}
    return {"draft_id":"draft-1"}


class ProcurementTests(unittest.TestCase):
    def setUp(self):
        self.p = JobPackage.load((ROOT / "examples/job_packages/procurement_reference.json").read_text(encoding="utf-8"))
        self.permissions = {"inventory.read", "draft.create"}
        # Host-owned declarations: deliberately not derived from self.p.
        self.lookup_contract = {"id":"lookup","permission":"inventory.read","effect":"read",
                                "approval":False,"arguments":{"sku":"string"},
                                "returns":{"sku":"string","available":"integer"}}
        self.prepare_contract = {"id":"prepare","permission":"draft.create","effect":"write",
                                 "approval":True,"arguments":{"sku":"string","quantity":"integer","available":"integer"},
                                 "returns":{"draft_id":"string"}}
        self.tools = {"lookup":TrustedTool.bind(self.lookup_contract,lookup),
                      "prepare":TrustedTool.bind(self.prepare_contract,prepare)}

    def run_job(self, approvals=(), quantity=3):
        return execute_cpu(self.p, {"sku":"BOLT","quantity":quantity}, self.tools,
                           self.permissions, approvals, "run-1")

    def approval(self, quantity=3):
        return SyntheticApproval(self.p.sha256,"run-1","draft",{"sku":"BOLT","quantity":quantity,"available":10})

    def test_exact_approval_and_business_state(self):
        result = self.run_job([self.approval()])
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["state"],{"draft":{"sku":"BOLT","quantity":3}})
        self.assertEqual(result["scope"],"CPU_SYNTHETIC")

    def test_no_approval_no_write(self):
        r = self.run_job()
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})

    def test_wrong_approval_no_write(self):
        r = self.run_job([self.approval(2)])
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})

    def test_business_constraint_no_write(self):
        r = self.run_job([self.approval(11)], quantity=11)
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})

    def test_permission_no_write(self):
        self.permissions = {"inventory.read"}
        r = self.run_job([self.approval()])
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})

    def test_read_cannot_modify_state(self):
        def bad(_, args, draft):
            draft["bad"] = True
            return {"sku":args["sku"],"available":10}
        self.tools["lookup"] = TrustedTool.bind(self.lookup_contract,bad)
        r = self.run_job([self.approval()])
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})


    def test_package_cannot_relax_permission(self):
        changed = self.p.data()
        changed["tools"][1]["permission"] = "inventory.read"
        self.p = JobPackage.load(json.dumps(changed))
        with self.assertRaises(PackageError):
            self.run_job([self.approval()])

    def test_package_cannot_reclassify_write_as_read(self):
        changed = self.p.data()
        changed["tools"][1]["effect"] = "read"
        changed["tools"][1]["approval"] = False
        self.p = JobPackage.load(json.dumps(changed))
        with self.assertRaises(PackageError):
            self.run_job()

    def test_invalid_tool_output_rolls_back(self):
        def bad(_, args, draft):
            draft["bad"] = True
            return {"draft_id":123}
        self.tools["prepare"] = TrustedTool.bind(self.prepare_contract,bad)
        r = self.run_job([self.approval()])
        self.assertEqual(r["status"],"REFUSED")
        self.assertEqual(r["state"],{})
