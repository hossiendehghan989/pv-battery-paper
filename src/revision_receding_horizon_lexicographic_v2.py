#!/usr/bin/env python3
"""Versioned receding-horizon replay with deterministic lexicographic actions.

The historical solver and outputs remain unchanged. This v2 protocol first
minimizes the existing modeled-cost objective, then minimizes executed
first-step throughput within a declared primary-cost cap and finally
minimizes first-step charge within a 1e-8 kW throughput band. The primary
gap check allows only the configured HiGHS primal-feasibility slack beyond
the declared cap. Only the selected first-step action is executed.

Run from the repository root:
    python3 src/revision_receding_horizon_lexicographic_v2.py
Smoke test without writing outputs:
    python3 src/revision_receding_horizon_lexicographic_v2.py --limit-hours 48
A separate reproducibility replay can use --output-dir /tmp/rh_v2_replay.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import warnings
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog, OptimizeWarning
import scipy

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
import revision_receding_horizon as _legacy

# Public model interface used by the sensitivity runner. Physical constants
# are kept local so each sensitivity case can set them without editing legacy.
DATA = _legacy.DATA
FORECAST = _legacy.FORECAST
H = _legacy.H
T_START = _legacy.T_START
T_END = _legacy.T_END
CAP = _legacy.CAP
PMAX = _legacy.PMAX
ETA = _legacy.ETA
S_MIN = _legacy.S_MIN
S_MAX = _legacy.S_MAX
SOC0 = _legacy.SOC0
LAMBDA = _legacy.LAMBDA
S_SCEN = _legacy.S_SCEN
SEED = _legacy.SEED
ANCHOR_K = _legacy.ANCHOR_K
QCOLS = _legacy.QCOLS
QLEVELS = _legacy.QLEVELS

V2_OUT = ROOT / "results" / "revision" / "receding_horizon_lexicographic_v2"
OUT_DIR = V2_OUT

PRIMARY_TOL_ABS_EUR = 1e-9
PRIMARY_TOL_REL = 1e-12
ACTION_TOL_KW = 1e-8
SOLVER_OPTIONS = {
    "threads": 1,
    "random_seed": SEED,
    "primal_feasibility_tolerance": 1e-9,
    "dual_feasibility_tolerance": 1e-9,
}
PRIMARY_GAP_CHECK_EUR = SOLVER_OPTIONS["primal_feasibility_tolerance"]

_DIAGNOSTICS: dict[str, Any] = {}


def _sync_legacy_physics() -> None:
    """Keep the legacy builder/executor's globals aligned with this module."""
    _legacy.CAP = float(CAP)
    _legacy.PMAX = float(PMAX)
    _legacy.ETA = float(ETA)
    _legacy.S_MIN = float(S_MIN)
    _legacy.S_MAX = float(S_MAX)
    _legacy.SOC0 = float(SOC0)
    _legacy.LAMBDA = float(LAMBDA)


def build_lp(n_scen: int):
    _sync_legacy_physics()
    return _legacy.build_lp(n_scen)


def load_inputs():
    return _legacy.load_inputs()


def interp_traj(anchor_q):
    return _legacy.interp_traj(anchor_q)


def scenario_trajs(traj_by_var, rng):
    return _legacy.scenario_trajs(traj_by_var, rng)


def execute(c_plan, d_plan, pv_t, load_t, price_t, soc):
    _sync_legacy_physics()
    return _legacy.execute(c_plan, d_plan, pv_t, load_t, price_t, soc)


def _csr(matrix: Any, ncols: int) -> sparse.csr_matrix:
    if matrix is None:
        return sparse.csr_matrix((0, ncols), dtype=float)
    return sparse.csr_matrix(matrix, dtype=float)


def _stack_rows(matrix: Any, row: sparse.csr_matrix, ncols: int) -> sparse.csr_matrix:
    base = _csr(matrix, ncols)
    return sparse.vstack((base, row), format="csr")


def _solve_lp(objective: np.ndarray, *, A_ub: Any, b_ub: Any,
              A_eq: Any, b_eq: Any, bounds: Any, stage: str):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", OptimizeWarning)
        result = linprog(
            objective,
            A_ub=A_ub,
            b_ub=b_ub,
            A_eq=A_eq,
            b_eq=b_eq,
            bounds=bounds,
            method="highs",
            options=SOLVER_OPTIONS,
        )
    if not result.success:
        raise RuntimeError(f"lexicographic LP {stage} failed: {result.message}")
    if not np.isfinite(result.fun) or not np.isfinite(result.x).all():
        raise RuntimeError(f"lexicographic LP {stage} returned non-finite values")
    return result


