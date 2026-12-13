#!/usr/bin/env python3
"""Verify the public Zenodo workbook can reproduce the current four-column CSV.

This read-only audit does not download files or alter repository data. It checks
both recorded source-asset digests, applies the documented field selection and
working-scale conversion, and compares the generated CSV bytes with the current
canonical input. It does not establish the identity of a missing historical
8-column file or prove which file a past model run consumed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

SOURCE_BYTES = 1_552_222
SOURCE_MD5 = "5bca1590f3146a3c9e82835da376d1c7"
SOURCE_SHA256 = "889e282c228a1e7c80969df375497a40f24ef08eb9690318ffb97928526bd9c8"
CURRENT_CSV_BYTES = 356_929
CURRENT_CSV_SHA256 = "7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878"
SHEET = "2023 data"
EXPECTED_HEADERS = (
    "Date",
    "PV generation (kW)",
    "Consumption (kW)",
    "Consumption (pu)",
    "Energy price (EUR/MWh)",
    "Energy price (EUR/kWh)",
)
OUTPUT_HEADERS = ("date", "pv_kw", "load_kw", "price_eur_per_kwh")
EXPECTED_ROWS = 8_760


def digest(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: {message}")


def derive_csv_bytes(workbook_path: Path) -> tuple[bytes, int]:
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        if SHEET not in workbook.sheetnames:
            fail(f"workbook has no {SHEET!r} sheet")
        sheet = workbook[SHEET]
        first = next(
            sheet.iter_rows(min_row=1, max_row=1, min_col=1, max_col=6, values_only=True)
        )
        if tuple(first) != EXPECTED_HEADERS:
            fail(f"unexpected {SHEET!r} A:F headers: {tuple(first)!r}")

        rows: list[tuple[datetime, float, float, float]] = []
        for excel_row in sheet.iter_rows(min_row=2, min_col=1, max_col=6, values_only=True):
            date_value, pv_raw, load_raw, _load_pu, _price_mwh, price_kwh = excel_row
            if not isinstance(date_value, datetime) or date_value.year != 2023:
                continue
            if any(value is None for value in (pv_raw, load_raw, price_kwh)):
                fail(f"missing selected value at {date_value!s}")
            rows.append(
                (date_value, float(pv_raw) / 1000.0, float(load_raw) / 1000.0, float(price_kwh))
            )
    finally:
        workbook.close()

    if len(rows) != EXPECTED_ROWS:
        fail(f"expected {EXPECTED_ROWS} dated 2023 rows, found {len(rows)}")
    if rows[0][0] != datetime(2023, 1, 1, 0, 0) or rows[-1][0] != datetime(2023, 12, 31, 23, 0):
        fail(f"unexpected date endpoints: {rows[0][0]!s} to {rows[-1][0]!s}")
    for before, after in zip(rows, rows[1:]):
        if after[0] - before[0] != timedelta(hours=1):
            fail(f"non-hourly or non-unique timestamp: {before[0]!s} -> {after[0]!s}")

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(OUTPUT_HEADERS)
    for date_value, pv_kw, load_kw, price_kwh in rows:
        writer.writerow(
            (
                date_value.strftime("%Y-%m-%d %H:%M:%S"),
                str(pv_kw),
                str(load_kw),
                str(price_kwh),
            )
        )
    return buffer.getvalue().encode("utf-8"), len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, help="local copy of Zenodo v1.1 Dataset.xlsx")
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("data/cleaned_2023_hourly.csv"),
        help="current four-column CSV (default: data/cleaned_2023_hourly.csv)",
    )
    args = parser.parse_args()

    if not args.workbook.is_file():
        fail(f"workbook does not exist: {args.workbook}")
    source_bytes = args.workbook.stat().st_size
    source_md5 = digest(args.workbook, "md5")
    source_sha256 = digest(args.workbook, "sha256")
    if (source_bytes, source_md5, source_sha256) != (SOURCE_BYTES, SOURCE_MD5, SOURCE_SHA256):
        fail(
            "workbook does not match the audited Zenodo v1.1 asset: "
            f"bytes={source_bytes}, MD5={source_md5}, SHA-256={source_sha256}"
        )
    if not args.csv.is_file():
        fail(f"current CSV does not exist: {args.csv}")
    current_bytes = args.csv.read_bytes()
    current_sha256 = hashlib.sha256(current_bytes).hexdigest()
    if len(current_bytes) != CURRENT_CSV_BYTES or current_sha256 != CURRENT_CSV_SHA256:
        fail(
            "current CSV differs from the audited canonical file: "
            f"bytes={len(current_bytes)}, SHA-256={current_sha256}"
        )

    derived_bytes, row_count = derive_csv_bytes(args.workbook)
    if derived_bytes != current_bytes:
        derived_lines = derived_bytes.splitlines()
        current_lines = current_bytes.splitlines()
        first_difference = next(
            (
                i + 1
                for i, (derived, current) in enumerate(zip(derived_lines, current_lines))
                if derived != current
            ),
            min(len(derived_lines), len(current_lines)) + 1,
        )
        fail(f"derived CSV differs from current CSV at line {first_difference}")

    print(f"PASS: {row_count} hourly rows reproduce the current CSV byte-for-byte")
    print(f"Source workbook bytes: {source_bytes}")
    print(f"Source MD5 (Zenodo): {source_md5}")
    print(f"Source SHA-256 (repository manifest): {source_sha256}")
    print(f"Current CSV SHA-256: {current_sha256}")
    print("Mapping: 2023 data A/B/C/F; divide B and C by 1,000; keep F in EUR/kWh")
    print("Historical eight-column input/run provenance: not established by this check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
