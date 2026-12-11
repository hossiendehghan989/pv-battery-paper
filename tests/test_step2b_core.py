from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import step2b_core as core


HORIZONS = tuple(range(1, 25))
# This is the real, in-sample grid: every valid target label and every allowed
# horizon, rather than a made-up evaluation grid.
TARGET_GRID = np.repeat(np.arange(core.EVAL_START, 8760, dtype=int), len(HORIZONS))
HORIZON_GRID = np.tile(np.asarray(HORIZONS, dtype=int), 8760 - core.EVAL_START)
ORIGIN_GRID = TARGET_GRID - HORIZON_GRID
# 144 + 168*j, for every issuance not exceeding the final data index 8758.
RETRAIN_ISSUANCES = tuple(range(144, 8759, 168))


def _unit_dates(n=720):
    return pd.date_range("2023-01-01", periods=n, freq="h")


def _unit_series(n=720):
    """Deterministic unit-test signal; it is not a research-data surrogate."""
    i = np.arange(n, dtype=float)
    return 0.13 * i + 0.7 * np.sin(i / 11.0) + (i % 9) / 19.0


@pytest.fixture(scope="module")
def deterministic_feature_case():
    y = _unit_series()
    dates = _unit_dates(len(y))
    origin, target = 400, 424
    poisoned = y.copy()
    poisoned[origin + 1 :] = -10000.0 - np.arange(len(poisoned) - origin - 1)
    clean = core.make_features(y, dates, np.array([origin]), np.array([target]))
    future_poisoned = core.make_features(
        poisoned, dates, np.array([origin]), np.array([target])
    )
    return origin, target, clean, future_poisoned


@pytest.mark.parametrize("feature_index,feature_name", list(enumerate(core.FEATURES)), ids=core.FEATURES)
def test_every_feature_is_invariant_to_future_label_poisoning(
    deterministic_feature_case, feature_index, feature_name
):
    """Each concrete observed feature ignores labels later than its origin."""
    origin, target, clean, future_poisoned = deterministic_feature_case
    assert target - origin == 24
    np.testing.assert_array_equal(
        clean[:, feature_index],
        future_poisoned[:, feature_index],
        err_msg=f"{feature_name} changed after poisoning labels after origin {origin}",
    )


@pytest.mark.parametrize("h", HORIZONS, ids=lambda h: f"h{h:02d}")
def test_feature_sources_stay_within_individual_origin_at_earliest_and_latest_real_pairs(h):
    """Trace bounds hold at both valid data endpoints for every requested horizon."""
    for origin, target in ((core.EVAL_START - h, core.EVAL_START), (8759 - h, 8759)):
        trace = core.feature_sources(origin, target)
        assert set(trace) == set(core.FEATURES)
        assert all(
            source is None or 0 <= source[0] <= source[1] <= origin
            for source in trace.values()
        )
        # The latest same-hour and target-lag sources are exactly no later than
        # the individual origin when h=24, and strictly earlier otherwise.
        assert trace["target_lag_24"][1] <= origin
        assert trace["same_hour_mean7"][1] <= origin


def test_real_target_horizon_grid_is_complete_and_not_fabricated():
    assert TARGET_GRID.min() == 168
    assert TARGET_GRID.max() == 8759
    assert len(TARGET_GRID) == (8760 - 168) * 24
    assert set(np.unique(HORIZON_GRID)) == set(HORIZONS)
    assert np.array_equal(ORIGIN_GRID, TARGET_GRID - HORIZON_GRID)
    assert np.all(ORIGIN_GRID >= 119)


