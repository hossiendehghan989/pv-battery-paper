#!/usr/bin/env python3
"""Full-horizon forecast-to-control extension (version 3).

Uses only hash-verified frozen STEP 2b arrays and the current cleaned 2023
series. It preserves historical outputs, uses the existing lexicographic solver,
and writes new outputs only to a versioned, collision-protected directory.

Run from the repository root:
    python3 src/revision_receding_horizon_full_horizon_v3.py
No-write smoke run:
    python3 src/revision_receding_horizon_full_horizon_v3.py --limit-hours 48
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_full_horizon_uncertainty as forecast_audit  # noqa: E402
import revision_receding_horizon_lexicographic_v2 as solver  # noqa: E402

OUT = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3"
FORECAST_MANIFEST = ROOT / "results" / "revision" / "full_horizon_forecast_manifest.json"
SELECTED_EXPORT = ROOT / "results" / "step2c" / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"

TARGET_START = 168
TARGET_END = 8759
H = 24
T_START = 168
T_END = 8735  # 8,568 hours = 357 complete days for non-circular daily blocks
N_HOURS = T_END - T_START + 1
N_DAYS = N_HOURS // 24
HORIZONS = np.arange(1, H + 1, dtype=int)
VARIABLES = ("pv", "load", "price")
Q = np.round(np.arange(0.05, 1.0, 0.05), 2)
BLOCK_DAYS = (7, 14)
BOOTSTRAP_REPLICATES = 5_000
BOOTSTRAP_SEED = 20_261_213

POLICIES = (
    "no_battery",
    "target_hour_persistence_det",
    "origin_persistence_det",
    "seven_day_mean_det",
    "hour_season_empirical_q50_det",
    "boosted_q50_det",
    "adaptive_q50_det",
    "adaptive_scenario",
    "clairvoyant_det",
)
QUANTILE_TO_POLICY = {
    "hour_season_empirical": "hour_season_empirical_q50_det",
    "boosted_quantile": "boosted_q50_det",
    "adaptive_cqr": "adaptive_q50_det",
}
CONTRASTS = (
    ("adaptive_scenario", "adaptive_q50_det"),
    ("adaptive_q50_det", "boosted_q50_det"),
    ("adaptive_q50_det", "hour_season_empirical_q50_det"),
    ("adaptive_scenario", "target_hour_persistence_det"),
    ("adaptive_scenario", "origin_persistence_det"),
    ("adaptive_scenario", "seven_day_mean_det"),
    ("adaptive_scenario", "hour_season_empirical_q50_det"),
    ("boosted_q50_det", "target_hour_persistence_det"),
    ("origin_persistence_det", "target_hour_persistence_det"),
    ("seven_day_mean_det", "target_hour_persistence_det"),
    ("clairvoyant_det", "adaptive_scenario"),
)

# Hash-guard both historical outputs and all read-only inputs/checkpoints. Missing
# paths are recorded too, so an unexpected newly-created artifact is detected.
PROTECTED_RELATIVE_PATHS = (
    "results/revision/receding_horizon_hourly.csv",
    "results/revision/receding_horizon_summary.csv",
    "results/revision/receding_horizon_bootstrap.csv",
    "results/revision/receding_horizon_design.md",
    "results/revision/receding_horizon_lexicographic_v2/receding_horizon_hourly.csv",
    "results/revision/receding_horizon_lexicographic_v2/receding_horizon_summary.csv",
    "results/revision/receding_horizon_lexicographic_v2/receding_horizon_bootstrap.csv",
    "results/revision/receding_horizon_lexicographic_v2/design.md",
    "results/revision/receding_horizon_lexicographic_v2/manifest.json",
    "results/revision/.battery_parameter_sensitivity_checkpoint.json",
    "results/revision/.battery_parameter_sensitivity_v2_checkpoint.json",
    "data/cleaned_2023_hourly.csv",
    "results/revision/full_horizon_forecast_manifest.json",
    "results/revision/full_horizon_forecasts/pv_forecasts.npz",
    "results/revision/full_horizon_forecasts/load_forecasts.npz",
    "results/revision/full_horizon_forecasts/price_forecasts.npz",
    "results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz",
    "src/revision_receding_horizon_full_horizon_v3.py",
    "src/revision_full_horizon_uncertainty.py",
    "src/revision_receding_horizon_lexicographic_v2.py",
    "src/revision_receding_horizon.py",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def diagonal_indices(
    origin: int,
    *,
    target_start: int = TARGET_START,
    target_end: int = TARGET_END,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return row, horizon-column, and target indices for one 24-step origin."""
    origin = int(origin)
    targets = origin + HORIZONS
    if targets[0] < target_start or targets[-1] > target_end:
        raise ValueError("the complete 24-step plan is outside the frozen target panel")
    rows = targets - target_start
    cols = HORIZONS - 1
    if not np.array_equal(targets - HORIZONS, np.full(H, origin)):
        raise AssertionError("selected forecast cells do not share one issuance origin")
    return rows, cols, targets


