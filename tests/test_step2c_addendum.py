import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import step2c_addendum as addendum  # noqa: E402


@pytest.mark.parametrize("nominal,lo,hi", [(0.5, 4, 14), (0.8, 1, 17), (0.9, 0, 18)])
def test_central_interval_quantile_indices_match_declared_grid(nominal, lo, hi):
    assert addendum.interval_indices(nominal) == (lo, hi)
    assert np.isclose(addendum.Q[lo], (1-nominal)/2)
    assert np.isclose(addendum.Q[hi], 1-(1-nominal)/2)


def test_step2c_scope_uses_only_selected_horizons_and_expected_hashes():
    assert addendum.HORIZONS == (1, 6, 12, 24)
    assert set(addendum.EXPECTED) == {"pv", "load", "price"}
    assert all(len(digest) == 64 for digest in addendum.EXPECTED.values())


def test_inclusive_zero_boundary_is_covered_only_when_endpoint_contains_zero():
    actual = np.array([0.0, 0.0, 1.0])
    lower = np.array([0.0, 0.2, 0.0])
    upper = np.array([0.5, 0.8, 1.0])
    covered = (actual >= lower) & (actual <= upper)
    assert covered.tolist() == [True, False, True]


def test_reproduced_forecast_hashes_match_the_original_and_npz_is_not_packaged():
    hashes = json.loads((ROOT / "results/step2c/reproduction_hashes.json").read_text())
    assert hashes["all_exact_hashes_match"] is True
    assert hashes["npz_included_in_zip"] is False
    assert {k: v["regenerated_sha256"] for k, v in hashes["variables"].items()} == addendum.EXPECTED


def test_export_has_103104_rows_all_selected_horizons_and_19_quantiles():
    path = ROOT / "results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"
    data = pd.read_csv(path)
    assert len(data) == 103104
    assert set(data.variable) == {"pv", "load", "price"}
    assert set(data.horizon_h) == {1, 6, 12, 24}
    assert set(data.model) == {"adaptive_cqr"}
    assert not data.duplicated(["variable", "horizon_h", "target_timestamp"]).any()
    for var in ("pv", "load", "price"):
        for h in addendum.HORIZONS:
            assert len(data[(data.variable == var) & (data.horizon_h == h)]) == 8592
    qcols = [f"q{int(round(q*100)):02d}" for q in addendum.Q]
    q = data[qcols].to_numpy()
    assert np.isfinite(q).all()
    assert np.all(np.diff(q, axis=1) >= -1e-6)


def test_pv_stratum_table_covers_all_24_horizons_and_exact_zero_counts():
    coverage = pd.read_csv(ROOT / "results/step2c/pv_positive_zero_coverage.csv")
    assert len(coverage) == 144
    assert set(coverage.horizon_h) == set(range(1,25))
    assert set(coverage.nominal) == set(addendum.NOMINAL)
    assert set(coverage.stratum) == {"PV-positive_daylight_proxy", "PV-zero_night_proxy"}
    positive = coverage[coverage.stratum == "PV-positive_daylight_proxy"]
    zero = coverage[coverage.stratum == "PV-zero_night_proxy"]
    assert (positive.n == 4645).all()
    assert (zero.n == 3947).all()
    assert ((coverage.coverage >= 0) & (coverage.coverage <= 1)).all()


def test_pit_ks_table_reports_all_72_primary_combinations():
    pit = pd.read_csv(ROOT / "results/step2c/primary_pit_ks_selected_horizons.csv")
    assert len(pit) == 72
    assert set(pit.variable) == {"pv", "load", "price"}
    assert set(pit.horizon_h) == set(range(1,25))
    assert np.isfinite(pit.pit_ks_distance).all()
    report = (ROOT / "results/step2c/STEP2C_ADDENDUM.md").read_text()
    assert report.count("| ") > 200
    assert "pit_ks_distance" in report


def test_primary_verdicts_use_requested_pv_language_and_keep_pooled_boolean():
    verdicts = pd.read_csv(ROOT / "results/step2c/primary_calibration_verdicts_step2c.csv")
    pv = verdicts[verdicts.variable == "pv"]
    assert len(verdicts) == 72 and len(pv) == 24
    assert pv.inclusive_coverage_pass.all()
    assert pv.verdict.str.contains("passes the inclusive-coverage criterion").all()
    assert pv.verdict.str.contains("not conditionally calibrated|PV-positive subgroup diagnostic").all()
