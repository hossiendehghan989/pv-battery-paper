#!/usr/bin/env python3
"""Fetch omitted raw source files and verify each against the packaged SHA-256 manifest.

Run from any working directory with ``python src/v4_fetch_external.py`` or
``make fetch-external``. The program writes only below the project root and
never leaves an unverified partial file at its final destination.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
from pathlib import Path, PurePosixPath
import sys
import time
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = Path("data/external/omitted_raw_source_manifest.csv")
USER_AGENT = "solar-battery-project/4 external-source-fetcher"
CHUNK_SIZE = 1024 * 1024


class FetchExternalError(RuntimeError):
    """Raised when the manifest or a downloaded source fails validation."""


def parse_manifest(manifest_path: str | Path) -> list[dict[str, str]]:
    """Read and validate the source manifest without performing network I/O."""
    path = Path(manifest_path)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"relative_path", "source_url", "bytes", "sha256"}
            if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                missing = sorted(required - set(reader.fieldnames or []))
                raise FetchExternalError(
                    f"Manifest is missing required columns: {', '.join(missing)}"
                )
            rows: list[dict[str, str]] = []
            seen: set[str] = set()
            for line_number, row in enumerate(reader, start=2):
                if None in row:
                    raise FetchExternalError(f"Malformed manifest row at line {line_number}")
                relative = (row.get("relative_path") or "").strip()
                digest = (row.get("sha256") or "").strip().lower()
                try:
                    expected_bytes = int((row.get("bytes") or "").strip())
                except ValueError as exc:
                    raise FetchExternalError(
                        f"Invalid byte count at manifest line {line_number}"
                    ) from exc
                rel_path = PurePosixPath(relative)
                if (not relative or rel_path.is_absolute() or ".." in rel_path.parts
                        or "\\" in relative or relative in {".", ".."}):
                    raise FetchExternalError(
                        f"Unsafe relative_path at manifest line {line_number}: {relative!r}"
                    )
                if relative in seen:
                    raise FetchExternalError(f"Duplicate manifest path: {relative}")
                if expected_bytes < 0:
                    raise FetchExternalError(
                        f"Negative byte count at manifest line {line_number}"
                    )
                if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                    raise FetchExternalError(
                        f"Invalid SHA-256 at manifest line {line_number}: {relative}"
                    )
                source_url = (row.get("source_url") or "").strip()
                if not source_url.startswith("https://"):
                    raise FetchExternalError(
                        f"Expected an HTTPS source_url at manifest line {line_number}"
                    )
                clean = {k: (v or "").strip() for k, v in row.items() if k is not None}
                clean["relative_path"] = relative
                clean["source_url"] = source_url
                clean["bytes"] = str(expected_bytes)
                clean["sha256"] = digest
                rows.append(clean)
                seen.add(relative)
    except OSError as exc:
        raise FetchExternalError(f"Cannot read manifest {path}: {exc}") from exc
    if not rows:
        raise FetchExternalError(f"Manifest contains no data rows: {path}")
    return rows


def download_url(row: dict[str, str]) -> str:
    """Resolve a manifest entry to its public per-file download URL."""
    relative = PurePosixPath(row["relative_path"])
    name = relative.name
    if relative.parts[:2] == ("data", "omie_official"):
        if not name.startswith("marginalpdbcpt_") or not name.endswith(".1"):
            raise FetchExternalError(f"Unexpected OMIE filename in manifest: {name}")
        parts = urlsplit(row["source_url"])
        base = f"{parts.scheme}://{parts.netloc}/en/file-download"
        return f"{base}?" + urlencode(
            {"parents": "marginalpdbcpt", "filename": name}
        )
    if relative.parts[:1] == ("data",) and name in {"Dataset.xlsx", "Dataset_v1.1.xlsx"}:
        # Zenodo's record contains one workbook named Dataset.xlsx. The project
        # retains a second local alias (Dataset_v1.1.xlsx) for source history;
        # both manifest entries are byte-identical, so both fetch from that
        # one public record asset.
        record = row["source_url"].rstrip("/")
        if "/records/15394961" not in record:
            record = "https://zenodo.org/records/15394961"
        return f"{record}/files/Dataset.xlsx?download=1"
    raise FetchExternalError(f"No download URL rule for manifest path: {row['relative_path']}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_once(url: str, destination: Path, timeout: float) -> tuple[int, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    digest = hashlib.sha256()
    byte_count = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(request, timeout=timeout) as response, destination.open("wb") as out:
        status = getattr(response, "status", 200)
        if status != 200:
            raise FetchExternalError(f"HTTP {status} downloading {url}")
        while True:
            chunk = response.read(CHUNK_SIZE)
            if not chunk:
                break
            out.write(chunk)
            digest.update(chunk)
            byte_count += len(chunk)
        out.flush()
        os.fsync(out.fileno())
    return byte_count, digest.hexdigest()


def fetch_manifest(
    rows: Iterable[dict[str, str]],
    project_root: str | Path = PROJECT_ROOT,
    timeout: float = 60.0,
    retries: int = 2,
) -> tuple[int, int]:
    """Fetch all rows, reusing verified files; return (downloaded, already_valid)."""
    root = Path(project_root).resolve()
    downloaded = already_valid = 0
    for index, row in enumerate(rows, start=1):
        relative = PurePosixPath(row["relative_path"])
        target = (root / Path(*relative.parts)).resolve()
        if not target.is_relative_to(root):
            raise FetchExternalError(f"Path escapes project root: {row['relative_path']}")
        expected_size = int(row["bytes"])
        expected_hash = row["sha256"].lower()
        if target.exists():
            actual_hash = sha256_file(target)
            actual_size = target.stat().st_size
            if actual_hash == expected_hash and actual_size == expected_size:
                already_valid += 1
                print(f"[{index}] VERIFIED existing {relative}", flush=True)
                continue
            raise FetchExternalError(
                f"Existing file does not match manifest; refusing to overwrite: {relative} "
                f"(expected {expected_size} bytes sha256={expected_hash}; "
                f"got {actual_size} bytes sha256={actual_hash})"
            )
        url = download_url(row)
        partial = target.with_name(target.name + ".part")
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            try:
                if partial.exists():
                    partial.unlink()
                size, digest = _download_once(url, partial, timeout)
                if size != expected_size or digest != expected_hash:
                    raise FetchExternalError(
                        f"SHA-256/size mismatch for {relative} from {url}: "
                        f"expected {expected_size} bytes sha256={expected_hash}; "
                        f"got {size} bytes sha256={digest}. Partial file removed."
                    )
                partial.replace(target)
                downloaded += 1
                print(f"[{index}] DOWNLOADED+VERIFIED {relative}", flush=True)
                last_error = None
                break
            except FetchExternalError:
                if partial.exists():
                    partial.unlink()
                raise
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if partial.exists():
                    partial.unlink()
                if attempt < retries:
                    time.sleep(min(2 ** attempt, 5))
        if last_error is not None:
            raise FetchExternalError(
                f"Failed downloading {relative} after {retries + 1} attempts: {last_error}"
            ) from last_error
    return downloaded, already_valid


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download omitted Zenodo and OMIE source files and verify SHA-256."
    )
    parser.add_argument(
        "--manifest", type=Path, default=PROJECT_ROOT / DEFAULT_MANIFEST,
        help="CSV source manifest (default: data/external/omitted_raw_source_manifest.csv)",
    )
    parser.add_argument(
        "--root", type=Path, default=PROJECT_ROOT,
        help="Project root under which manifest paths are written.",
    )
    parser.add_argument("--timeout", type=float, default=60.0, help="Per-request timeout in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Retries for network/HTTP errors.")
    args = parser.parse_args(argv)
    try:
        rows = parse_manifest(args.manifest)
        print(f"Manifest validated: {len(rows)} files", flush=True)
        downloaded, verified = fetch_manifest(rows, args.root, args.timeout, args.retries)
    except (FetchExternalError, HTTPError, URLError, TimeoutError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr, flush=True)
        return 1
    print(
        f"Complete: downloaded_and_verified={downloaded}, already_verified={verified}, "
        f"total={downloaded + verified}", flush=True
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
