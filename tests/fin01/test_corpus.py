"""FIN01-04 corpus format and schema tests.

These are CPU checks only: no parser, no GPU, no model. They verify that the committed
corpus metadata actually describes the data that was acquired, and that no coverage
claim is made without documents behind it.
"""

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

CORPUS = ROOT / "datasets/FIN001/corpus"
MANIFEST = ROOT / "datasets/FIN001/manifests/DATASET_MANIFEST.json"
FIELD_STATUS = {"AVAILABLE", "DERIVABLE", "PARTIAL", "NOT_AVAILABLE"}


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = json.loads((CORPUS / "CORPUS_MANIFEST.json").read_text(encoding="utf-8"))
        cls.coverage = json.loads((CORPUS / "CORPUS_COVERAGE.json").read_text(encoding="utf-8"))
        cls.mapping = json.loads((CORPUS / "CANONICAL_DOCUMENT_MAPPING.json").read_text(encoding="utf-8"))
        cls.acquisition = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_every_asset_has_a_positive_record_count(self):
        for asset in self.corpus["assets"]:
            self.assertGreater(asset["record_count"], 0, asset["asset_id"])
            self.assertGreater(asset["annotation_count"], 0, asset["asset_id"])

    def test_declared_totals_match_the_assets(self):
        self.assertEqual(self.corpus["totals"]["assets"], len(self.corpus["assets"]))
        self.assertEqual(self.corpus["totals"]["records"],
                         sum(a["record_count"] for a in self.corpus["assets"]))

    def test_pinned_digests_come_from_the_acquisition_manifest(self):
        pinned = set()
        for entry in self.acquisition["entries"]:
            for art in entry["artifacts"]:
                if art.get("sha256"):
                    pinned.add(art["sha256"])
        for asset in self.corpus["assets"]:
            values = asset.get("pinned_source_sha256")
            if values is None:
                continue
            if isinstance(values, str):
                values = [values]
            for value in values:
                self.assertIn(value, pinned, asset["asset_id"] + " cites a digest not in the manifest")

    def test_unlabelled_split_is_declared_unlabelled(self):
        finqa = next(a for a in self.corpus["assets"] if a["dataset_id"] == "FINQA")
        self.assertFalse(finqa["labels"]["splits"]["private_test"]["labelled"],
                         "private_test carries questions only and must not be scored")

    def test_coverage_never_claims_documents_it_does_not_have(self):
        for category in self.coverage["categories"]:
            if category["status"] == "ABSENT":
                self.assertEqual(category["documents"], 0, category["category"])
            if category["status"] == "PRESENT":
                self.assertGreater(category["documents"], 0, category["category"])

    def test_coverage_summary_matches_the_rows(self):
        rows = self.coverage["categories"]
        summary = self.coverage["summary"]
        self.assertEqual(summary["total_categories"], len(rows))
        for status, key in (("PRESENT", "present"), ("PARTIAL", "partial"), ("ABSENT", "absent")):
            self.assertEqual(summary[key], sum(1 for r in rows if r["status"] == status), status)

    def test_mapping_uses_only_declared_status_values(self):
        for mapping in self.mapping["mappings"]:
            for field, spec in mapping["fields"].items():
                self.assertIn(spec["status"], FIELD_STATUS, mapping["dataset_id"] + "." + field)

    def test_mapping_declares_bbox_unavailable(self):
        # Neither admitted asset carries page images, so no bbox may be claimed.
        for mapping in self.mapping["mappings"]:
            self.assertEqual(mapping["fields"]["bounding_box"]["status"], "NOT_AVAILABLE")

    def test_corpus_is_versioned(self):
        self.assertTrue(self.corpus["version"])
        self.assertEqual(self.corpus["corpus_id"], self.coverage["corpus_id"])


if __name__ == "__main__":
    unittest.main()