@pytest.mark.parametrize("issuance", RETRAIN_ISSUANCES, ids=lambda o: f"o{o:04d}")
def test_training_masks_at_every_scheduled_retraining_issuance(issuance):
    """Every scheduled fit/cal split uses the actual 168..8759 x h=1..24 grid."""
    fit, cal = core.training_masks(issuance, TARGET_GRID, ORIGIN_GRID)

    assert np.all(TARGET_GRID[fit] < issuance)
    assert np.all(TARGET_GRID[cal] <= issuance)
    assert not np.any(fit & cal)
    assert np.all(ORIGIN_GRID[fit] < TARGET_GRID[fit])
    assert np.all(ORIGIN_GRID[cal] < TARGET_GRID[cal])
    # For every row in this grid, the latest observed target-lag/same-hour
    # source is t-24, which is never after its own origin for h <= 24.
    selected = fit | cal
    assert np.all(TARGET_GRID[selected] - 24 <= ORIGIN_GRID[selected])
    if fit.any() and cal.any():
        assert TARGET_GRID[fit].max() < TARGET_GRID[cal].min()
        # A calibration feature vector must be issued no earlier than the
        # last training label; target disjointness alone is insufficient.
        assert TARGET_GRID[fit].max() <= ORIGIN_GRID[cal].min()


@pytest.fixture(scope="module")
def baseline_future_poison_case():
    y = _unit_series(480)
    dates = _unit_dates(len(y))
    issuance = 360
    poisoned = y.copy()
    poisoned[issuance + 1 :] = 50000.0 + np.arange(len(y) - issuance - 1)
    before = core.base_forecasts(y, dates)
    after = core.base_forecasts(poisoned, dates)
    return issuance, before, after


@pytest.mark.parametrize("h", HORIZONS, ids=lambda h: f"h{h:02d}")
@pytest.mark.parametrize(
    "model_index,model_name",
    [(0, "persistence"), (1, "seven_day_mean"), (2, "hour_season_empirical")],
    ids=["persistence", "seven_day_mean", "hour_season_empirical"],
)
def test_each_baseline_is_invariant_to_future_poisoning_at_each_horizon(
    baseline_future_poison_case, model_index, model_name, h
):
    issuance, before, after = baseline_future_poison_case
    target = issuance + h
    expected, poisoned = before[model_index][target], after[model_index][target]
    np.testing.assert_array_equal(
        np.asarray(expected),
        np.asarray(poisoned),
        err_msg=f"{model_name} used a value later than issuance at h={h}",
    )


@pytest.mark.parametrize("model_index", [0, 1], ids=["persistence", "seven_day_mean"])
def test_point_baselines_are_scored_as_dirac_forecasts(model_index):
    y = _unit_series(480)
    forecasts = core.base_forecasts(y, _unit_dates(len(y)))
    target = 360
    point = forecasts[model_index][target]
    actual = y[target]
    assert actual != point
    declared_dirac = np.full((1, len(core.Q)), point)
    np.testing.assert_allclose(core.crps(np.array([actual]), declared_dirac), [abs(actual - point)])


def test_predict_models_monotone_rearranges_quantiles_and_clips_physical_variables():
    class Booster:
        def __init__(self, value):
            self.value = value

        def predict(self, X, num_threads=1):
            return np.full(len(X), self.value)

    class Model:
        def __init__(self, value):
            self.booster_ = Booster(value)

    raw_values = [2.0, -3.0, 1.0, 5.0]
    models = [Model(value) for value in raw_values]
    X = np.ones((3, 2), dtype=np.float32)
    price = core.predict_models(models, X, "price")
    pv = core.predict_models(models, X, "pv")
    assert np.all(np.diff(price, axis=1) >= 0)
    np.testing.assert_allclose(price[0], np.sort(raw_values))
    assert np.all(np.diff(pv, axis=1) >= 0)
    assert np.all(pv >= 0)


def test_crps_matches_numerical_integration_of_declared_inverse_cdf():
    predictions = np.vstack(
        [np.linspace(-1.5, 3.2, len(core.Q)), np.linspace(0.2, 7.6, len(core.Q))]
    )
    actual = np.array([0.37, 8.1])
    declared_p = np.r_[0.0, core.Q, 1.0]
    integration_p = np.linspace(0.0, 1.0, 200001)
    numerical = []
    for y, q in zip(actual, predictions):
        inverse_cdf = np.interp(integration_p, declared_p, np.r_[q[0], q, q[-1]])
        pinball_loss = np.maximum(
            integration_p * (y - inverse_cdf),
            (integration_p - 1.0) * (y - inverse_cdf),
        )
        numerical.append(2.0 * np.trapezoid(pinball_loss, integration_p))
    np.testing.assert_allclose(core.crps(actual, predictions), numerical, rtol=0, atol=2e-8)


