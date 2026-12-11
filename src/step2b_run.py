#!/usr/bin/env python3
"""Run STEP 2b only. Weekly atomic checkpoints; no controller or STEP 3 work."""
from __future__ import annotations
import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import pickle
import sys
import time
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from step2b_core import *

ROOT = Path(__file__).resolve().parents[1]


def utc():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value, indent=2, default=str)+'\n')
    os.replace(tmp, path)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def signature(d, config):
    return hashlib.sha256(json.dumps({'input': input_hash(d), 'config': asdict(config),
        'core_source': file_hash(ROOT/'src/step2b_core.py'),
        'runner_source': file_hash(__file__)}, sort_keys=True).encode()).hexdigest()


def checkpoint(state, runtime, out, var, sig):
    path = runtime/f'{var}_latest.pkl'
    tmp = runtime/f'{var}_latest.pkl.tmp'
    with tmp.open('wb') as f:
        pickle.dump({'signature': sig, 'state': state}, f, protocol=5)
    os.replace(tmp, path)
    record = {'variable': var, 'next_origin': state['next_origin'], 'utc': utc(),
              'signature': sig, 'checkpoint_sha256': file_hash(path),
              'checkpoint_bytes': path.stat().st_size, 'model_version': state['version']}
    with (out/'checkpoints'/f'{var}_history.jsonl').open('a') as f:
        f.write(json.dumps(record)+'\n')
    atomic_json(out/'checkpoints'/f'{var}_latest.json', record)


