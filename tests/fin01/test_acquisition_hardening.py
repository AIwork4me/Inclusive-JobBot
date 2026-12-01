"""A02 acquisition hardening: reproduce-first regression tests.

Part 1 (reproduce): the FIN01-03 downloader in scripts/fin001/acquire_datasets.py
is attacked through a local HTTP server and crafted archives; each test
records that the defect is real (the attack succeeds against the old code).
Part 2 (hardened): the same attack against src/fin01/acquisition.py must fail
closed.
"""

import http.server
import importlib.util
import pathlib
import sys
import threading
import unittest
import zipfile
from pathlib import Path

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from fin01 import acquisition as acq  # noqa: E402


def _load_old():
    spec = importlib.util.spec_from_file_location(
        "fin01_acq_v1", REPO / "scripts" / "fin001" / "acquire_datasets.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OLD = _load_old()


class RangeServer(http.server.BaseHTTPRequestHandler):
    """Minimal HTTP fixture: byte ranges, ETag, If-Range, 416."""

    # class-level payload knobs, set per test
    payload = b"x" * 1000
    etag = '"v1"'

    def do_GET(self):  # noqa: N802
        rng = self.headers.get("Range")
        ifr = self.headers.get("If-Range")
        total = len(type(self).payload)
        if rng and ifr and ifr != type(self).etag:
            # resource changed since the partial: full body
            body = type(self).payload
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", type(self).etag)
            self.end_headers()
            self.wfile.write(body)
            return
        if rng:
            try:
                start = int(rng.replace("bytes=", "").split("-")[0])
            except ValueError:
                start = -1
            if start >= total:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.end_headers()
                return
            body = type(self).payload[start:]
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{total-1}/{total}")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", type(self).etag)
            self.end_headers()
            self.wfile.write(body)
            return
        body = type(self).payload
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("ETag", type(self).etag)
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # noqa: N802
        pass


def start_server() -> tuple[int, type[RangeServer]]:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RangeServer)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv.server_address[1], srv.RequestHandlerClass


def url(port: int) -> str:
    return f"http://127.0.0.1:{port}/data.bin"


class ServerFixture(unittest.TestCase):
    def setUp(self):
        self.port, self.handler = start_server()
        self.handler.payload = b"x" * 1000
        self.handler.etag = '"v1"'

    def tearDown(self):
        # server thread is a daemon; nothing to stop deterministically here
        pass

    def fetch(self, url_str, dest, opener=None, **kw):
        import urllib.request
        opener = opener or (lambda req, timeout=60: urllib.request.urlopen(req, timeout=timeout))
        return acq.download(url_str, dest, opener, **kw)


