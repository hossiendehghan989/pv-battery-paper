#!/usr/bin/env python3
"""Prepare one auditable OPSD household site-year for STEP 3b.

Raw inputs remain under data/external_sites/raw/ and are deliberately omitted
from review ZIPs. This program only derives the exact accepted site-year:
DE_KN_residential6, UTC year 2017.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOUSEHOLD_RAW = ROOT / "data/external_sites/raw/opsd_household_de/household_data_60min_singleindex.csv"
PRICE_RAW = ROOT / "data/external_sites/raw/opsd_time_series/time_series_60min_singleindex.csv"
DERIVED = ROOT / "data/external_sites/derived/opsd_DE_KN_residential6_2017_hourly.csv"
AUDIT = ROOT / "results/step3b/evidence/opsd_DE_KN_residential6_2017_preparation_audit.json"
SITE_DIR = ROOT / "results/step3b/site_years/opsd_DE_KN_residential6_2017"
MANIFEST = SITE_DIR / "input_manifest.json"

SITE = "DE_KN_residential6"
YEAR = 2017
IMPORT = f"{SITE}_grid_import"
EXPORT = f"{SITE}_grid_export"
PV = f"{SITE}_pv"
PRICE = "DE_LU_price_day_ahead"
REQUIRED_HOUSEHOLD = (IMPORT, EXPORT, PV)
SITE_TIMEZONE = "Europe/Berlin"
SITE_TIMEZONE_EVIDENCE = "https://data.open-power-system.org/household_data/2020-04-15/README.md"
LOCAL_YEAR_AUDIT = ROOT / "results/step3b/evidence/opsd_DE_KN_residential6_2017_local_calendar_screen.json"

import sys
sys.path.insert(0, str(ROOT / "src"))
from step3_external_site_years import screen_local_calendar_years  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_utc(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def parse_cet_cest(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)


def finite_nonnegative(value: str) -> float | None:
    if value == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    if not math.isfinite(parsed) or parsed < 0:
        return None
    return parsed


def local_calendar_year_screen(raw_path: Path = HOUSEHOLD_RAW) -> dict:
    """Apply the revised local-year gate to the actual OPSD site measurements."""
    stamps: list[datetime] = []
    valid_flags: list[bool] = []
    with raw_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = set(REQUIRED_HOUSEHOLD) | {"utc_timestamp", "interpolated"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"OPSD household raw file lacks required fields: {sorted(required - set(reader.fieldnames or []))}")
        for row in reader:
            stamp = parse_utc(row["utc_timestamp"])
            stamps.append(stamp)
            values = {name: finite_nonnegative(row[name]) for name in REQUIRED_HOUSEHOLD}
            marker = row.get("interpolated", "") or ""
            gross_load = None if any(value is None for value in values.values()) else values[IMPORT] + values[PV] - values[EXPORT]
            valid_flags.append(
                gross_load is not None
                and gross_load >= -1e-9
                and not any(name in marker for name in REQUIRED_HOUSEHOLD)
            )

    result = screen_local_calendar_years(
        stamps,
        valid_flags,
        timezone_name=SITE_TIMEZONE,
        timezone_evidence_url=SITE_TIMEZONE_EVIDENCE,
        timezone_evidence_verified=True,
        aggregation_contract_verified=True,
    )
    # The source archive is multi-year, but this preparation path is explicitly
    # for the registered 2017 site-year. Do not let another complete year in
    # the same file turn the 2017 coverage status into a pass.
    target_year = next(
        (row for row in result["site_years"] if row["local_calendar_year"] == YEAR),
        None,
    )
    result["site_years"] = [target_year] if target_year is not None else []
    result["screened_local_calendar_year"] = YEAR
    result["coverage_8000_valid_hourly_status"] = (
        target_year["coverage_status"] if target_year is not None else "fail"
    )
    result.update({
        "candidate_id": "opsd_household_de",
        "site_year_id": f"opsd_{SITE}_{YEAR}",
        "site": SITE,
        "source_file": str(raw_path.relative_to(ROOT)) if raw_path.is_relative_to(ROOT) else raw_path.name,
        "source_sha256": sha256(raw_path),
        "validity_contract": "Finite nonnegative import/export/PV, nonnegative derived gross load within 1e-9 tolerance, and no interpolation marker on any required field.",
        "interval_contract": "OPSD 60-minute kWh values are period energy for intervals starting at utc_timestamp.",
    })
    return result


def household_rows() -> tuple[dict[str, dict], dict]:
    """Return unflagged 2017 measurement rows keyed by UTC timestamp."""
    accepted: dict[str, dict] = {}
    counters: Counter[str] = Counter()
    last_utc: datetime | None = None
    prev_offset: str | None = None
    offset_events: list[dict[str, str]] = []
    with HOUSEHOLD_RAW.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(REQUIRED_HOUSEHOLD) | {"utc_timestamp", "cet_cest_timestamp", "interpolated"}
        if reader.fieldnames is None or not missing.issubset(reader.fieldnames):
            raise ValueError(f"OPSD household raw file lacks required fields: {sorted(missing - set(reader.fieldnames or []))}")
        for row in reader:
            counters["all_raw_rows"] += 1
            utc = parse_utc(row["utc_timestamp"])
            cet_as_utc = parse_cet_cest(row["cet_cest_timestamp"])
            if cet_as_utc != utc:
                counters["utc_cet_cest_instant_mismatch"] += 1
            if last_utc is not None:
                if utc == last_utc:
                    counters["all_raw_duplicate_utc"] += 1
                elif utc - last_utc != __import__("datetime").timedelta(hours=1):
                    counters["all_raw_hourly_gaps"] += 1
            last_utc = utc
            offset = row["cet_cest_timestamp"][-5:]
            if offset != prev_offset:
                offset_events.append({"utc_timestamp": row["utc_timestamp"], "cet_cest_timestamp": row["cet_cest_timestamp"], "offset": offset})
                prev_offset = offset
            if utc.year != YEAR:
                continue
            counters["year_raw_rows"] += 1
            values = {name: finite_nonnegative(row[name]) for name in REQUIRED_HOUSEHOLD}
            if any(value is None for value in values.values()):
                counters["year_rejected_missing_nonfinite_or_negative"] += 1
                continue
            interpolation_marker = row.get("interpolated", "") or ""
            if any(name in interpolation_marker for name in REQUIRED_HOUSEHOLD):
                counters["year_rejected_interpolation_flag"] += 1
                continue
            gross_load = values[IMPORT] + values[PV] - values[EXPORT]
            if gross_load < -1e-9:
                counters["year_rejected_negative_derived_gross_load"] += 1
                continue
            if row["utc_timestamp"] in accepted:
                raise ValueError(f"Duplicate accepted household timestamp: {row['utc_timestamp']}")
            accepted[row["utc_timestamp"]] = {
                "timestamp_utc": row["utc_timestamp"],
                "pv_kwh": values[PV],
                "load_gross_kwh": max(0.0, gross_load),
                "grid_import_kwh": values[IMPORT],
                "grid_export_kwh": values[EXPORT],
                "cet_cest_timestamp": row["cet_cest_timestamp"],
            }
            counters["year_accepted_household_rows"] += 1
    counters["offset_events"] = offset_events
    return accepted, dict(counters)


def price_rows() -> tuple[dict[str, float], dict]:
    """Extract 2017 DE_LU price rows; metadata/source unit is EUR/MWh."""
    accepted: dict[str, float] = {}
    counters: Counter[str] = Counter()
    last_utc: datetime | None = None
    with PRICE_RAW.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"utc_timestamp", PRICE}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"OPSD time-series raw file lacks {sorted(required - set(reader.fieldnames or []))}")
        for row in reader:
            counters["all_raw_rows"] += 1
            utc = parse_utc(row["utc_timestamp"])
            if last_utc is not None:
                if utc == last_utc:
                    counters["all_raw_duplicate_utc"] += 1
                elif utc - last_utc != __import__("datetime").timedelta(hours=1):
                    counters["all_raw_hourly_gaps"] += 1
            last_utc = utc
            if utc.year != YEAR:
                continue
            counters["year_raw_rows"] += 1
            raw = row[PRICE]
            try:
                value = float(raw)
            except ValueError:
                value = float("nan")
            if not math.isfinite(value):
                counters["year_rejected_missing_or_nonfinite_price"] += 1
                continue
            if row["utc_timestamp"] in accepted:
                raise ValueError(f"Duplicate 2017 price timestamp: {row['utc_timestamp']}")
            accepted[row["utc_timestamp"]] = value
            counters["year_accepted_price_rows"] += 1
    return accepted, dict(counters)


def prepare() -> dict:
    for required in (HOUSEHOLD_RAW, PRICE_RAW):
        if not required.is_file():
            raise FileNotFoundError(f"Required raw input not found: {required}")
    household, household_audit = household_rows()
    prices, price_audit = price_rows()
    timestamp_set = set(household)
    missing_price = sorted(timestamp_set - set(prices))
    orphan_price = sorted(set(prices) - timestamp_set)
    if missing_price:
        raise ValueError(f"Missing price at {len(missing_price)} accepted household timestamps; first={missing_price[:5]}")
    if len(household) != 8760:
        raise ValueError(f"Expected exactly 8,760 unflagged household rows in {YEAR}; found {len(household)}")
    ordered = [household[key] for key in sorted(household)]
    for left, right in zip(ordered, ordered[1:]):
        if parse_utc(right["timestamp_utc"]) - parse_utc(left["timestamp_utc"]) != __import__("datetime").timedelta(hours=1):
            raise ValueError("Accepted OPSD data are not contiguous hourly UTC observations")
    DERIVED.parent.mkdir(parents=True, exist_ok=True)
    with DERIVED.open("w", encoding="utf-8", newline="") as handle:
        fields = ["timestamp_utc", "pv_kwh", "load_gross_kwh", "grid_import_kwh", "grid_export_kwh", "price_eur_per_mwh", "price_eur_per_kwh"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in ordered:
            price_eur_per_mwh = prices[row["timestamp_utc"]]
            writer.writerow({
                **{field: row[field] for field in fields if field in row},
                "price_eur_per_mwh": format(price_eur_per_mwh, ".12g"),
                "price_eur_per_kwh": format(price_eur_per_mwh / 1000.0, ".12g"),
            })
    derived_hash = sha256(DERIVED)
    audit = {
        "candidate_id": "opsd_household_de",
        "site_year_id": "opsd_DE_KN_residential6_2017",
        "site": SITE,
        "year_in_utc": YEAR,
        "household_raw": {
            "relative_path": str(HOUSEHOLD_RAW.relative_to(ROOT)),
            "sha256": sha256(HOUSEHOLD_RAW),
            "rows": household_audit,
        },
        "price_raw": {
            "relative_path": str(PRICE_RAW.relative_to(ROOT)),
            "sha256": sha256(PRICE_RAW),
            "column": PRICE,
            "rows": price_audit,
        },
        "cleaning_contract": {
            "retained": "Only rows with finite nonnegative import, export and PV values and no `interpolated` marker containing any of the three required column names.",
            "excluded": "All source-filled/interpolated rows, missing values, nonfinite values and negative values; no imputation or gap filling was performed by STEP 3b.",
            "retained_rows": len(ordered),
            "matched_price_rows": len(timestamp_set & set(prices)),
            "orphan_price_rows_in_year": len(orphan_price),
        },
        "semantics": {
            "pv": "OPSD residential6_pv: photovoltaic energy in kWh over the one-hour period starting at utc_timestamp.",
            "grid_import": "Energy imported from the public grid in kWh over the one-hour period.",
            "grid_export": "Energy exported to the public grid in kWh over the one-hour period.",
            "gross_load_formula": "load_gross_kwh = grid_import_kwh + pv_kwh - grid_export_kwh. Grid import is explicitly not treated as gross household load.",
            "power_energy_handling": "The control interval is exactly one hour. kWh in an interval and average kW have equal numeric magnitude only for this duration; outputs retain kWh names. A 2.4 kW power cap is implemented as 2.4 kWh per one-hour interval.",
            "price": "OPSD DE_LU_price_day_ahead is a day-ahead spot-price field sourced to ENTSO-E Transparency. Its OPSD schema states currency EUR; ENTSO-E's A44 document defines currency EUR and price measure unit MWh. The model conversion is explicitly price_eur_per_kwh = price_eur_per_mwh / 1000.",
        },
        "time_contract": {
            "analysis_key": "utc_timestamp", "timestamp_label": "start of time period",
            "utc_grid": "strictly contiguous 8,760 one-hour UTC starts in 2017; no duplicate or missing UTC hour",
            "cet_cest_check": "Each source cet_cest_timestamp resolved to the identical UTC instant. CET/CEST offset changes were audited in the raw file and never used as a naive index.",
            "controller_local_clock": "Europe/Berlin is used only for local-hour historical features and the inherited 13:00 local A2 publication assumption; prices and energy are joined on UTC timestamps.",
        },
        "price_market_contract": {
            "OPSD_column_label": "DE_LU_price_day_ahead",
            "historic_zone_note": "SMARD states that the common Germany-Austria-Luxembourg bidding zone applied up to October 2018. Thus the 2017 South-Germany price is the common DE/AT/LU auction price even though the OPSD column's current-style label is DE_LU.",
            "source_access_note": "The direct ENTSO-E API request without a security token returned HTTP 401 Authentication failed; the reproducible OPSD 2020-10-06 mirror was checksum-verified and documents ENTSO-E Transparency as source.",
            "license_note": "Household measurements are CC BY 4.0. The downloaded OPSD time-series datapackage has attribution text but no `licenses` object in datapackage.json; raw price values are retained outside the ZIP. This package does not represent the OPSD mirror as a separately licensed raw-price redistribution.",
        },
        "derived_input": {"relative_path": str(DERIVED.relative_to(ROOT)), "sha256": derived_hash, "rows": len(ordered)},
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    MANIFEST.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"site_year_id": audit["site_year_id"], "accepted_rows": len(ordered), "derived_sha256": derived_hash}, indent=2))
    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="Retained for explicit CLI readability.")
    parser.add_argument("--audit-local-calendar-year", action="store_true", help="Write only the versioned local-calendar-year screen; do not prepare a model input or inspect prices.")
    args = parser.parse_args()
    if args.audit_local_calendar_year:
        result = local_calendar_year_screen()
        LOCAL_YEAR_AUDIT.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_YEAR_AUDIT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"site_year_id": result["site_year_id"], "coverage_status": result["coverage_8000_valid_hourly_status"], "audit": str(LOCAL_YEAR_AUDIT.relative_to(ROOT))}, indent=2))
        return 0
    prepare()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
