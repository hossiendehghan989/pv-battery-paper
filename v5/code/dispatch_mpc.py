"""MILP battery dispatch primitives for v5.

All energies are interval energies in kWh; power limits are converted using each
interval duration. The model is intentionally tariff-scenario based: it has no
claim to represent a site's retail bill. A binary mode variable enforces charge
and discharge complementarity. Stochastic solves share the first continuous
battery action across every scenario.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix


@dataclass(frozen=True)
class BatterySpec:
    capacity_kwh: float
    c_rate: float
    eta_charge: float = 0.95
    eta_discharge: float = 0.95
    soc_min_fraction: float = 0.10
    soc_max_fraction: float = 0.90
    throughput_proxy_eur_per_kwh: float = 0.0

    @property
    def soc_min(self) -> float:
        return self.capacity_kwh * self.soc_min_fraction

    @property
    def soc_max(self) -> float:
        return self.capacity_kwh * self.soc_max_fraction

    @property
    def power_kw(self) -> float:
        return self.capacity_kwh * self.c_rate


def _validate_paths(paths: np.ndarray, dt_hours: np.ndarray) -> tuple[int, int]:
    if paths.ndim != 3 or paths.shape[2] != 3:
        raise ValueError("paths must have shape (scenarios, horizon, 3) ordered as PV, load, price")
    n_scenarios, horizon, _ = paths.shape
    if n_scenarios < 1 or horizon < 1:
        raise ValueError("at least one scenario and one horizon step are required")
    if dt_hours.shape != (horizon,) or np.any(~np.isfinite(dt_hours)) or np.any(dt_hours <= 0):
        raise ValueError("dt_hours must be positive and match the horizon")
    if not np.isfinite(paths).all() or np.any(paths[:, :, :2] < -1e-12):
        raise ValueError("PV/load must be finite and non-negative; price must be finite")
    return n_scenarios, horizon


def solve_stochastic_mpc(
    paths: np.ndarray,
    spec: BatterySpec,
    soc0_kwh: float,
    dt_hours: Iterable[float] | None = None,
    terminal_rule: str = "initial",
    time_limit_seconds: float | None = 30.0,
) -> dict:
    """Solve a no-export stochastic MPC with a common first battery action.

    ``paths[s,t]`` stores [PV kWh, load kWh, import price EUR/kWh]. The model
    minimizes expected energy-import cost plus a clearly labelled throughput
    proxy. `terminal_rule` is either `initial` or `minimum`.
    """
    paths = np.asarray(paths, dtype=float)
    horizon = paths.shape[1]
    dt = np.ones(horizon, dtype=float) if dt_hours is None else np.asarray(list(dt_hours), dtype=float)
    s_count, horizon = _validate_paths(paths, dt)
    if not (spec.soc_min - 1e-9 <= soc0_kwh <= spec.soc_max + 1e-9):
        raise ValueError("initial SOC is outside the specified SOC window")
    if terminal_rule not in {"initial", "minimum"}:
        raise ValueError("terminal_rule must be 'initial' or 'minimum'")

    # Per scenario, c,d,g,curtail,soc[0..H],mode[0..H-1].
    # This is 4H continuous flows + (H+1) SOC + H binary modes.
    width = 6 * horizon + 1
    n_var = s_count * width
    def at(s: int, kind: int, t: int) -> int:
        # kinds 0=c, 1=d, 2=grid, 3=curtail, 4=soc, 5=mode.
        starts = (0, horizon, 2 * horizon, 3 * horizon, 4 * horizon, 5 * horizon + 1)
        return s * width + starts[kind] + t

    objective = np.zeros(n_var)
    integrality = np.zeros(n_var, dtype=int)
    lower = np.zeros(n_var)
    upper = np.full(n_var, np.inf)
    for s in range(s_count):
        for t in range(horizon):
            c_i, d_i, g_i, q_i, z_i = at(s, 0, t), at(s, 1, t), at(s, 2, t), at(s, 3, t), at(s, 5, t)
            energy_limit = spec.power_kw * dt[t]
            upper[c_i] = upper[d_i] = energy_limit
            upper[g_i] = float(paths[s, t, 1] + energy_limit)
            upper[q_i] = float(paths[s, t, 0])
            upper[z_i] = 1.0
            integrality[z_i] = 1
            objective[g_i] = paths[s, t, 2] / s_count
            objective[c_i] = objective[d_i] = spec.throughput_proxy_eur_per_kwh / s_count
        for t in range(horizon + 1):
            soc_i = at(s, 4, t)
            lower[soc_i], upper[soc_i] = spec.soc_min, spec.soc_max
            if t == 0:
                lower[soc_i] = upper[soc_i] = soc0_kwh
            if t == horizon:
                if terminal_rule == "initial":
                    lower[soc_i] = upper[soc_i] = soc0_kwh
                else:
                    lower[soc_i] = spec.soc_min

    # Equalities: energy balance and SOC transition, then common first c/d.
    n_eq = s_count * (2 * horizon) + 2 * (s_count - 1)
    a_eq = lil_matrix((n_eq, n_var), dtype=float)
    b_eq = np.zeros(n_eq)
    row = 0
    for s in range(s_count):
        for t in range(horizon):
            # grid + PV + discharge = load + charge + curtailment (no export).
            a_eq[row, at(s, 2, t)] = 1
            a_eq[row, at(s, 1, t)] = 1
            a_eq[row, at(s, 0, t)] = -1
            a_eq[row, at(s, 3, t)] = -1
            b_eq[row] = paths[s, t, 1] - paths[s, t, 0]
            row += 1
            # soc(t+1) = soc(t) + eta_c*c - d/eta_d.
            a_eq[row, at(s, 4, t + 1)] = 1
            a_eq[row, at(s, 4, t)] = -1
            a_eq[row, at(s, 0, t)] = -spec.eta_charge
            a_eq[row, at(s, 1, t)] = 1 / spec.eta_discharge
            row += 1
    for s in range(1, s_count):
        a_eq[row, at(s, 0, 0)] = 1
        a_eq[row, at(0, 0, 0)] = -1
        row += 1
        a_eq[row, at(s, 1, 0)] = 1
        a_eq[row, at(0, 1, 0)] = -1
        row += 1

    # Complementarity mode: c <= power*z and d <= power*(1-z).
    n_ub = 2 * s_count * horizon
    a_ub = lil_matrix((n_ub, n_var), dtype=float)
    b_ub = np.zeros(n_ub)
    row = 0
    for s in range(s_count):
        for t in range(horizon):
            p = spec.power_kw * dt[t]
            a_ub[row, at(s, 0, t)] = 1
            a_ub[row, at(s, 5, t)] = -p
            b_ub[row] = 0
            row += 1
            a_ub[row, at(s, 1, t)] = 1
            a_ub[row, at(s, 5, t)] = p
            b_ub[row] = p
            row += 1

    options = {"time_limit": time_limit_seconds} if time_limit_seconds is not None else None
    result = milp(
        c=objective,
        integrality=integrality,
        bounds=Bounds(lower, upper),
        constraints=[LinearConstraint(a_eq.tocsr(), b_eq, b_eq), LinearConstraint(a_ub.tocsr(), -np.inf, b_ub)],
        options=options,
    )
    if not result.success or result.x is None:
        raise RuntimeError(f"MPC solve failed: status={result.status}; message={result.message}")

    x = result.x
    first = {"charge_kwh": float(x[at(0, 0, 0)]), "discharge_kwh": float(x[at(0, 1, 0)])}
    rows: list[dict] = []
    for s in range(s_count):
        for t in range(horizon):
            rows.append({
                "scenario": s, "step": t, "pv_kwh": float(paths[s, t, 0]), "load_kwh": float(paths[s, t, 1]),
                "price_eur_per_kwh": float(paths[s, t, 2]), "charge_kwh": float(x[at(s, 0, t)]),
                "discharge_kwh": float(x[at(s, 1, t)]), "grid_import_kwh": float(x[at(s, 2, t)]),
                "curtailment_kwh": float(x[at(s, 3, t)]), "soc_start_kwh": float(x[at(s, 4, t)]),
                "soc_end_kwh": float(x[at(s, 4, t + 1)]), "mode_charge": int(round(x[at(s, 5, t)])),
            })
    return {"objective_eur": float(result.fun), "first_action": first, "rows": rows, "solver_message": result.message}


def solve_deterministic_mpc(
    forecast: np.ndarray, spec: BatterySpec, soc0_kwh: float, **kwargs
) -> dict:
    """Solve deterministic MPC; forecast shape is (horizon, 3)."""
    return solve_stochastic_mpc(np.asarray(forecast, dtype=float)[None, :, :], spec, soc0_kwh, **kwargs)


def solve_conservative_path_mpc(
    lower_pv: np.ndarray,
    upper_load: np.ndarray,
    upper_price: np.ndarray,
    spec: BatterySpec,
    soc0_kwh: float,
    **kwargs,
) -> dict:
    """Conservative comparator using an explicit single worst-path scenario.

    This is a deterministic robust benchmark, not distributionally robust
    optimization. It is named explicitly so it cannot be mistaken for one.
    """
    path = np.column_stack([lower_pv, upper_load, upper_price])
    return solve_deterministic_mpc(path, spec, soc0_kwh, **kwargs)


def execute_first_action(
    actual_pv_kwh: float,
    actual_load_kwh: float,
    actual_price_eur_per_kwh: float,
    action: dict,
    soc_kwh: float,
    spec: BatterySpec,
    interval_hours: float = 1.0,
) -> dict:
    """Execute one planned action against realized PV/load under no-export accounting."""
    values = np.asarray([actual_pv_kwh, actual_load_kwh, actual_price_eur_per_kwh, soc_kwh, interval_hours], dtype=float)
    if not np.isfinite(values).all() or actual_pv_kwh < 0 or actual_load_kwh < 0 or interval_hours <= 0:
        raise ValueError("PV/load, price, SOC and interval_hours must be finite; PV/load must be non-negative and interval_hours positive")
    if not (spec.soc_min - 1e-9 <= soc_kwh <= spec.soc_max + 1e-9):
        raise ValueError("SOC is outside the specified SOC window")
    requested_c = float(action["charge_kwh"])
    requested_d = float(action["discharge_kwh"])
    if not np.isfinite([requested_c, requested_d]).all() or requested_c < 0 or requested_d < 0:
        raise ValueError("requested charge and discharge must be finite and non-negative")
    if requested_c > 1e-9 and requested_d > 1e-9:
        raise ValueError("a first action cannot request simultaneous charge and discharge")
    energy_limit = spec.power_kw * interval_hours
    max_charge = max(0.0, (spec.soc_max - soc_kwh) / spec.eta_charge)
    charge = min(requested_c, energy_limit, max_charge)
    deficit_after_charge = max(0.0, actual_load_kwh + charge - actual_pv_kwh)
    max_discharge = max(0.0, (soc_kwh - spec.soc_min) * spec.eta_discharge)
    discharge = min(requested_d, energy_limit, max_discharge, deficit_after_charge)
    grid = max(0.0, actual_load_kwh + charge - actual_pv_kwh - discharge)
    curtailment = max(0.0, actual_pv_kwh + discharge - actual_load_kwh - charge)
    soc_next = soc_kwh + spec.eta_charge * charge - discharge / spec.eta_discharge
    balance = grid + actual_pv_kwh + discharge - actual_load_kwh - charge - curtailment
    return {
        "interval_hours": float(interval_hours), "charge_kwh": charge, "discharge_kwh": discharge, "grid_import_kwh": grid,
        "curtailment_kwh": curtailment, "soc_next_kwh": soc_next,
        "energy_balance_residual_kwh": balance,
        "scenario_energy_cost_eur": actual_price_eur_per_kwh * grid,
        "throughput_proxy_eur": spec.throughput_proxy_eur_per_kwh * (charge + discharge),
    }