class OldDownloaderDefects(ServerFixture):
    """Reproduce: each attack succeeds against the FIN01-03 downloader."""

    def test_d2_resume_without_if_range_concatenates_changed_resource(self):
        import tempfile, urllib.request
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            part = tmp / "a.bin.part"
            part.write_bytes(self.handler.payload[:300])
            self.handler.payload = b"y" * 1000  # upstream changed, same size
            self.handler.etag = '"v2"'
            digest, size = OLD.download(url(self.port), dest, expected_bytes=None)
            # the old downloader appends the NEW full-resource tail onto the
            # OLD partial -> a Frankenstein artifact accepted as success
            body = dest.read_bytes()
            self.assertEqual(body[:300], b"x" * 300)
            self.assertEqual(body[300:], b"y" * 700)
            self.assertEqual(size, 1000)

    def test_d3_416_silently_accepts_oversized_partial(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            part = tmp / "a.bin.part"
            part.write_bytes(b"z" * 5000)  # larger than the 1000-byte resource
            self.handler.payload = b"x" * 1000
            digest, size = OLD.download(url(self.port), dest, expected_bytes=None)
            # old code treats 416 as "complete" and finalizes 5000 corrupt bytes
            self.assertEqual(size, 5000)
            self.assertEqual(dest.read_bytes()[:5], b"zzzzz")

    def test_d1_existing_file_reused_without_digest_check(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            dest.write_bytes(b"garbage-but-1000-bytes" + b"g" * 978)
            digest, size = OLD.download(url(self.port), dest, expected_bytes=1000)
            # size matches -> old code reuses garbage and reports it as acquired
            self.assertEqual(size, 1000)
            self.assertEqual(dest.read_bytes()[:7], b"garbage")


class HardenedDownloader(ServerFixture):
    """The same attacks must fail closed on the A02 module."""

    def test_resume_with_if_range_restarts_on_change(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            part = tmp / "a.bin.part"
            part.write_bytes(b"x" * 300)
            self.handler.payload = b"y" * 1000
            self.handler.etag = '"v2"'
            r = self.fetch(url(self.port), dest, etag='"v1"')
            self.assertFalse(r.resumed)
            self.assertEqual(dest.read_bytes(), b"y" * 1000)

    def test_resume_without_known_etag_and_content_range_mismatch_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            part = tmp / "a.bin.part"
            part.write_bytes(b"x" * 300)
            # server continues at a different offset than the partial
            class BadOffset(RangeServer):
                def do_GET(self):  # noqa: N802
                    if self.headers.get("Range"):
                        self.send_response(206)
                        self.send_header("Content-Range", "bytes 999-999/1000")
                        self.send_header("Content-Length", "1")
                        self.end_headers()
                        self.wfile.write(b"x")
                        return
                    super().do_GET()
            self.handler.payload = b"x" * 1000
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), BadOffset)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            with self.assertRaises(acq.AcquisitionError):
                self.fetch(f"http://127.0.0.1:{srv.server_address[1]}/d", dest)

    def test_existing_file_failing_reverification_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            dest.write_bytes(b"garbage" + b"g" * 993)
            with self.assertRaises(acq.AcquisitionError):
                self.fetch(url(self.port), dest,
                           expected_bytes=1000,
                           expected_sha256="1" * 64)
            # not silently replaced either: explicit failure
            self.assertTrue(dest.exists())

    def test_existing_file_reuse_is_reverified_and_labelled(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            body = b"x" * 1000
            dest.write_bytes(body)
            import hashlib
            digest = hashlib.sha256(body).hexdigest()
            r = self.fetch(url(self.port), dest, expected_bytes=1000,
                           expected_sha256=digest, upstream_sha256=digest)
            self.assertTrue(r.reused_existing)
            self.assertTrue(r.validation["reverified"])
            self.assertEqual(r.sha256_source, "UPSTREAM_PUBLISHED")
            # locally-computed when no upstream digest corroborates
            r2 = self.fetch(url(self.port), dest, expected_bytes=1000, expected_sha256=digest)
            self.assertEqual(r2.sha256_source, "LOCALLY_COMPUTED")

    def test_digest_mismatch_preserves_part_and_never_finalizes(self):
        import tempfile, urllib.request
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dest = tmp / "a.bin"
            with self.assertRaises(acq.AcquisitionError):
                self.fetch(url(self.port), dest, expected_sha256="0" * 64)
            self.assertFalse(dest.exists())
            self.assertTrue(dest.with_name(dest.name + ".part").exists())


class CraftedArchiveTests(unittest.TestCase):
    def _zip(self, path: Path, members: dict):
        with zipfile.ZipFile(path, "w") as zf:
            for name, data in members.items():
                zf.writestr(name, data)

    def test_old_extractor_bomb_is_unbounded(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            z = tmp / "bomb.zip"
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("bomb.bin", b"\x00" * (40 << 20))  # 40 MiB of zeros
            info = zipfile.ZipFile(z).getinfo("bomb.bin")
            self.assertGreater(info.file_size // max(info.compress_size, 1), 1000)
            out = tmp / "out"
            OLD.safe_extract(z, out)  # succeeds: no cap in the old code
            self.assertEqual((out / "bomb.bin").stat().st_size, 40 << 20)

    def test_hardened_extractor_rejects_bomb(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            z = tmp / "bomb.zip"
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("bomb.bin", b"\x00" * (4 << 20))
            with self.assertRaises(acq.AcquisitionError):
                acq.safe_extract(z, tmp / "out", max_total_bytes=1024)

    def test_traversal_rejected_both(self):
        import tempfile
        for mod, fn in ((OLD, OLD.safe_extract), (acq, acq.safe_extract)):
            with self.subTest(mod=mod.__name__):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp = Path(tmp)
                    z = tmp / "t.zip"
                    self._zip(z, {"../escape.txt": b"x"})
                    with self.assertRaises((ValueError, acq.AcquisitionError)):
                        fn(z, tmp / "out")

    def test_hardened_rejects_colon_nul_reserved_names(self):
        import tempfile
        bad_names = ["C:/windows/evil.txt", "CON", "nul.txt", "a|b"]
        for name in bad_names:
            with self.subTest(name=repr(name)), tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                z = tmp / "t.zip"
                self._zip(z, {name: b"x"})
                with self.assertRaises((ValueError, acq.AcquisitionError)):
                    acq.safe_extract(z, tmp / "out")

    def test_safe_member_name_rejects_nul_defensively(self):
        # zipfile sanitizes NUL on this build, so the guard is unit-tested
        # directly rather than through a crafted archive.
        with self.assertRaises(acq.AcquisitionError):
            acq._safe_member_name("a\x00b")

    def test_hardened_rejects_extraction_into_reparse_containing_dir(self):
        # a symlink inside the target directory must abort extraction
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            z = tmp / "ok.zip"
            self._zip(z, {"a.txt": b"x"})
            out = tmp / "out"
            out.mkdir()
            link = out / "link"
            try:
                link.symlink_to(tmp / "elsewhere")
            except OSError:
                self.skipTest("symlinks unavailable")
            with self.assertRaises(acq.AcquisitionError):
                acq.safe_extract(z, out)

    def test_member_cap(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            z = tmp / "many.zip"
            self._zip(z, {f"f{i}.txt": b"x" for i in range(10)})
            with self.assertRaises(acq.AcquisitionError):
                acq.safe_extract(z, tmp / "out", max_members=5)


if __name__ == "__main__":
    unittest.main()
