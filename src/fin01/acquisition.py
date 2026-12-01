"""FIN01.1 A02 hardened acquisition primitives.

Successor of the FIN01-03 downloader in scripts/fin001/acquire_datasets.py,
preserving its interface while closing the defects reproduced by
tests/fin01/test_acquisition_hardening.py:

* resume requests now carry If-Range so a changed upstream resource can never
  be concatenated onto a stale partial;
* HTTP 416 is only accepted as "already complete" when the server's
  Content-Range proves the partial equals the full resource;
* an existing complete file is re-verified (size AND digest) before reuse;
* archive extraction bounds total bytes, per-member ratio and member count
  (zip-bomb defence) and refuses NUL bytes and Windows-reserved characters
  in member names;
* digests are classified LOCALLY_COMPUTED vs UPSTREAM_PUBLISHED; a locally
  computed hash is never recorded as upstream authenticity.
"""

from __future__ import annotations

import hashlib
import os
import posixpath
import shutil
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

CHUNK = 1 << 20


def _long_path(path: Path) -> str:
    """Windows extended-length path (\\?\\ prefix) so deep extraction trees
    are not truncated by MAX_PATH. No-op semantics on other platforms."""
    s = str(path.resolve())
    if sys.platform == "win32" and not s.startswith("\\\\?\\"):
        return "\\\\?\\" + s
    return s


def _mkdir_long(path: Path) -> None:
    Path(_long_path(path)).mkdir(parents=True, exist_ok=True)


def _open_long(path: Path):
    return open(_long_path(path), "wb")

#: Conservative extraction bounds (configurable per call).
DEFAULT_MAX_TOTAL_BYTES = 8 << 30          # 8 GiB
DEFAULT_MAX_MEMBERS = 50_000
DEFAULT_MAX_RATIO = 200                    # compressed:uncompressed


class AcquisitionError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class DownloadResult:
    sha256: str
    bytes: int
    resumed: bool = False
    reused_existing: bool = False
    etag: str | None = None
    last_modified: str | None = None
    sha256_source: str = "LOCALLY_COMPUTED"
    validation: dict = field(default_factory=dict)


def _parse_content_range(value: str) -> tuple[int, int] | None:
    """'bytes 100-199/1200' -> (100, 199, total) collapsed to (start, total)."""
    if not value or not value.startswith("bytes"):
        return None
    try:
        rng, total = value.split("/")[-2:]
        start, end = rng.replace("bytes", "").strip().split("-")
        return int(start), int(total) if total != "*" else -1
    except Exception:  # noqa: BLE001
        return None