def lexicographic_lp(
    primary_objective: np.ndarray,
    *,
    A_ub: Any = None,
    b_ub: Any = None,
    A_eq: Any = None,
    b_eq: Any = None,
    bounds: Any,
    first_charge_index: int,
    first_discharge_index: int,
    primary_tolerance_abs_eur: float = PRIMARY_TOL_ABS_EUR,
    primary_tolerance_rel: float = PRIMARY_TOL_REL,
) -> tuple[Any, dict[str, float]]:
    """Solve primary cost, then deterministic first action within its tolerance.

    Stage 1 minimizes the original objective. Stage 2 constrains that objective
    to at most optimum + tau and minimizes executed throughput c0+d0. Stage 3
    keeps throughput within ACTION_TOL_KW of that minimum and minimizes c0.
    This is numerical lexicography with declared tolerances, not exact symbolic
    ordering.
    """
    primary = np.asarray(primary_objective, dtype=float).reshape(-1)
    nvars = len(primary)
    cidx, didx = int(first_charge_index), int(first_discharge_index)
    if not (0 <= cidx < nvars and 0 <= didx < nvars and cidx != didx):
        raise ValueError("first-action indices must be distinct valid variable indices")
    if primary_tolerance_abs_eur < 0 or primary_tolerance_rel < 0:
        raise ValueError("primary objective tolerances must be nonnegative")
    aub = _csr(A_ub, nvars)
    bub = np.asarray(b_ub, dtype=float).reshape(-1) if b_ub is not None else np.empty(0)
    aeq = _csr(A_eq, nvars)
    beq = np.asarray(b_eq, dtype=float).reshape(-1) if b_eq is not None else np.empty(0)

    stage1 = _solve_lp(primary, A_ub=aub if aub.shape[0] else None,
                       b_ub=bub if len(bub) else None,
                       A_eq=aeq if aeq.shape[0] else None,
                       b_eq=beq if len(beq) else None, bounds=bounds, stage="primary")
    optimum = float(stage1.fun)
    tau = max(float(primary_tolerance_abs_eur), float(primary_tolerance_rel) * abs(optimum))

    # A primary-objective cap avoids arbitrary weighted sums and makes the
    # maximum permissible cost sacrifice explicit in EUR per 24-hour plan.
    primary_row = sparse.csr_matrix(primary.reshape(1, -1))
    aub2 = sparse.vstack((aub, primary_row), format="csr")
    bub2 = np.r_[bub, optimum + tau]

    throughput = np.zeros(nvars, dtype=float)
    throughput[cidx] = 1.0
    throughput[didx] = 1.0
    stage2 = _solve_lp(throughput, A_ub=aub2, b_ub=bub2,
                       A_eq=aeq if aeq.shape[0] else None,
                       b_eq=beq if len(beq) else None,
                       bounds=bounds, stage="first-action-throughput")
    minimum_throughput = float(throughput @ stage2.x)

    # Within a declared numerical band around the minimum throughput, choose
    # the smallest charge. The two-sided band avoids brittle exact equalities.
    action_row = sparse.csr_matrix(throughput.reshape(1, -1))
    aub3 = sparse.vstack((aub2, action_row, -action_row), format="csr")
    bub3 = np.r_[bub2, minimum_throughput + ACTION_TOL_KW, -minimum_throughput + ACTION_TOL_KW]
    tertiary = np.zeros(nvars, dtype=float)
    tertiary[cidx] = 1.0
    final = _solve_lp(tertiary, A_ub=aub3, b_ub=bub3,
                      A_eq=aeq if aeq.shape[0] else None,
                      b_eq=beq if len(beq) else None, bounds=bounds,
                      stage="charge-ordering")

    primary_value = float(primary @ final.x)
    primary_gap = primary_value - optimum
    throughput_gap = float(throughput @ final.x) - minimum_throughput
    if primary_gap < -PRIMARY_GAP_CHECK_EUR or primary_gap > tau + PRIMARY_GAP_CHECK_EUR:
        raise RuntimeError(f"tie-break exceeded primary objective cap: gap={primary_gap}, tau={tau}")
    if abs(throughput_gap) > ACTION_TOL_KW + PRIMARY_GAP_CHECK_EUR:
        raise RuntimeError(f"tie-break changed minimum first-action throughput: {throughput_gap}")
    return final, {
        "primary_objective_eur": optimum,
        "primary_gap_eur": primary_gap,
        "primary_tolerance_eur": tau,
        "first_action_throughput_kw": float(throughput @ final.x),
        "first_action_charge_kw": float(final.x[cidx]),
        "first_action_discharge_kw": float(final.x[didx]),
    }


