"""Tests of actual completed STEP2b outputs, not claimed/inferred test counts."""
from functools import lru_cache
import hashlib
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import step2b_core as core
OUT = ROOT/'results/step2b'

@lru_cache(None)
def table(name):
    return pd.read_csv(OUT/f'{name}.csv')

TARGETS = np.repeat(np.arange(168, 8760), 24)
HORIZONS = np.tile(np.arange(1, 25), 8592)
ORIGINS = TARGETS-HORIZONS

@pytest.mark.parametrize('variable', core.VARIABLES)
@pytest.mark.parametrize('o', range(144, 8759, 168), ids=lambda v: f'retrain_o{v}')
def test_every_actual_retrain_has_causal_verified_fit_and_split_calibration(variable, o):
    """One genuine test case per real variable/retraining event in run log."""
    x = table('retraining_audit')
    r = x[(x.variable == variable) & (x.retrain_origin_index == o)]
    assert len(r) == 1
    r = r.iloc[0]
    fit, cal = core.training_masks(o, TARGETS, ORIGINS)
    assert r.fit_rows == fit.sum() and r.cal_rows == cal.sum()
    assert r.fit_label_index_sha256 == hashlib.sha256(TARGETS[fit].tobytes()).hexdigest()
    assert r.cal_label_index_sha256 == hashlib.sha256(TARGETS[cal].tobytes()).hexdigest()
    assert r.fit_cal_target_disjoint
    if fit.any():
        assert r.fit_label_max == TARGETS[fit].max() <= o-168
        assert r.fit_label_min == TARGETS[fit].min()
        assert TARGETS[fit].max() <= ORIGINS[cal].min() == r.cal_origin_min
    if cal.any():
        assert r.cal_label_max == TARGETS[cal].max() <= o
    # ALL observed feature source bounds for ALL fit and calibration rows.
    selected = fit | cal
    for lag in core.ORIGIN_LAGS:
        assert np.all(ORIGINS[selected]-lag+1 >= 0)
        assert np.all(ORIGINS[selected]-lag+1 <= ORIGINS[selected])
    for lag in core.DAY_LAGS:
        assert np.all(TARGETS[selected]-lag >= 0)
        assert np.all(TARGETS[selected]-lag <= ORIGINS[selected])
    for window in core.ROLLS:
        assert np.all(ORIGINS[selected]-window+1 >= 0)
    assert r.max_fit_feature_index_minus_own_origin == 0
    assert r.max_cal_feature_index_minus_own_origin == 0
    assert r.status == ('cold_start_empirical_fallback' if o < 480 else 'fitted')

@pytest.mark.parametrize('variable', core.VARIABLES)
@pytest.mark.parametrize('h', range(1, 25), ids=lambda v: f'h{v}')
def test_every_real_variable_horizon_has_exact_same_targets_and_complete_scores(variable, h):
    s = table('scores')
    rows = s[(s.variable == variable) & (s.horizon_h == h)]
    assert set(rows.model) == set(core.MODELS) and len(rows) == 5
    assert (rows.n == 8592).all()
    assert np.isfinite(rows.select_dtypes('number')).all().all()
    cv = table('coverage_width')
    cv = cv[(cv.variable == variable) & (cv.horizon_h == h)]
    assert len(cv) == 15
    for model in core.MODELS:
        m = cv[cv.model == model].sort_values('nominal')
        np.testing.assert_allclose(m.nominal, core.NOMINAL)
        assert (m.mean_width_sharpness >= -1e-7).all()
        verdict = table('calibration_verdicts')
        v = verdict[(verdict.variable == variable) & (verdict.horizon_h == h) & (verdict.model == model)].iloc[0]
        assert v.verdict == ('calibrated' if core.coverage_verdict(m.coverage) else 'not-calibrated')
        q = table('quantile_reliability')
        q = q[(q.variable == variable) & (q.horizon_h == h) & (q.model == model)].sort_values('q')
        assert len(q) == 19
        np.testing.assert_allclose(q.q, core.Q)
        assert (q.pinball_loss >= -1e-10).all()
        assert (q.empirical_F_le >= q.empirical_F_lt).all()
        p = table('pit_histogram')
        p = p[(p.variable == variable) & (p.horizon_h == h) & (p.model == model)]
        assert len(p) == 10 and p['count'].sum() == 8592
    a = table('issuance_audit')
    a = a[(a.variable == variable) & (a.horizon_h == h)].iloc[0]
    assert a.n_forecasts == 8592 and a.target_index_min == 168 and a.target_index_max == 8759
    assert a.origin_index_min == 168-h and a.origin_index_max == 8759-h
    assert a.max_feature_index_minus_origin <= 0 and a.max_fit_label_index_minus_origin <= 0
    assert a.calibration_labels_never_after_origin
    assert a.cold_start_fallback_forecasts == 480+h-168
    b = table('bootstrap_comparisons')
    b = b[(b.variable == variable) & (b.horizon_h == h)]
    assert set(b.block_days) == {7, 14} and set(b.baseline) == set(core.MODELS[:2])
    assert (b.replicates == 1000).all() and (b.n_hours == 8592).all() and (b.n_days == 358).all()
    assert np.isfinite(b[['mean_difference_model_minus_baseline', 'ci95_lower', 'ci95_upper']]).all().all()
    assert (b.ci95_lower <= b.ci95_upper).all()
    assert not b.duplicated(['model', 'baseline', 'metric', 'block_days']).any()

