#!/usr/bin/env python3
"""No-fit forecast subgroup diagnostics for the frozen STEP 2c quantile export.

This revision script deliberately consumes only the supplied selected-horizon
adaptive-CQR quantile export (h=1, 6, 12, 24) plus the 168-hour warm-up portion
of the cleaned input for fixed high-outcome thresholds.  It does not import the
training runner, fit a model, alter STEP 2b/2c outputs, or generate forecasts.

Outputs are written only beneath results/revision.  Existing STEP 2b/2c tables
are read-only cross-check sources.

High-outcome strata are defined as actual target values strictly above the
variable-specific empirical 90th percentile in the first 168 source hours.
Those thresholds have no future-data leakage, but membership is still known
only after the target outcome is observed.  Therefore high-outcome results are
descriptive post-hoc outcome strata, not conditional-calibration tests.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT = ROOT / "results" / "step2c" / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"
DEFAULT_INPUT = ROOT / "data" / "cleaned_2023_hourly.csv"
DEFAULT_STEP2B = ROOT / "results" / "step2b"
DEFAULT_OUT = ROOT / "results" / "revision"

HORIZONS = (1, 6, 12, 24)
VARIABLES = ("pv", "load", "price")
LEVELS = (0.50, 0.80, 0.90)
QUANTILES = np.round(np.arange(0.05, 1.0, 0.05), 2)
Q_COLUMNS = tuple(f"q{int(round(q * 100)):02d}" for q in QUANTILES)
HIGH_QUANTILE = 0.90


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, default=DEFAULT_EXPORT,
                        help="Step 2c selected-horizon quantile CSV.GZ")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                        help="Cleaned hourly input; only rows 0:168 define thresholds")
    parser.add_argument("--step2b", type=Path, default=DEFAULT_STEP2B,
                        help="Read-only original Step 2b aggregate tables")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help="Revision output directory")
    return parser.parse_args()


def sha256(path: Path) -> str:
    """Return a content hash without altering the immutable source artifact."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_core():
    """Import only immutable score helpers from STEP 2b core."""
    sys.path.insert(0, str(ROOT / "src"))
    import step2b_core as core  # noqa: PLC0415
    if not np.array_equal(core.Q, QUANTILES):
        raise RuntimeError("STEP 2b quantile grid differs from the frozen export grid.")
    return core


def interval_indices(level: float) -> tuple[int, int]:
    lower_q = (1.0 - level) / 2.0
    upper_q = 1.0 - lower_q
    lo = int(np.argmin(np.abs(QUANTILES - lower_q)))
    hi = int(np.argmin(np.abs(QUANTILES - upper_q)))
    if not (np.isclose(QUANTILES[lo], lower_q) and np.isclose(QUANTILES[hi], upper_q)):
        raise ValueError(f"No frozen quantile pair for nominal level {level}")
    return lo, hi


def calendar_season(timestamp: pd.Series) -> pd.Series:
    """Return northern-hemisphere meteorological season from target calendar month."""
    month = timestamp.dt.month
    labels = np.select(
        [month.isin([12, 1, 2]), month.isin([3, 4, 5]), month.isin([6, 7, 8])],
        ["winter", "spring", "summer"],
        default="autumn",
    )
    return pd.Series(labels, index=timestamp.index, dtype="string")


def source_column(variable: str) -> str:
    return {"pv": "pv_kw", "load": "load_kw", "price": "price_eur_per_kwh"}[variable]


def unit_for(variable: str) -> str:
    return "EUR/kWh" if variable == "price" else "kW_working_scale"


def high_thresholds(input_path: Path) -> pd.DataFrame:
    source = pd.read_csv(input_path, parse_dates=["date"])
    if len(source) != 8760:
        raise ValueError(f"Expected 8,760 input rows, found {len(source)}")
    warmup = source.iloc[:168].copy()
    if warmup.date.min() != pd.Timestamp("2023-01-01 00:00:00") or warmup.date.max() != pd.Timestamp("2023-01-07 23:00:00"):
        raise ValueError("The first 168 rows are not the documented 2023-01-01 to 2023-01-07 warm-up.")
    rows = []
    for variable in VARIABLES:
        values = warmup[source_column(variable)].to_numpy(float)
        threshold = float(np.quantile(values, HIGH_QUANTILE, method="linear"))
        rows.append({
            "variable": variable,
            "actual_unit": unit_for(variable),
            "threshold_name": f"warmup_p{int(HIGH_QUANTILE * 100)}",
            "threshold_quantile": HIGH_QUANTILE,
            "threshold": threshold,
            "comparison": "actual > threshold",
            "warmup_n": len(values),
            "warmup_start": warmup.date.min().isoformat(sep=" "),
            "warmup_end": warmup.date.max().isoformat(sep=" "),
            "threshold_data_scope": "first_168_source_hours_only",
            "future_outcome_used_to_set_threshold": False,
            "membership_type": "outcome_conditioned_descriptive_only",
        })
    return pd.DataFrame(rows)


