"""Witness tests for the IJ-NANO-14A trusted final-answer parser.

Each rejection class of the frozen contract
(docs/IJNANO_14A_OUTPUT_PROTOCOL_CONTRACT.md v1) gets witnesses.
CPU-only; no model, no network.
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmarks.ij_nano.n14a.final_answer_parser import (
    AMBIGUOUS_BOUNDARY, DUPLICATE_KEYS, EMPTY, FinalAnswerParser,
    INVALID_IDENTIFIER, MISSING_FIELD, MULTIPLE_ANSWERS, NON_FINITE,
    OK, TRUNCATED_AS_COMPLETE, UNKNOWN_FIELD, UNSUPPORTED_REPRESENTATION)

JSON_REP = {
    "type": "json_schema",
    "schema": {
        "type": "object",
        "properties": {"code": {"type": "string"},
                       "is_error": {"type": "boolean"}},
        "required": ["code"],
    },
    "identifier_fields": ["code"],
}
DSL_REP = {"type": "compact_dsl",
           "line_pattern": r"^(SET|MOVE|ESC)[a-z_]*:[A-Za-z0-9_.:\-]+$"}


class JsonSchemaWitnesses(unittest.TestCase):
    def setUp(self):
        self.p = FinalAnswerParser(JSON_REP)

    def test_ok_bare_object(self):
        r = self.p.parse('{"code": "E_TIMEOUT", "is_error": true}')
        self.assertTrue(r.ok)
        self.assertEqual(r.value["code"], "E_TIMEOUT")
        self.assertEqual(r.boundary, "bare-object")

    def test_ok_fenced(self):
        r = self.p.parse('Explanation:\n```json\n{"code": "E_AUTH"}\n```\n')
        self.assertTrue(r.ok)
        self.assertEqual(r.boundary, "fenced")

    def test_ok_tagged(self):
        r = self.p.parse('<final_answer>{"code": "E_AUTH"}</final_answer>')
        self.assertTrue(r.ok)
        self.assertEqual(r.boundary, "tagged")

    def test_multiple_answers_rejected(self):
        r = self.p.parse('```json\n{"code": "a"}\n```\n and \n'
                         '```json\n{"code": "b"}\n```')
        self.assertEqual(r.parse_class, MULTIPLE_ANSWERS)

    def test_ambiguous_boundary_rejected(self):
        # JSON-like braces in free prose without any declared boundary
        r = self.p.parse('The answer is {"code": "E_AUTH"} as shown above.')
        self.assertEqual(r.parse_class, AMBIGUOUS_BOUNDARY)

    def test_empty_and_none(self):
        self.assertEqual(self.p.parse("").parse_class, EMPTY)
        self.assertEqual(self.p.parse(None).parse_class, EMPTY)

    def test_duplicate_keys_rejected(self):
        r = self.p.parse('{"code": "a", "code": "b"}')
        self.assertEqual(r.parse_class, DUPLICATE_KEYS)

    def test_truncated_as_complete_rejected(self):
        r = self.p.parse('{"code": "E_TI')
        self.assertEqual(r.parse_class, TRUNCATED_AS_COMPLETE)

    def test_unknown_and_missing_fields(self):
        r = self.p.parse('{"code": "a", "extra": 1, "other": 2}')
        self.assertEqual(r.parse_class, UNKNOWN_FIELD)
        self.assertIn("unknown fields", r.violations[0])
        r2 = self.p.parse('{"is_error": true}')
        self.assertEqual(r2.parse_class, MISSING_FIELD)

    def test_invalid_identifier_rejected(self):
        r = self.p.parse('{"code": "- **DOC-001**"}')
        self.assertEqual(r.parse_class, INVALID_IDENTIFIER)

    def test_non_finite_rejected(self):
        r = self.p.parse('{"code": "a", "is_error": NaN}')
        self.assertEqual(r.parse_class, NON_FINITE)


class DslWitnesses(unittest.TestCase):
    def setUp(self):
        self.p = FinalAnswerParser(DSL_REP)

    def test_ok_lines(self):
        r = self.p.parse("MOVE:cart:sku-1\nSET:total:42")
        self.assertTrue(r.ok)
        self.assertEqual(r.value, ["MOVE:cart:sku-1", "SET:total:42"])

    def test_unsupported_line_rejected(self):
        r = self.p.parse("- **DOC-001** with markdown decoration")
        self.assertEqual(r.parse_class, UNSUPPORTED_REPRESENTATION)

    def test_reasoning_fragment_never_parses(self):
        # prose "reasoning" has no declared boundary -> never OK
        r = self.p.parse("Let me think: the fallback is MOVE:a:b "
                         "because the primary failed.")
        self.assertFalse(r.ok)
        self.assertEqual(r.parse_class, UNSUPPORTED_REPRESENTATION)


class ContractGuards(unittest.TestCase):
    def test_unsupported_representation_type_rejected_at_init(self):
        with self.assertRaises(ValueError):
            FinalAnswerParser({"type": "yaml"})

    def test_identity_pinned(self):
        self.assertEqual(FinalAnswerParser.identity,
                         "ij_nano.14A.final_answer_parser@1")


if __name__ == "__main__":
    unittest.main()
