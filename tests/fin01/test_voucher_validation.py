"""A03 voucher instance validation tests. Fixtures are synthetic, built from
the published standard structure with fictitious identities - no official
sample bytes are copied into the repository."""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

from fin01.voucher_validation import VoucherValidationError, check_instance  # noqa: E402

INSTANCE = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
            xmlns:einv="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv"
            xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <xbrli:context id="c1">
    <xbrli:entity><xbrli:identifier scheme="urn:fin011-synthetic">SYN-0001</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2026-11-30</xbrli:instant></xbrli:period>
  </xbrli:context>
  <xbrli:unit id="u1"><xbrli:measure>CNY</xbrli:measure></xbrli:unit>
  <einv:TotalAmount contextRef="c1" decimals="2" unitRef="u1">1130.00</einv:TotalAmount>
  <einv:TaxAmount contextRef="c1" decimals="2" unitRef="u1">130.00</einv:TaxAmount>
</xbrli:xbrl>
"""


class VoucherValidationTests(unittest.TestCase):
    def _write(self, text: str) -> pathlib.Path:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = pathlib.Path(self.tmp.name) / "instance.xml"
        p.write_text(text, encoding="utf-8")
        return p

    def test_valid_synthetic_instance_passes(self):
        r = check_instance(self._write(INSTANCE))
        self.assertEqual(r.errors, [])
        self.assertTrue(r.ok)
        self.assertEqual(r.facts, 2)
        self.assertEqual(len(r.mof_namespaces), 1)
        self.assertEqual(len(r.amount_facts), 2)

    def test_missing_mof_namespace_rejected(self):
        bad = INSTANCE.replace('xmlns:einv="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv"',
                               'xmlns:einv="http://example.invalid/einv"')
        r = check_instance(self._write(bad))
        self.assertFalse(r.ok)
        self.assertTrue(any("xbrl.mof.gov.cn" in e for e in r.errors))

    def test_precision_violation_rejected(self):
        bad = INSTANCE.replace('decimals="2" unitRef="u1">1130.00',
                               'decimals="2" unitRef="u1">1130.001')
        r = check_instance(self._write(bad))
        self.assertFalse(r.ok)
        self.assertTrue(any("fractional digits" in e for e in r.errors))

    def test_dtd_and_external_entities_rejected(self):
        bad = INSTANCE.replace(
            '?>\n',
            '?>\n<!DOCTYPE xbrli:xbrl [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>\n', 1)
        with self.assertRaises(VoucherValidationError):
            check_instance(self._write(bad))

    def test_malformed_xml_rejected(self):
        with self.assertRaises(VoucherValidationError):
            check_instance(self._write("<not-xml"))

    def test_non_xbrl_root_rejected(self):
        # rebinding the root element to a foreign namespace: the root is not
        # an XBRL instance element even though children remain bound
        bad = INSTANCE.replace("<xbrli:xbrl ", "<foo:bar xmlns:foo=\"http://example.invalid/foo\" ", 1)
        bad = bad.replace("</xbrli:xbrl>", "</foo:bar>")
        r = check_instance(self._write(bad))
        self.assertFalse(r.ok)
        self.assertTrue(any("not an XBRL instance" in e for e in r.errors))

    def test_duplicate_fact_rejected(self):
        dup = INSTANCE.replace(
            "</xbrli:xbrl>",
            '  <einv:TotalAmount contextRef="c1" decimals="2" unitRef="u1">999.00</einv:TotalAmount>\n</xbrli:xbrl>')
        r = check_instance(self._write(dup))
        self.assertFalse(r.ok)
        self.assertTrue(any("duplicate fact" in e for e in r.errors))

    def test_official_sample_if_present_locally(self):
        """If the official packages exist under .runtime, run the checks
        against a real sample instance (never committed)."""
        root = pathlib.Path(__file__).resolve().parents[2] / ".runtime" / "fin001" / "official" / "cn_voucher_standards"
        samples = []
        for z in root.glob("*.zip.extracted"):
            for p in z.rglob("*.xml"):
                try:
                    head = p.read_text(encoding="utf-8", errors="replace")[:600]
                except OSError:
                    continue  # MAX_PATH-deep members; readable via \\?\ in the validator caller
                if "<xbrli:xbrl" in head:
                    samples.append(p)
        if not samples:
            self.skipTest("official packages not extracted locally")
        r = check_instance(samples[0])
        self.assertTrue(r.ok, r.errors)
        self.assertGreater(r.facts, 0)
        self.assertTrue(r.mof_namespaces)


if __name__ == "__main__":
    unittest.main()
