#!/usr/bin/env python3
"""Build the OMIE 2023 machine-readable price ledger and audit statistics.

Downloads (or reuses) the raw daily OMIE ``marginalpdbcpt`` files listed in
``data/external/omitted_raw_source_manifest.csv``, verifies SHA-256 and size
against the manifest, parses the Portuguese day-ahead price column, and maps
every cleaned-series timestamp to its OMIE delivery period.

Finding encoded here (verified 2026-12-12): the cleaned price column is the
unbroken chronological sequence of OMIE Portugal delivery periods for 2023
(8,760 periods: 363x24 + 23 on 2023-03-26 + 25 on 2023-10-29), and the naive
dataset timestamp is the period start on a fixed UTC+1 clock. Row i of the
cleaned series equals the i-th OMIE period of 2023 exactly (8,760/8,760).

Three delivery dates are absent from the manifest because only a higher file
version exists on OMIE (20230121.3, 20230223.2, 20230528.2); they are fetched
and recorded with their hashes but have no manifest entry to verify against.

Raw files are not redistributed in this repository (reuse license not
independently established); they are cached in the directory given by
``--raw-dir`` (default: ``omie_raw`` next to the repository root's parent
workspace layout, override as needed).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "external" / "omitted_raw_source_manifest.csv"
CLEANED = ROOT / "data" / "cleaned_2023_hourly.csv"
LEDGER = ROOT / "data" / "external" / "omie_2023_price_ledger.csv"
STATS = ROOT / "results" / "revision" / "omie_ledger_stats.json"
DOWNLOAD_URL = "https://www.omie.es/en/file-download?parents=marginalpdbcpt&filename={fn}"
EXTRA_VERSIONS = {
    "marginalpdbcpt_20230121.3": "20230121",
    "marginalpdbcpt_20230223.2": "20230223",
    "marginalpdbcpt_20230528.2": "20230528",
}
MADRID = ZoneInfo("Europe/Madrid")   # OMIE market clock (CET/CEST)
LISBON = ZoneInfo("Europe/Lisbon")   # delivery zone local time (WET/WEST)
FIXED_UTC1 = timezone(timedelta(hours=1))


def fetch(fn: str, raw_dir: Path) -> bytes:
    dst = raw_dir / fn
    if dst.exists():
        return dst.read_bytes()
    req = urllib.request.Request(
        DOWNLOAD_URL.format(fn=fn), headers={"User-Agent": "Mozilla/5.0"}
    )
    data = urllib.request.urlopen(req, timeout=60).read()
    raw_dir.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    time.sleep(0.15)
    return data


def parse(fn: str, data: bytes) -> list[dict]:
    rows = []
    for line in data.decode("utf-8", errors="ignore").splitlines()[1:]:
        p = line.strip().rstrip(";").split(";")
        if len(p) >= 6 and p[0].isdigit():
            rows.append(
                {
                    "file": fn,
                    "delivery_date": f"{int(p[0]):04d}-{int(p[1]):02d}-{int(p[2]):02d}",
                    "period": int(p[3]),
                    "price_pt_eur_mwh": float(p[4]),
                    "price_es_eur_mwh": float(p[5]),
                }
            )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default=str(ROOT.parent / "omie_raw"))
    args = ap.parse_args()
    raw_dir = Path(args.raw_dir)

    manifest = [
        r
        for r in csv.DictReader(open(MANIFEST))
        if "omie_official" in r["relative_path"]
    ]
    stats = {
        "manifest_files": len(manifest),
        "manifest_verified": 0,
        "manifest_failed": [],
        "extra_version_files": {},
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    periods: list[dict] = []
    file_sha: dict[str, str] = {}
    for r in manifest:
        fn = os.path.basename(r["relative_path"])
        data = fetch(fn, raw_dir)
        sha = hashlib.sha256(data).hexdigest()
        file_sha[fn] = sha
        if sha == r["sha256"] and len(data) == int(r["bytes"]):
            stats["manifest_verified"] += 1
        else:
            stats["manifest_failed"].append(fn)
        periods.extend(parse(fn, data))
    for fn in EXTRA_VERSIONS:
        data = fetch(fn, raw_dir)
        sha = hashlib.sha256(data).hexdigest()
        file_sha[fn] = sha
        stats["extra_version_files"][fn] = {"bytes": len(data), "sha256": sha}
        periods.extend(parse(fn, data))

    periods.sort(key=lambda x: (x["delivery_date"], x["period"]))
    cleaned = list(csv.DictReader(open(CLEANED)))
    assert len(periods) == len(cleaned) == 8760, (len(periods), len(cleaned))

    ledger_rows = []
    exact = 0
    label_date_differs = 0
    for row, per in zip(cleaned, periods):
        label = datetime.fromisoformat(row["date"])  # naive dataset timestamp
        d = datetime.fromisoformat(per["delivery_date"]).date()
        # Period 1 starts at market-local midnight; later periods follow in
        # absolute time (23/25-period DST days stay continuous).
        start_market = (
            datetime(d.year, d.month, d.day, tzinfo=MADRID).astimezone(timezone.utc)
            + timedelta(hours=per["period"] - 1)
        ).astimezone(MADRID)
        start_utc = start_market.astimezone(timezone.utc)
        label_fixed = start_utc.astimezone(FIXED_UTC1).replace(tzinfo=None)
        assert label_fixed == label, (label, label_fixed, per)
        dataset_eur_mwh = float(row["price_eur_per_kwh"]) * 1000.0
        match = abs(dataset_eur_mwh - per["price_pt_eur_mwh"]) < 1e-9
        exact += match
        label_date_differs += label.date().isoformat() != per["delivery_date"]
        ledger_rows.append(
            {
                "dataset_timestamp": row["date"],
                "label_convention": "fixed UTC+1 period-start",
                "omie_delivery_date": per["delivery_date"],
                "omie_period": per["period"],
                "period_start_utc": start_utc.isoformat(),
                "period_start_europe_lisbon": start_utc.astimezone(LISBON).isoformat(),
                "period_start_market_cet_cest": start_market.isoformat(),
                "price_pt_eur_mwh": per["price_pt_eur_mwh"],
                "price_es_eur_mwh": per["price_es_eur_mwh"],
                "dataset_price_eur_per_kwh": row["price_eur_per_kwh"],
                "exact_match": int(match),
                "source_file": per["file"],
                "source_sha256": file_sha[per["file"]],
                "source_url": DOWNLOAD_URL.format(fn=per["file"]),
            }
        )

    stats.update(
        {
            "ledger_rows": len(ledger_rows),
            "exact_matches": exact,
            "zero_price_rows": sum(
                1 for r in ledger_rows if float(r["dataset_price_eur_per_kwh"]) == 0
            ),
            "zero_rows_mapping_to_omie_zero": sum(
                1
                for r in ledger_rows
                if float(r["dataset_price_eur_per_kwh"]) == 0
                and r["price_pt_eur_mwh"] == 0
            ),
            "rows_label_date_differs_from_delivery_date": label_date_differs,
            "periods_per_day": {
                "2023-03-26": 23,
                "2023-10-29": 25,
                "all_other_days": 24,
            },
        }
    )
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ledger_rows[0]))
        w.writeheader()
        w.writerows(ledger_rows)
    STATS.parent.mkdir(parents=True, exist_ok=True)
    STATS.write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
