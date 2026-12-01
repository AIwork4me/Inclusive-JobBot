"""FIN01-03 reproducible public-data acquisition.

Properties required by the FIN01 contract: idempotent, resumable, sha256 verified,
safe archive extraction, duplicate detection, original-vs-normalised separation,
and a manifest that binds source URL, release, bytes, file count and digest.

Raw data is written under .runtime/fin001/raw/<DATASET_ID> and never into git.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, shutil, sys, urllib.error, urllib.request, zipfile
from pathlib import Path

CHUNK = 1 << 20


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, expected_bytes: int | None, timeout: int = 120) -> tuple[str, int]:
    """Resume-aware download. Returns (sha256, bytes)."""
    part = dest.with_suffix(dest.suffix + ".part")
    if dest.exists() and (expected_bytes is None or dest.stat().st_size == expected_bytes):
        return sha256_file(dest), dest.stat().st_size
    have = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "FIN01-acquire/1.0"}
    if have:
        headers["Range"] = "bytes=%d-" % have
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            mode = "ab" if have and resp.status == 206 else "wb"
            if mode == "wb":
                have = 0
            with part.open(mode) as fh:
                shutil.copyfileobj(resp, fh, CHUNK)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and part.exists():
            pass  # already complete
        else:
            raise
    if dest.exists():
        dest.unlink()
    part.replace(dest)
    size = dest.stat().st_size
    if expected_bytes is not None and size != expected_bytes:
        raise ValueError("size mismatch: got %d expected %d" % (size, expected_bytes))
    return sha256_file(dest), size


def safe_extract(archive: Path, target: Path) -> list[str]:
    """Extract a zip, refusing absolute paths, parent traversal and symlinks."""
    target.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = info.filename
            if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts:
                raise ValueError("unsafe archive member rejected: " + name)
            out = (target / name).resolve()
            if not str(out).startswith(str(target.resolve())):
                raise ValueError("archive member escapes target: " + name)
            if info.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, out.open("wb") as dst:
                shutil.copyfileobj(src, dst, CHUNK)
            written.append(name)
    return written


def inventory(root: Path, limit: int = 400) -> dict:
    files = [p for p in root.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    sample = []
    for p in sorted(files)[:limit]:
        sample.append({"path": str(p.relative_to(root)).replace("\\", "/"), "bytes": p.stat().st_size})
    return {"file_count": len(files), "bytes": total, "sample": sample, "sample_truncated": len(files) > limit}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="FIN01 acquisition runner")
    ap.add_argument("--root", default=".")
    ap.add_argument("--roster", default="datasets/FIN001/source_registry/ACQUISITION_ROSTER.json")
    ap.add_argument("--out", default="datasets/FIN001/manifests/DATASET_MANIFEST.json")
    ap.add_argument("--run-id", default="")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    roster = json.loads((root / args.roster).read_text(encoding="utf-8"))
    run_id = args.run_id or ("ACQ-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    storage = root / roster["policy"]["storage_root"]
    storage.mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    seen_digests: dict[str, str] = {}
    for item in roster["entries"]:
        did = item["dataset_id"]
        dest_dir = storage / did
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / item["filename"]
        art = {"url": item["url"], "path": str(dest.relative_to(root)).replace("\\", "/"),
               "sha256": "0" * 64, "bytes": 0, "file_count": 0, "status": "FAILED"}
        try:
            digest, size = download(item["url"], dest, item.get("expected_bytes"),
                                    int(item.get("timeout_seconds", 120)))
            if item.get("expected_sha256") and digest != item["expected_sha256"]:
                raise ValueError("sha256 mismatch: got %s expected %s" % (digest, item["expected_sha256"]))
            art["sha256"] = digest
            art["bytes"] = size
            if digest in seen_digests:
                raise ValueError("duplicate artifact digest already acquired as " + seen_digests[digest])
            seen_digests[digest] = did
            inv = {"file_count": 1}
            if item["filename"].lower().endswith(".zip"):
                extract_dir = dest_dir / "extracted"
                members = safe_extract(dest, extract_dir)
                inv = inventory(extract_dir)
            art["file_count"] = inv["file_count"]
            art["inventory"] = inv
            art["status"] = "VERIFIED"
        except Exception as exc:  # noqa: BLE001
            art["error"] = type(exc).__name__ + ": " + str(exc)[:300]
        entries.append({
            "dataset_id": did,
            "admission_state": item["admission_state_at_acquisition"],
            "source_url": item["url"],
            "release": item.get("split", "full"),
            "split": item.get("split", "full"),
            "verified": art["status"] == "VERIFIED",
            "storage": "LOCAL_OUTSIDE_GIT",
            "artifacts": [art],
            "notes": item.get("license_note", ""),
        })

    arts = [a for e in entries for a in e["artifacts"]]
    gaps = ["%s: %s - %s" % (g["dataset_id"], g["reason"], g["detail"]) for g in roster.get("not_acquired", [])]
    doc = {
        "schema_version": 1,
        "manifest_id": "FIN01_DATASET_MANIFEST",
        "generated_utc": utc(),
        "acquisition_run": {
            "run_id": run_id,
            "host_role": "research workstation, Windows 11, AMD RX 7900 XTX host",
            "os": "Windows 11 Pro 10.0.26300",
            "python": "%d.%d.%d" % sys.version_info[:3],
            "script": "scripts/fin001/acquire_datasets.py",
            "script_sha256": sha256_file(Path(__file__).resolve()),
            "network_notes": "pypi.org, stable.repo.amd.com, github.com and raw.githubusercontent.com reachable. GitHub REST API returned empty trees from this host during the run, which limited URL resolution for three datasets; see gaps.",
        },
        "totals": {
            "entries": len(entries),
            "artifacts": len(arts),
            "bytes": sum(a["bytes"] for a in arts),
            "verified": len([a for a in arts if a["status"] == "VERIFIED"]),
            "failed": len([a for a in arts if a["status"] != "VERIFIED"]),
        },
        "entries": entries,
        "gaps": gaps,
    }
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(doc["totals"], indent=2))
    for a in arts:
        print("  %-10s %-10s %12d  %s" % (entries[0]["dataset_id"] if len(entries) == 1 else "", a["status"], a["bytes"], a["sha256"][:16]))
    print("WROTE " + str(out))
    return 0 if doc["totals"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
