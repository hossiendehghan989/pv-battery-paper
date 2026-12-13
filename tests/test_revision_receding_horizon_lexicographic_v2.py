from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_lexicographic_v2 as v2


def test_unique_primary_optimum_is_preserved():
    # x_charge + x_discharge = 1; minimizing discharge uniquely selects charge.
    result, detail = v2.lexicographic_lp(
        np.array([0.0, 1.0]),
        A_eq=np.array([[1.0, 1.0]]),
        b_eq=np.array([1.0]),
        bounds=[(0.0, 1.0), (0.0, 1.0)],
        first_charge_index=0,
        first_discharge_index=1,
    )
    assert result.x[0] == pytest.approx(1.0, abs=1e-9)
    assert result.x[1] == pytest.approx(0.0, abs=1e-9)
    assert abs(detail["primary_gap_eur"]) <= detail["primary_tolerance_eur"] + v2.PRIMARY_GAP_CHECK_EUR + 1e-12


def test_degenerate_primary_solution_selects_the_same_action_repeatedly():
    # All feasible actions cost the same; the tie-break selects minimum c+d,
    # then minimum c, producing (c,d)=(0,1) under c+d>=1.
    actions = []
    for _ in range(5):
        result, detail = v2.lexicographic_lp(
            np.zeros(2),
            A_ub=np.array([[-1.0, -1.0]]),
            b_ub=np.array([-1.0]),
            bounds=[(0.0, 1.0), (0.0, 1.0)],
            first_charge_index=0,
            first_discharge_index=1,
        )
        actions.append(result.x[:2].copy())
        assert abs(detail["primary_gap_eur"]) <= detail["primary_tolerance_eur"] + v2.PRIMARY_GAP_CHECK_EUR + 1e-12
    for action in actions:
        np.testing.assert_allclose(action, [0.0, 1.0], atol=1e-9, rtol=0.0)


def test_primary_tolerance_is_an_explicit_cap_on_tradeoff():
    # q is primary cost, c is executed throughput, and q+c>=1. With tau=0.1,
    # the secondary solve may trade at most 0.1 primary-cost units for less c.
    result, detail = v2.lexicographic_lp(
        np.array([1.0, 0.0, 0.0]),
        A_ub=np.array([[-1.0, -1.0, 0.0]]),
        b_ub=np.array([-1.0]),
        bounds=[(0.0, 1.0), (0.0, 1.0), (0.0, 0.0)],
        first_charge_index=1,
        first_discharge_index=2,
        primary_tolerance_abs_eur=0.1,
        primary_tolerance_rel=0.0,
    )
    assert result.x[0] == pytest.approx(0.1, abs=2e-8)
    assert result.x[1] == pytest.approx(0.9, abs=2e-8)
    assert detail["primary_gap_eur"] <= 0.1 + v2.PRIMARY_GAP_CHECK_EUR + 1e-12


def test_failed_lexicographic_stage_fails_closed(monkeypatch):
    original = v2._solve_lp

    def fail_secondary(objective, **kwargs):
        if kwargs["stage"] == "first-action-throughput":
            raise RuntimeError("simulated secondary-stage failure")
        return original(objective, **kwargs)

    monkeypatch.setattr(v2, "_solve_lp", fail_secondary)
    with pytest.raises(RuntimeError, match="simulated secondary-stage failure"):
        v2.lexicographic_lp(
            np.zeros(2),
            bounds=[(0.0, 1.0), (0.0, 1.0)],
            first_charge_index=0,
            first_discharge_index=1,
        )


def test_scenario_lp_preserves_nonanticipativity_under_tie_break():
    v2.reset_diagnostics()
    pv = np.zeros((2, v2.H), dtype=float)
    load = np.ones((2, v2.H), dtype=float)
    price = np.zeros((2, v2.H), dtype=float)
    lp = v2.build_lp(2)
    c0, d0 = v2.solve_plan(pv, load, price, v2.SOC0, lp)
    assert np.isfinite(c0) and np.isfinite(d0)
    assert v2.diagnostics()["max_nonanticipativity_action_gap_kw"] <= v2.ACTION_TOL_KW
    assert v2.diagnostics()["max_primary_objective_gap_eur"] <= v2.diagnostics()["max_primary_tolerance_eur"] + v2.PRIMARY_GAP_CHECK_EUR + 1e-12