def reset_diagnostics() -> None:
    global _DIAGNOSTICS
    _DIAGNOSTICS = {
        "lp_plans": 0,
        "max_primary_objective_gap_eur": 0.0,
        "max_primary_tolerance_eur": 0.0,
        "max_nonanticipativity_action_gap_kw": 0.0,
        "max_first_action_throughput_kw": 0.0,
    }


def diagnostics() -> dict[str, Any]:
    if not _DIAGNOSTICS:
        reset_diagnostics()
    return dict(_DIAGNOSTICS)


def solve_plan(pv, load, price, soc, lp):
    """Return a deterministic first action under the versioned lexicographic rule."""
    _sync_legacy_physics()
    pv = np.asarray(pv, dtype=float)
    load = np.asarray(load, dtype=float)
    price = np.asarray(price, dtype=float)
    if pv.ndim != 2 or load.shape != pv.shape or price.shape != pv.shape or pv.shape[1] != H:
        raise ValueError(f"expected matching (n_scenarios, {H}) PV/load/price arrays")
    a_eq, a_ub, b_ub, nv_s = lp
    n_scen = pv.shape[0]
    b_eq = np.zeros(a_eq.shape[0], dtype=float)
    b_eq[: n_scen * H] = (load - pv).ravel()
    objective = np.zeros(n_scen * nv_s, dtype=float)
    bounds = [(0.0, None)] * (n_scen * nv_s)
    for scenario in range(n_scen):
        offset = scenario * nv_s
        objective[offset : offset + H] = LAMBDA / n_scen
        objective[offset + H : offset + 2 * H] = LAMBDA / n_scen
        objective[offset + 2 * H : offset + 3 * H] = price[scenario] / n_scen
        for k in range(H):
            bounds[offset + 3 * H + k] = (0.0, float(pv[scenario, k]))
        for k in range(H + 1):
            bounds[offset + 4 * H + k] = (S_MIN, S_MAX)
        bounds[offset + 4 * H] = (float(soc), float(soc))

    result, detail = lexicographic_lp(
        objective,
        A_ub=a_ub,
        b_ub=b_ub,
        A_eq=a_eq,
        b_eq=b_eq,
        bounds=bounds,
        first_charge_index=0,
        first_discharge_index=H,
    )
    first_c = np.asarray([result.x[s * nv_s] for s in range(n_scen)], dtype=float)
    first_d = np.asarray([result.x[s * nv_s + H] for s in range(n_scen)], dtype=float)
    action_gap = max(float(np.ptp(first_c)), float(np.ptp(first_d))) if n_scen > 1 else 0.0
    if action_gap > ACTION_TOL_KW:
        raise RuntimeError(f"scenario first actions violate nonanticipativity: {action_gap}")
    if not _DIAGNOSTICS:
        reset_diagnostics()
    _DIAGNOSTICS["lp_plans"] += 1
    _DIAGNOSTICS["max_primary_objective_gap_eur"] = max(_DIAGNOSTICS["max_primary_objective_gap_eur"], abs(detail["primary_gap_eur"]))
    _DIAGNOSTICS["max_primary_tolerance_eur"] = max(_DIAGNOSTICS["max_primary_tolerance_eur"], detail["primary_tolerance_eur"])
    _DIAGNOSTICS["max_nonanticipativity_action_gap_kw"] = max(_DIAGNOSTICS["max_nonanticipativity_action_gap_kw"], action_gap)
    _DIAGNOSTICS["max_first_action_throughput_kw"] = max(_DIAGNOSTICS["max_first_action_throughput_kw"], detail["first_action_throughput_kw"])
    return float(first_c[0]), float(first_d[0])


