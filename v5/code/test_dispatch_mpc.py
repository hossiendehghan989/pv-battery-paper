from __future__ import annotations

import numpy as np
import pytest

from dispatch_mpc import BatterySpec, execute_first_action, solve_deterministic_mpc, solve_stochastic_mpc


def _spec():
    return BatterySpec(capacity_kwh=4.0, c_rate=0.5, throughput_proxy_eur_per_kwh=0.001)


def test_deterministic_milp_enforces_mode_and_balance():
    spec = _spec()
    # Starting at the lower SOC bound, price creates a reason to charge before
    # the expensive interval rather than simply spending already stored energy.
    forecast = np.array([[0.0, 1.0, 0.05], [0.0, 1.0, 0.50]])
    solved = solve_deterministic_mpc(forecast, spec, soc0_kwh=0.4, terminal_rule="minimum")
    assert solved["first_action"]["charge_kwh"] > 0
    for row in solved["rows"]:
        assert not (row["charge_kwh"] > 1e-8 and row["discharge_kwh"] > 1e-8)
        assert abs(row["grid_import_kwh"] + row["pv_kwh"] + row["discharge_kwh"] - row["load_kwh"] - row["charge_kwh"] - row["curtailment_kwh"]) < 1e-7


def test_stochastic_first_action_is_common_to_all_scenarios():
    spec = _spec()
    paths = np.array([
        [[0.0, 1.0, 0.05], [0.0, 1.0, 0.50]],
        [[0.0, 1.2, 0.05], [0.0, 0.8, 0.45]],
    ])
    solved = solve_stochastic_mpc(paths, spec, soc0_kwh=2.0, terminal_rule="minimum")
    first_rows = [r for r in solved["rows"] if r["step"] == 0]
    assert len(first_rows) == 2
    assert np.isclose(first_rows[0]["charge_kwh"], first_rows[1]["charge_kwh"])
    assert np.isclose(first_rows[0]["discharge_kwh"], first_rows[1]["discharge_kwh"])


def test_execution_clips_discharge_and_preserves_no_export_balance():
    spec = _spec()
    actual = execute_first_action(3.0, 1.0, 0.20, {"charge_kwh": 0.0, "discharge_kwh": 2.0}, 2.0, spec)
    assert actual["discharge_kwh"] == 0.0
    assert actual["grid_import_kwh"] == 0.0
    assert actual["curtailment_kwh"] == 2.0
    assert abs(actual["energy_balance_residual_kwh"]) < 1e-9


def test_execution_applies_power_cap_to_a_quarter_hour_interval():
    spec = _spec()  # 2 kW, therefore 0.5 kWh in 15 minutes.
    actual = execute_first_action(0.0, 0.0, 0.20, {"charge_kwh": 2.0, "discharge_kwh": 0.0}, 2.0, spec, interval_hours=0.25)
    assert actual["interval_hours"] == 0.25
    assert np.isclose(actual["charge_kwh"], 0.5)
    assert np.isclose(actual["grid_import_kwh"], 0.5)
    assert abs(actual["energy_balance_residual_kwh"]) < 1e-9


def test_execution_rejects_a_simultaneous_first_action():
    with pytest.raises(ValueError, match="simultaneous"):
        execute_first_action(0.0, 1.0, 0.20, {"charge_kwh": 0.2, "discharge_kwh": 0.2}, 2.0, _spec())
