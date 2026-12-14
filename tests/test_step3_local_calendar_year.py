from datetime import datetime, timedelta, timezone
import csv
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from step3b_prepare_opsd import local_calendar_year_screen  # noqa: E402
from step3_external_site_years import screen_local_calendar_years


def utc_instants_for_local_year(year: int, timezone_name: str) -> list[datetime]:
    zone = ZoneInfo(timezone_name)
    current = datetime(year, 1, 1, tzinfo=zone).astimezone(timezone.utc)
    end = datetime(year + 1, 1, 1, tzinfo=zone).astimezone(timezone.utc)
    result = []
    while current < end:
        result.append(current)
        current += timedelta(hours=1)
    return result


def screen(stamps: list[datetime], valid: list[bool] | None = None) -> dict[str, object]:
    return screen_local_calendar_years(
        stamps,
        valid if valid is not None else [True] * len(stamps),
        timezone_name="Europe/Berlin",
        timezone_evidence_url="https://example.org/timezone-source",
        timezone_evidence_verified=True,
        aggregation_contract_verified=True,
    )


def test_berlin_calendar_year_preserves_dst_fold_and_does_not_create_spring_hour():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")
    result = screen(stamps)
    year = result["site_years"][0]

    assert result["timestamp_aggregation_status"] == "pass"
    assert result["coverage_8000_valid_hourly_status"] == "pass"
    assert year["local_calendar_year"] == 2023
    assert year["full_calendar_year_window_observed"] is True
    assert year["expected_utc_hour_span"] == 8760
    assert year["observed_utc_hourly_instants"] == 8760
    assert year["valid_hourly_observations"] == 8760
    assert "2023-10-29T02:00" in year["repeated_local_hour_labels"]

    local_labels = [stamp.astimezone(ZoneInfo("Europe/Berlin")).replace(tzinfo=None) for stamp in stamps]
    assert datetime(2023, 3, 26, 2, 0) not in local_labels
    assert local_labels.count(datetime(2023, 10, 29, 2, 0)) == 2
    assert result["nonexistent_local_hours_synthesized"] is False


def test_expected_utc_span_uses_elapsed_instants_across_permanent_offset_change():
    stamps = utc_instants_for_local_year(2016, "Europe/Istanbul")
    result = screen_local_calendar_years(
        stamps,
        [True] * len(stamps),
        timezone_name="Europe/Istanbul",
        timezone_evidence_url="https://example.org/timezone-source",
        timezone_evidence_verified=True,
        aggregation_contract_verified=True,
    )

    assert result["site_years"][0]["expected_utc_hour_span"] == 8783
    assert result["site_years"][0]["observed_utc_hourly_instants"] == 8783


def test_missing_observation_is_not_filled_and_valid_count_uses_observed_rows_only():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")
    del stamps[100:200]
    result = screen(stamps)
    year = result["site_years"][0]

    assert year["full_calendar_year_window_observed"] is True
    assert year["observed_utc_hourly_instants"] == 8660
    assert year["valid_hourly_observations"] == 8660
    assert result["missing_data_filled"] is False
    assert result["coverage_8000_valid_hourly_status"] == "pass"


def test_full_year_with_fewer_than_threshold_valid_hours_fails_coverage():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")
    flags = [idx < 7999 for idx in range(len(stamps))]
    result = screen(stamps, flags)

    assert result["site_years"][0]["full_calendar_year_window_observed"] is True
    assert result["site_years"][0]["valid_hourly_observations"] == 7999
    assert result["coverage_8000_valid_hourly_status"] == "fail"


def test_timezone_evidence_missing_never_passes_time_or_coverage():
    result = screen_local_calendar_years(
        utc_instants_for_local_year(2023, "Europe/Berlin"),
        [True] * 8760,
        timezone_name=None,
        timezone_evidence_url=None,
        aggregation_contract_verified=True,
    )

    assert result["timestamp_aggregation_status"] == "not_attempted"
    assert result["coverage_8000_valid_hourly_status"] == "not_attempted"
    assert result["site_years"] == []


