import csv
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import v4_fetch_external as fetcher  # noqa: E402


def _write_manifest(path, rows):
    fields = ["relative_path", "source_url", "bytes", "sha256", "note"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_parse_manifest_reads_valid_rows_without_network(tmp_path, monkeypatch):
    payload = b"fixture bytes; parser test only"
    manifest = tmp_path / "manifest.csv"
    _write_manifest(manifest, [{
        "relative_path": "data/omie_official/marginalpdbcpt_20230101.1",
        "source_url": "https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price",
        "bytes": str(len(payload)),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "note": "offline fixture",
    }])

    def network_must_not_run(*args, **kwargs):
        raise AssertionError("manifest parsing must not use the network")

    monkeypatch.setattr(fetcher, "urlopen", network_must_not_run)
    rows = fetcher.parse_manifest(manifest)

    assert len(rows) == 1
    assert rows[0]["relative_path"].endswith("20230101.1")
    assert rows[0]["bytes"] == str(len(payload))
    assert fetcher.download_url(rows[0]) == (
        "https://www.omie.es/en/file-download?"
        "parents=marginalpdbcpt&filename=marginalpdbcpt_20230101.1"
    )


def test_parse_manifest_rejects_duplicate_paths(tmp_path):
    digest = "0" * 64
    row = {
        "relative_path": "data/Dataset.xlsx",
        "source_url": "https://zenodo.org/records/15394961",
        "bytes": "1",
        "sha256": digest,
        "note": "fixture",
    }
    manifest = tmp_path / "manifest.csv"
    _write_manifest(manifest, [row, row])
    with pytest.raises(fetcher.FetchExternalError, match="Duplicate manifest path"):
        fetcher.parse_manifest(manifest)


def test_parse_manifest_rejects_path_traversal(tmp_path):
    manifest = tmp_path / "manifest.csv"
    _write_manifest(manifest, [{
        "relative_path": "../outside.xlsx",
        "source_url": "https://zenodo.org/records/15394961",
        "bytes": "1",
        "sha256": "0" * 64,
        "note": "fixture",
    }])
    with pytest.raises(fetcher.FetchExternalError, match="Unsafe relative_path"):
        fetcher.parse_manifest(manifest)


def test_parse_manifest_rejects_bad_hash(tmp_path):
    manifest = tmp_path / "manifest.csv"
    _write_manifest(manifest, [{
        "relative_path": "data/Dataset.xlsx",
        "source_url": "https://zenodo.org/records/15394961",
        "bytes": "1",
        "sha256": "not-a-hash",
        "note": "fixture",
    }])
    with pytest.raises(fetcher.FetchExternalError, match="Invalid SHA-256"):
        fetcher.parse_manifest(manifest)


def test_zenodo_local_alias_uses_single_public_workbook_asset():
    row = {
        "relative_path": "data/Dataset_v1.1.xlsx",
        "source_url": "https://zenodo.org/records/15394961",
    }
    assert fetcher.download_url(row) == (
        "https://zenodo.org/records/15394961/files/Dataset.xlsx?download=1"
    )
