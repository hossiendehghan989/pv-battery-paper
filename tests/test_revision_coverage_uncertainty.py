from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import revision_coverage_uncertainty as analysis
from step2b_core import moving_block_counts


def test_inclusive_coverage_counts_both_interval_boundaries():
    actual = np.array([0.0, 1.0, 2.0, 2.1])
    lower = np.array([0.0, 0.0, 2.0, 2.0])
    upper = np.array([1.0, 1.0, 2.0, 2.0])
    np.testing.assert_array_equal(analysis.inclusive_coverage(actual, lower, upper), [1, 1, 1, 0])


def test_daily_coverage_rates_averages_complete_calendar_days():
    times = pd.date_range("2023-01-01 00:00", periods=48, freq="h").as_unit("us")
    covered = np.r_[np.ones(24), np.r_[np.ones(12), np.zeros(12)]]
    np.testing.assert_allclose(analysis.daily_coverage_rates(covered, times), [1.0, 0.5])


def test_daily_coverage_rates_rejects_incomplete_day():
    times = pd.date_range("2023-01-01 00:00", periods=47, freq="h")
    with pytest.raises(AssertionError):
        analysis.daily_coverage_rates(np.ones(47), times)


def test_coverage_deviation_interval_is_deterministic_for_constant_daily_rates():
    daily = np.full(28, 0.8)
    counts, _ = moving_block_counts(28, 7, 25, seed=2026)
    result = analysis.coverage_deviation_interval(daily, nominal=0.9, counts=counts)
    np.testing.assert_allclose(result, [-10.0, -10.0, -10.0], atol=1e-12)


def test_daily_coverage_rates_rejects_full_length_timestamp_gap():
    times = pd.date_range("2023-01-01 00:00", periods=48, freq="h").as_unit("us").to_numpy(copy=True)
    times[24:] += np.timedelta64(1, "h")
    with pytest.raises(AssertionError):
        analysis.daily_coverage_rates(np.ones(48), times)


def test_coverage_deviation_interval_matches_seeded_moving_block_reference():
    daily = np.linspace(0.35, 0.85, 28)
    nominal = 0.60
    counts, _ = moving_block_counts(28, 7, 25, seed=2026)
    repeated_counts, _ = moving_block_counts(28, 7, 25, seed=2026)
    np.testing.assert_array_equal(counts, repeated_counts)
    bootstrap_errors = 100.0 * (counts @ daily / len(daily) - nominal)
    expected = (
        100.0 * (daily.mean() - nominal),
        float(np.quantile(bootstrap_errors, 0.025)),
        float(np.quantile(bootstrap_errors, 0.975)),
    )
    observed = analysis.coverage_deviation_interval(daily, nominal, counts)
    np.testing.assert_allclose(observed, expected, rtol=0.0, atol=1e-12)