def test_generalized_pit_randomizes_a_unit_atom():
    pred = np.zeros((3, len(core.Q)))
    uniforms = np.array([0.0, 0.37, 1.0])
    values, atom = core.pit(np.zeros(3), pred, uniforms)
    np.testing.assert_allclose(atom, 1.0)
    np.testing.assert_allclose(values, uniforms)


def test_generalized_pit_has_correct_lower_and_upper_tails():
    pred = np.tile(np.linspace(1.0, 19.0, len(core.Q)), (2, 1))
    values, atom = core.pit(np.array([-4.0, 25.0]), pred, np.array([0.23, 0.81]))
    np.testing.assert_allclose(values, [0.0, 1.0])
    np.testing.assert_allclose(atom, [0.0, 0.0])


def test_pv_zero_atom_overcoverage_is_not_a_point_baseline_coverage_claim():
    """A PV atom at zero can cover every zero outcome and must fail a nominal gate."""
    pv_atom = np.zeros((40, len(core.Q)))
    actual = np.zeros(40)
    coverages = []
    for nominal in core.NOMINAL:
        lo, hi = core.central_interval(pv_atom, nominal)
        coverages.append(np.mean((lo <= actual) & (actual <= hi)))
    np.testing.assert_allclose(coverages, [1.0, 1.0, 1.0])
    assert not core.coverage_verdict(coverages)


def test_finite_sample_radius_uses_declared_bounded_order_statistic_rank():
    scores = np.tile(np.array([1.0, 3.0, 7.0, 9.0])[:, None], (1, 9))
    alpha = np.array([0.50, 0.80, 0.90, 0.01, 0.30, 0.40, 0.60, 0.70, 0.20])
    radius, clipped = core.finite_sample_radius(scores, alpha)
    requested_rank = np.ceil((len(scores) + 1) * (1.0 - alpha)).astype(int)
    bounded_rank = np.clip(requested_rank, 1, len(scores))
    expected = np.sort(scores, axis=0)[bounded_rank - 1, np.arange(9)]
    np.testing.assert_allclose(radius, expected)
    np.testing.assert_array_equal(clipped, requested_rank > len(scores))


def test_alpha_update_feedback_has_the_declared_sign_and_bounds():
    alpha = np.full(9, 0.5)
    too_few_errors = core.alpha_update(alpha, np.zeros(9), gamma=0.1)
    too_many_errors = core.alpha_update(alpha, np.ones(9), gamma=0.1)
    assert np.all(too_few_errors > alpha)
    assert np.all(too_many_errors < alpha)
    clipped = core.alpha_update(np.full(9, 0.999), np.zeros(9), gamma=10.0)
    assert np.all((0.001 <= clipped) & (clipped <= 0.999))


def test_coherent_cqr_is_monotone_physically_bounded_and_interval_nested():
    raw = np.linspace(-2.0, 7.0, len(core.Q))
    radius = np.array([1.2, 0.1, 1.8, 0.3, 1.1, 0.4, 1.5, 0.2, 0.9])
    pred, crossed = core.coherent_cqr(raw, radius, median_error=-4.0, variable="pv")
    assert crossed == 0
    assert np.all(pred >= 0.0)
    assert np.all(np.diff(pred) >= -1e-7)
    lo50, hi50 = core.central_interval(pred, 0.50)
    lo80, hi80 = core.central_interval(pred, 0.80)
    lo90, hi90 = core.central_interval(pred, 0.90)
    assert lo90 <= lo80 <= lo50 <= pred[9] <= hi50 <= hi80 <= hi90


@pytest.mark.parametrize("sign", [-1.0, 1.0], ids=["lower_boundary", "upper_boundary"])
def test_coverage_verdict_includes_exact_three_percentage_point_boundary(sign):
    assert core.coverage_verdict(np.asarray(core.NOMINAL) + sign * 0.03)


