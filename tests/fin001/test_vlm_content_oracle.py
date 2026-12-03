"""C02 content-oracle unit tests (order v1.1 §C02).

Covers the exact historical pathologies: keyword-hit-PASS on truncated
output, the 800/1500 max_tokens cases, amount formatting variance, table
cell coverage, distractor immediate-EOS classification, and determinism.
"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "fin001"))

import vlm_content_oracle as co  # noqa: E402

TABLE_MD = """
## 利润表

| 项目 | 金额 |
| --- | --- |
| 营业收入 | 12,345,678.90 |
| 净利润 | 987,654.32 |
| 合计 | 13,333,333.22 |
"""

GOOD_FIELDS = {"title": "利润表", "revenue": "12,345,678.90"}


def fields(text, ctok, mtok=800, fr=None):
    return {"text": text, "completion_tokens": ctok, "max_tokens": mtok,
            "finish_reason": fr}


class FinishClassificationTests(unittest.TestCase):
    def test_historical_800_case_is_max_tokens(self):
        f = co.classify_finish(fields(TABLE_MD, 800, 800, fr=None))
        self.assertEqual(f["class"], "MAX_TOKENS_INFERRED")

    def test_explicit_length_finish(self):
        f = co.classify_finish(fields("x", 800, 800, fr="length"))
        self.assertEqual(f["class"], "MAX_TOKENS")

    def test_normal_stop(self):
        f = co.classify_finish(fields(TABLE_MD, 227, 800, fr="stop"))
        self.assertEqual(f["class"], "EOS_NORMAL")

    def test_distractor_immediate_eos(self):
        f = co.classify_finish(fields("<|im_end|>", 1, 800, fr="stop"))
        self.assertEqual(f["class"], "EARLY_STOP")

    def test_mid_table_tail_is_serialization_suspect(self):
        cut = TABLE_MD[:TABLE_MD.rindex("13,333")] + "| 营业外收"
        f = co.classify_finish(fields(cut, 400, 800, fr="stop"))
        self.assertEqual(f["class"], "SERIALIZATION_SUSPECT")


class ContentCheckTests(unittest.TestCase):
    def test_fields_with_cjk_spacing_variance(self):
        r = co.check_fields("利 润 表（2025 年度）\n收入 12,345,678.90 元",
                            GOOD_FIELDS)
        self.assertTrue(r["all_present"])

    def test_amounts_require_all(self):
        r = co.check_amounts(TABLE_MD, ["12,345,678.90", "987,654.32",
                                        "13,333,333.22"])
        self.assertTrue(r["all_present"])
        r2 = co.check_amounts(TABLE_MD.replace("987,654.32", "—"),
                              ["12,345,678.90", "987,654.32"])
        self.assertFalse(r2["all_present"])
        self.assertEqual(r2["missing"], ["987,654.32"])

    def test_amount_grouping_tolerance(self):
        self.assertTrue(co.check_amounts(
            "总计 1 234 567,89 元", ["1,234,567.89"])["all_present"])

    def test_table_structure_and_cells(self):
        r = co.check_tables(TABLE_MD, ["营业收入", "13,333,333.22"])
        self.assertTrue(r["structural_ok"])
        self.assertTrue(r["all_cells_present"])

    def test_ragged_table_fails_structure(self):
        ragged = "| a | b |\n| --- |\n| 1 | 2 |\n| 3 |\n"
        r = co.check_tables(ragged, [])
        self.assertFalse(r["structural_ok"])


class ScenarioVerdictTests(unittest.TestCase):
    def test_truncated_output_not_assessable(self):
        v = co.scenario_verdict(
            "complex_table", fields(TABLE_MD, 800, 800, fr=None),
            {"expected_fields": GOOD_FIELDS})
        self.assertEqual(v["verdict"], "NOT_ASSESSABLE_TRUNCATED")
        self.assertFalse(v["content_assessable"])

    def test_complete_output_passes(self):
        v = co.scenario_verdict(
            "normal", fields(TABLE_MD + "\n完毕。", 227, 800, fr="stop"),
            {"expected_fields": GOOD_FIELDS,
             "expected_amounts": ["12,345,678.90", "13,333,333.22"],
             "required_cells": ["净利润"]})
        self.assertEqual(v["verdict"], "PASS")

    def test_missing_amount_fails_content(self):
        v = co.scenario_verdict(
            "amounts", fields(TABLE_MD.replace("987,654.32", "999"), 300, 800,
                              fr="stop"),
            {"expected_amounts": ["987,654.32"]})
        self.assertEqual(v["verdict"], "FAIL_CONTENT")
        self.assertIn("987,654.32", v["reason"])

    def test_determinism_axis(self):
        v = co.scenario_verdict(
            "repeat", fields("same text", 10, 800, fr="stop"),
            {"determinism_hashes": ["h1", "h1", "h1"]})
        self.assertTrue(v["axes"]["determinism"]["identical"])
        v2 = co.scenario_verdict(
            "repeat", fields("same text", 10, 800, fr="stop"),
            {"determinism_hashes": ["h1", "h2", "h1"]})
        self.assertFalse(v2["axes"]["determinism"]["identical"])

    def test_early_stop_fails(self):
        v = co.scenario_verdict("distractor", fields("<|im_end|>", 1, 800,
                                                     fr="stop"),
                                {"expected_fields": {"title": "利润表"}})
        self.assertEqual(v["verdict"], "FAIL_EARLY_STOP")


if __name__ == "__main__":
    unittest.main()