def validate_export(panel: pd.DataFrame) -> pd.DataFrame:
    required = {"target_timestamp", "target_index", "origin_timestamp", "origin_index", "variable",
                "model", "horizon_h", "actual", "actual_unit", "model_version", *Q_COLUMNS}
    missing = required.difference(panel.columns)
    if missing:
        raise ValueError(f"Frozen export is missing columns: {sorted(missing)}")
    if len(panel) != 3 * 4 * 8592:
        raise ValueError(f"Expected 103,104 export rows, found {len(panel)}")
    panel = panel.copy()
    panel["target_timestamp"] = pd.to_datetime(panel["target_timestamp"])
    panel["origin_timestamp"] = pd.to_datetime(panel["origin_timestamp"])
    expected_combinations = {(v, h) for v in VARIABLES for h in HORIZONS}
    found = set(zip(panel.variable, panel.horizon_h))
    if found != expected_combinations:
        raise ValueError(f"Unexpected variable/horizon combinations: {found}")
    if set(panel.model) != {"adaptive_cqr"}:
        raise ValueError("The frozen export must contain adaptive_cqr forecasts only.")
    for (variable, horizon), group in panel.groupby(["variable", "horizon_h"], sort=False):
        if len(group) != 8592:
            raise ValueError(f"{variable}/h{horizon} has {len(group)}, not 8,592 rows")
        if not group.target_index.is_monotonic_increasing or group.target_index.nunique() != 8592:
            raise ValueError(f"{variable}/h{horizon} target index is not a unique increasing common panel")
        if (group.target_index.to_numpy() != np.arange(168, 8760)).any():
            raise ValueError(f"{variable}/h{horizon} targets do not match the frozen common panel")
        if (group.origin_index.to_numpy() != group.target_index.to_numpy() - horizon).any():
            raise ValueError(f"{variable}/h{horizon} origin index violates declared causality")
        predicted = group.loc[:, Q_COLUMNS].to_numpy(float)
        if not np.isfinite(predicted).all() or not np.isfinite(group.actual.to_numpy(float)).all():
            raise ValueError(f"{variable}/h{horizon} contains non-finite values")
        if (np.diff(predicted, axis=1) < -1e-7).any():
            raise ValueError(f"{variable}/h{horizon} quantiles are not nondecreasing")
    return panel


def add_coverage_rows(
    rows: list[dict],
    *,
    variable: str,
    horizon: int,
    actual: np.ndarray,
    prediction: np.ndarray,
    mask: np.ndarray,
    condition_family: str,
    condition_label: str,
    condition_scope: str,
    threshold: float | None = None,
) -> None:
    n = int(mask.sum())
    if n == 0:
        raise ValueError(f"Empty subgroup: {variable}/h{horizon}/{condition_label}")
    for nominal in LEVELS:
        lo_idx, hi_idx = interval_indices(nominal)
        lower, upper = prediction[:, lo_idx], prediction[:, hi_idx]
        covered = (actual >= lower) & (actual <= upper)
        covered_n = int(np.sum(mask & covered))
        width = upper[mask] - lower[mask]
        row = {
            "variable": variable,
            "actual_unit": unit_for(variable),
            "model": "adaptive_cqr",
            "horizon_h": horizon,
            "condition_family": condition_family,
            "condition_label": condition_label,
            "condition_scope": condition_scope,
            "threshold": threshold,
            "n": n,
            "nominal": nominal,
            "lower_quantile": QUANTILES[lo_idx],
            "upper_quantile": QUANTILES[hi_idx],
            "covered_n": covered_n,
            "coverage": covered_n / n,
            "coverage_error_pp": 100.0 * (covered_n / n - nominal),
            "mean_width": float(np.mean(width)),
            "median_width": float(np.median(width)),
        }
        if variable == "pv":
            zero_actual = mask & (actual == 0.0)
            row["actual_zero_n"] = int(zero_actual.sum())
            row["actual_zero_and_lower_endpoint_zero_n"] = int(np.sum(zero_actual & (lower == 0.0)))
        else:
            row["actual_zero_n"] = pd.NA
            row["actual_zero_and_lower_endpoint_zero_n"] = pd.NA
        rows.append(row)


