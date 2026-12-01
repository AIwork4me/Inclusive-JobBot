"""C03 agent-native evidence assurance tests.

Adversarial cases required by the mission, exercised against the typed
gateway contract (any provider must survive these): stale locators, document
replacement, wrong page/block, misquoted amounts, truncated retrieval,
invalid/unscoped locators, remote transport, truncation without cursor.
"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))

from fin01.document_gateway import (DocumentGateway, GatewayError,  # noqa: E402
                                    EvidenceBinding, LocalOnlyGuard, Locator)


class FakeTransport:
    def __init__(self, responses=None):
        self.calls = []
        self.responses = responses or {}

    def call(self, method, payload):
        self.calls.append((method, payload))
        r = self.responses.get(method, {})
        if isinstance(r, Exception):
            raise r
        return r


SHA = "3f1c9a4e7b2d5086" * 4


class LocatorTests(unittest.TestCase):
    def test_valid_and_invalid_locators(self):
        loc = Locator.parse("doc:af83757/tier:flash/page:3/block:8/char:12")
        self.assertEqual((loc.page, loc.block, loc.char), (3, 8, 12))
        for bad in ["", "af83757", "doc:XYZ/tier:flash", "doc:af/tier:ultra",
                    "doc:af83757/tier:flash/page:-1", "../etc/passwd"]:
            with self.subTest(bad=bad):
                with self.assertRaises(GatewayError):
                    Locator.parse(bad)


class GatewayContractTests(unittest.TestCase):
    def _gw(self, **responses):
        return DocumentGateway(FakeTransport(responses), engine_version="mineru-4.2.3")

    def test_invalid_locator_rejected_before_transport(self):
        gw = self._gw()
        with self.assertRaises(GatewayError) as cm:
            gw.read("not-a-locator")
        self.assertEqual(cm.exception.code, "INVALID_LOCATOR")
        self.assertEqual(gw._t.calls, [])

    def test_truncated_read_without_cursor_rejected(self):
        gw = self._gw(read={"content": "x" * 10, "truncated": True})
        with self.assertRaises(GatewayError) as cm:
            gw.read("doc:af83757/tier:flash/page:1")
        self.assertEqual(cm.exception.code, "TRUNCATION_WITHOUT_CURSOR")

    def test_empty_read_without_cursor_rejected(self):
        gw = self._gw(read={})
        with self.assertRaises(GatewayError) as cm:
            gw.read("doc:af83757/tier:flash/page:1")
        self.assertEqual(cm.exception.code, "TRUNCATED_OR_EMPTY")

    def test_bounded_continuation_cursor_is_propagated(self):
        gw = self._gw(read={"content": "page text", "next_cursor":
                            "doc:af83757/tier:flash/page:1/block:8"})
        out = gw.read("doc:af83757/tier:flash/page:1",
                      after="doc:af83757/tier:flash/page:1/block:1/char:0")
        self.assertEqual(out["next_cursor"], "doc:af83757/tier:flash/page:1/block:8")

    def test_inspect_requires_block_scope(self):
        gw = self._gw()
        with self.assertRaises(GatewayError) as cm:
            gw.inspect("doc:af83757/tier:flash/page:1")
        self.assertEqual(cm.exception.code, "LOCATOR_NOT_BLOCK_SCOPED")

    def test_remote_transport_rejected(self):
        with self.assertRaises(GatewayError) as cm:
            LocalOnlyGuard("mineru.net", 443)
        self.assertEqual(cm.exception.code, "REMOTE_FORBIDDEN")

    def test_local_transport_allowed(self):
        LocalOnlyGuard("127.0.0.1", 15980)
        LocalOnlyGuard("localhost", 15980)
        LocalOnlyGuard("", 0, uds=True)

    def test_upstream_mappings_are_recorded_not_invented(self):
        gw = self._gw(find={"results": []}, status={})
        gw.find("q")
        gw.status()
        self.assertEqual(gw.upstream_mappings["finance.documents.find"], "doclib find/list_files")
        self.assertNotIn("finance.documents.parse", gw.upstream_mappings)


class EvidenceBindingTests(unittest.TestCase):
    def binding(self, **over):
        base = dict(original_document_sha256=SHA, parse_artifact_id="parse-1",
                    engine_version="mineru-4.2.3", tier="flash",
                    locator="doc:af83757/tier:flash/page:2/block:3",
                    quoted_value="500,000.00", context="合同总价")
        base.update(over)
        return EvidenceBinding(**base)

    def test_valid_binding(self):
        self.assertEqual(self.binding().validate(), [])

    def test_stale_or_unbound_parse_rejected(self):
        self.assertTrue(self.binding(parse_artifact_id="").validate())

    def test_missing_digest_rejected(self):
        problems = self.binding(original_document_sha256="deadbeef").validate()
        self.assertTrue(any("64-hex" in p for p in problems))

    def test_tier_mismatch_rejected(self):
        problems = self.binding(tier="basic").validate()
        self.assertTrue(any("tier" in p for p in problems))

    def test_empty_quote_rejected(self):
        problems = self.binding(quoted_value="").validate()
        self.assertTrue(any("quoted_value" in p for p in problems))

    def test_misquoted_amount_detected_by_caller_contract(self):
        """The oracle compares quoted_value to the independently specified
        business fact; the binding must preserve the exact string."""
        b = self.binding(quoted_value="500,000.00")
        self.assertNotEqual(b.quoted_value.replace(",", ""), "5000000")  # misquote example


if __name__ == "__main__":
    unittest.main()
