"""FIN01.2 F01 regression witnesses (mission FIN01.2 section F01).

Ten witnesses pinning the corrected XBRL-aware voucher validator semantics.
Witnesses 1-9 use synthetic fixtures (no official sample bytes in the repo);
witness 10 runs the exact historical slot-23 instance when the official
package is extracted locally.

Each witness documents the historical defect it guards against (from
evidence/FIN001/FIN012/WAVE0_HISTORICAL_AUDIT.json and
F01_ARELLE_ADJUDICATION.json).
"""

import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))

from fin01.voucher_validation import (  # noqa: E402
    VoucherValidationError, check_instance, resolve_locator)

XSD = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:xbrli="http://www.xbrl.org/2003/instance"
           xmlns:einv="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv"
           targetNamespace="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv"
           elementFormDefault="qualified">
  <xs:import namespace="http://www.xbrl.org/2003/instance" schemaLocation="xbrl-instance.xsd"/>
  <xs:element name="DetailTuple" substitutionGroup="xbrli:tuple"/>
  <xs:element name="InnerTuple" substitutionGroup="xbrli:tuple"/>
  <xs:element name="Station" substitutionGroup="xbrli:item" type="xbrli:stringItemType"/>
  <xs:element name="TotalAmount" substitutionGroup="xbrli:item" type="xbrli:monetaryItemType"/>
</xs:schema>
"""

# minimal stand-in so the local import resolves (content is never type-checked)
XBRLI_STUB = """<?xml version="1.0"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           targetNamespace="http://www.xbrl.org/2003/instance"/>
"""

INSTANCE_TPL = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:einv="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv"
            xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <link:schemaRef xmlns:link="http://www.xbrl.org/2003/linkbase"
                  xlink:type="simple" xmlns:xlink="http://www.w3.org/1999/xlink"
                  xlink:href="{schema_ref}"/>
  <xbrli:context id="c1">
    <xbrli:entity><xbrli:identifier scheme="urn:fin012-witness">W-0001</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2026-12-02</xbrli:instant></xbrli:period>
  </xbrli:context>
  <xbrli:unit id="u1"><xbrli:measure>CNY</xbrli:measure></xbrli:unit>
{body}
</xbrli:xbrl>
"""

VALID_TUPLES = """  <einv:DetailTuple>
    <einv:Station contextRef="c1">HFE</einv:Station>
  </einv:DetailTuple>
  <einv:DetailTuple>
    <einv:Station contextRef="c1">CAN</einv:Station>
  </einv:DetailTuple>
  <einv:TotalAmount contextRef="c1" decimals="2" unitRef="u1">1130.00</einv:TotalAmount>
"""


class WitnessBase(unittest.TestCase):
    def _write(self, body: str, schema_ref: str = "witness.xsd",
               write_xsd: bool = True) -> pathlib.Path:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = pathlib.Path(self.tmp.name)
        if write_xsd:
            (d / "witness.xsd").write_text(XSD, encoding="utf-8")
            (d / "xbrl-instance.xsd").write_text(XBRLI_STUB, encoding="utf-8")
        p = d / "instance.xml"
        p.write_text(INSTANCE_TPL.format(schema_ref=schema_ref, body=body),
                     encoding="utf-8")
        return p


class W1ValidRepeatedTuples(WitnessBase):
    """Witness 1: repeated Tuple occurrences without contextRef are legitimate
    detail groups (the historical slot-23 false rejection)."""

    def test_repeated_tuples_valid(self):
        r = check_instance(self._write(VALID_TUPLES))
        self.assertEqual(r.errors, [])
        self.assertTrue(r.ok)
        self.assertEqual(r.tuple_occurrences, 2)
        self.assertTrue(r.taxonomy_resolved)


