"""FIN01.2 F06.4 cache-isolation tests - the six mission scenarios."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))

from fin01.cache_isolation import (  # noqa: E402
    Locator, ParseIdentity, StaleCacheError, TierMismatchError,
    locator_resolves, validate_reuse)


def ident(tier="standard", doc="a" * 64, models=None, backend=None,
          pages=(None, None), engine="mineru-4.2.3", config=None):
    return ParseIdentity(
        doc_sha256=doc, engine=engine, requested_tier=tier,
        effective_tier=tier, page_range=pages,
        model_digests=models or {"layout": "m1", "ocr": "m2"},
        backend_profile=backend or {"ep": "AMDGPU"},
        parse_config=config or {"lang": "ch"})


class CacheIsolationTests(unittest.TestCase):
    def test_flash_cannot_masquerade_as_standard(self):
        with self.assertRaises(TierMismatchError):
            validate_reuse(ident("flash"), ident("standard"))

    def test_basic_cannot_masquerade_as_advanced(self):
        with self.assertRaises(TierMismatchError):
            validate_reuse(ident("basic"), ident("advanced"))

    def test_changed_source_invalidates(self):
        with self.assertRaises(StaleCacheError):
            validate_reuse(ident("standard", doc="a" * 64),
                           ident("standard", doc="b" * 64))

    def test_changed_model_requires_requalification(self):
        with self.assertRaises(StaleCacheError):
            validate_reuse(ident("standard", models={"layout": "m1", "ocr": "m2"}),
                           ident("standard", models={"layout": "m9", "ocr": "m2"}))

    def test_changed_backend_requires_requalification(self):
        with self.assertRaises(StaleCacheError):
            validate_reuse(ident("standard", backend={"ep": "AMDGPU"}),
                           ident("standard", backend={"ep": "CPU"}))

    def test_partial_cannot_satisfy_full(self):
        with self.assertRaises(StaleCacheError):
            validate_reuse(ident("standard", pages=(1, 3)),
                           ident("standard", pages=(None, None)))

    def test_full_satisfies_subrange(self):
        validate_reuse(ident("standard", pages=(None, None)),
                       ident("standard", pages=(2, 3)))

    def test_wider_partial_rejected(self):
        with self.assertRaises(StaleCacheError):
            validate_reuse(ident("standard", pages=(1, 3)),
                           ident("standard", pages=(1, 5)))

    def test_same_identity_valid(self):
        validate_reuse(ident(), ident())

    def test_cache_keys_differ_across_tiers(self):
        self.assertNotEqual(ident("flash").cache_key(),
                            ident("standard").cache_key())

    def test_advanced_locator_not_on_basic_artifact(self):
        loc = Locator(doc_sha256="a" * 64, tier="advanced", page=1, block=2)
        self.assertTrue(locator_resolves(loc, ident("advanced", doc="a" * 64)))
        self.assertFalse(locator_resolves(loc, ident("basic", doc="a" * 64)))
        self.assertFalse(locator_resolves(loc, ident("advanced", doc="c" * 64)))

    def test_locator_render_roundtrip_fields(self):
        loc = Locator(doc_sha256="ab" * 32, tier="standard", page=4, block=7)
        s = loc.render()
        self.assertIn("tier:standard", s)
        self.assertIn("page:4", s)
        self.assertIn("block:7", s)


if __name__ == "__main__":
    unittest.main()
