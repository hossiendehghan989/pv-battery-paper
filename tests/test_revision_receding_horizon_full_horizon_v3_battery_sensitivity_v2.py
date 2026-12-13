from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_full_horizon_v3 as v3
import revision_receding_horizon_full_horizon_v3_battery_sensitivity as sensitivity_v1
import revision_receding_horizon_full_horizon_v3_battery_sensitivity_v2 as sensitivity_v2


def test_v2_protocol_has_separate_namespace_and_declares_equivalent_shortcut():
    assert sensitivity_v2.OUT.name.endswith("battery_sensitivity_v2")
    assert sensitivity_v2.OUT != sensitivity_v1.OUT
    assert sensitivity_v2.SCHEMA_VERSION != sensitivity_v1.SCHEMA_VERSION
    protocol = sensitivity_v2._protocol_descriptor()
    shortcut = protocol["solver_contract"]["equivalent_zero_throughput_charge_ordering_shortcut"]
    assert "alternate sensitivity cases only" in shortcut["scope"]
    assert "global lower bound zero" in shortcut["proof"]


def test_zero_throughput_shortcut_skips_only_redundant_stage_three_and_keeps_gap_check(monkeypatch):
    calls = []
    primary_gap = 1.116291865e-9

    def fake_solve_lp(objective, *, A_ub, b_ub, A_eq, b_eq, bounds, stage):
        calls.append(stage)
        if stage == "primary":
            return SimpleNamespace(success=True, fun=2.0, x=np.array([2.0, 0.0, 0.0]))
        if stage == "first-action-throughput":
            return SimpleNamespace(success=True, fun=0.0, x=np.array([2.0 + primary_gap, 0.0, 0.0]))
        raise AssertionError("stage three must be skipped after its exact lower bound is attained")

    monkeypatch.setattr(v3.solver, "_solve_lp", fake_solve_lp)
    with sensitivity_v2._zero_throughput_charge_shortcut() as stats:
        result, detail = v3.solver.lexicographic_lp(
            np.array([1.0, 0.0, 0.0]),
            bounds=[(0.0, None), (0.0, None), (0.0, None)],
            first_charge_index=1,
            first_discharge_index=2,
        )

    assert calls == ["primary", "first-action-throughput"]
    assert np.array_equal(result.x, np.array([2.0 + primary_gap, 0.0, 0.0]))
    assert np.isclose(detail["primary_gap_eur"], primary_gap, rtol=0.0, atol=1e-15)
    assert detail["first_action_throughput_kw"] == 0.0
    assert detail["first_action_charge_kw"] == 0.0
    assert stats["zero_throughput_charge_ordering_shortcuts"] == 1


def test_shortcut_does_not_suppress_charge_ordering_when_throughput_is_nonzero(monkeypatch):
    calls = []

    def fake_solve_lp(objective, *, A_ub, b_ub, A_eq, b_eq, bounds, stage):
        calls.append(stage)
        if stage == "primary":
            return SimpleNamespace(success=True, fun=0.0, x=np.zeros(2))
        if stage == "first-action-throughput":
            return SimpleNamespace(success=True, fun=0.25, x=np.array([0.25, 0.0]))
        if stage == "charge-ordering":
            return SimpleNamespace(success=True, fun=0.25, x=np.array([0.25, 0.0]))
        raise AssertionError(f"unexpected stage: {stage}")

    monkeypatch.setattr(v3.solver, "_solve_lp", fake_solve_lp)
    with sensitivity_v2._zero_throughput_charge_shortcut() as stats:
        result, detail = v3.solver.lexicographic_lp(
            np.zeros(2),
            bounds=[(0.0, None), (0.0, None)],
            first_charge_index=0,
            first_discharge_index=1,
        )

    assert calls == ["primary", "first-action-throughput", "charge-ordering"]
    assert result.x[0] == 0.25
    assert detail["first_action_throughput_kw"] == 0.25
    assert stats["zero_throughput_charge_ordering_shortcuts"] == 0


def test_shortcut_restores_solver_method_after_exception(monkeypatch):
    original = object()
    monkeypatch.setattr(v3.solver, "_solve_lp", original)
    try:
        with sensitivity_v2._zero_throughput_charge_shortcut():
            assert callable(v3.solver._solve_lp)
            raise RuntimeError("synthetic failure")
    except RuntimeError as exc:
        assert str(exc) == "synthetic failure"
    assert v3.solver._solve_lp is original
