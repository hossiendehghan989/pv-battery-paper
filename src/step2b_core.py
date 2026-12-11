"""STEP 2b: causal target-aligned probabilistic forecasting primitives.

Observation index o is the LAST observed hour. Forecast target t=o+h.
No realized target, published-future price, weather, or oracle input is used.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from collections import deque
import hashlib
import json
import numpy as np
import pandas as pd

Q = np.round(np.arange(.05, 1, .05), 2)
NOMINAL = (.50, .80, .90)
VARIABLES = ('pv', 'load', 'price')
MODELS = ('persistence', 'seven_day_mean', 'hour_season_empirical',
          'boosted_quantile', 'adaptive_cqr')
EVAL_START = 168
ORIGIN_LAGS = (1, 24, 48, 72, 120)
DAY_LAGS = (24, 48, 72, 96, 120, 144, 168)
ROLLS = {24: ('mean', 'std', 'min', 'max'), 72: ('mean', 'std'),
         120: ('mean', 'std')}
CALENDAR = ('hour_sin', 'hour_cos', 'weekday_sin', 'weekday_cos',
            'year_sin', 'year_cos', 'season', 'horizon')
FEATURES = tuple([f'origin_lag_{l}' for l in ORIGIN_LAGS] +
                 [f'roll_{w}_{s}' for w, stats in ROLLS.items() for s in stats] +
                 [f'target_lag_{l}' for l in DAY_LAGS] + ['same_hour_mean7'] + list(CALENDAR))

@dataclass(frozen=True)
class Config:
    retrain_hours: int = 168
    split_cal_hours: int = 168
    fit_window_hours: int = 2160
    origin_stride: int = 6
    min_fit_rows: int = 96
    empirical_window_days: int = 90
    conformal_window: int = 672
    gamma: float = .01
    n_estimators: int = 48
    num_leaves: int = 15
    min_child_samples: int = 24
    max_bin: int = 31
    seed: int = 20261026
    bootstrap_reps: int = 1000
    bootstrap_blocks_days: tuple = (7, 14)


def season(month):
    m = np.asarray(month)
    return np.select([np.isin(m, [12, 1, 2]), np.isin(m, [3, 4, 5]),
                      np.isin(m, [6, 7, 8])], [0, 1, 2], default=3).astype(int)


def load_input(path):
    d = pd.read_csv(path, usecols=['date', 'pv_kw', 'load_kw', 'price_eur_per_kwh'])
    d['date'] = pd.to_datetime(d['date'])
    assert d.date.is_monotonic_increasing and d.date.is_unique
    assert (d.date.diff().dropna() == pd.Timedelta(hours=1)).all()
    d = d.rename(columns={'pv_kw': 'pv', 'load_kw': 'load', 'price_eur_per_kwh': 'price'})
    assert np.isfinite(d[list(VARIABLES)].to_numpy()).all()
    return d


def input_hash(d):
    return hashlib.sha256(d.to_csv(index=False).encode()).hexdigest()


def feature_sources(o, t):
    """Every observed feature has a concrete source range; calendars use no labels."""
    assert 1 <= t-o <= 24 and o >= 119 and t >= EVAL_START
    trace = {f'origin_lag_{l}': (o-l+1, o-l+1) for l in ORIGIN_LAGS}
    trace.update({f'roll_{w}_{s}': (o-w+1, o) for w, stats in ROLLS.items() for s in stats})
    trace.update({f'target_lag_{l}': (t-l, t-l) for l in DAY_LAGS})
    trace['same_hour_mean7'] = (t-168, t-24)
    trace.update({name: None for name in CALENDAR})
    assert set(trace) == set(FEATURES)
    assert all(v is None or (0 <= v[0] <= v[1] <= o) for v in trace.values())
    return trace


def make_features(y, dates, origins, targets):
    """Vectorized features with strictly bounded observed source indices."""
    y = np.asarray(y, float)
    o, t = np.asarray(origins, int), np.asarray(targets, int)
    assert o.shape == t.shape and np.all((t-o >= 1) & (t-o <= 24))
    assert np.all(o >= 119) and np.all(t >= EVAL_START)
    a = []
    for l in ORIGIN_LAGS:
        a.append(y[o-l+1])
    s = pd.Series(y)
    for w, stats in ROLLS.items():
        r = s.rolling(w, min_periods=w)
        for stat in stats:
            v = r.std(ddof=0) if stat == 'std' else getattr(r, stat)()
            a.append(v.to_numpy()[o])
    day_values = []
    for l in DAY_LAGS:
        assert np.all(t-l <= o) and np.all(t-l >= 0)
        v = y[t-l]
        a.append(v)
        day_values.append(v)
    a.append(np.mean(day_values, axis=0))
    dt = pd.DatetimeIndex(dates)[t]
    a += [np.sin(2*np.pi*dt.hour/24), np.cos(2*np.pi*dt.hour/24),
          np.sin(2*np.pi*dt.dayofweek/7), np.cos(2*np.pi*dt.dayofweek/7),
          np.sin(2*np.pi*(dt.dayofyear-1)/365.25),
          np.cos(2*np.pi*(dt.dayofyear-1)/365.25), season(dt.month), (t-o)/24]
    out = np.column_stack(a).astype(np.float32)
    assert out.shape[1] == len(FEATURES) and np.isfinite(out).all()
    return out


def base_forecasts(y, dates, config=Config()):
    """Same-hour causal baselines, identical across h<=24 for a fixed target.

    All source observations are at t-24 or earlier. Seasonal pool falls back
    to same hour, never to future/current-target observations. The initial
    t<24 rows are unused. A 7-day mean uses available days before day 7.
    """
    y = np.asarray(y, float)
    n = len(y)
    emp = np.full((n, len(Q)), np.nan)
    pers, mean = np.full(n, np.nan), np.full(n, np.nan)
    ss = season(pd.DatetimeIndex(dates).month)
    counts = np.zeros(n, int)
    for t in range(24, n):
        idx = np.arange(t-24, max(-1, t-config.empirical_window_days*24-1), -24)
        pool = idx[ss[idx] == ss[t]]
        if len(pool) < 7:
            pool = idx
        assert len(pool) and np.max(pool) <= t-24
        pers[t], mean[t] = y[t-24], np.mean(y[idx[:7]])
        emp[t], counts[t] = np.quantile(y[pool], Q), len(pool)
    return pers, mean, emp, counts


def training_masks(o, target_grid, origin_grid, config=Config()):
    """Chronological fit/calibration split, re-created at every retraining."""
    t, src = np.asarray(target_grid), np.asarray(origin_grid)
    fit_end = o-config.split_cal_hours
    fit_start = max(EVAL_START, fit_end-config.fit_window_hours+1)
    fit = ((t >= fit_start) & (t <= fit_end) & (src % config.origin_stride == 0))
    # Fixed-model calibration predictions must also be causal at their OWN
    # historical origins, not merely have disjoint target labels.
    cal = ((t > fit_end) & (t <= o) & (src >= fit_end))
    assert np.all(src[fit] < t[fit]) and np.all(t[fit] <= fit_end)
    assert np.all(t[cal] <= o) and not np.any(fit & cal)
    if fit.any() and cal.any():
        assert np.max(t[fit]) < np.min(t[cal])
        assert np.max(t[fit]) <= np.min(src[cal])
    return fit, cal


def fit_models(X, y, origins, targets, o, config=Config()):
    from lightgbm import LGBMRegressor
    fit, cal = training_masks(o, targets, origins, config)
    if fit.sum() < config.min_fit_rows:
        return None, fit, cal
    models = []
    for q in Q:
        m = LGBMRegressor(objective='quantile', alpha=float(q),
                          n_estimators=config.n_estimators, num_leaves=config.num_leaves,
                          min_child_samples=config.min_child_samples, max_bin=config.max_bin,
                          learning_rate=.08, reg_lambda=1., random_state=config.seed,
                          n_jobs=1, verbosity=-1, deterministic=True, force_col_wise=True)
        m.fit(X[fit], np.asarray(y)[targets[fit]])
        models.append(m)
    return models, fit, cal


def predict_models(models, X, variable):
    # Booster.predict avoids sklearn feature-name warning on ndarray inference.
    out = np.column_stack([m.booster_.predict(X, num_threads=1) for m in models])
    out.sort(axis=-1)  # preregistered monotone rearrangement
    if variable in ('pv', 'load'):
        out = np.maximum(out, 0.)
    return out.astype(np.float32)


def conformity(raw, actual):
    raw = np.asarray(raw)
    y = np.asarray(actual)
    return np.maximum(raw[..., :9] - y[..., None], y[..., None] - raw[..., 18:9:-1])


def finite_sample_radius(scores, alpha):
    """CQR order-statistic radius. Bounded-rank variant, explicitly audited.

    Clipping k to n instead of +infinity sacrifices universal finite-sample
    coverage for very small alpha. No such guarantee is claimed here.
    """
    s = np.asarray(scores, float)
    assert s.ndim == 2 and s.shape[1] == 9 and len(s)
    alpha = np.asarray(alpha, float)
    k = np.ceil((len(s)+1)*(1-alpha)).astype(int)
    clipped = (k > len(s)) | (k < 1)
    k = np.clip(k, 1, len(s))
    v = np.sort(s, axis=0)
    return v[k-1, np.arange(9)], clipped


def coherent_cqr(raw, radius, median_error, variable):
    """Conformal central pairs; outward nesting, point median, physical bounds.

    Empty shrunken pairs become singleton raw medians. Outward nesting can
    only widen central intervals. Coverage is evaluated AFTER these steps.
    """
    raw = np.asarray(raw, float)
    lo, hi = raw[:9]-radius, raw[18:9:-1]+radius
    center = raw[9]
    crossed = lo > hi
    lo = np.where(crossed, center, lo)
    hi = np.where(crossed, center, hi)
    for j in range(7, -1, -1):
        lo[j] = min(lo[j], lo[j+1])
        hi[j] = max(hi[j], hi[j+1])
    med = np.clip(center+median_error, lo[8], hi[8])
    out = np.r_[lo, med, hi[::-1]]
    if variable in ('pv', 'load'):
        out = np.maximum(out, 0.)
    assert np.all(np.diff(out) >= -1e-12)
    return out.astype(np.float32), int(crossed.sum())


def alpha_update(alpha, errors, gamma=.01):
    nominal_errors = 2*Q[:9]
    return np.clip(np.asarray(alpha)+gamma*(nominal_errors-np.asarray(errors)), .001, .999)


def central_interval(pred, nominal):
    tail = (1-nominal)/2
    j = int(np.argmin(abs(Q-tail)))
    assert abs(Q[j]-tail) < 1e-8
    return pred[..., j], pred[..., 18-j]


def pinball(y, pred):
    e = np.asarray(y)[..., None]-np.asarray(pred)
    return np.maximum(Q*e, (Q-1)*e)


def crps(y, pred):
    """Exact CRPS of the declared bounded piecewise-linear inverse CDF.

    Q(p) constant for p<=.05 and p>=.95; linear between supplied quantiles.
    This is not a three-quantile/truncated trapezoidal approximation.
    """
    y, pred = np.asarray(y, float), np.asarray(pred, float)
    assert pred.shape[:-1] == y.shape and pred.shape[-1] == len(Q)
    pp = np.r_[0., Q, 1.]
    qq = np.concatenate([pred[..., :1], pred, pred[..., -1:]], axis=-1)
    out = np.zeros_like(y)
    for j in range(len(pp)-1):
        a, b = pp[j:j+2]
        u, v = qq[..., j], qq[..., j+1]
        slope = (v-u)/(b-a)
        intercept = u-slope*a
        cross = np.where(slope > 0, a+(y-u)/np.where(slope > 0, slope, 1.),
                         np.where(y >= u, b, a))
        cross = np.clip(cross, a, b)
        def pos(p):
            return (y-intercept)*p*p/2-slope*p*p*p/3
        def neg(p):
            return (intercept-y)*p+(slope-intercept+y)*p*p/2-slope*p*p*p/3
        out += pos(cross)-pos(a)+neg(b)-neg(cross)
    return np.maximum(2*out, 0.)


def pit(y, pred, uniforms):
    """Randomized generalized PIT F(y-)+U*[F(y)-F(y-)] for distribution atoms."""
    y, pred = np.asarray(y), np.asarray(pred)
    pp = np.r_[0., Q, 1.]
    qq = np.concatenate([pred[..., :1], pred, pred[..., -1:]], axis=-1)
    strict, atom = np.zeros_like(y, float), np.zeros_like(y, float)
    for j in range(len(pp)-1):
        lo, hi, dp = qq[..., j], qq[..., j+1], pp[j+1]-pp[j]
        flat = hi == lo
        fraction = np.clip((y-lo)/np.where(flat, 1., hi-lo), 0, 1)
        strict += dp*np.where(flat, (y > lo).astype(float), fraction)
        atom += dp*(flat & (y == lo))
    return np.clip(strict+np.asarray(uniforms)*atom, 0, 1), atom


def coverage_verdict(coverages):
    errors = np.asarray(coverages)-np.asarray(NOMINAL)
    return bool(np.all(np.abs(errors) <= .030000000000001))


def moving_block_counts(n_days, block_days, reps, seed):
    """Non-circular paired moving blocks; truncated only at replicate end."""
    assert 1 <= block_days <= n_days
    rng = np.random.default_rng(seed)
    blocks = int(np.ceil(n_days/block_days))
    starts = rng.integers(0, n_days-block_days+1, size=(reps, blocks))
    idx = (starts[..., None]+np.arange(block_days)).reshape(reps, -1)[:, :n_days]
    counts = np.array([np.bincount(row, minlength=n_days) for row in idx], dtype=float)
    assert np.all(counts.sum(axis=1) == n_days)
    return counts, idx