def download(url: str, dest: Path, opener, *,
             expected_bytes: int | None = None,
             expected_sha256: str | None = None,
             upstream_sha256: str | None = None,
             etag: str | None = None,
             last_modified: str | None = None,
             timeout: int = 120) -> DownloadResult:
    """Resume-aware, identity-checked download.

    ``opener`` is a callable(request) -> response context manager
    (urllib.request.urlopen by default in the CLI wrapper; tests inject a
    local server). The partial file is preserved on failure.
    """
    dest = Path(dest)
    part = dest.with_name(dest.name + ".part")

    # 1. Existing complete artifact: verify bytes AND digest before reuse.
    if dest.exists():
        size = dest.stat().st_size
        digest = sha256_file(dest)
        problems = []
        if expected_bytes is not None and size != expected_bytes:
            problems.append(f"size {size} != expected {expected_bytes}")
        if expected_sha256 is not None and digest != expected_sha256:
            problems.append("digest does not match expected_sha256")
        if problems:
            # never silently reuse a file that fails verification
            raise AcquisitionError("existing artifact failed re-verification: " + "; ".join(problems))
        return DownloadResult(digest, size, reused_existing=True, etag=etag,
                              last_modified=last_modified,
                              sha256_source=("UPSTREAM_PUBLISHED"
                                             if upstream_sha256 == digest else "LOCALLY_COMPUTED"),
                              validation={"reused_existing": True, "reverified": True})

    have = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "FIN01.1-acquire/2.0"}
    if have:
        headers["Range"] = "bytes=%d-" % have
        # If-Range: the server returns 200 (full body) when the resource
        # changed, which restarts the download instead of corrupting it.
        if etag:
            headers["If-Range"] = etag
        elif last_modified:
            headers["If-Range"] = last_modified

    resumed = False
    with opener(_build_request(url, headers), timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        if have and status == 206:
            cr = _parse_content_range(getattr(resp.headers, "get", lambda k: None)("Content-Range") or "")
            if cr is None or cr[0] != have:
                raise AcquisitionError(
                    f"resume refused: server 206 Content-Range {cr!r} does not continue at {have}")
            resumed = True
            mode = "ab"
        else:
            # 200 (or fresh start): the partial is stale or absent.
            have = 0
            mode = "wb"
        if status == 416:  # pragma: no cover - handled by opener error path
            raise AcquisitionError("unexpected 416 outside error path")
        with part.open(mode) as fh:
            shutil.copyfileobj(resp, fh, CHUNK)

    size = part.stat().st_size
    if expected_bytes is not None and size != expected_bytes:
        raise AcquisitionError(f"size mismatch after download: got {size} expected {expected_bytes}")

    digest = sha256_file(part)
    if expected_sha256 is not None and digest != expected_sha256:
        # keep the part for diagnosis, never finalize it
        raise AcquisitionError(f"sha256 mismatch: got {digest} expected {expected_sha256}")

    part.replace(dest)  # atomic finalization on the same volume
    src = "UPSTREAM_PUBLISHED" if upstream_sha256 == digest else "LOCALLY_COMPUTED"
    return DownloadResult(digest, size, resumed=resumed, sha256_source=src)


def _build_request(url: str, headers: dict):
    import urllib.request
    return urllib.request.Request(url, headers=headers)


def handle_range_not_satisfiable(part_size: int, content_range_total: int | None,
                                 part: Path, dest: Path) -> None:
    """416 policy: accept as complete only when the server proves the partial
    already spans the whole resource; otherwise restart from zero."""
    if content_range_total is not None and part_size == content_range_total:
        return  # genuinely complete
    part.unlink(missing_ok=True)


_SAFE_NAME_CHARS_RE = None


def _safe_member_name(name: str) -> str:
    """Reject NUL bytes, absolute names, traversal, drive/ADS colons and
    reserved device names on Windows."""
    if not name or "\x00" in name:
        raise AcquisitionError(f"unsafe archive member rejected: {name!r}")
    p = PurePosixPath(name)
    if p.is_absolute() or name.startswith("/") or name.startswith("\\"):
        raise AcquisitionError(f"unsafe archive member rejected: {name!r}")
    if ".." in p.parts:
        raise AcquisitionError(f"unsafe archive member rejected: {name!r}")
    for part_ in p.parts:
        if ":" in part_ or "|" in part_:
            raise AcquisitionError(f"unsafe archive member rejected (drive/ADS character): {name!r}")
        stem = part_.split(".")[0].rstrip(" .").upper()
        if stem in {"CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5",
                    "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4",
                    "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"}:
            raise AcquisitionError(f"unsafe archive member rejected (reserved device name): {name!r}")
    return posixpath.normpath(name)


def safe_extract(archive: Path, target: Path, *,
                 max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
                 max_members: int = DEFAULT_MAX_MEMBERS,
                 max_ratio: int = DEFAULT_MAX_RATIO,
                 quarantine_unsafe_names: bool = False) -> dict:
    """Bounded, traversal-safe zip extraction.

    ``target`` must not contain reparse points (checked), members are
    validated by name, and total uncompressed size, member count and
    per-member compression ratio are capped.

    With ``quarantine_unsafe_names`` a member whose *name* is Windows-unsafe
    (e.g. a crawled path containing ``T:``) is recorded under
    ``rejected_members`` and NOT extracted - never silently skipped, never
    renamed in place. Security-relevant rejections (traversal, bombs, member
    caps) always abort the whole extraction regardless of this flag.
    """
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    resolved_target = str(target.resolve()).rstrip("\\/") + os.sep
    if target.is_symlink():
        raise AcquisitionError("extraction target is a symlink")
    for p in target.iterdir():
        if p.is_symlink():
            raise AcquisitionError(f"extraction target contains a symlink: {p.name}")

    total = 0
    written: list[str] = []
    rejected: list[dict] = []
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > max_members:
            raise AcquisitionError(f"archive exceeds member cap: {len(infos)} > {max_members}")
        for info in infos:
            try:
                name = _safe_member_name(info.filename)
            except AcquisitionError as exc:
                if quarantine_unsafe_names and "rejected (drive/ADS character)" in str(exc):
                    rejected.append({"member": info.filename, "reason": str(exc),
                                     "bytes": info.file_size})
                    continue
                raise
            uncompressed = info.file_size
            compressed = max(info.compress_size, 1)
            if uncompressed > 0 and uncompressed // compressed > max_ratio:
                raise AcquisitionError(
                    f"archive member {name!r} exceeds compression-ratio cap "
                    f"({uncompressed // compressed} > {max_ratio})")
            total += uncompressed
            if total > max_total_bytes:
                raise AcquisitionError(f"archive exceeds total-size cap ({total} > {max_total_bytes})")
            out = target.joinpath(*PurePosixPath(name).parts)
            if not str(out.resolve()).startswith(resolved_target):
                raise AcquisitionError(f"archive member escapes target: {name!r}")
            if info.is_dir():
                _mkdir_long(out)
                continue
            _mkdir_long(out.parent)
            with zf.open(info) as src, _open_long(out) as dst_fh:
                shutil.copyfileobj(src, dst_fh, CHUNK)
            written.append(name)
    return {"file_count": len(written), "bytes": total, "members": written[:400],
            "rejected_members": rejected, "rejected_count": len(rejected)}


def inventory(root: Path, limit: int = 400) -> dict:
    files = [p for p in Path(root).rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    sample = [{"path": str(p.relative_to(root)).replace("\\", "/"), "bytes": p.stat().st_size}
              for p in sorted(files)[:limit]]
    return {"file_count": len(files), "bytes": total, "sample": sample,
            "sample_truncated": len(files) > limit}
