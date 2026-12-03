"""C02 + v1.2 A01/A02 oracle tests.

A01 negative regressions (each was a v1 false positive or must be rejected):
digits-collapse, decimal-shift, sign, substring, wrong-field, wrong-currency,
row/column misalignment. A02: no vacuous PASS paths, mutation detection.
"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "fin001"))

import vlm_content_oracle as co  # noqa: E402

TABLE_MD = """## 利润表

| 项目 | 金额 |
| --- | --- |
| 营业收入 | 12,345,678.90 |
| 净利润 | 987,654.32 |
| 合计 | 13,333,333.22 |
"""

GOOD_FIELDS = {"title": "利润表"}


def fields(text, ctok, mtok=800, fr=None):
    return {"text": text, "completion_tokens": ctok, "max_tokens": mtok,
            "finish_reason": fr}


class A01AmountIntegrityTests(unittest.TestCase):
    def test_digits_collapse_rejected(self):
        # v1 digits-only canon made '1234.56' match text containing '123456'
        r = co.check_amounts("total 123456 units", ["1234.56"])
        self.assertFalse(r["all_present"])

    def test_decimal_shift_rejected(self):
        # '100.00' vs '1000.0': both collapse to digits '10000' in v1
        r = co.check_amounts("balance 1000.0", ["100.00"])
        self.assertFalse(r["all_present"])

    def test_sign_matters(self):
        r = co.check_amounts("adjustment -500.00", ["500.00"])
        self.assertFalse(r["all_present"])
        self.assertIn("WRONG SIGN", r["reasons"]["500.00"])
        self.assertTrue(co.check_amounts("adjustment -500.00", ["-500.00"])["all_present"])

    def test_substring_rejected(self):
        r = co.check_amounts("subtotal 2100.00", ["100.00"])
        self.assertFalse(r["all_present"])

    def test_wrong_field_binding(self):
        text = "预算 500.00 元；实际支出 480.00 元"
        r = co.check_amounts(text, [{"value": "500.00", "field": "实际支出"}])
        self.assertFalse(r["all_present"])
        r2 = co.check_amounts(text, [{"value": "480.00", "field": "实际支出"}])
        self.assertTrue(r2["all_present"])

    def test_wrong_currency_binding(self):
        r = co.check_amounts("amount $500.00", [{"value": "500.00", "currency": "CNY"}])
        self.assertFalse(r["all_present"])
        r2 = co.check_amounts("amount ¥500.00", [{"value": "500.00", "currency": "CNY"}])
        self.assertTrue(r2["all_present"])

    def test_row_misalignment_detected(self):
        # 987,654.32 sits on the 净利润 row, not on 营业收入
        r = co.check_amounts(TABLE_MD, [{"value": "987,654.32", "row_label": "营业收入"}])
        self.assertFalse(r["all_present"])
        r2 = co.check_amounts(TABLE_MD, [{"value": "987,654.32", "row_label": "净利润"}])
        self.assertTrue(r2["all_present"])

    def test_legal_format_conversions_accepted(self):
        r = co.check_amounts("总计 1 234 567,89 元", ["1,234,567.89"])
        self.assertTrue(r["all_present"])
        r2 = co.check_amounts("income 12,345,678.90", ["12345678.90"])
        self.assertTrue(r2["all_present"])

    def test_numeric_semantic_change_rejected(self):
        r = co.check_amounts("合计 13,333,333.99", ["13,333,333.22"])
        self.assertFalse(r["all_present"])


class A02VerdictHardeningTests(unittest.TestCase):
    def test_empty_oracle_fails(self):
        v = co.scenario_verdict("x", fields(TABLE_MD, 100, 800, fr="stop"), {})
        self.assertEqual(v["verdict"], "FAIL_NO_ORACLE")

    def test_finish_only_opt_in(self):
        v = co.scenario_verdict("probe", fields("ok", 5, 800, fr="stop"),
                                {"finish_only": True})
        self.assertEqual(v["verdict"], "PASS")
        v2 = co.scenario_verdict("probe", fields("ok", 5, 800, fr="length"),
                                 {"finish_only": True})
        self.assertEqual(v2["verdict"], "NOT_ASSESSABLE_TRUNCATED")

    def test_server_truncation_not_pass(self):
        v = co.scenario_verdict("x", fields(TABLE_MD, 50, 800, fr="content_filter"),
                                {"expected_fields": GOOD_FIELDS})
        self.assertEqual(v["verdict"], "NOT_ASSESSABLE_TRUNCATED")

    def test_unknown_finish_not_pass(self):
        v = co.scenario_verdict("x", fields(TABLE_MD, 50, 800, fr=None),
                                {"expected_fields": GOOD_FIELDS})
        self.assertNotEqual(v["verdict"], "PASS")

    def test_table_structure_required_even_with_cells(self):
        ragged = "| a | b |\n| --- |\n| 1 | 2 |\n| 3 |\n"
        v = co.scenario_verdict("t", fields(ragged, 40, 800, fr="stop"),
                                {"required_cells": ["1"]})
        self.assertEqual(v["verdict"], "FAIL_CONTENT")
        self.assertIn("table-structure", v["reason"])

    def test_cell_coordinates(self):
        v = co.scenario_verdict("t", fields(TABLE_MD, 40, 800, fr="stop"),
                                {"cell_coordinates": [
                                    {"row": "净利润", "col": "金额", "value": "987,654.32"}]})
        self.assertEqual(v["verdict"], "PASS")
        v2 = co.scenario_verdict("t", fields(TABLE_MD, 40, 800, fr="stop"),
                                 {"cell_coordinates": [
                                     {"row": "净利润", "col": "金额", "value": "12,345,678.90"}]})
        self.assertEqual(v2["verdict"], "FAIL_CONTENT")

    def test_page_coverage_single_keyword_insufficient(self):
        # two-page doc, only page-1 sentinel present -> coverage FAIL
        text = "第一页专用哨兵 alpha\n| 项目 | 金额 |\n| --- | --- |\n| x | 1 |\n"
        v = co.scenario_verdict("mp", fields(text, 200, 800, fr="stop"),
                                {"page_sentinels": ["第一页专用哨兵 alpha",
                                                    "第二页专用哨兵 beta"]})
        self.assertEqual(v["verdict"], "FAIL_CONTENT")
        self.assertIn("pages", v["reason"])


class A02MutationTests(unittest.TestCase):
    """Mutate a known-good answer; every mutation must be detected."""

    GOLDEN = TABLE_MD + "\n货币：人民币（CNY）\n备注：第一页专用哨兵 alpha 第二页专用哨兵 beta\n"
    ORACLE = {
        "expected_fields": {"title": "利润表"},
        "expected_amounts": [{"value": "12,345,678.90", "row_label": "营业收入"},
                              {"value": "987,654.32", "row_label": "净利润"},
                              "13,333,333.22"],
        "required_cells": ["营业收入", "合计"],
        "cell_coordinates": [{"row": "合计", "col": "金额", "value": "13,333,333.22"}],
        "page_sentinels": ["第一页专用哨兵 alpha", "第二页专用哨兵 beta"],
    }

    def verdict(self, text):
        return co.scenario_verdict("mut", fields(text, 300, 800, fr="stop"),
                                   self.ORACLE)["verdict"]

    def test_golden_passes(self):
        self.assertEqual(self.verdict(self.GOLDEN), "PASS")

    def test_mut_delete_key_field(self):
        m = self.GOLDEN.replace("## 利润表", "## 报表")
        self.assertNotEqual(self.verdict(m), "PASS")

    def test_mut_modify_amount(self):
        m = self.GOLDEN.replace("987,654.32", "987,654.99")
        self.assertNotEqual(self.verdict(m), "PASS")

    def test_mut_swap_table_rows(self):
        m = self.GOLDEN.replace(
            "| 营业收入 | 12,345,678.90 |\n| 净利润 | 987,654.32 |",
            "| 净利润 | 12,345,678.90 |\n| 营业收入 | 987,654.32 |")
        # values exist but row binding breaks
        self.assertNotEqual(self.verdict(m), "PASS")

    def test_mut_swap_columns(self):
        m = self.GOLDEN.replace(
            "| 项目 | 金额 |", "| 金额 | 项目 |").replace(
            "| 营业收入 | 12,345,678.90 |", "| 12,345,678.90 | 营业收入 |")
        self.assertNotEqual(self.verdict(m), "PASS")

    def test_mut_truncate_page(self):
        m = self.GOLDEN.replace(" 第二页专用哨兵 beta", "")
        self.assertNotEqual(self.verdict(m), "PASS")

    def test_mut_truncate_output(self):
        v = co.scenario_verdict(
            "mut", fields(self.GOLDEN[:len(self.GOLDEN) // 2], 800, 800, fr=None),
            self.ORACLE)
        self.assertEqual(v["verdict"], "NOT_ASSESSABLE_TRUNCATED")


class SpecialTokenAndMidContentTests(unittest.TestCase):
    def test_special_tokens_stripped_before_classification(self):
        # regression: '<|txt_contd_src|>...</p><|im_end|>' tails used to trip
        # the pipe heuristic as SERIALIZATION_SUSPECT
        txt = ("金额：30,990.74" + chr(10) + "本回单为虚构研究样例。<|txt_contd_src|>"
               + chr(10) + "</p>" + chr(10) + "</p><|im_end|>")
        f = co.classify_finish({"text": txt, "completion_tokens": 115,
                                "max_tokens": 4096, "finish_reason": "stop"})
        self.assertNotEqual(f["class"], "SERIALIZATION_SUSPECT")

    def test_eos_mid_number_classified(self):
        txt = "项目名称 金额（元） 税率" + chr(10) + "咨询服务费 14,757.27 13"
        f = co.classify_finish({"text": txt, "completion_tokens": 227,
                                "max_tokens": 4096, "finish_reason": "stop"})
        self.assertEqual(f["class"], "EOS_MID_CONTENT")

    def test_eos_mid_content_fails_verdict(self):
        v = co.scenario_verdict("x",
                                {"text": "咨询 14,757.27 13", "completion_tokens": 227,
                                 "max_tokens": 4096, "finish_reason": "stop"},
                                {"expected_fields": {"t": "咨询"}})
        self.assertEqual(v["verdict"], "FAIL_EOS_MID_CONTENT")


if __name__ == "__main__":
    unittest.main()


class HtmlTableParsingTests(unittest.TestCase):
    """A12.4: official otsl2html output must be assessed like pipe tables."""

    def test_html_table_structural_ok(self):
        html = ("<table><tr><td>项目</td><td>本期</td></tr>"
                "<tr><td>一、营业收入</td><td>12,345,678.90</td></tr>"
                "<tr><td>减：营业成本</td><td>9,876,543.21</td></tr></table>")
        r = co.check_tables(html, required_cells=["12,345,678.90"])
        self.assertTrue(r["tables_found"] >= 1)
        self.assertTrue(r["structural_ok"])
        self.assertTrue(r["all_cells_present"])

    def test_html_table_missing_cell_detected(self):
        html = ("<table><tr><td>项目</td><td>本期</td></tr>"
                "<tr><td>一、营业收入</td><td>0.00</td></tr></table>")
        r = co.check_tables(html, required_cells=["12,345,678.90"])
        self.assertFalse(r["all_cells_present"])

    def test_html_single_row_not_structural(self):
        html = "<table><tr><td>only header</td></tr></table>"
        r = co.check_tables(html, required_cells=[])
        self.assertFalse(r["structural_ok"])
