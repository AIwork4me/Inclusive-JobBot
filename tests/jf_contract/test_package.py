import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from jobbot_factory.package import JobPackage, PackageError, value_matches


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "examples/job_packages/procurement_reference.json").read_text(encoding="utf-8")
        self.data = json.loads(self.raw)

    def rejected(self):
        with self.assertRaises(PackageError):
            JobPackage.load(json.dumps(self.data))

    def test_digest_and_copy(self):
        p = JobPackage.load(self.raw)
        self.assertEqual(p.sha256, JobPackage.load(json.dumps(self.data, sort_keys=True)).sha256)
        p.data()["job_id"] = "changed"
        self.assertEqual(p.data()["job_id"], "procurement-reference")

    def test_write_needs_approval(self):
        self.data["tools"][1]["approval"] = False
        self.rejected()

    def test_unknown_reference(self):
        self.data["workflow"][1]["bind"]["sku"] = "$step.other.sku"
        self.rejected()

    def test_type_mismatch(self):
        self.data["workflow"][1]["bind"]["quantity"] = "$input.sku"
        self.rejected()

    def test_forward_dependency(self):
        self.data["workflow"][0]["depends_on"] = ["draft"]
        self.rejected()

    def test_non_cpu_profile_refused(self):
        self.data["deployment"]["provider"] = "GPU"
        self.rejected()

    def test_unqualified_evaluation_scope_refused(self):
        self.data["evaluation"]["scope"] = "PHYSICAL"
        self.rejected()

    def test_duplicate_json_key(self):
        with self.assertRaises(PackageError):
            JobPackage.load('{"schema":"x","schema":"y"}')

    def test_bool_is_not_integer(self):
        self.assertFalse(value_matches(True, "integer"))
        self.assertTrue(value_matches(1, "integer"))

    def test_missing_and_extra(self):
        self.data["workflow"][0]["extra"] = True
        self.rejected()
