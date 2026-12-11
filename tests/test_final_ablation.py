from itertools import product
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import information_value_ablation as iva

FINAL = ROOT / 'results' / 'information_value_ablation_final'


def test_reference_gap_audit_reproduces_action_divergence_and_degeneracy():
    p = FINAL / 'audit' / 'reference_gap_audit.json'
    assert p.exists(), 'Run `make ablation` before integration tests.'
    r = json.loads(p.read_text())
    assert r['legacy_hours'] == 8592
    assert r['divergent_hours'] == 226
    assert r['all_divergences_in_hours_11_through_16'] is True
    assert r['divergent_hours_pv_greater_than_load'] == 212
    assert r['divergent_hours_curtailment_positive_either_trajectory'] == 209
    assert r['legacy_violations_curtailment_gt_pv'] == 0
    assert r['legacy_violations_charge_plus_discharge_gt_pmax'] == 0
    assert r['degeneracy_hypothesis_supported'] is True
    assert r['both_actions_on_legacy_optimal_face_for_all_first_10'] is True
    assert len(r['first_10_divergent_hours_lp_diagnostics']) == 10
    for row in r['first_10_divergent_hours_lp_diagnostics']:
        assert row['controlled_legacy_lp']['optimal'] is True
        assert row['controlled_constrained_lp']['optimal'] is True
        assert row['fix_legacy_action_in_legacy_lp']['optimal'] is True
        assert row['fix_constrained_action_in_legacy_lp']['optimal'] is True
        assert row['fix_legacy_action_in_legacy_lp']['legacy_optimal_action'] is True
        assert row['fix_constrained_action_in_legacy_lp']['legacy_optimal_action'] is True
        assert 'whole_horizon' in row['controlled_constrained_lp']['active_added_constraints']


def test_two_consecutive_full_cell_runs_have_byte_identical_total_costs():
    p = FINAL / 'determinism_check.json'
    assert p.exists(), 'Run `make ablation` before integration tests.'
    r = json.loads(p.read_text())
    assert r['cell'] == 'A1B1C1'
    assert r['byte_identical_total_costs'] is True
    assert r['run_1_float_hex'].encode() == r['run_2_float_hex'].encode()


def test_all_18_final_trajectories_respect_energy_soc_and_no_export_physics():
    gate_path = FINAL / 'reference_gate_assertions.json'
    assert gate_path.exists(), 'Run `make ablation` before integration tests.'
    gate = json.loads(gate_path.read_text())
    assert gate['passed'] is True
    limits = iva
    for a, b, c in product(['A1', 'A2', 'A3'], ['B0', 'B1'], ['C1', 'C2', 'C3']):
        x = pd.read_csv(FINAL / f'{a}{b}{c}.csv.gz', parse_dates=['date'])
        assert len(x) == 8592
        assert (x.date.diff().dropna() == pd.Timedelta(hours=1)).all()
        assert (x[['grid', 'curtail', 'charge', 'discharge']] >= -1e-9).all().all()
        assert (x.charge + x.discharge <= limits.P_MAX + 1e-8).all()
        assert (x.curtail <= x.pv + 1e-8).all()
        realized_deficit = np.maximum(0.0, x.load + x.charge - x.pv)
        assert (x.discharge <= realized_deficit + 1e-8).all()
        grid_expected = np.maximum(0.0, x.load + x.charge - x.pv - x.discharge)
        curtail_expected = np.maximum(0.0, x.pv - x.load - x.charge + x.discharge)
        assert np.allclose(x.grid, grid_expected, atol=1e-8, rtol=0.0)
        assert np.allclose(x.curtail, curtail_expected, atol=1e-8, rtol=0.0)
        s = np.r_[limits.SOC0, x.soc.to_numpy(float)[:-1]]
        expected_soc = s + limits.ETA_C*x.charge.to_numpy(float) - x.discharge.to_numpy(float)/limits.ETA_D
        assert np.allclose(x.soc, expected_soc, atol=1e-8, rtol=0.0)
        assert (x.soc >= limits.SOC_MIN - 1e-8).all()
        assert (x.soc <= limits.SOC_MAX + 1e-8).all()


def test_price_threshold_uses_separate_60_day_calibration_and_305_day_holdout():
    p = FINAL / 'price_threshold_rule.json'
    assert p.exists(), 'Run `make ablation` before integration tests.'
    r = json.loads(p.read_text())
    assert r['thresholds']['calibration_days'] == 60
    assert r['evaluation_days'] == 305
    assert r['headline_eligible'] is False
    x = pd.read_csv(FINAL / 'price_threshold_rule_test.csv')
    assert len(x) == 305 * 24
    assert r['worse_than_no_battery'] == (
        r['price_threshold_rule_test']['total_cost_eur'] >
        r['no_battery_same_test_window']['total_cost_eur']
    )