@pytest.mark.parametrize("sign", [-1.0, 1.0], ids=["below_boundary", "above_boundary"])
def test_coverage_verdict_rejects_just_outside_three_percentage_point_boundary(sign):
    assert not core.coverage_verdict(np.asarray(core.NOMINAL) + sign * 0.0301)


def test_moving_block_bootstrap_preserves_pairing_and_block_contiguity():
    n_days, block_days, reps = 17, 5, 9
    counts, indices = core.moving_block_counts(n_days, block_days, reps, seed=741)
    assert indices.shape == (reps, n_days)
    np.testing.assert_allclose(counts.sum(axis=1), n_days)
    assert np.all((0 <= indices) & (indices < n_days))
    for row in indices:
        for start in range(0, n_days, block_days):
            block = row[start : start + block_days]
            assert np.all(np.diff(block) == 1)

    left = np.arange(n_days, dtype=float)
    right = left + 13.0
    paired_difference = (counts @ (left - right)) / n_days
    np.testing.assert_allclose(paired_difference, -13.0)


@pytest.fixture(scope="module")
def real_cleaned_input():
    return core.load_input(ROOT / "data" / "cleaned_2023_hourly.csv")


def test_real_cleaned_input_has_8760_rows_and_target_8592_h24_is_observed(real_cleaned_input):
    data = real_cleaned_input
    target, horizon = 8592, 24
    origin = target - horizon
    assert len(data) == 8760
    assert target == 8592 and origin == 8568
    assert 0 <= origin < target < len(data)
    X = core.make_features(
        data["price"].to_numpy(), data["date"], np.array([origin]), np.array([target])
    )
    assert X.shape == (1, len(core.FEATURES))
    assert np.isfinite(X).all()


def test_real_data_small_refit_and_predictions_ignore_future_label_poisoning(real_cleaned_input):
    """Two small deterministic refits verify causality without a production-scale fit sweep."""
    data = real_cleaned_input.iloc[:720].copy()
    y = data["price"].to_numpy(dtype=float)
    dates = data["date"]
    issuance = 600
    targets = np.repeat(np.arange(core.EVAL_START, issuance + 25, dtype=int), 24)
    horizons = np.tile(np.arange(1, 25, dtype=int), issuance + 25 - core.EVAL_START)
    origins = targets - horizons
    config = core.Config(
        split_cal_hours=48,
        fit_window_hours=96,
        origin_stride=6,
        min_fit_rows=96,
        n_estimators=3,
        num_leaves=5,
        min_child_samples=5,
    )

    future_poisoned_y = y.copy()
    future_poisoned_y[issuance + 1 :] = 9000.0 + np.arange(len(y) - issuance - 1)
    clean_X = core.make_features(y, dates, origins, targets)
    poisoned_X = core.make_features(future_poisoned_y, dates, origins, targets)
    clean_models, clean_fit, clean_cal = core.fit_models(
        clean_X, y, origins, targets, issuance, config
    )
    poisoned_models, poisoned_fit, poisoned_cal = core.fit_models(
        poisoned_X, future_poisoned_y, origins, targets, issuance, config
    )
    assert clean_models is not None and poisoned_models is not None
    np.testing.assert_array_equal(clean_fit, poisoned_fit)
    np.testing.assert_array_equal(clean_cal, poisoned_cal)

    forecast_rows = (origins == issuance) & (targets == issuance + horizons)
    assert forecast_rows.sum() == 24
    # All fitting labels, calibration labels, and current-origin forecast
    # features are observed by issuance, so poisoning after issuance changes none.
    observed_rows = clean_fit | clean_cal | forecast_rows
    np.testing.assert_array_equal(clean_X[observed_rows], poisoned_X[observed_rows])
    clean_pred = core.predict_models(clean_models, clean_X[forecast_rows], "price")
    poisoned_pred = core.predict_models(poisoned_models, poisoned_X[forecast_rows], "price")
    np.testing.assert_allclose(clean_pred, poisoned_pred, rtol=0, atol=0)
