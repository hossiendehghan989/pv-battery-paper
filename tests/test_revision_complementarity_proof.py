from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon as rh
from revision_complementarity_input_audit import audit_lp_inputs


def test_committed_lp_inputs_satisfy_complementarity_price_and_nonnegative_data_conditions():
    result = audit_lp_inputs()
    threshold = result["strict_price_threshold_eur_per_kwh"]

    assert result["origin_count"] == rh.T_END - rh.T_START + 1 == 8569
    assert result["scenario_count"] == rh.S_SCEN == 20
    assert result["cleaned_series"]["rows"] == 8760
    assert result["cleaned_series"]["variables"]["price"]["min"] == 0.0
    assert result["cleaned_series"]["variables"]["price"]["negative_count"] == 0
    assert result["cleaned_series"]["variables"]["price"]["zero_count"] == 70
    assert result["cleaned_series"]["variables"]["price"]["at_or_below_price_threshold_count"] == 0
    assert result["raw_price_forecast_anchors"]["min"] > threshold
    assert np.isclose(result["raw_price_forecast_anchors"]["min"], -0.123718895, atol=1e-9, rtol=0.0)
    assert result["raw_price_forecast_anchors"]["at_or_below_price_threshold_count"] == 0

    for policy, variables in result["lp_inputs_by_policy"].items():
        assert variables["pv"]["min"] >= 0.0, policy
        assert variables["load"]["min"] >= 0.0, policy
        assert variables["price"]["min"] == 0.0, policy
        assert variables["price"]["negative_count"] == 0, policy
        assert variables["price"]["nonfinite_count"] == 0, policy
        assert variables["price"]["at_or_below_price_threshold_count"] == 0, policy

    assert (
        result["lp_inputs_by_policy"]["adaptive_scenario"]["price"]["count"]
        == 8569 * rh.H * rh.S_SCEN
    )


def _soc_path(c: np.ndarray, d: np.ndarray, initial_soc: float) -> np.ndarray:
    soc = np.empty((c.shape[0], c.shape[1] + 1), dtype=float)
    soc[:, 0] = initial_soc
    for k in range(c.shape[1]):
        soc[:, k + 1] = soc[:, k] + rh.ETA * c[:, k] - d[:, k] / rh.ETA
    return soc


def _assert_scenario_plan_feasible(
    pv: np.ndarray,
    load: np.ndarray,
    c: np.ndarray,
    d: np.ndarray,
    g: np.ndarray,
    q: np.ndarray,
    soc: np.ndarray,
) -> None:
    tol = 1e-10
    assert np.allclose(g + pv - q + d, load + c, atol=tol, rtol=0.0)
    assert np.allclose(soc[:, 1:], soc[:, :-1] + rh.ETA * c - d / rh.ETA, atol=tol, rtol=0.0)
    assert np.all(c >= -tol) and np.all(d >= -tol) and np.all(g >= -tol)
    assert np.all(q >= -tol) and np.all(q <= pv + tol)
    assert np.all(c + d <= rh.PMAX + tol)
    assert np.all(soc >= rh.S_MIN - tol) and np.all(soc <= rh.S_MAX + tol)


def test_noncorner_soc_preserving_exchange_is_strictly_improving_above_price_threshold():
    theta = rh.ETA * rh.ETA
    beta = 1.0 - theta
    threshold = -rh.LAMBDA * (1.0 + theta) / beta
    price = -0.1950  # Above the strict cutoff for the configured parameters.
    assert price > threshold

    pv = np.array([[0.0]])
    load = np.array([[1.0]])
    c = np.array([[1.0]])
    d = np.array([[theta]])
    q = np.array([[0.0]])
    g = np.array([[1.0 + beta]])
    soc = _soc_path(c, d, 1.2)
    _assert_scenario_plan_feasible(pv, load, c, d, g, q, soc)

    eps = 0.01
    c_new = c.copy()
    d_new = d.copy()
    g_new = g.copy()
    c_new[0, 0] -= eps
    d_new[0, 0] -= theta * eps
    g_new[0, 0] -= beta * eps
    soc_new = _soc_path(c_new, d_new, 1.2)
    _assert_scenario_plan_feasible(pv, load, c_new, d_new, g_new, q, soc_new)
    assert np.allclose(soc_new, soc, atol=1e-12, rtol=0.0)

    before = float(np.sum(price * g + rh.LAMBDA * (c + d)))
    after = float(np.sum(price * g_new + rh.LAMBDA * (c_new + d_new)))
    assert after < before


def test_shared_first_step_corner_can_be_repaired_at_future_soc_ceiling():
    theta = rh.ETA * rh.ETA
    beta = 1.0 - theta
    alpha = 1.0 / rh.ETA - rh.ETA
    threshold = -rh.LAMBDA * (1.0 + theta) / beta
    price_at_grid_repair = -0.1950
    assert price_at_grid_repair > threshold

    # Scenario 0 has the saturated-curtailment/zero-import corner at k=0.
    # Scenario 1 has grid import there. Both share the same initial SOC and
    # first-stage charge/discharge; their k=1 recourse uses different balance
    # repairs (curtailment increase versus grid reduction).
    pv = np.array([[1.0, 1.0], [0.0, 0.0]])
    load = np.array([[0.0, 0.0], [1.0, 1.0]])
    c1 = alpha / rh.ETA
    c = np.array([[1.0, c1], [1.0, c1]])
    d = np.array([[1.0, 0.0], [1.0, 0.0]])
    g = np.array([[0.0, 0.0], [1.0, 1.0 + c1]])
    q = np.array([[1.0, 1.0 - c1], [0.0, 0.0]])
    price = np.array([[0.0, 0.10], [0.0, price_at_grid_repair]])
    soc = _soc_path(c, d, rh.S_MAX)
    _assert_scenario_plan_feasible(pv, load, c, d, g, q, soc)
    assert np.isclose(soc[0, 2], rh.S_MAX)
    assert np.isclose(soc[1, 2], rh.S_MAX)

    eps = 0.01
    delta = alpha * eps
    repair = delta / rh.ETA
    c_new = c.copy()
    d_new = d.copy()
    g_new = g.copy()
    q_new = q.copy()

    # The shared equal reduction leaves both first-step balances unchanged.
    c_new[:, 0] -= eps
    d_new[:, 0] -= eps
    # Scenario 0 uses curtailment slack; scenario 1 reduces grid import.
    c_new[:, 1] -= repair
    q_new[0, 1] += repair
    g_new[1, 1] -= repair
    soc_new = _soc_path(c_new, d_new, rh.S_MAX)
    _assert_scenario_plan_feasible(pv, load, c_new, d_new, g_new, q_new, soc_new)

    assert np.allclose(c_new[:, 0], c_new[0, 0])
    assert np.allclose(d_new[:, 0], d_new[0, 0])
    assert np.allclose(soc_new[:, 1], soc[:, 1] + delta)
    assert np.allclose(soc_new[:, 2], soc[:, 2])

    before = float(np.mean(np.sum(price * g + rh.LAMBDA * (c + d), axis=1)))
    after = float(np.mean(np.sum(price * g_new + rh.LAMBDA * (c_new + d_new), axis=1)))
    assert after < before