def add_score_row(
    rows: list[dict],
    *,
    core,
    variable: str,
    horizon: int,
    actual: np.ndarray,
    prediction: np.ndarray,
    mask: np.ndarray,
    condition_family: str,
    condition_label: str,
    condition_scope: str,
    threshold: float | None = None,
) -> None:
    if int(mask.sum()) == 0:
        raise ValueError(f"Empty score subgroup: {variable}/h{horizon}/{condition_label}")
    y, pred = actual[mask], prediction[mask]
    rows.append({
        "variable": variable,
        "actual_unit": unit_for(variable),
        "model": "adaptive_cqr",
        "horizon_h": horizon,
        "condition_family": condition_family,
        "condition_label": condition_label,
        "condition_scope": condition_scope,
        "threshold": threshold,
        "n": int(mask.sum()),
        "crps": float(np.mean(core.crps(y, pred))),
        "mae_q50": float(np.mean(np.abs(y - pred[:, 9]))),
        "pinball_mean": float(np.mean(core.pinball(y, pred))),
    })


def diagnostic_masks(group: pd.DataFrame, variable: str, threshold: float) -> Iterable[tuple[str, str, str, float | None, np.ndarray]]:
    """Yield pre-specified calendar and descriptive high-outcome masks."""
    timestamp = group.target_timestamp
    seasons = calendar_season(timestamp)
    for season in ("winter", "spring", "summer", "autumn"):
        yield "target_calendar_season", season, "issuance_known_calendar", None, (seasons == season).to_numpy()
    hour = timestamp.dt.hour.to_numpy()
    for value in range(24):
        yield "target_calendar_hour", f"hour_{value:02d}", "issuance_known_calendar", None, hour == value
    outcome = group.actual.to_numpy(float)
    yield ("high_actual_outcome", f"high_{variable}_actual_warmup_p90",
           "outcome_conditioned_descriptive_only", threshold, outcome > threshold)