def select_quantile_paths(
    arrays: dict[str, dict[str, np.ndarray]], origin: int,
) -> tuple[dict[str, dict[str, np.ndarray]], dict[str, int]]:
    """Select target/horizon diagonals, one issuance origin, and three families."""
    rows, cols, targets = diagonal_indices(origin)
    paths: dict[str, dict[str, np.ndarray]] = {
        "hour_season_empirical": {},
        "boosted_quantile": {},
        "adaptive_cqr": {},
    }
    version_by_variable: dict[str, int] = {}
    for variable in VARIABLES:
        archive = arrays[variable]
        versions = np.asarray(archive["versions"])[rows, cols]
        if not np.all(versions == versions[0]):
            raise AssertionError(
                f"{variable} forecast cells do not share one model version at origin {origin}"
            )
        version_by_variable[variable] = int(versions[0])
        paths["hour_season_empirical"][variable] = np.asarray(
            archive["empirical"][rows, :], dtype=float
        ).copy()
        paths["boosted_quantile"][variable] = np.asarray(
            archive["raw"][rows, cols, :], dtype=float
        ).copy()
        paths["adaptive_cqr"][variable] = np.asarray(
            archive["adaptive_cqr"][rows, cols, :], dtype=float
        ).copy()
        for family in paths:
            quantiles = paths[family][variable]
            if quantiles.shape != (H, len(Q)) or not np.isfinite(quantiles).all():
                raise AssertionError(f"invalid {family} quantiles for {variable} at origin {origin}")
            # The established scheduling protocol clips negative forecast inputs.
            np.maximum(quantiles, 0.0, out=quantiles)
            if np.any(np.diff(quantiles, axis=1) < -1e-8):
                raise AssertionError(f"{family} quantiles are not ordered for {variable}")

    # STEP 2b's target-hour empirical history ends no later than target−24.
    if np.any(targets - 24 > origin):
        raise AssertionError("hour-season empirical history extends past the plan origin")
    return paths, version_by_variable


def deterministic_baselines(
    actual: dict[str, np.ndarray], origin: int, targets: np.ndarray,
) -> dict[str, dict[str, np.ndarray]]:
    """Build causal point-forecast paths using only observations available at origin."""
    targets = np.asarray(targets, dtype=int)
    if targets.shape != (H,) or np.any(targets - HORIZONS != int(origin)):
        raise ValueError("targets must be the consecutive h=1..24 path for origin")
    persistence_idx = targets - 24
    week_idx = targets[:, None] - 24 * np.arange(1, 8, dtype=int)[None, :]
    if np.any(persistence_idx < 0) or np.any(week_idx < 0):
        raise ValueError("baseline history is unavailable at this origin")
    if np.any(persistence_idx > origin) or np.any(week_idx > origin):
        raise AssertionError("a baseline uses an observation later than its origin")
    result = {
        "target_hour_persistence_det": {},
        "origin_persistence_det": {},
        "seven_day_mean_det": {},
    }
    for variable, values in actual.items():
        values = np.asarray(values, dtype=float)
        if values.ndim != 1 or values.size <= int(origin) or targets[-1] >= values.size:
            raise ValueError(f"invalid actual series length for {variable}")
        result["target_hour_persistence_det"][variable] = values[persistence_idx].copy()
        result["origin_persistence_det"][variable] = np.full(H, values[int(origin)], dtype=float)
        result["seven_day_mean_det"][variable] = values[week_idx].mean(axis=1)
    return result


def noncircular_block_indices(
    n_days: int, block_days: int, replicates: int, seed: int,
) -> np.ndarray:
    """Non-circular moving blocks over complete daily observations."""
    if not (1 <= block_days <= n_days) or replicates < 1:
        raise ValueError("invalid block-bootstrap dimensions")
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n_days / block_days))
    starts = rng.integers(0, n_days - block_days + 1, size=(replicates, n_blocks))
    indices = (starts[..., None] + np.arange(block_days)).reshape(replicates, -1)[:, :n_days]
    if indices.min() < 0 or indices.max() >= n_days:
        raise AssertionError("non-circular bootstrap index escaped the observed days")
    return indices


