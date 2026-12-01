import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import factories as fx  # noqa: E402
from fin01 import invariants as inv  # noqa: E402


def codes(findings):
    return [f.code for f in findings]


def errors(findings):
    return [f for f in findings if f.severity == inv.ERROR]

import json
import shutil
import tempfile

from fin01.cli import run_validation
from fin01.load import ArtifactSet


REPO = pathlib.Path(__file__).resolve().parents[2]


def _write(root, rel, doc):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")


def build_tree(root):
    art = ArtifactSet(root=root)
    reg = fx.admission_registry()
    _write(root, art.PATHS["admission_registry"], reg)
    _write(root, art.PATHS["dataset_manifest"], fx.dataset_manifest())
    _write(root, art.PATHS["source_inventory"], fx.source_inventory())
    _write(root, art.PATHS["reference_policy"], fx.reference_policy())
    _write(root, art.PATHS["metric_dictionary"], fx.metric_dictionary())
    _write(root, art.PATHS["rule_registry"], fx.full_rule_registry())
    _write(root, art.PATHS["skills"], fx.skill_registry())
    _write(root, art.PATHS["coverage_matrix"], fx.coverage_matrix())
    _write(root, art.PATHS["hw_evidence"], fx.hw_evidence())
    shutil.copytree(REPO / "contracts" / "FIN001" / "schemas", root / "contracts" / "FIN001" / "schemas")
    return art


class CliIntegrationTests(unittest.TestCase):
    def test_complete_consistent_tree_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build_tree(root)
            report = run_validation(root)
            self.assertEqual(report["verdict"], "PASS", json.dumps(report["findings"][:8], indent=2))
            self.assertEqual(report["counts"]["error"], 0)

    def test_missing_artifact_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build_tree(root)
            (root / "datasets/FIN001/manifests/DATASET_MANIFEST.json").unlink()
            report = run_validation(root)
            self.assertEqual(report["verdict"], "FAIL")
            self.assertIn("dataset_manifest", report["missing"])

    def test_empty_tree_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run_validation(pathlib.Path(tmp), allow_missing=True)
            self.assertEqual(report["verdict"], "NOT_RUN")

    def test_schema_layer_rejects_unknown_property(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            build_tree(root)
            path = root / "datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json"
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc["datasets"][0]["smuggled_field"] = True
            path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
            report = run_validation(root)
            self.assertEqual(report["verdict"], "FAIL")
            self.assertTrue(any(f["code"] == "FIN01-SCH-001" for f in report["findings"]), report["findings"][:5])
