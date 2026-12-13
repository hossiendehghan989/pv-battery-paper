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
import revision_receding_horizon_full_horizon_v3_battery_sensitivity_v3 as sensitivity_v3


STATUS_15 = "HiGHS Status 15: model_status is Unknown; primal_status is Infeasible"


def _nonzero_throughput_stage(stage, objective):
    if stage == "primary":
        return SimpleNamespace(success=True, fun=0.5, x=np.array([0.5, 0.0]))
    if stage == "first-action-throughput":
        return SimpleNamespace(success=True, fun=0.5, x=np.array([0.5, 0.0]))
    raise AssertionError(f"unexpected stage: {stage}")


def _run_lexicographic():
    return v3.solver.lexicographic_lp(
        np.array([1.0, 0.0]),
        bounds=[(0.0, None), (0.0, None)],
        first_charge_index=0,
        first_discharge_index=1,
    )


def test_v3_uses_separate_namespace_and_declares_numerically_equivalent_retry():
    assert sensitivity_v3.OUT.name.endswith("battery_sensitivity_v3")
    assert sensitivity_v3.OUT != sensitivity_v3.ROOT / "results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v2"
    contract = sensitivity_v3._protocol_descriptor()["solver_contract"]["charge_ordering_status_15_retry"]
    assert "alternate sensitivity cases only" in contract["scope"]
    assert "same objective, constraints, bounds" in contract["retry"]
    assert "presolve=False" in contract["retry"]


def test_status15_retries_identical_stage_three_lp_without_presolve(monkeypatch):
    stages = []
    stage_three = {}

    def fake_solve_lp(objective, *, A_ub, b_ub, A_eq, b_eq, bounds, stage):
        stages.append(stage)
        if stage != "charge-ordering":
            return _nonzero_throughput_stage(stage, objective)
        stage_three.update({
            "objective": np.asarray(objective).copy(), "A_ub": A_ub,
            "b_ub": b_ub, "A_eq": A_eq, "b_eq": b_eq, "bounds": bounds,
        })
        raise RuntimeError(f"lexicographic LP charge-ordering failed: {STATUS_15}")

    retry_calls = []

    def fake_linprog(objective, **kwargs):
        retry_calls.append((np.asarray(objective).copy(), kwargs))
        x = np.array([0.5, 0.0])
        return SimpleNamespace(success=True, fun=float(np.asarray(objective) @ x), x=x)

    monkeypatch.setattr(v3.solver, "_solve_lp", fake_solve_lp)
    monkeypatch.setattr(v3.solver, "linprog", fake_linprog)
    prior = v3.solver._solve_lp
    with sensitivity_v3._zero_throughput_charge_shortcut() as stats:
        result, detail = _run_lexicographic()
    assert v3.solver._solve_lp is prior

    assert stages == ["primary", "first-action-throughput", "charge-ordering"]
    assert stats["charge_ordering_no_presolve_retries"] == 1
    assert len(retry_calls) == 1
    retry_objective, retry = retry_calls[0]
    np.testing.assert_array_equal(retry_objective, stage_three["objective"])
    assert retry["A_ub"] is stage_three["A_ub"]
    assert retry["b_ub"] is stage_three["b_ub"]
    assert retry["A_eq"] is stage_three["A_eq"]
    assert retry["b_eq"] is stage_three["b_eq"]
    assert retry["bounds"] is stage_three["bounds"]
    assert retry["method"] == "highs"
    assert retry["options"] == {**v3.solver.SOLVER_OPTIONS, "presolve": False}
    np.testing.assert_array_equal(result.x, np.array([0.5, 0.0]))
    assert detail["primary_gap_eur"] == 0.0
    assert detail["first_action_throughput_kw"] == 0.5


def test_retry_is_not_used_for_other_solver_errors(monkeypatch):
    def fake_solve_lp(objective, *, A_ub, b_ub, A_eq, b_eq, bounds, stage):
        if stage == "charge-ordering":
            raise RuntimeError("different solver failure")
        return _nonzero_throughput_stage(stage, objective)

    def unexpected_linprog(*args, **kwargs):
        raise AssertionError("unrelated solver errors must not trigger a retry")

    monkeypatch.setattr(v3.solver, "_solve_lp", fake_solve_lp)
    monkeypatch.setattr(v3.solver, "linprog", unexpected_linprog)
    try:
        with sensitivity_v3._zero_throughput_charge_shortcut():
            _run_lexicographic()
    except RuntimeError as exc:
        assert str(exc) == "different solver failure"
    else:
        raise AssertionError("the original unrelated solver error must propagate")


def test_failed_status15_retry_propagates_and_does_not_count(monkeypatch):
    def fake_solve_lp(objective, *, A_ub, b_ub, A_eq, b_eq, bounds, stage):
        if stage == "charge-ordering":
            raise RuntimeError(f"charge-ordering failed: {STATUS_15}")
        return _nonzero_throughput_stage(stage, objective)

    def failed_linprog(objective, **kwargs):
        return SimpleNamespace(success=False, message="retry remains infeasible", fun=None, x=None)

    monkeypatch.setattr(v3.solver, "_solve_lp", fake_solve_lp)
    monkeypatch.setattr(v3.solver, "linprog", failed_linprog)
    with sensitivity_v3._zero_throughput_charge_shortcut() as stats:
        try:
            _run_lexicographic()
        except RuntimeError as exc:
            assert "charge-ordering status-15 retry failed" in str(exc)
        else:
            raise AssertionError("unsuccessful fallback must not be accepted")
    assert stats["charge_ordering_no_presolve_retries"] == 0
