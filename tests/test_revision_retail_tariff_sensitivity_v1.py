from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_retail_tariff_sensitivity_v1 as tariff


def _hourly(
    start: str = "2023-01-08 00:00:00",
    *,
    days: int = 1,
    imports: float = 1.0,
    charge: float = 0.0,
    discharge: float = 0.0,
) -> pd.DataFrame:
    timestamps = pd.date_range(start, periods=days * 24, freq="h")
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "t": np.arange(168, 168 + len(timestamps), dtype=int),
            "p_g": np.full(len(timestamps), imports, dtype=float),
            "p_c": np.full(len(timestamps), charge, dtype=float),
            "p_d": np.full(len(timestamps), discharge, dtype=float),
        }
    )


def _summary(throughput: float = 0.0) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "policy": ["p"],
            "throughput_kwh": [throughput],
            "throughput_proxy_eur": [tariff.THROUGHPUT_PROXY_EUR_PER_KWH * throughput],
        }
    )


def test_official_rate_schedule_contains_expected_simple_rates_and_power_tiers():
    rates = tariff.tariff_rate_schedule()
    assert len(rates) == 3 * 10
    assert rates[["period_id", "contracted_power_kva"]].drop_duplicates().shape[0] == 30

    small = rates[rates["contracted_power_kva"] == 1.15].sort_values("period_id")
    standard = rates[rates["contracted_power_kva"] == 3.45].sort_values("period_id")
    np.testing.assert_allclose(
        small["simple_energy_rate_eur_per_kwh"].to_numpy(),
        [0.1578, 0.1521, 0.1521],
        rtol=0.0,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        standard["simple_energy_rate_eur_per_kwh"].to_numpy(),
        [0.1624, 0.1567, 0.1567],
        rtol=0.0,
        atol=1e-12,
    )
    assert rates["contracted_power_kva"].drop_duplicates().tolist() == [
        1.15, 2.3, 3.45, 4.6, 5.75, 6.9, 10.35, 13.8, 17.25, 20.7
    ]
    np.testing.assert_allclose(
        rates[rates["period_id"] == tariff.RATE_PERIODS[0]["period_id"]][
            "contracted_power_term_eur_per_day"
        ].to_numpy(),
        [0.0803, 0.1335, 0.1688, 0.2197, 0.2703, 0.3210, 0.4729, 0.6249, 0.7768, 0.9288],
        rtol=0.0,
        atol=1e-12,
    )


def test_period_boundaries_assign_complete_days_once_and_apply_daily_term():
    hourly = _hourly("2023-03-31 00:00:00", days=93, imports=1.0)
    summary, periods, panel = tariff.calculate_sensitivity(hourly, _summary())

    assert panel["panel_days"] == 93
    assert panel["panel_hours"] == 93 * 24
    assert [period["panel_days"] for period in panel["panel_periods"]] == [1, 91, 1]
    assert [period["panel_hours"] for period in panel["panel_periods"]] == [24, 91 * 24, 24]
    assert len(periods) == 3 * 10

    small = periods[periods["contracted_power_kva"] == 1.15].set_index("period_id")
    expected_energy = {
        tariff.RATE_PERIODS[0]["period_id"]: 24 * 0.1578,
        tariff.RATE_PERIODS[1]["period_id"]: 91 * 24 * 0.1521,
        tariff.RATE_PERIODS[2]["period_id"]: 24 * 0.1521,
    }
    expected_power = {
        tariff.RATE_PERIODS[0]["period_id"]: 0.0803,
        tariff.RATE_PERIODS[1]["period_id"]: 91 * 0.0803,
        tariff.RATE_PERIODS[2]["period_id"]: 0.0803,
    }
    for period_id in expected_energy:
        assert small.loc[period_id, "pre_tax_energy_charge_eur_assuming_kwh"] == pytest.approx(
            expected_energy[period_id]
        )
        assert small.loc[period_id, "contracted_power_charge_eur_panel"] == pytest.approx(
            expected_power[period_id]
        )
    assert len(summary) == 10
    assert summary["panel_days"].eq(93).all()


def test_energy_and_panel_power_term_are_added_but_throughput_proxy_stays_separate():
    hourly = _hourly(imports=2.5, charge=0.2, discharge=0.1)
    throughput = float((hourly["p_c"] + hourly["p_d"]).sum())
    summary, _, _ = tariff.calculate_sensitivity(hourly, _summary(throughput))
    row = summary.loc[summary["contracted_power_kva"] == 1.15].iloc[0]

    assert row["modeled_grid_import_kwh_assumed"] == pytest.approx(60.0)
    assert row["pre_tax_energy_charge_eur_assuming_kwh"] == pytest.approx(60.0 * 0.1578)
    assert row["contracted_power_charge_eur_panel"] == pytest.approx(0.0803)
    assert row["pre_tax_reference_cost_eur_assuming_kwh"] == pytest.approx(60.0 * 0.1578 + 0.0803)
    assert row["throughput_kwh_assumed"] == pytest.approx(7.2)
    assert row["throughput_proxy_eur_separate"] == pytest.approx(0.072)
    assert row["pre_tax_reference_cost_eur_assuming_kwh"] != pytest.approx(
        60.0 * 0.1578 + 0.0803 + 0.072
    )


def test_incomplete_day_and_negative_frozen_import_are_rejected():
    incomplete = _hourly().iloc[:-1].copy()
    with pytest.raises(ValueError, match="exactly 24 hourly rows"):
        tariff.calculate_sensitivity(incomplete, _summary())

    negative = _hourly()
    negative.loc[0, "p_g"] = -0.1
    with pytest.raises(ValueError, match="finite nonnegative"):
        tariff.calculate_sensitivity(negative, _summary())


def test_incomplete_rate_schedule_is_rejected():
    rates = tariff.tariff_rate_schedule().iloc[:-1].copy()
    with pytest.raises(ValueError, match="schedule is incomplete"):
        tariff.calculate_sensitivity(_hourly(), _summary(), rates=rates)


def test_hourly_and_summary_throughput_must_reconcile():
    hourly = _hourly(charge=0.2)
    with pytest.raises(ValueError, match="hourly and summary throughput differ"):
        tariff.calculate_sensitivity(hourly, _summary(throughput=0.0))


def test_writer_refuses_existing_versioned_directory_without_touching_it(tmp_path, monkeypatch):
    parent = tmp_path / "revision"
    parent.mkdir()
    output_dir = parent / "retail_tariff_sensitivity_v1"
    output_dir.mkdir()
    sentinel = output_dir / "sentinel.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    monkeypatch.setattr(tariff, "OUT", output_dir)

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        tariff.write_outputs(
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
            {},
            {},
            {},
            output_dir=output_dir,
        )
    assert sentinel.read_text(encoding="utf-8") == "preserve"


def test_documented_solver_noise_is_retained_and_materially_negative_actions_fail():
    hourly = _hourly(charge=0.1, discharge=0.1)
    hourly.loc[0, "p_d"] = -5e-8
    throughput = float((hourly["p_c"] + hourly["p_d"]).sum())
    summary, _, _ = tariff.calculate_sensitivity(hourly, _summary(throughput))
    assert summary["throughput_kwh_assumed"].iloc[0] == pytest.approx(throughput)

    materially_negative = _hourly()
    materially_negative.loc[0, "p_d"] = -(tariff.PHYSICAL_TOLERANCE * 2)
    with pytest.raises(ValueError, match="finite nonnegative"):
        tariff.calculate_sensitivity(materially_negative, _summary())