def run(args: argparse.Namespace) -> dict[str, Path]:
    core = load_core()
    thresholds = high_thresholds(args.input)
    threshold_map = thresholds.set_index("variable")["threshold"].to_dict()
    panel = validate_export(pd.read_csv(args.export))
    args.out.mkdir(parents=True, exist_ok=True)

    coverage_rows: list[dict] = []
    score_rows: list[dict] = []
    atom_rows: list[dict] = []
    aggregate_rows: list[dict] = []

    existing_scores = pd.read_csv(args.step2b / "scores.csv")
    existing_coverage = pd.read_csv(args.step2b / "coverage_width.csv")

    for variable in VARIABLES:
        for horizon in HORIZONS:
            group = (panel[(panel.variable == variable) & (panel.horizon_h == horizon)]
                     .sort_values("target_index").reset_index(drop=True))
            actual = group.actual.to_numpy(float)
            prediction = group.loc[:, Q_COLUMNS].to_numpy(float)
            full_mask = np.ones(len(group), dtype=bool)

            # Recalculate the exported aggregate and compare read-only with STEP 2b.
            crps = float(np.mean(core.crps(actual, prediction)))
            mae = float(np.mean(np.abs(actual - prediction[:, 9])))
            pinball_mean = float(np.mean(core.pinball(actual, prediction)))
            old_score = existing_scores[(existing_scores.variable == variable) &
                                        (existing_scores.model == "adaptive_cqr") &
                                        (existing_scores.horizon_h == horizon)]
            if len(old_score) != 1:
                raise ValueError(f"Missing original score row for {variable}/h{horizon}")
            old_score = old_score.iloc[0]
            aggregate = {
                "variable": variable,
                "actual_unit": unit_for(variable),
                "model": "adaptive_cqr",
                "horizon_h": horizon,
                "n": len(group),
                "export_crps": crps,
                "step2b_crps": float(old_score.crps),
                "absolute_difference_crps": abs(crps - float(old_score.crps)),
                "export_mae_q50": mae,
                "step2b_mae_q50": float(old_score.mae_q50),
                "absolute_difference_mae_q50": abs(mae - float(old_score.mae_q50)),
                "export_pinball_mean": pinball_mean,
                "step2b_pinball_mean": float(old_score.pinball_mean),
                "absolute_difference_pinball_mean": abs(pinball_mean - float(old_score.pinball_mean)),
            }
            for nominal in LEVELS:
                lo_idx, hi_idx = interval_indices(nominal)
                coverage = float(np.mean((actual >= prediction[:, lo_idx]) & (actual <= prediction[:, hi_idx])))
                old_cov = existing_coverage[(existing_coverage.variable == variable) &
                                            (existing_coverage.model == "adaptive_cqr") &
                                            (existing_coverage.horizon_h == horizon) &
                                            np.isclose(existing_coverage.nominal, nominal)]
                if len(old_cov) != 1:
                    raise ValueError(f"Missing original coverage row for {variable}/h{horizon}/{nominal}")
                old_cov = old_cov.iloc[0]
                suffix = str(int(nominal * 100))
                aggregate[f"export_coverage{suffix}"] = coverage
                aggregate[f"step2b_coverage{suffix}"] = float(old_cov.coverage)
                aggregate[f"absolute_difference_coverage{suffix}"] = abs(coverage - float(old_cov.coverage))
                aggregate[f"export_coverage{suffix}_error_pp"] = 100.0 * (coverage - nominal)
            aggregate["all_coverage_differences_within_one_common_target"] = all(
                aggregate[f"absolute_difference_coverage{int(level * 100)}"] <= 1 / 8592 + 1e-12
                for level in LEVELS
            )
            aggregate["all_three_export_coverages_within_3pp"] = all(
                abs(aggregate[f"export_coverage{int(level * 100)}"] - level) <= .030000000000001
                for level in LEVELS
            )
            aggregate_rows.append(aggregate)

            for family, label, scope, threshold, mask in diagnostic_masks(group, variable, threshold_map[variable]):
                add_coverage_rows(coverage_rows, variable=variable, horizon=horizon, actual=actual,
                                  prediction=prediction, mask=mask, condition_family=family,
                                  condition_label=label, condition_scope=scope, threshold=threshold)
                add_score_row(score_rows, core=core, variable=variable, horizon=horizon, actual=actual,
                              prediction=prediction, mask=mask, condition_family=family,
                              condition_label=label, condition_scope=scope, threshold=threshold)

            if variable == "pv":
                for label, mask in (("PV_zero_exact_atom", actual == 0.0),
                                    ("PV_positive_actual", actual > 0.0)):
                    add_coverage_rows(atom_rows, variable=variable, horizon=horizon, actual=actual,
                                      prediction=prediction, mask=mask, condition_family="pv_zero_atom",
                                      condition_label=label, condition_scope="outcome_conditioned_descriptive_only")

    coverage = pd.DataFrame(coverage_rows).sort_values(
        ["variable", "horizon_h", "condition_family", "condition_label", "nominal"]
    ).reset_index(drop=True)
    scores = pd.DataFrame(score_rows).sort_values(
        ["variable", "horizon_h", "condition_family", "condition_label"]
    ).reset_index(drop=True)
    atoms = pd.DataFrame(atom_rows).sort_values(
        ["horizon_h", "condition_label", "nominal"]
    ).reset_index(drop=True)
    aggregates = pd.DataFrame(aggregate_rows).sort_values(["variable", "horizon_h"]).reset_index(drop=True)

    if len(coverage) != 1044 or len(scores) != 348 or len(atoms) != 24 or len(aggregates) != 12:
        raise RuntimeError("Unexpected row count; subgroup design was not reproduced as specified.")
    if not aggregates.all_coverage_differences_within_one_common_target.all():
        raise RuntimeError("Recomputed export coverage does not reproduce Step 2b within one common target.")

    paths = {
        "input_provenance": args.out / "forecast_input_provenance.csv",
        "thresholds": args.out / "forecast_thresholds.csv",
        "coverage": args.out / "forecast_subgroup_coverage.csv",
        "scores": args.out / "forecast_subgroup_scores.csv",
        "pv_atoms": args.out / "forecast_pv_zero_atom_coverage.csv",
        "aggregate": args.out / "forecast_aggregate_recalculation.csv",
    }
    provenance = pd.DataFrame([{
        "selected_quantile_export": str(args.export.relative_to(ROOT)),
        "selected_quantile_export_sha256": sha256(args.export),
        "cleaned_input": str(args.input.relative_to(ROOT)),
        "cleaned_input_sha256": sha256(args.input),
        "original_step2b_scores": str((args.step2b / "scores.csv").relative_to(ROOT)),
        "original_step2b_scores_sha256": sha256(args.step2b / "scores.csv"),
        "original_step2b_coverage": str((args.step2b / "coverage_width.csv").relative_to(ROOT)),
        "original_step2b_coverage_sha256": sha256(args.step2b / "coverage_width.csv"),
        "analysis_mode": "no_fit_post_processing_of_frozen_step2c_export",
        "selected_horizons": "1,6,12,24",
        "common_targets_per_variable_horizon": 8592,
        "high_outcome_threshold_source": "first_168_source_hours_only",
    }])
    provenance.to_csv(paths["input_provenance"], index=False)
    thresholds.to_csv(paths["thresholds"], index=False, float_format="%.12g")
    coverage.to_csv(paths["coverage"], index=False, float_format="%.12g")
    scores.to_csv(paths["scores"], index=False, float_format="%.12g")
    atoms.to_csv(paths["pv_atoms"], index=False, float_format="%.12g")
    aggregates.to_csv(paths["aggregate"], index=False, float_format="%.12g")
    return paths


def main() -> None:
    paths = run(parse_args())
    print("No-fit selected-horizon forecast diagnostics written:")
    for label, path in paths.items():
        print(f"  {label}: {path}")


if __name__ == "__main__":
    main()