class W2InvalidTupleStructure(WitnessBase):
    """Witness 2: a Tuple containing an element the taxonomy does not declare
    is invalid structure (not blanket-accepted)."""

    def test_undeclared_tuple_child_rejected(self):
        body = """  <einv:DetailTuple>
    <einv:Station contextRef="c1">HFE</einv:Station>
    <einv:NotDeclared contextRef="c1">x</einv:NotDeclared>
  </einv:DetailTuple>
"""
        r = check_instance(self._write(body))
        self.assertFalse(r.ok)
        self.assertTrue(any("undeclared concept NotDeclared" in e for e in r.errors))

    def test_tuple_with_context_ref_rejected(self):
        r = check_instance(self._write(
            '  <einv:DetailTuple contextRef="c1">\n'
            '    <einv:Station contextRef="c1">HFE</einv:Station>\n  </einv:DetailTuple>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("carries contextRef" in e for e in r.errors))


class W3ValidNestedFacts(WitnessBase):
    """Witness 3: nested Tuples with inner facts enumerate and validate."""

    def test_nested_tuple_facts(self):
        body = """  <einv:DetailTuple>
    <einv:InnerTuple>
      <einv:Station contextRef="c1">HFE</einv:Station>
    </einv:InnerTuple>
    <einv:Station contextRef="c1">CAN</einv:Station>
  </einv:DetailTuple>
"""
        r = check_instance(self._write(body))
        self.assertEqual(r.errors, [])
        self.assertEqual(r.tuple_occurrences, 2)
        self.assertEqual(r.item_occurrences, 2)


class W4ConflictingDuplicateItems(WitnessBase):
    """Witness 4: duplicate Items (same concept+context+unit, P-equals
    parents) with different values remain a consistency error."""

    def test_inconsistent_duplicate_rejected(self):
        dup = VALID_TUPLES + ('  <einv:TotalAmount contextRef="c1" decimals="2"'
                              ' unitRef="u1">999.00</einv:TotalAmount>\n')
        r = check_instance(self._write(dup))
        self.assertFalse(r.ok)
        self.assertTrue(any("duplicate fact" in e for e in r.errors))

    def test_consistent_duplicate_allowed(self):
        dup = VALID_TUPLES + ('  <einv:TotalAmount contextRef="c1" decimals="2"'
                              ' unitRef="u1">1130.00</einv:TotalAmount>\n')
        r = check_instance(self._write(dup))
        self.assertEqual(r.errors, [])
        self.assertEqual(r.consistent_duplicate_items, 1)

    def test_same_concept_different_tuples_not_duplicates(self):
        """Station under two different Tuple occurrences with different values
        is NOT a duplicate pair (P-equality of parents fails)."""
        r = check_instance(self._write(VALID_TUPLES))
        self.assertEqual(r.errors, [])
        self.assertEqual(r.consistent_duplicate_items, 0)


class W5InvalidContext(WitnessBase):
    """Witness 5: unusable contexts and dangling references."""

    def test_dangling_context_ref(self):
        r = check_instance(self._write(
            '  <einv:Station contextRef="c99">HFE</einv:Station>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("unknown context 'c99'" in e for e in r.errors))

    def test_fact_without_context_ref(self):
        r = check_instance(self._write('  <einv:Station>HFE</einv:Station>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("no contextRef" in e for e in r.errors))

    def test_context_without_period(self):
        p0 = self._write('  <einv:Station contextRef="c1">HFE</einv:Station>\n')
        body = p0.read_text(encoding="utf-8").replace(
            '<xbrli:period><xbrli:instant>2026-12-02</xbrli:instant></xbrli:period>', '')
        p = p0.parent / "no_period.xml"
        p.write_text(body, encoding="utf-8")
        r = check_instance(p)
        self.assertFalse(r.ok)
        self.assertTrue(any("no usable period" in e for e in r.errors))


class W6InvalidUnit(WitnessBase):
    """Witness 6: unitRef must resolve to a declared unit; numeric facts need
    a unitRef (FIN01.1 never checked units at all)."""

    def test_unknown_unit_rejected(self):
        r = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="2" unitRef="uX">'
            '10.00</einv:TotalAmount>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("unknown unit 'uX'" in e for e in r.errors))

    def test_numeric_without_unit_rejected(self):
        r = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="2">10.00'
            '</einv:TotalAmount>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("has no unitRef" in e for e in r.errors))


class W7PrecisionNumericEdges(WitnessBase):
    """Witness 7: decimals=INF legal; NaN rejected; negative decimals enforced
    on the integer tail; non-integer decimals rejected (FIN01.1 rejected INF
    and accepted NaN - both wrong)."""

    def test_decimals_inf_legal(self):
        r = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="INF" unitRef="u1">'
            '1130.123456</einv:TotalAmount>\n'))
        self.assertEqual(r.errors, [])
        self.assertTrue(r.ok)

    def test_nan_rejected(self):
        r = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="2" unitRef="u1">'
            'NaN</einv:TotalAmount>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("non-finite" in e for e in r.errors))

    def test_negative_decimals_tail(self):
        # decimals="-3": value must be a multiple of 1000
        ok = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="-3" unitRef="u1">'
            '12000</einv:TotalAmount>\n'))
        bad = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="-3" unitRef="u1">'
            '12345</einv:TotalAmount>\n'))
        self.assertEqual(ok.errors, [])
        self.assertTrue(any("rounded to the declared" in e for e in bad.errors))

    def test_non_integer_decimals_rejected(self):
        r = check_instance(self._write(
            '  <einv:TotalAmount contextRef="c1" decimals="two" unitRef="u1">'
            '10.00</einv:TotalAmount>\n'))
        self.assertFalse(r.ok)
        self.assertTrue(any("non-integer decimals" in e for e in r.errors))