def assert_output_path_unused(path: Path) -> None:
    """Fail closed for an existing file, directory, or symlink at the output path."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"refusing to overwrite existing versioned output path: {path}")


def _protected_hashes() -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for relative in PROTECTED_RELATIVE_PATHS:
        path = ROOT / relative
        result[relative] = sha256(path) if path.is_file() else None
    return result


def _assert_protected_unchanged(before: dict[str, str | None], stage: str) -> None:
    after = _protected_hashes()
    changed = [key for key in before if before[key] != after.get(key)]
    if changed:
        raise AssertionError(f"protected repository files changed during {stage}: {changed}")


def _input_hashes(forecast_manifest: dict, cleaned_hash: str, selected_hash: str) -> dict[str, str]:
    paths = {
        "cleaned_input": ROOT / "data/cleaned_2023_hourly.csv",
        "forecast_manifest": ROOT / "results/revision/full_horizon_forecast_manifest.json",
        "selected_horizon_export": ROOT / "results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz",
        "uncertainty_loader": ROOT / "src/revision_full_horizon_uncertainty.py",
        "lexicographic_solver": ROOT / "src/revision_receding_horizon_lexicographic_v2.py",
        "legacy_physics_and_executor": ROOT / "src/revision_receding_horizon.py",
        "experiment_script": Path(__file__).resolve(),
    }
    for variable in VARIABLES:
        relative = forecast_manifest["forecast_arrays"][variable]["path"]
        paths[f"forecast_{variable}"] = ROOT / relative
    digests = {name: sha256(path) for name, path in paths.items()}
    if digests["cleaned_input"] != cleaned_hash:
        raise AssertionError("cleaned input changed after forecast validation")
    if digests["selected_horizon_export"] != selected_hash:
        raise AssertionError("selected-horizon export changed after forecast validation")
    return digests


def _summary(hourly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for policy in POLICIES:
        charge = hourly[f"{policy}_c"].to_numpy(dtype=float)
        discharge = hourly[f"{policy}_d"].to_numpy(dtype=float)
        grid = hourly[f"{policy}_g"].to_numpy(dtype=float)
        curtail = hourly[f"{policy}_q"].to_numpy(dtype=float)
        soc = hourly[f"{policy}_soc"].to_numpy(dtype=float)
        pv = hourly.pv.to_numpy(dtype=float)
        load = hourly.load.to_numpy(dtype=float)
        price = hourly.price.to_numpy(dtype=float)
        soc_path = np.r_[solver.SOC0, soc]
        energy_cost = float(np.sum(price * grid))
        throughput_kwh = float(np.sum(charge + discharge))
        total_cost = float(hourly[f"{policy}_cost"].sum())
        soc_resid = np.diff(soc_path) - (solver.ETA * charge - discharge / solver.ETA)
        no_export_violation = max(
            0.0,
            float(-grid.min()),
            float((curtail - pv).max()),
            float((discharge - np.maximum(0.0, load + charge - pv)).max()),
        )
        cost_row = price * grid + solver.LAMBDA * (charge + discharge)
        max_row_cost_error = float(np.abs(cost_row - hourly[f"{policy}_cost"].to_numpy(dtype=float)).max())
        max_cost_decomposition_error = abs(
            total_cost - energy_cost - solver.LAMBDA * throughput_kwh
        )
        if max_cost_decomposition_error > 1e-7 or max_row_cost_error > 1e-7:
            raise AssertionError(f"cost decomposition failed for {policy}")
        rows.append({
            "policy": policy,
            "hours": len(hourly),
            "modeled_total_cost_eur": total_cost,
            "energy_cost_eur": energy_cost,
            "throughput_proxy_eur": solver.LAMBDA * throughput_kwh,
            "charge_kwh": float(charge.sum()),
            "discharge_kwh": float(discharge.sum()),
            "throughput_kwh": throughput_kwh,
            "grid_import_kwh": float(grid.sum()),
            "curtailment_kwh": float(curtail.sum()),
            "start_soc_kwh": float(solver.SOC0),
            "end_soc_kwh": float(soc[-1]),
            "terminal_soc_change_kwh": float(soc[-1] - solver.SOC0),
            "max_abs_balance_residual_kwh": float(np.abs(hourly[f"{policy}_resid"].to_numpy(dtype=float)).max()),
            "max_soc_residual_kwh": float(np.abs(soc_resid).max()),
            "max_min_charge_discharge_kw": float(np.minimum(charge, discharge).max()),
            "soc_min_kwh": float(soc_path.min()),
            "soc_max_kwh": float(soc_path.max()),
            "max_power_excess_kw": max(0.0, float((charge + discharge - solver.PMAX).max())),
            "max_soc_violation_kwh": max(
                0.0, solver.S_MIN - float(soc_path.min()), float(soc_path.max()) - solver.S_MAX
            ),
            "max_no_export_violation_kw": no_export_violation,
            "max_cost_decomposition_error_eur": max_cost_decomposition_error,
            "max_hourly_cost_error_eur": max_row_cost_error,
            "soc_interpretation": "ledger placeholder; no physical battery" if policy == "no_battery" else "modeled battery path",
        })
    summary = pd.DataFrame(rows)
    checks = [
        "max_abs_balance_residual_kwh", "max_soc_residual_kwh",
        "max_power_excess_kw", "max_soc_violation_kwh", "max_no_export_violation_kw",
        "max_cost_decomposition_error_eur", "max_hourly_cost_error_eur",
    ]
    if not np.isfinite(summary[checks].to_numpy(dtype=float)).all():
        raise AssertionError("non-finite physical execution diagnostic")
    if (summary[checks].to_numpy(dtype=float) > 1e-7).any():
        raise AssertionError("one or more physical execution checks exceeded tolerance")
    if (summary["max_min_charge_discharge_kw"].to_numpy(dtype=float) > 1e-7).any():
        raise AssertionError("simultaneous charge/discharge detected")
    if float(summary.loc[summary.policy == "no_battery", "throughput_kwh"].iloc[0]) != 0.0:
        raise AssertionError("no-battery baseline has non-zero battery throughput")
    return summary


def _bootstrap(hourly: pd.DataFrame) -> pd.DataFrame:
    if len(hourly) != N_DAYS * 24:
        raise AssertionError("the bootstrap panel must contain complete 24-hour days")
    daily_costs = np.column_stack([
        hourly[f"{policy}_cost"].to_numpy(dtype=float).reshape(N_DAYS, 24).sum(axis=1)
        for policy in POLICIES
    ])
    policy_index = {policy: i for i, policy in enumerate(POLICIES)}
    daily_differences = np.column_stack([
        daily_costs[:, policy_index[a]] - daily_costs[:, policy_index[b]]
        for a, b in CONTRASTS
    ])
    point = daily_differences.sum(axis=0)
    rows = []
    for block_days in BLOCK_DAYS:
        seed = BOOTSTRAP_SEED + block_days
        indices = noncircular_block_indices(N_DAYS, block_days, BOOTSTRAP_REPLICATES, seed)
        draws = np.empty((BOOTSTRAP_REPLICATES, len(CONTRASTS)), dtype=float)
        for j in range(len(CONTRASTS)):
            draws[:, j] = daily_differences[indices, j].sum(axis=1)
        se = draws.std(axis=0, ddof=1)
        pointwise = np.quantile(draws, [0.025, 0.975], axis=0)
        varying = se > 0
        studentized = np.zeros_like(draws)
        studentized[:, varying] = np.abs((draws[:, varying] - point[varying]) / se[varying])
        max_t_critical = float(np.quantile(studentized.max(axis=1), 0.95))
        for j, (policy_a, policy_b) in enumerate(CONTRASTS):
            rows.append({
                "policy_a": policy_a,
                "policy_b": policy_b,
                "contrast": f"{policy_a}_minus_{policy_b}",
                "point_total_difference_eur": float(point[j]),
                "pointwise_percentile_95_lower_eur": float(pointwise[0, j]),
                "pointwise_percentile_95_upper_eur": float(pointwise[1, j]),
                "max_t_simultaneous_95_lower_eur": float(point[j] - max_t_critical * se[j]),
                "max_t_simultaneous_95_upper_eur": float(point[j] + max_t_critical * se[j]),
                "bootstrap_standard_error_eur": float(se[j]),
                "max_t_critical_95": max_t_critical,
                "block_days": block_days,
                "replicates": BOOTSTRAP_REPLICATES,
                "seed": seed,
                "family_size": len(CONTRASTS),
                "interval_method": "paired non-circular moving-block bootstrap of complete daily cost differences; max-|t| simultaneous within the 11-contrast family for each block length",
                "negative_favors_policy_a": True,
            })
    result = pd.DataFrame(rows)
    if len(result) != len(CONTRASTS) * len(BLOCK_DAYS):
        raise AssertionError("unexpected bootstrap result count")
    return result


def _validate_hourly(hourly: pd.DataFrame, *, full_panel: bool) -> None:
    expected_hours = N_HOURS if full_panel else len(hourly)
    if len(hourly) != expected_hours or len(hourly) == 0:
        raise AssertionError(f"unexpected hourly panel size: {len(hourly)}")
    if full_panel and (len(hourly) % 24 or len(hourly) != N_DAYS * 24):
        raise AssertionError("full panel is not an integer number of complete days")
    if hourly.t.duplicated().any() or not hourly.t.is_monotonic_increasing:
        raise AssertionError("hourly indices are not unique and increasing")
    if not (pd.to_datetime(hourly.timestamp).diff().dropna() == pd.Timedelta(hours=1)).all():
        raise AssertionError("hourly timestamps are not continuous")
    numeric = hourly.select_dtypes(include=[np.number]).to_numpy(dtype=float)
    if not np.isfinite(numeric).all():
        raise AssertionError("hourly output contains non-finite numeric values")
    if (hourly[["pv", "load", "price"]].to_numpy(dtype=float) < -1e-10).any():
        raise AssertionError("realized input contains negative PV, load, or price")


def simulate(limit_hours: int | None = None, *, progress: bool = False) -> dict:
    started_at = time.monotonic()
    arrays, forecast_manifest, data, cleaned_hash = forecast_audit.load_archived_forecasts()
    selected_hash = forecast_audit.verify_selected_export(arrays, data)
    if len(data) != 8_760 or cleaned_hash != forecast_audit.EXPECTED_CLEANED_SHA256:
        raise AssertionError("cleaned data failed its frozen provenance checks")
    if N_HOURS != 8_568 or N_DAYS != 357:
        raise AssertionError("unexpected complete-day execution panel")
    times = pd.to_datetime(data.date)
    if times.iloc[T_START] != pd.Timestamp("2023-01-08 00:00:00"):
        raise AssertionError("unexpected execution-panel start")
    if times.iloc[T_END] != pd.Timestamp("2023-12-30 23:00:00"):
        raise AssertionError("unexpected execution-panel end")
    if not (times.diff().dropna() == pd.Timedelta(hours=1)).all():
        raise AssertionError("input timestamps are not continuous hourly labels")

    actual = {variable: data[variable].to_numpy(dtype=float) for variable in VARIABLES}
    if any(not np.isfinite(values).all() for values in actual.values()):
        raise AssertionError("actual input contains non-finite values")
    if any(np.min(actual[variable]) < -1e-10 for variable in VARIABLES):
        raise AssertionError("the current input contains negative physical/price values")

    hours = list(range(T_START, T_END + 1))
    if limit_hours is not None:
        if int(limit_hours) < 1 or int(limit_hours) > N_HOURS:
            raise ValueError(f"limit_hours must be between 1 and {N_HOURS}")
        hours = hours[: int(limit_hours)]
    lp_det = solver.build_lp(1)
    lp_scen = solver.build_lp(solver.S_SCEN)
    solver.reset_diagnostics()
    scenario_rng = np.random.default_rng(solver.SEED)
    soc = {policy: float(solver.SOC0) for policy in POLICIES}
    records = []
    version_values = {variable: set() for variable in VARIABLES}

    for i, t in enumerate(hours):
        origin = t - 1
        _, _, targets = diagonal_indices(origin)
        qpaths, versions = select_quantile_paths(arrays, origin)
        for variable, version in versions.items():
            version_values[variable].add(version)
        baseline_paths = deterministic_baselines(actual, origin, targets)
        for family, policy in QUANTILE_TO_POLICY.items():
            baseline_paths[policy] = {
                variable: qpaths[family][variable][:, 9].copy()
                for variable in VARIABLES
            }
        baseline_paths["clairvoyant_det"] = {
            variable: actual[variable][targets].copy()
            for variable in VARIABLES
        }

        plans = {"no_battery": (0.0, 0.0)}
        for policy, forecasts in baseline_paths.items():
            plans[policy] = solver.solve_plan(
                forecasts["pv"][None, :],
                forecasts["load"][None, :],
                forecasts["price"][None, :],
                soc[policy],
                lp_det,
            )
        scenario_pv, scenario_load, scenario_price = solver.scenario_trajs(
            qpaths["adaptive_cqr"], scenario_rng
        )
        plans["adaptive_scenario"] = solver.solve_plan(
            scenario_pv, scenario_load, scenario_price,
            soc["adaptive_scenario"], lp_scen,
        )

        pv_t, load_t, price_t = (float(actual[variable][t]) for variable in VARIABLES)
        row = {
            "t": t,
            "origin_index": origin,
            "timestamp": times.iloc[t],
            "pv": pv_t,
            "load": load_t,
            "price": price_t,
            "forecast_version_pv": versions["pv"],
            "forecast_version_load": versions["load"],
            "forecast_version_price": versions["price"],
        }
        for policy in POLICIES:
            c_plan, d_plan = plans[policy]
            execution = solver.execute(c_plan, d_plan, pv_t, load_t, price_t, soc[policy])
            soc[policy] = float(execution["soc_next"])
            for key in ("c", "d", "g", "q", "soc_next", "cost", "resid"):
                output_key = "soc" if key == "soc_next" else key
                row[f"{policy}_{output_key}"] = execution[key]
        records.append(row)
        if progress and (i + 1) % 1_000 == 0:
            elapsed = time.monotonic() - started_at
            print(f"{i + 1}/{len(hours)} origins; {elapsed:.1f}s", flush=True)

    hourly = pd.DataFrame(records)
    full_panel = limit_hours is None
    _validate_hourly(hourly, full_panel=full_panel)
    summary = _summary(hourly)
    diagnostics = solver.diagnostics()
    expected_plans = len(hours) * (len(POLICIES) - 1)
    if diagnostics["lp_plans"] != expected_plans:
        raise AssertionError(f"unexpected LP-plan count: {diagnostics['lp_plans']} != {expected_plans}")
    if diagnostics["max_nonanticipativity_action_gap_kw"] > solver.ACTION_TOL_KW:
        raise AssertionError("scenario first-action non-anticipativity check failed")
    if diagnostics["max_primary_objective_gap_eur"] > diagnostics["max_primary_tolerance_eur"] + solver.PRIMARY_GAP_CHECK_EUR + 1e-12:
        raise AssertionError("lexicographic primary-objective gap exceeded its declared tolerance")

    result = {
        "hourly": hourly,
        "summary": summary,
        "bootstrap": _bootstrap(hourly) if full_panel else None,
        "forecast_manifest": forecast_manifest,
        "cleaned_hash": cleaned_hash,
        "selected_export_hash": selected_hash,
        "input_hashes": _input_hashes(forecast_manifest, cleaned_hash, selected_hash),
        "forecast_versions": {variable: sorted(values) for variable, values in version_values.items()},
        "solver_diagnostics": diagnostics,
        "elapsed_seconds": time.monotonic() - started_at,
    }
    return result


def _build_design(result: dict, output_hashes: dict[str, dict]) -> str:
    summary = result["summary"].set_index("policy")
    bootstrap = result["bootstrap"]
    hourly = result["hourly"]
    lines = [
        "# Full-horizon receding-horizon experiment v3",
        "",
        "This versioned extension preserves the historical anchor-interpolated result and the lexicographic v2 output. It uses hash-verified frozen STEP 2b arrays, does not refit models or download data, and makes no change to the manuscript or historical numerical artifacts.",
        "",
        "## Design",
        "",
        f"- Forecasts are selected from target-aligned arrays on the single-origin diagonal: for origin `o`, horizon `h=1,…,24` uses target `o+h`, row `target−{TARGET_START}`, and column `h−1`. All cells for a variable are asserted to share the same issuance origin and model version. No interpolation is used.",
        f"- Execution panel: indices {T_START}–{T_END} ({N_HOURS:,} hours; {N_DAYS} complete days), {hourly.timestamp.iloc[0]} through {hourly.timestamp.iloc[-1]}. Relative to the earlier 8,569-hour panel, the one trailing 00:00 boundary hour is omitted so the panel is 357 complete days for paired block resampling. Historical results remain unchanged.",
        "- Each 24-hour plan is re-solved hourly; only its first action is executed, and realized SOC is carried forward. The unchanged v2 solver applies the primary modeled-cost objective, minimum first-action throughput within its declared numerical tolerance, then minimum first-step charge.",
        "- Arms: no-battery; target-hour persistence; origin persistence; seven-day same-hour mean; hour-by-season empirical q50; boosted-quantile q50; adaptive-CQR q50; adaptive-CQR 20-scenario policy; and clairvoyant deterministic comparator. The empirical baseline uses source observations no later than target−24. The other observed-value baselines use only history available at the plan origin. Clairvoyant uses realized future values and is a finite-horizon comparator, not a bound.",
        "- Planned PV, load, and price are clipped below at zero before optimization, consistent with the inherited controller. The adaptive-scenario policy uses the existing stratified marginal-quantile construction: quantile ranks are held across the 24 hours within each variable and independently permuted across variables. This does not validate a joint predictive distribution.",
        f"- Inherited modeled contract: {solver.CAP:g} kWh capacity, {solver.PMAX:g} kW power, efficiency {solver.ETA:g}, SOC [{solver.S_MIN:g}, {solver.S_MAX:g}] kWh, initial SOC {solver.SOC0:g} kWh, planned terminal SOC at least {solver.S_MIN:g} kWh, and throughput coefficient {solver.LAMBDA:g} EUR/kWh; realized discharge is clipped to prevent export.",
        "- Modeled cost is wholesale market-price proxy × grid import plus the throughput proxy, not a retail bill. No-battery SOC is a ledger placeholder. Comparisons with no-battery are not terminal-inventory-neutral.",
        "",
        "## Realized modeled costs",
        "",
        "| Policy | Total (€) | Throughput (kWh) | Grid import (kWh) | Curtailment (kWh) | End SOC (kWh) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for policy in POLICIES:
        row = summary.loc[policy]
        lines.append(
            f"| {policy} | {row.modeled_total_cost_eur:.2f} | {row.throughput_kwh:.2f} | "
            f"{row.grid_import_kwh:.2f} | {row.curtailment_kwh:.2f} | {row.end_soc_kwh:.3f} |"
        )
    lines += [
        "",
        "### Paired prespecified contrasts",
        "",
        "Negative differences favor policy A. Intervals use paired non-circular moving blocks of complete daily cost differences. Max-|t| intervals adjust across the 11 listed contrasts within each block length; the two block lengths are dependence sensitivities, not independent confirmations. No adjustment is made across the two block-length analyses.",
        "",
        "| Policy A − policy B | Block days | Difference (€) | Pointwise 95% interval (€) | Simultaneous 95% interval (€) |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in bootstrap.itertuples(index=False):
        lines.append(
            f"| {row.policy_a} − {row.policy_b} | {row.block_days} | {row.point_total_difference_eur:.2f} | "
            f"[{row.pointwise_percentile_95_lower_eur:.2f}, {row.pointwise_percentile_95_upper_eur:.2f}] | "
            f"[{row.max_t_simultaneous_95_lower_eur:.2f}, {row.max_t_simultaneous_95_upper_eur:.2f}] |"
        )
    diag = result["solver_diagnostics"]
    lines += [
        "",
        "## Validation and interpretation",
        "",
        f"- {len(hourly):,} realized hourly rows passed finite-value, timestamp-continuity, energy-balance, SOC-transition, SOC/power, no-export, non-simultaneous-action, and hourly/aggregate cost checks (tolerance 1e−7 in the corresponding units).",
        f"- Solver diagnostic: {diag['lp_plans']:,} plans; maximum primary-objective gap {diag['max_primary_objective_gap_eur']:.3g} EUR per plan; maximum scenario first-action non-anticipativity gap {diag['max_nonanticipativity_action_gap_kw']:.3g} kW.",
        "- These are conditional realized modeled-proxy comparisons for one site-year and frozen forecast paths. They do not estimate a retail bill, validate actual battery specifications or degradation costs, establish a globally optimal closed-loop controller, or support transfer to another year/site. Intervals do not include forecast training, model-selection, or forecast-generation uncertainty.",
        "- Forecast model versions encountered by variable: " + "; ".join(f"{v}={result['forecast_versions'][v]}" for v in VARIABLES) + ".",
        "",
        "## Provenance",
        "",
        "Input SHA-256 values are recorded in `manifest.json`. Output hashes:",
    ]
    for name, metadata in output_hashes.items():
        lines.append(f"- `{name}`: `{metadata['sha256']}` ({metadata['bytes']} bytes)")
    lines += ["", ""]
    return "\n".join(lines)


def _environment_versions() -> dict[str, str]:
    versions = {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__}
    for package in ("highspy", "threadpoolctl"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = "not-installed"
    return versions


def write_outputs(result: dict, *, output_dir: Path = OUT) -> dict:
    """Stage validated outputs, then claim a new output directory exclusively."""
    output_dir = Path(output_dir).resolve()
    assert_output_path_unused(output_dir)
    if result["bootstrap"] is None or len(result["hourly"]) != N_HOURS:
        raise ValueError("only a complete experiment may write versioned outputs")
    if output_dir.parent != OUT.parent.resolve():
        raise ValueError("versioned outputs must remain in results/revision")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".receding_horizon_full_horizon_v3_stage_", dir=output_dir.parent))
    names = (
        "receding_horizon_hourly.csv",
        "receding_horizon_summary.csv",
        "receding_horizon_bootstrap.csv",
        "design.md",
        "manifest.json",
    )
    try:
        hourly_path = stage / names[0]
        summary_path = stage / names[1]
        bootstrap_path = stage / names[2]
        design_path = stage / names[3]
        manifest_path = stage / names[4]
        result["hourly"].to_csv(hourly_path, index=False, float_format="%.10g")
        result["summary"].to_csv(summary_path, index=False, float_format="%.10g")
        result["bootstrap"].to_csv(bootstrap_path, index=False, float_format="%.10g")
        if len(pd.read_csv(hourly_path)) != N_HOURS:
            raise AssertionError("hourly CSV failed row-count readback")
        if len(pd.read_csv(summary_path)) != len(POLICIES):
            raise AssertionError("summary CSV failed row-count readback")
        if len(pd.read_csv(bootstrap_path)) != len(CONTRASTS) * len(BLOCK_DAYS):
            raise AssertionError("bootstrap CSV failed row-count readback")

        output_hashes = {}
        for name in names[:3]:
            path = stage / name
            output_hashes[name] = {"sha256": sha256(path), "bytes": path.stat().st_size}
        design_path.write_text(_build_design(result, output_hashes), encoding="utf-8")
        output_hashes[names[3]] = {"sha256": sha256(design_path), "bytes": design_path.stat().st_size}

        manifest = {
            "version": "receding_horizon_full_horizon_v3",
            "scope": "Full-horizon forecast-to-control replay using hash-verified frozen STEP 2b arrays; no model refit or external data.",
            "panel": {
                "start_index": T_START,
                "end_index": T_END,
                "hours": N_HOURS,
                "complete_days": N_DAYS,
                "start_timestamp": str(result["hourly"].timestamp.iloc[0]),
                "end_timestamp": str(result["hourly"].timestamp.iloc[-1]),
                "excluded_trailing_boundary_index": 8736,
                "excluded_trailing_boundary_timestamp": "2023-12-31 00:00:00",
            },
            "forecast_alignment": {
                "rule": "for origin o and horizon h=1..24, select target=o+h; row=target-168; column=h-1",
                "interpolation": False,
                "forecast_versions_by_variable": result["forecast_versions"],
                "frozen_forecast_manifest_sha256": result["input_hashes"]["forecast_manifest"],
                "selected_horizon_export_sha256": result["selected_export_hash"],
            },
            "policies": list(POLICIES),
            "contrasts": [f"{a}_minus_{b}" for a, b in CONTRASTS],
            "physics": {
                "capacity_kwh": solver.CAP,
                "power_kw": solver.PMAX,
                "efficiency_charge_and_discharge": solver.ETA,
                "soc_min_kwh": solver.S_MIN,
                "soc_max_kwh": solver.S_MAX,
                "initial_soc_kwh": solver.SOC0,
                "terminal_planned_soc_rule": f"at least {solver.S_MIN} kWh",
                "throughput_proxy_eur_per_kwh": solver.LAMBDA,
                "price_interpretation": "wholesale market-price proxy; not a retail tariff",
                "no_battery_soc": "ledger placeholder; not a physical battery endpoint",
            },
            "bootstrap": {
                "method": "paired non-circular moving-block resampling of daily cost differences",
                "block_days": list(BLOCK_DAYS),
                "replicates_per_block": BOOTSTRAP_REPLICATES,
                "seed_by_block_days": {str(block): BOOTSTRAP_SEED + block for block in BLOCK_DAYS},
                "pointwise_interval": "95% bootstrap percentile",
                "simultaneous_interval": "95% max-|t| within the 11-contrast family separately for each block length",
                "not_adjusted_across_block_lengths": True,
            },
            "solver": {
                "implementation": "existing revision_receding_horizon_lexicographic_v2.py",
                "method": "scipy.optimize.linprog(method='highs')",
                "options": solver.SOLVER_OPTIONS,
                "diagnostics": result["solver_diagnostics"],
            },
            "validation": {
                "physical_tolerance": 1e-7,
                "hourly_rows": len(result["hourly"]),
                "summary_rows": len(result["summary"]),
                "bootstrap_rows": len(result["bootstrap"]),
                "readback_row_counts_passed": True,
                "protected_files_unchanged": True,
            },
            "input_sha256": result["input_hashes"],
            "environment": _environment_versions(),
            "elapsed_seconds": round(float(result["elapsed_seconds"]), 3),
            "outputs": output_hashes,
            "limits": [
                "single site-year and frozen forecast paths",
                "no forecast training, model-selection, or forecast-generation uncertainty",
                "no inference to other years or sites",
                "market-price proxy, not retail-bill savings",
                "battery parameters and throughput penalty remain modeling assumptions",
                "no-battery terminal inventory is not neutral to battery policies",
                "scenario construction does not validate joint predictive dependence",
            ],
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        # Exclusive mkdir is the collision gate. The staged files are moved into
        # this newly claimed directory only after all content checks pass.
        output_dir.mkdir()
        for name in names:
            os.replace(stage / name, output_dir / name)
        for name, metadata in output_hashes.items():
            final = output_dir / name
            if sha256(final) != metadata["sha256"] or final.stat().st_size != metadata["bytes"]:
                raise AssertionError(f"published output hash check failed: {final}")
        manifest["manifest_sha256"] = sha256(output_dir / "manifest.json")
        return manifest
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-hours", type=int, default=None, help="run a no-write smoke subset")
    args = parser.parse_args(argv)
    full_run = args.limit_hours is None
    if full_run:
        assert_output_path_unused(OUT)
    protected_before = _protected_hashes()
    started = time.monotonic()
    result = simulate(limit_hours=args.limit_hours, progress=full_run)
    _assert_protected_unchanged(protected_before, "simulation")
    if not full_run:
        print(result["summary"].to_string(index=False))
        print(json.dumps({
            "hours": len(result["hourly"]),
            "solver_diagnostics": result["solver_diagnostics"],
            "elapsed_seconds": round(time.monotonic() - started, 2),
            "output_written": False,
        }, indent=2))
        return 0
    manifest = write_outputs(result)
    _assert_protected_unchanged(protected_before, "output generation")
    print(json.dumps({
        "output_dir": str(OUT),
        "hours": len(result["hourly"]),
        "policies": len(result["summary"]),
        "solver_diagnostics": result["solver_diagnostics"],
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "manifest_sha256": manifest["manifest_sha256"],
        "outputs": manifest["outputs"],
        "protected_files_unchanged": True,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