def test_year_missing_boundary_hour_does_not_count_as_complete_calendar_year():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")[1:]
    result = screen(stamps)

    assert result["site_years"][0]["valid_hourly_observations"] == 8759
    assert result["site_years"][0]["full_calendar_year_window_observed"] is False
    assert result["coverage_8000_valid_hourly_status"] == "fail"


def test_duplicate_utc_instants_are_rejected_but_repeated_local_labels_are_allowed():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")
    with pytest.raises(ValueError, match="duplicate UTC instants"):
        screen(stamps + [stamps[0]])


def test_timezone_url_without_reliability_verification_does_not_pass():
    result = screen_local_calendar_years(
        utc_instants_for_local_year(2023, "Europe/Berlin"),
        [True] * 8760,
        timezone_name="Europe/Berlin",
        timezone_evidence_url="https://example.org/timezone-source",
        aggregation_contract_verified=True,
    )

    assert result["timestamp_aggregation_status"] == "not_attempted"
    assert result["coverage_8000_valid_hourly_status"] == "not_attempted"
    assert "not been verified as reliable" in result["reason"]


def test_unverified_aggregation_contract_stays_not_attempted():
    stamps = utc_instants_for_local_year(2023, "Europe/Berlin")
    result = screen_local_calendar_years(
        stamps,
        [True] * len(stamps),
        timezone_name="Europe/Berlin",
        timezone_evidence_url="https://example.org/timezone-source",
        timezone_evidence_verified=True,
        aggregation_contract_verified=False,
    )

    assert result["timestamp_aggregation_status"] == "not_attempted"
    assert result["coverage_8000_valid_hourly_status"] == "not_attempted"


def test_opsd_raw_audit_path_uses_local_calendar_screen(tmp_path):
    stamps = utc_instants_for_local_year(2017, "Europe/Berlin")
    raw = tmp_path / "opsd_household.csv"
    fields = ["utc_timestamp", "DE_KN_residential6_grid_import", "DE_KN_residential6_grid_export",
              "DE_KN_residential6_pv", "interpolated"]
    with raw.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for index, stamp in enumerate(stamps):
            writer.writerow({
                "utc_timestamp": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "DE_KN_residential6_grid_import": "1.0",
                "DE_KN_residential6_grid_export": "0.0",
                "DE_KN_residential6_pv": "" if index == 50 else "0.5",
                "interpolated": "DE_KN_residential6_pv" if index == 51 else "",
            })

    result = local_calendar_year_screen(raw)
    year = result["site_years"][0]
    assert result["timestamp_aggregation_status"] == "pass"
    assert result["coverage_8000_valid_hourly_status"] == "pass"
    assert result["source_sha256"]
    assert year["local_calendar_year"] == 2017
    assert year["full_calendar_year_window_observed"] is True
    assert year["valid_hourly_observations"] == 8758
    assert "2017-10-29T02:00" in year["repeated_local_hour_labels"]


def test_opsd_multiyear_archive_does_not_use_another_year_to_pass_2017(tmp_path):
    raw = tmp_path / "opsd_multiyear.csv"
    fields = ["utc_timestamp", "DE_KN_residential6_grid_import", "DE_KN_residential6_grid_export",
              "DE_KN_residential6_pv", "interpolated"]
    with raw.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for year in (2016, 2017):
            for index, stamp in enumerate(utc_instants_for_local_year(year, "Europe/Berlin")):
                valid = year == 2016 or index < 7999
                writer.writerow({
                    "utc_timestamp": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "DE_KN_residential6_grid_import": "1.0" if valid else "",
                    "DE_KN_residential6_grid_export": "0.0" if valid else "",
                    "DE_KN_residential6_pv": "0.5" if valid else "",
                    "interpolated": "",
                })

    result = local_calendar_year_screen(raw)

    assert result["screened_local_calendar_year"] == 2017
    assert [row["local_calendar_year"] for row in result["site_years"]] == [2017]
    assert result["site_years"][0]["valid_hourly_observations"] == 7999
    assert result["coverage_8000_valid_hourly_status"] == "fail"