class W8SourceLocatorMismatch(WitnessBase):
    """Witness 8: recorded locators must re-resolve against the instance."""

    def test_resolve_and_mismatch(self):
        p = self._write(VALID_TUPLES)
        r = check_instance(p)
        self.assertIn("TotalAmount[1]", r.fact_locators)
        self.assertEqual(resolve_locator(p, "TotalAmount[1]"), "1130.00")
        with self.assertRaises(VoucherValidationError):
            resolve_locator(p, "TotalAmount[7]")
        with self.assertRaises(VoucherValidationError):
            resolve_locator(p, "NoSuchConcept[1]")


class W9XxeAndUntrustedReferences(WitnessBase):
    """Witness 9: DTD/entity injection refused before parse; remote schemaRef
    refused so taxonomy resolution stays local."""

    def test_dtd_refused(self):
        p = self._write(VALID_TUPLES)
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace(
            "?>\n", '?>\n<!DOCTYPE xbrli:xbrl [<!ENTITY xxe SYSTEM '
            '"file:///etc/passwd">]>\n', 1), encoding="utf-8")
        with self.assertRaises(VoucherValidationError):
            check_instance(p)

    def test_remote_schema_ref_rejected(self):
        p = self._write(VALID_TUPLES, schema_ref="http://evil.example/x.xsd")
        r = check_instance(p)
        self.assertFalse(r.ok)
        self.assertTrue(any("must stay local" in e for e in r.errors))


class W10ExactOriginalSlot23(unittest.TestCase):
    """Witness 10: the exact official instance of historical slot 23 passes
    the corrected validator with 2 Tuple occurrences (red-to-green closure;
    skips when the official package is not extracted locally)."""

    def test_slot23_green(self):
        repo = pathlib.Path(__file__).resolve().parents[3]
        roster = json.loads(
            (repo / "datasets/FIN001/roster/FIN011_DEV_ROSTER_60.json")
            .read_text(encoding="utf-8"))
        rel = roster["documents"][22]["path"]
        p = repo / rel
        lp = "\\\\?\\" + str(p.resolve()) if sys.platform == "win32" else str(p)
        if not os.path.exists(lp):
            self.skipTest("official slot-23 instance not extracted locally")
        r = check_instance(pathlib.Path(lp))
        self.assertEqual(r.errors, [], r.errors)
        self.assertTrue(r.ok)
        self.assertEqual(r.tuple_occurrences, 2)
        self.assertTrue(r.taxonomy_resolved)
        self.assertTrue(r.mof_namespaces)


if __name__ == "__main__":
    unittest.main()