@pytest.mark.parametrize('variable', ('pv', 'load'))
def test_real_variable_refit_and_cqr_holdout_are_future_poison_invariant(variable):
    # Price equivalent is in test_step2b_core.py; these cases cover the other two.
    d = core.load_input(ROOT/'data/cleaned_2023_hourly.csv').iloc[:720]
    y = d[variable].to_numpy()
    t = np.repeat(np.arange(168, 625), 24)
    h = np.tile(np.arange(1, 25), 457)
    o = t-h
    c = core.Config(split_cal_hours=48, fit_window_hours=96, n_estimators=3,
                    num_leaves=5, min_child_samples=5)
    altered = y.copy()
    altered[601:] = 1e6
    clean_X, poison_X = [core.make_features(z, d.date, o, t) for z in (y, altered)]
    m1, fit, cal = core.fit_models(clean_X, y, o, t, 600, c)
    m2, fit2, cal2 = core.fit_models(poison_X, altered, o, t, 600, c)
    assert m1 is not None and m2 is not None
    np.testing.assert_array_equal(fit, fit2)
    np.testing.assert_array_equal(cal, cal2)
    observed = fit | cal | (o == 600)
    np.testing.assert_array_equal(clean_X[observed], poison_X[observed])
    p1 = core.predict_models(m1, clean_X[cal | (o == 600)], variable)
    p2 = core.predict_models(m2, poison_X[cal | (o == 600)], variable)
    np.testing.assert_array_equal(p1, p2)


def test_primary_gate_has_all_72_variable_horizon_verdicts_and_216_nominal_checks():
    v = table('primary_calibration_verdicts')
    assert len(v) == 72 and set(v.variable) == set(core.VARIABLES)
    assert set(v.horizon_h) == set(range(1, 25)) and set(v.model) == {'adaptive_cqr'}
    assert not v.duplicated(['variable', 'horizon_h']).any()
    assert set(v.verdict).issubset({'calibrated', 'not-calibrated'})
    c = table('coverage_width')
    assert len(c[c.model == 'adaptive_cqr']) == 216


def test_dirac_baselines_have_zero_width_and_are_never_claimed_calibrated():
    c = table('coverage_width')
    b = c[c.model.isin(core.MODELS[:2])]
    assert (b.mean_width_sharpness == 0).all()
    v = table('calibration_verdicts')
    assert (v[v.model.isin(core.MODELS[:2])].verdict == 'not-calibrated').all()


def test_step1b_is_accepted_and_step3_has_not_been_started():
    import json
    m = json.loads((OUT/'manifest.json').read_text())
    assert 'STEP 1b' in m['scope'] and 'STEP 3 NOT STARTED' in m['scope']
    assert m['evaluation_rows_per_model'] == 618624
    assert m['evaluation_target_hours'] == 8592

@pytest.mark.parametrize('variable', core.VARIABLES)
def test_rolling_engine_maturity_refit_and_cqr_are_future_poison_invariant(variable, monkeypatch, tmp_path):
    """Execute the real engine through its first fitted week, twice per variable.

    This checks inference batching, split reset, delayed model-version scores,
    final CQR feedback and all forecasts issued by origin 647, not just selectors.
    Future poisoning affects actual input values only after origin 647.
    """
    import pickle
    import step2b_run as runner
    from dataclasses import replace
    d = core.load_input(ROOT/'data/cleaned_2023_hourly.csv')
    altered = d.copy()
    altered.loc[648:, variable] = 1e6
    captured = []
    class CheckpointStop(Exception):
        pass
    def intercept_checkpoint(state, *args):
        if state['next_origin'] == 648:
            captured.append(pickle.loads(pickle.dumps(state, protocol=5)))
            raise CheckpointStop
    monkeypatch.setattr(runner, 'checkpoint', intercept_checkpoint)
    config = replace(core.Config(), n_estimators=3, num_leaves=5, min_child_samples=5)
    for run_index, data in enumerate((d, altered)):
        monkeypatch.setattr(runner, 'load_input', lambda path, data=data: data)
        with pytest.raises(CheckpointStop):
            runner.run_variable(variable, ROOT, tmp_path/f'out{run_index}', tmp_path/f'runtime{run_index}', config)
    a, b = captured
    target_indices = np.arange(8760)[:, None]
    h = np.arange(1, 25)[None, :]
    issued = (target_indices >= 168) & (target_indices-h <= 647)
    assert a['version'] == b['version'] == 0
    np.testing.assert_array_equal(a['conf'][issued], b['conf'][issued])
    np.testing.assert_array_equal(a['raw'][issued], b['raw'][issued])
    np.testing.assert_array_equal(a['alpha'], b['alpha'])
    np.testing.assert_array_equal(a['feedback_count'], b['feedback_count'])
    for k in range(24):
        np.testing.assert_array_equal(np.array(a['scores'][k]), np.array(b['scores'][k]))
        np.testing.assert_array_equal(np.array(a['median_errors'][k]), np.array(b['median_errors'][k]))
        assert a['max_cal_label'][k] <= 647