def run_model(max_hours: int | None = None, progress: bool = False) -> pd.DataFrame:
    _sync_legacy_physics()
    data, actual, anchors = load_inputs()
    hours = list(range(T_START, T_END + 1))
    if max_hours is not None:
        if int(max_hours) < 1:
            raise ValueError("max_hours must be positive")
        hours = hours[: int(max_hours)]
    lp_det = build_lp(1)
    lp_scen = build_lp(S_SCEN)
    rng = np.random.default_rng(SEED)
    policies = ["no_battery", "persistence_det", "adaptive_q50_det", "adaptive_scenario", "clairvoyant_det"]
    soc = {policy: float(SOC0) for policy in policies}
    records = []
    for i, t in enumerate(hours):
        pv_t, load_t, price_t = float(actual["pv"][t]), float(actual["load"][t]), float(actual["price"][t])
        traj = {v: interp_traj(anchors[v][t - 1]) for v in anchors}
        q50 = {v: traj[v][:, 9][None, :] for v in traj}
        persist = {v: actual[v][t - 24 : t][None, :] for v in actual}
        clair = {v: actual[v][t : t + H][None, :] for v in actual}
        plans = {
            "no_battery": (0.0, 0.0),
            "persistence_det": solve_plan(persist["pv"], persist["load"], persist["price"], soc["persistence_det"], lp_det),
            "adaptive_q50_det": solve_plan(q50["pv"], q50["load"], q50["price"], soc["adaptive_q50_det"], lp_det),
            "clairvoyant_det": solve_plan(clair["pv"], clair["load"], clair["price"], soc["clairvoyant_det"], lp_det),
        }
        spv, sload, sprice = scenario_trajs(traj, rng)
        plans["adaptive_scenario"] = solve_plan(spv, sload, sprice, soc["adaptive_scenario"], lp_scen)
        row = {"t": t, "timestamp": data.date[t], "pv": pv_t, "load": load_t, "price": price_t}
        for policy in policies:
            ex = execute(*plans[policy], pv_t, load_t, price_t, soc[policy])
            soc[policy] = float(ex["soc_next"])
            row.update({f"{policy}_{key}": ex[key] for key in ("c", "d", "g", "q", "soc_next", "cost", "resid")})
            row[f"{policy}_soc"] = row.pop(f"{policy}_soc_next")
        records.append(row)
        if progress and (i + 1) % 1000 == 0:
            print(f"{i + 1}/{len(hours)} origins", flush=True)
    return pd.DataFrame(records)


def _summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for policy in ("no_battery", "persistence_det", "adaptive_q50_det", "adaptive_scenario", "clairvoyant_det"):
        c = df[f"{policy}_c"].to_numpy(float)
        d = df[f"{policy}_d"].to_numpy(float)
        g = df[f"{policy}_g"].to_numpy(float)
        q = df[f"{policy}_q"].to_numpy(float)
        soc = df[f"{policy}_soc"].to_numpy(float)
        soc_path = np.r_[SOC0, soc]
        energy_cost = float(np.sum(df.price.to_numpy(float) * g))
        throughput = float(np.sum(c + d))
        cost = float(df[f"{policy}_cost"].sum())
        soc_resid = np.diff(soc_path) - (ETA * c - d / ETA)
        no_export = max(0.0, float(-g.min()), float((q - df.pv.to_numpy(float)).max()),
                        float((d - np.maximum(0.0, df.load.to_numpy(float) + c - df.pv.to_numpy(float))).max()))
        rows.append({
            "policy": policy,
            "hours": len(df),
            "modeled_total_cost_eur": cost,
            "energy_cost_eur": energy_cost,
            "throughput_proxy_eur": LAMBDA * throughput,
            "charge_kwh": float(c.sum()),
            "discharge_kwh": float(d.sum()),
            "throughput_kwh": throughput,
            "grid_import_kwh": float(g.sum()),
            "curtailment_kwh": float(q.sum()),
            "start_soc_kwh": float(SOC0),
            "end_soc_kwh": float(soc[-1]),
            "terminal_soc_change_kwh": float(soc[-1] - SOC0),
            "max_abs_balance_residual_kwh": float(np.abs(df[f"{policy}_resid"].to_numpy(float)).max()),
            "max_soc_residual_kwh": float(np.abs(soc_resid).max()),
            "max_min_cd_kw": float(np.minimum(c, d).max()),
            "soc_min_kwh": float(soc_path.min()),
            "soc_max_kwh": float(soc_path.max()),
            "max_power_excess_kw": max(0.0, float((c + d - PMAX).max())),
            "max_soc_violation_kwh": max(0.0, S_MIN - float(soc_path.min()), float(soc_path.max()) - S_MAX),
            "max_no_export_violation_kw": no_export,
        })
    return pd.DataFrame(rows)