def test_bootstrap_contrasts_and_shapley_attribution_reconcile():
    boot = pd.read_csv(FINAL / 'paired_moving_block_bootstrap.csv')
    assert len(boot) == 51 * 2
    assert set(boot.block_days) == {7, 14}
    assert (boot.paired_days == 358).all()
    assert (boot.bootstrap_resamples == 5000).all()
    assert np.isfinite(boot[['ci_low_eur_per_day', 'ci_high_eur_per_day']]).all().all()
    assert (boot.ci_low_eur_per_day <= boot.ci_high_eur_per_day).all()

    summary = pd.read_csv(FINAL / 'summary_18_cells_and_baselines.csv').set_index('method')
    attribution = pd.read_csv(FINAL / 'shapley_attribution.csv')
    gap = summary.loc['A1B0C1', 'total_cost_eur'] - summary.loc['A3B1C3', 'total_cost_eur']
    assert abs(attribution.cost_reduction_eur.sum() - gap) < 1e-8


def test_a2_1300_price_publication_contract_before_and_after_cutoff():
    d = iva.load_data()
    idx_before = int(d.index[(d.date == pd.Timestamp('2023-02-10 12:00:00'))][0])
    f_before = iva.forecast_at(d, idx_before, 'A2', False, 'C1')
    next_day = d.loc[idx_before, 'date'].normalize() + pd.Timedelta(days=1)
    k = int((next_day - d.loc[idx_before, 'date']).total_seconds() // 3600)
    hist = iva.historical_hourly(d, d.loc[idx_before, 'date'])
    assert abs(f_before.loc[k, 'price'] - hist.loc[next_day.hour, 'price']) < 1e-12

    idx_after = int(d.index[(d.date == pd.Timestamp('2023-02-10 13:00:00'))][0])
    f_after = iva.forecast_at(d, idx_after, 'A2', False, 'C1')
    ts = d.loc[idx_after, 'date']
    next_day = ts.normalize() + pd.Timedelta(days=1)
    k = int((next_day - ts).total_seconds() // 3600)
    assert abs(f_after.loc[k, 'price'] - d.loc[idx_after + k, 'price']) < 1e-12


def test_no_leakage_contract_for_every_axis_level():
    d = iva.load_data()
    idx = iva.EVAL_START + 37
    for a, b, c in product(['A1', 'A2', 'A3'], ['B0', 'B1'], ['C1', 'C2', 'C3']):
        base = iva.forecast_at(d, idx, a, b == 'B1', c)
        current_change = d.copy()
        current_change.loc[idx, ['pv', 'load', 'price']] += 7.123
        changed = iva.forecast_at(current_change, idx, a, b == 'B1', c)
        # B1 alone grants a current PV/load nowcast; current price exposure follows A.
        if b == 'B0':
            assert np.allclose(base.loc[0, ['pv', 'load']].to_numpy(float), changed.loc[0, ['pv', 'load']].to_numpy(float))
        else:
            assert not np.allclose(base.loc[0, ['pv', 'load']].to_numpy(float), changed.loc[0, ['pv', 'load']].to_numpy(float))
        if a == 'A1':
            assert abs(float(base.loc[0, 'price']) - float(changed.loc[0, 'price'])) < 1e-12
        else:
            # A2 knows the current-day price and A3 is full price oracle.
            assert abs(float(base.loc[0, 'price']) - float(changed.loc[0, 'price'])) > 1e-6

        # Perturb all realized future PV/load/prices. Only explicitly authorized
        # oracle axes may expose those target observations to the 24-hour forecast.
        future_change = d.copy()
        future_change.loc[idx+1:, ['pv', 'load', 'price']] += 3.456
        changed_future = iva.forecast_at(future_change, idx, a, b == 'B1', c)
        if c in ['C1', 'C2']:
            assert np.allclose(base[['pv', 'load']].to_numpy(float), changed_future[['pv', 'load']].to_numpy(float))
        else:
            assert not np.allclose(base.loc[1:, ['pv', 'load']].to_numpy(float), changed_future.loc[1:, ['pv', 'load']].to_numpy(float))
        if a == 'A1':
            assert np.allclose(base.price.to_numpy(float), changed_future.price.to_numpy(float))