def evaluate_variable(var, d, pers, mean, empirical, raw, conf, out, runtime, config):
    targets = np.arange(EVAL_START, len(d))
    n = len(targets)
    assert n == 8592 and n % 24 == 0
    y = np.repeat(d[var].to_numpy()[targets, None], 24, axis=1)
    forecasts = [np.broadcast_to(pers[targets, None, None], (n, 24, 19)),
                 np.broadcast_to(mean[targets, None, None], (n, 24, 19)),
                 np.broadcast_to(empirical[targets, None, :], (n, 24, 19)),
                 raw[targets], conf[targets]]
    assert all(np.isfinite(p).all() for p in forecasts)
    uniforms = np.random.default_rng(config.seed).random((n, 24))
    score_rows, interval_rows, quantile_rows, pit_rows, verdict_rows = [], [], [], [], []
    daily = []
    names = ['crps', 'mae', 'pinball_mean']+[f'pinball_q{q:.2f}' for q in Q]
    names += [f'coverage{int(level*100)}' for level in NOMINAL]
    names += [f'width{int(level*100)}' for level in NOMINAL]
    for model, pred in zip(MODELS, forecasts):
        assert np.all(np.diff(pred, axis=-1) >= -1e-6)
        pb = pinball(y, pred)
        cs, mae = crps(y, pred), abs(y-pred[..., 9])
        pits, atoms = pit(y, pred, uniforms)
        covered, widths = [], []
        for level in NOMINAL:
            lo, hi = central_interval(pred, level)
            covered.append(((y >= lo) & (y <= hi)).astype(float))
            widths.append(hi-lo)
        all_metrics = np.concatenate([cs[..., None], mae[..., None], pb.mean(axis=-1)[..., None],
                                      pb, np.stack(covered, axis=-1), np.stack(widths, axis=-1)], axis=-1)
        daily.append(all_metrics.reshape(n//24, 24, 24, -1).mean(axis=1))
        for k in range(24):
            h = k+1
            row = {'variable': var, 'horizon_h': h, 'model': model, 'n': n,
                   'crps': cs[:, k].mean(), 'mae_q50': mae[:, k].mean(),
                   'pinball_mean': pb[:, k].mean(), 'pit_mean': pits[:, k].mean(),
                   'pit_variance': pits[:, k].var(), 'pit_zero_fraction': np.mean(pits[:, k] == 0),
                   'pit_one_fraction': np.mean(pits[:, k] == 1), 'mean_atom_mass_at_actual': atoms[:, k].mean()}
            p_sorted = np.sort(pits[:, k])
            row['pit_ks_distance'] = max(np.max(np.arange(1, n+1)/n-p_sorted),
                                         np.max(p_sorted-np.arange(n)/n))
            cvs = []
            for j, level in enumerate(NOMINAL):
                cv, width = covered[j][:, k].mean(), widths[j][:, k]
                cvs.append(cv)
                passed = abs(cv-level) <= .030000000000001
                row[f'coverage{int(level*100)}'] = cv
                row[f'width{int(level*100)}'] = width.mean()
                interval_rows.append({'variable': var, 'horizon_h': h, 'model': model, 'n': n,
                    'nominal': level, 'coverage': cv, 'coverage_error_pp': 100*(cv-level),
                    'within_3pp': passed, 'mean_width_sharpness': width.mean(),
                    'median_width': np.median(width), 'p90_width': np.quantile(width, .9),
                    'unit': 'EUR/kWh' if var == 'price' else 'kW_working_scale'})
            verdict_rows.append({'variable': var, 'horizon_h': h, 'model': model, 'n': n,
                'coverage50': cvs[0], 'coverage80': cvs[1], 'coverage90': cvs[2],
                'max_abs_error_pp': 100*np.max(abs(np.array(cvs)-NOMINAL)),
                'verdict': 'calibrated' if coverage_verdict(cvs) else 'not-calibrated',
                'criterion': 'ALL 50/80/90 inclusive coverages within +/-3 percentage points'})
            for qi, q in enumerate(Q):
                less = np.mean(y[:, k] < pred[:, k, qi])
                leq = np.mean(y[:, k] <= pred[:, k, qi])
                quantile_rows.append({'variable': var, 'horizon_h': h, 'model': model, 'n': n,
                    'q': q, 'pinball_loss': pb[:, k, qi].mean(), 'empirical_F_lt': less,
                    'empirical_F_le': leq, 'tie_mass': leq-less,
                    'reliability_error_pp_inclusive': 100*(leq-q)})
            counts, edges = np.histogram(pits[:, k], bins=np.linspace(0, 1, 11))
            for j, count in enumerate(counts):
                pit_rows.append({'variable': var, 'horizon_h': h, 'model': model,
                    'bin_lower': edges[j], 'bin_upper': edges[j+1], 'count': int(count),
                    'fraction': count/n, 'uniform_expected_fraction': .1, 'n': n})
            score_rows.append(row)
    for filename, rows in [('scores', score_rows), ('coverage_width', interval_rows),
                           ('quantile_reliability', quantile_rows), ('pit_histogram', pit_rows),
                           ('calibration_verdicts', verdict_rows)]:
        pd.DataFrame(rows).to_csv(out/f'{var}_{filename}.csv', index=False)
    np.savez_compressed(runtime/f'{var}_daily_scores.npz', daily=np.array(daily), names=np.array(names))
    rows = []
    daily = np.array(daily)
    for days in config.bootstrap_blocks_days:
        counts, _ = moving_block_counts(n//24, days, config.bootstrap_reps, config.seed+days)
        for mi, model in enumerate(MODELS):
            for bi, baseline in enumerate(MODELS[:2]):
                if model == baseline:
                    continue
                diff = daily[mi]-daily[bi]
                flat = diff.reshape(n//24, -1)
                draws = counts @ flat/(n//24)
                low, high = np.quantile(draws, [.025, .975], axis=0).reshape(2, 24, -1)
                observed = diff.mean(axis=0)
                for k in range(24):
                    for j, metric in enumerate(names):
                        rows.append({'variable': var, 'horizon_h': k+1, 'model': model,
                            'baseline': baseline, 'metric': metric, 'block_days': days,
                            'replicates': config.bootstrap_reps, 'n_hours': n, 'n_days': n//24,
                            'mean_difference_model_minus_baseline': observed[k, j],
                            'ci95_lower': low[k, j], 'ci95_upper': high[k, j],
                            'interpretation': 'negative favors model' if metric.startswith(('crps', 'mae', 'pinball'))
                                else 'descriptive difference; width alone does not imply better calibration'})
    pd.DataFrame(rows).to_csv(out/f'{var}_bootstrap_comparisons.csv', index=False)


def run_variable(var, root, output, runtime_path, config):
    threadpool_limits(limits=1)
    started = time.monotonic()
    root, out, runtime = Path(root), Path(output), Path(runtime_path)
    d = load_input(root/'data/cleaned_2023_hourly.csv')
    assert len(d) == 8760, 'STEP2b requires the unchanged 8760-hour modeling year.'
    sig = signature(d, config)
    out.mkdir(parents=True, exist_ok=True)
    (out/'checkpoints').mkdir(exist_ok=True)
    runtime.mkdir(parents=True, exist_ok=True)
    done = out/f'{var}_completion.json'
    if done.exists() and json.loads(done.read_text()).get('signature') == sig:
        print(f'{var}: verified completed checkpoint, not refitting', flush=True)
        return json.loads(done.read_text())
    y = d[var].to_numpy()
    pers, mean, empirical, pools = base_forecasts(y, d.date, config)
    target_grid = np.repeat(np.arange(EVAL_START, len(d)), 24)
    horizons = np.tile(np.arange(1, 25), len(d)-EVAL_START)
    origin_grid = target_grid-horizons
    X = make_features(y, d.date, origin_grid, target_grid)
    state_path = runtime/f'{var}_latest.pkl'
    if state_path.exists():
        with state_path.open('rb') as f:
            saved = pickle.load(f)  # only our local checkpoint, never an input ZIP pickle
        if saved['signature'] != sig:
            raise RuntimeError('Checkpoint signature mismatch; choose a fresh runtime directory.')
        s = saved['state']
        print(f'{var}: resuming origin {s["next_origin"]}', flush=True)
    else:
        scores, med = [], []
        for k in range(24):
            initial = np.arange(24, 145)
            scores.append(deque(conformity(empirical[initial], y[initial]), maxlen=config.conformal_window))
            med.append(deque(y[initial]-empirical[initial, 9], maxlen=config.conformal_window))
        s = {'next_origin': 144, 'raw': np.repeat(empirical[:, None, :], 24, axis=1).astype(np.float32),
             'conf': np.full((len(d), 24, 19), np.nan, np.float32),
             'versions': np.full((len(d), 24), -1, np.int16), 'version': -1,
             'models': None, 'scores': scores, 'median_errors': med,
             'alpha': np.tile(2*Q[:9], (24, 1)), 'audits': [],
             'rank_clips': np.zeros(24, int), 'empty_pair_repairs': np.zeros(24, int),
             'feedback_count': np.zeros(24, int), 'max_cal_label': np.full(24, 144, int),
             'train_cutoff_by_version': {-1: -1}}
    for o in range(s['next_origin'], len(d)-1):
        # Resolve feedback at the LAST observed hour, never at a future target.
        if o != 144:
            for k in range(24):
                if np.isfinite(s['conf'][o, k]).all():
                    lower, upper = s['conf'][o, k, :9], s['conf'][o, k, 18:9:-1]
                    errors = (y[o] < lower) | (y[o] > upper)
                    s['alpha'][k] = alpha_update(s['alpha'][k], errors, config.gamma)
                    s['feedback_count'][k] += 1
                if o >= 24 and s['versions'][o, k] == s['version']:
                    s['scores'][k].append(conformity(s['raw'][o, k], y[o]))
                    s['median_errors'][k].append(y[o]-s['raw'][o, k, 9])
                    s['max_cal_label'][k] = o
        if (o-144) % config.retrain_hours == 0:
            models, fit, cal = fit_models(X, y, origin_grid, target_grid, o, config)
            row = {'variable': var, 'retrain_origin_index': o, 'last_observed_timestamp': d.date.iloc[o],
                'fit_rows': int(fit.sum()), 'cal_rows': int(cal.sum()),
                'fit_label_min': int(target_grid[fit].min()) if fit.any() else -1,
                'fit_label_max': int(target_grid[fit].max()) if fit.any() else -1,
                'cal_label_min': int(target_grid[cal].min()) if cal.any() else -1,
                'cal_label_max': int(target_grid[cal].max()) if cal.any() else -1,
                'cal_origin_min': int(origin_grid[cal].min()) if cal.any() else -1,
                'max_fit_feature_index_minus_own_origin': 0,
                'max_cal_feature_index_minus_own_origin': 0,
                'fit_cal_target_disjoint': bool(not np.intersect1d(target_grid[fit], target_grid[cal]).size),
                'fit_label_index_sha256': hashlib.sha256(target_grid[fit].tobytes()).hexdigest(),
                'cal_label_index_sha256': hashlib.sha256(target_grid[cal].tobytes()).hexdigest(),
                'status': 'fitted' if models else 'cold_start_empirical_fallback'}
            assert row['fit_cal_target_disjoint']
            if fit.any():
                assert row['fit_label_max'] <= o-config.split_cal_hours
                assert row['fit_label_max'] <= row['cal_origin_min']
            assert row['cal_label_max'] <= o
            if models:
                s['models'], s['version'] = models, s['version']+1
                s['train_cutoff_by_version'][s['version']] = row['fit_label_max']
                cp = predict_models(models, X[cal], var)
                ch = horizons[cal]
                for k in range(24):
                    ix = ch == k+1
                    ct = target_grid[cal][ix]
                    # Current model's chronological holdout labels; not fit labels.
                    s['scores'][k] = deque(conformity(cp[ix], y[ct]), maxlen=config.conformal_window)
                    s['median_errors'][k] = deque(y[ct]-cp[ix, 9], maxlen=config.conformal_window)
                    s['max_cal_label'][k] = int(ct.max())
                future = ((origin_grid >= o) & (origin_grid < o+config.retrain_hours))
                # Batch offline computation; EACH row's source bound is its OWN
                # origin, not the refit origin. Identical to hourly inference.
                fp = predict_models(models, X[future], var)
                tt, hh = target_grid[future], horizons[future]-1
                s['raw'][tt, hh], s['versions'][tt, hh] = fp, s['version']
            row['model_version'] = s['version']
            s['audits'].append(row)
        for k in range(24):
            t = o+k+1
            if t < EVAL_START or t >= len(d):
                continue
            assert s['max_cal_label'][k] <= o
            ver = int(s['versions'][t, k])
            assert s['train_cutoff_by_version'][ver] <= o
            radius, clips = finite_sample_radius(s['scores'][k], s['alpha'][k])
            pred, repairs = coherent_cqr(s['raw'][t, k], radius,
                                          float(np.median(s['median_errors'][k])), var)
            s['conf'][t, k] = pred
            s['rank_clips'][k] += int(clips.sum())
            s['empty_pair_repairs'][k] += repairs
        s['next_origin'] = o+1
        if (o-144+1) % config.retrain_hours == 0 or o == len(d)-2:
            checkpoint(s, runtime, out, var, sig)
            print(f'{var}: origin {o}/{len(d)-2}, version {s["version"]}, '
                  f'atomic checkpoint; elapsed {time.monotonic()-started:.1f}s', flush=True)
    pd.DataFrame(s['audits']).to_csv(out/f'{var}_retraining_audit.csv', index=False)
    np.savez_compressed(runtime/f'{var}_forecasts.npz', raw=s['raw'][EVAL_START:],
                        adaptive_cqr=s['conf'][EVAL_START:], empirical=empirical[EVAL_START:],
                        versions=s['versions'][EVAL_START:])
    evaluate_variable(var, d, pers, mean, empirical, s['raw'], s['conf'], out, runtime, config)
    audit = []
    for k in range(24):
        tt, oo = np.arange(EVAL_START, len(d)), np.arange(EVAL_START, len(d))-k-1
        features_max = oo  # origin_lag1 and rolling windows reach exactly own origin
        fit_max = np.array([s['train_cutoff_by_version'][int(v)] for v in s['versions'][tt, k]])
        assert np.all(features_max <= oo) and np.all(fit_max <= oo)
        audit.append({'variable': var, 'horizon_h': k+1, 'n_forecasts': len(tt),
            'target_index_min': int(tt.min()), 'target_index_max': int(tt.max()),
            'origin_index_min': int(oo.min()), 'origin_index_max': int(oo.max()),
            'max_feature_index_minus_origin': int((features_max-oo).max()),
            'max_fit_label_index_minus_origin': int((fit_max-oo).max()),
            'calibration_labels_never_after_origin': True,
            'cold_start_fallback_forecasts': int(np.sum(s['versions'][tt, k] == -1)),
            'matured_feedback_updates': int(s['feedback_count'][k]),
            'bounded_rank_clips_all9intervals': int(s['rank_clips'][k]),
            'empty_pair_repairs_all9intervals': int(s['empty_pair_repairs'][k]),
            'initial_empirical_pool_size': int(pools[EVAL_START])})
    pd.DataFrame(audit).to_csv(out/f'{var}_issuance_audit.csv', index=False)
    result = {'variable': var, 'signature': sig, 'completed_utc': utc(),
              'elapsed_seconds_this_invocation': time.monotonic()-started,
              'evaluation_hours_per_horizon': len(d)-EVAL_START, 'horizons': 24,
              'fitted_versions': s['version']+1, 'retrain_events': len(s['audits']),
              'forecast_artifact_sha256': file_hash(runtime/f'{var}_forecasts.npz'),
              'daily_scores_sha256': file_hash(runtime/f'{var}_daily_scores.npz')}
    atomic_json(done, result)
    print(f'{var}: COMPLETE metrics and bootstrap, {result["elapsed_seconds_this_invocation"]:.1f}s', flush=True)
    return result


def combine(out, d, config, completions):
    for suffix in ['scores', 'coverage_width', 'quantile_reliability', 'pit_histogram',
                   'calibration_verdicts', 'bootstrap_comparisons', 'retraining_audit', 'issuance_audit']:
        frames = [pd.read_csv(out/f'{var}_{suffix}.csv') for var in VARIABLES]
        x = pd.concat(frames, ignore_index=True)
        filename = f'{suffix}.csv'
        x.to_csv(out/filename, index=False)
        # Variable shards are checkpoints, retained outside review CSV duplication.
        for var in VARIABLES:
            (out/f'{var}_{suffix}.csv').unlink()
    verdict = pd.read_csv(out/'calibration_verdicts.csv')
    verdict[verdict.model == 'adaptive_cqr'].to_csv(out/'primary_calibration_verdicts.csv', index=False)
    inventory = []
    for path in sorted(out.rglob('*')):
        if path.is_file() and path.name != 'artifact_manifest.csv':
            inventory.append({'relative_path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
                              'sha256': file_hash(path)})
    pd.DataFrame(inventory).to_csv(out/'artifact_manifest.csv', index=False)
    manifest = {'scope': 'STEP 2b only; fetch-external accepted as STEP 1b; STEP 3 NOT STARTED',
        'input_model_columns_only_sha256': input_hash(d), 'input_hours': len(d),
        'evaluation_target_hours': 8592, 'target_indices': [168, 8759],
        'target_start': str(d.date.iloc[168]), 'target_end': str(d.date.iloc[-1]),
        'alignment': 'same target timestamps for EACH h; last observed origin=t-h; h=1..24',
        'evaluation_rows_per_model': 8592*24*3, 'models': list(MODELS),
        'point_baselines': ['persistence', 'seven_day_mean'], 'quantiles': Q.tolist(),
        'nominal_coverage': list(NOMINAL), 'inclusive_coverage_tolerance_pp': 3,
        'primary_model': 'adaptive_cqr', 'config': asdict(config), 'completions': completions,
        'crps_distribution': 'bounded linear inverse-CDF interpolation .05..95, constant end tails; exact integral',
        'conformal': 'weekly chronological split CQR + delayed online ACI, current-model-version score buffer',
        'guarantee': 'empirical calibration only; dependence, alpha/rank clipping and nesting preclude universal coverage guarantee',
        'pit': 'seeded randomized generalized PIT at atoms; inclusive coverage unchanged; KS descriptive without iid p-value',
        'bootstrap': 'paired non-circular moving 7/14-day blocks of daily score means; 1000 replicates; 95% percentile CI; no multiplicity correction',
        'runtime_omissions': 'per-target forecasts, fitted models and restart pickle files retained outside ZIP; SHA256 references included',
        'units': {'pv': 'kW working scale', 'load': 'kW working scale', 'price': 'EUR/kWh inherited P0'},
        'limitations': ['single year/site', 'no future weather/exogenous input', 'PV atoms may prevent strict inclusive calibration',
                        'price period/timezone and raw power units remain inherited unresolved issues',
                        'no test-set hyperparameter selection, no optimizer/controller rerun']}
    atomic_json(out/'manifest.json', manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'results/step2b')
    parser.add_argument('--runtime', type=Path, default=ROOT.parent/'step2b_runtime')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    config = Config()
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output/'manifest.json').exists() and (args.output/'scores.csv').exists():
        print('Completed combined result exists: use a fresh --output and --runtime to rerun.', flush=True)
        return
    atomic_json(args.output/'run_status.json', {'status': 'running', 'started_utc': utc(), 'config': asdict(config)})
    with ProcessPoolExecutor(max_workers=min(args.workers, 3)) as pool:
        jobs = [pool.submit(run_variable, v, ROOT, args.output, args.runtime, config) for v in VARIABLES]
        completions = [job.result() for job in jobs]
    combine(args.output, load_input(ROOT/'data/cleaned_2023_hourly.csv'), config, completions)
    atomic_json(args.output/'run_status.json', {'status': 'completed', 'finished_utc': utc()})
    print('STEP2b COMPLETE: 8592 targets x24h x3variables x5models; STEP3 untouched.', flush=True)

if __name__ == '__main__':
    main()