def _bootstrap(df: pd.DataFrame) -> pd.DataFrame:
    pairs = [
        ("adaptive_scenario", "adaptive_q50_det"),
        ("adaptive_q50_det", "persistence_det"),
        ("adaptive_scenario", "persistence_det"),
        ("adaptive_q50_det", "no_battery"),
        ("adaptive_scenario", "no_battery"),
        ("persistence_det", "no_battery"),
        ("clairvoyant_det", "adaptive_scenario"),
        ("clairvoyant_det", "adaptive_q50_det"),
    ]
    rng = np.random.default_rng(SEED)
    n, block, reps = len(df), 168, 2000
    nblocks = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=(reps, nblocks))
    indices = (starts[:, :, None] + np.arange(block)) % n
    indices = indices.reshape(reps, -1)[:, :n]
    rows = []
    for a, b in pairs:
        diff = (df[f"{a}_cost"] - df[f"{b}_cost"]).to_numpy(float)
        draws = diff[indices].sum(axis=1)
        rows.append({
            "policy_a": a,
            "policy_b": b,
            "total_diff_eur": float(diff.sum()),
            "ci95_lo_eur": float(np.percentile(draws, 2.5)),
            "ci95_hi_eur": float(np.percentile(draws, 97.5)),
            "prob_a_cheaper": float((draws < 0).mean()),
        })
    return pd.DataFrame(rows)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-hours", type=int, default=None, help="run a no-write smoke subset")
    parser.add_argument("--output-dir", type=Path, default=V2_OUT)
    args = parser.parse_args(argv)
    reset_diagnostics()
    started = time.time()
    df = run_model(max_hours=args.limit_hours, progress=args.limit_hours is None)
    if args.limit_hours is not None:
        print(_summary(df).to_string(index=False))
        print({"hours": len(df), "solver_diagnostics": diagnostics()})
        return 0

    out_dir = args.output_dir.resolve()
    required = ["receding_horizon_hourly.csv", "receding_horizon_summary.csv", "receding_horizon_bootstrap.csv", "design.md", "manifest.json"]
    if any((out_dir / name).exists() for name in required):
        raise FileExistsError(f"refusing to overwrite versioned outputs in {out_dir}")
    legacy_paths = [
        ROOT / "results" / "revision" / "receding_horizon_hourly.csv",
        ROOT / "results" / "revision" / "receding_horizon_summary.csv",
        ROOT / "results" / "revision" / "receding_horizon_bootstrap.csv",
    ]
    legacy_before = {p.name: _sha256(p) for p in legacy_paths}
    out_dir.mkdir(parents=True, exist_ok=True)
    hourly_path = out_dir / "receding_horizon_hourly.csv"
    summary_path = out_dir / "receding_horizon_summary.csv"
    bootstrap_path = out_dir / "receding_horizon_bootstrap.csv"
    design_path = out_dir / "design.md"
    manifest_path = out_dir / "manifest.json"
    df.to_csv(hourly_path, index=False, float_format="%.10g")
    summary = _summary(df)
    summary.to_csv(summary_path, index=False, float_format="%.10g")
    bootstrap = _bootstrap(df)
    bootstrap.to_csv(bootstrap_path, index=False, float_format="%.10g")
    legacy_after = {p.name: _sha256(p) for p in legacy_paths}
    if legacy_before != legacy_after:
        raise AssertionError("historical receding-horizon artifacts changed during v2 run")
    input_paths = [DATA, FORECAST, Path(__file__), Path(_legacy.__file__)]
    inputs = {p.relative_to(ROOT).as_posix(): _sha256(p) for p in input_paths}
    outputs = {p.name: {"sha256": _sha256(p), "bytes": p.stat().st_size} for p in (hourly_path, summary_path, bootstrap_path)}
    summary_by = summary.set_index("policy")
    lines = [
        "# Receding-horizon baseline v2: deterministic lexicographic first actions",
        "",
        "This versioned replay leaves the original `receding_horizon_*` files and solver unchanged. It uses the same 2023 input series, frozen forecasts, policies, 24-hour horizon, scenario construction, execution rule, market-price proxy, and throughput coefficient as the historical design.",
        "",
        f"The original objective is capped at τ=max({PRIMARY_TOL_ABS_EUR:g} EUR, {PRIMARY_TOL_REL:g}×|f*|) above its optimum per plan. The final reported primary gap is checked against τ plus HiGHS' configured {PRIMARY_GAP_CHECK_EUR:g} EUR primal-feasibility tolerance. The solver then minimizes executed first-step c+d and minimizes first-step c while keeping c+d within ±{ACTION_TOL_KW:g} kW of its stage-two minimum. The selected action is executed and the model is re-solved at the next hour. This is numerical lexicography with explicit objective/action tolerances, not exact symbolic lexicography. HiGHS is constrained to one thread with a fixed seed; the SciPy linear-programming implementation is version-pinned separately in the manifest.",
        "",
        "## Results",
        "",
        "| Policy | Total modeled proxy cost (€) | Terminal SOC (kWh) | Max energy residual (kWh) | Max SOC residual (kWh) |",
        "|---|---:|---:|---:|---:|",
    ]
    for policy, row in summary_by.iterrows():
        lines.append(f"| {policy} | {row.modeled_total_cost_eur:.10f} | {row.end_soc_kwh:.10f} | {row.max_abs_balance_residual_kwh:.3g} | {row.max_soc_residual_kwh:.3g} |")
    lines += [
        "",
        f"Solver calls: {int(_DIAGNOSTICS['lp_plans'])}; maximum observed primary-objective gap after tie-breaking: {_DIAGNOSTICS['max_primary_objective_gap_eur']:.3g} EUR per plan; maximum first-action non-anticipativity gap: {_DIAGNOSTICS['max_nonanticipativity_action_gap_kw']:.3g} kW.",
        "",
        "The scenario intervals are paired circular 7-day hourly moving-block intervals with 2,000 replicates and seed 20261212; they are not multiplicity-adjusted. Battery parameters and price/throughput objective retain the original conditional interpretation; no hardware specification or bill-saving claim is inferred.",
        "",
        "## Provenance",
        "",
        f"Historical files were byte-identical before and after generation: `{legacy_before == legacy_after}`.",
        "",
        "Input hashes and output hashes are recorded in `manifest.json`.",
        "",
    ]
    design_path.write_text("\n".join(lines), encoding="utf-8")
    manifest = {
        "version": "receding_horizon_deterministic_v2",
        "protocol": "primary modeled objective cap plus configured primal-feasibility slack, then minimum executed first-step throughput, then minimum first-step charge within the action-throughput tolerance band",
        "primary_objective_tolerance": {"absolute_eur_per_plan": PRIMARY_TOL_ABS_EUR, "relative": PRIMARY_TOL_REL, "solver_feasibility_slack_eur": PRIMARY_GAP_CHECK_EUR, "observed_max_gap_eur_per_plan": _DIAGNOSTICS["max_primary_objective_gap_eur"], "observed_max_gap_over_declared_tolerance_eur": max(0.0, _DIAGNOSTICS["max_primary_objective_gap_eur"] - _DIAGNOSTICS["max_primary_tolerance_eur"])},
        "secondary_action_tolerance": {"first_step_throughput_band_kW": ACTION_TOL_KW},
        "solver": {"scipy_version": scipy.__version__, "method": "scipy.optimize.linprog(method='highs')", "options": SOLVER_OPTIONS},
        "design_inherited_from": "src/revision_receding_horizon.py",
        "panel": {"start_index": T_START, "end_index": T_END, "hours": len(df), "initial_soc_kwh": SOC0},
        "diagnostics": diagnostics(),
        "historical_artifacts_sha256_before_and_after": legacy_before,
        "historical_artifacts_unchanged": legacy_before == legacy_after,
        "input_hashes": inputs,
        "outputs": outputs,
        "design_sha256": _sha256(design_path),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if len(df) != T_END - T_START + 1:
        raise AssertionError(f"unexpected full panel length: {len(df)}")
    if not manifest["historical_artifacts_unchanged"]:
        raise AssertionError("historical artifacts were not preserved")
    print(json.dumps({"output_dir": str(out_dir), "hours": len(df), "policies": len(summary), "solver_diagnostics": diagnostics(), "elapsed_seconds": round(time.time() - started, 2)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
