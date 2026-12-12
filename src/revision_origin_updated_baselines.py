#!/usr/bin/env python3
"""Compare target-hour references with origin-updated no-fit baselines.

Inputs are the committed, hash-verified STEP 2b forecast arrays and cleaned
2023 series. No forecasts are refit and no historical artifacts are replaced.
Outputs are a new full-horizon comparison CSV, audit note, and provenance
manifest under results/revision/.
"""
from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "revision"
FORECAST_DIR = RES / "full_horizon_forecasts"
INPUT = ROOT / "data" / "cleaned_2023_hourly.csv"
SOURCE_MANIFEST = RES / "full_horizon_forecast_manifest.json"
REFERENCE_TABLE = RES / "forecast_family_comparison.csv"
OUTPUT_CSV = RES / "forecast_family_comparison_origin_updated.csv"
OUTPUT_REPORT = RES / "origin_updated_baseline_audit.md"
OUTPUT_MANIFEST = RES / "origin_updated_baseline_manifest.json"
BOOTSTRAP_OUTPUT = RES / "origin_updated_baseline_crps_bootstrap.csv"
BLOCK_DAYS = (7, 14)
BOOTSTRAP_REPLICATES = 5_000
BOOTSTRAP_SEED = 2_026_1026
VARIABLE_COLUMNS = {
    "pv": "pv_kw",
    "load": "load_kw",
    "price": "price_eur_per_kwh",
}
UNITS = {"pv": "kW_working_scale", "load": "kW_working_scale", "price": "EUR/kWh"}
HORIZONS = tuple(range(1, 25))
SELECTED_HORIZONS = (1, 6, 12, 24)
EVAL_START = 168
N_TARGETS = 8_592
N_DAYS = N_TARGETS // 24
EMPIRICAL_WINDOW_HOURS = 90 * 24
Q = np.round(np.arange(0.05, 1.0, 0.05), 2)
EXPECTED_INPUT_SHA256 = "7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878"
FAMILY_ORDER = (
    "target_hour_persistence",
    "target_hour_7day_mean",
    "hour_season_empirical",
    "origin_persistence",
    "origin_90d_empirical",
    "boosted_quantile",
    "adaptive_cqr",
)
DIRAC_FAMILIES = {
    "target_hour_persistence",
    "target_hour_7day_mean",
    "origin_persistence",
}
OLD_TO_NEW = {
    "persistence": "target_hour_persistence",
    "seven_day_mean": "target_hour_7day_mean",
    "hour_season_empirical": "hour_season_empirical",
    "boosted_quantile": "boosted_quantile",
    "adaptive_cqr": "adaptive_cqr",
}

sys.path.insert(0, str(ROOT / "src"))
import step2b_core as core  # noqa: E402

import revision_full_horizon_uncertainty as uncertainty  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def point_quantiles(point: np.ndarray) -> np.ndarray:
    """Represent a deterministic point forecast as the declared Dirac law."""
    point = np.asarray(point, dtype=float)
    return np.repeat(point[:, None], len(Q), axis=1)


def origin_empirical_quantiles(
    y: np.ndarray,
    origins: np.ndarray,
    window_hours: int = EMPIRICAL_WINDOW_HOURS,
) -> tuple[np.ndarray, np.ndarray]:
    """Quantiles of up to ``window_hours`` observations ending at each origin.

    The origin observation is included. At early origins the window expands
    from the beginning of the committed series; no forecast target is included.
    """
    y = np.asarray(y, dtype=float)
    origins = np.asarray(origins, dtype=int)
    if y.ndim != 1 or origins.ndim != 1 or not len(origins):
        raise ValueError("y and origins must be non-empty one-dimensional arrays")
    if window_hours < 1 or np.any(origins < 0) or np.any(origins >= len(y)):
        raise ValueError("window must be positive and every origin must index y")
    forecasts = np.empty((len(origins), len(Q)), dtype=float)
    counts = np.empty(len(origins), dtype=np.int32)
    for i, origin in enumerate(origins):
        start = max(0, int(origin) - window_hours + 1)
        history = y[start : int(origin) + 1]
        if not len(history) or start + len(history) - 1 != origin:
            raise AssertionError("origin empirical window does not end at the origin")
        forecasts[i] = np.quantile(history, Q, method="linear")
        counts[i] = len(history)
    return forecasts, counts


def score_forecast(actual: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    """Score one forecast family with the committed STEP 2b definitions."""
    actual = np.asarray(actual, dtype=float)
    prediction = np.asarray(prediction, dtype=float)
    if prediction.shape != (len(actual), len(Q)):
        raise ValueError("prediction must have shape (n_targets, 19)")
    if not np.isfinite(prediction).all() or not np.isfinite(actual).all():
        raise ValueError("forecast and actual values must be finite")
    if np.any(np.diff(prediction, axis=1) < -1e-10):
        raise ValueError("forecast quantiles must be nondecreasing")
    lo, hi = core.central_interval(prediction, 0.90)
    return {
        "crps": float(core.crps(actual, prediction).mean()),
        "mae_q50": float(np.abs(actual - prediction[:, 9]).mean()),
        "pinball_mean": float(core.pinball(actual, prediction).mean()),
        "coverage90": float(((actual >= lo) & (actual <= hi)).mean()),
        "width90": float((hi - lo).mean()),
    }


def _check_source_artifacts(source_manifest: dict) -> dict[str, str]:
    actual_hashes = {}
    if sha256(INPUT) != EXPECTED_INPUT_SHA256:
        raise RuntimeError("cleaned input hash differs from the committed full-horizon manifest")
    for variable in VARIABLE_COLUMNS:
        item = source_manifest["forecast_arrays"][variable]
        path = ROOT / item["path"]
        actual = sha256(path)
        if actual != item["sha256"]:
            raise RuntimeError(f"{variable} forecast array hash differs from its manifest")
        actual_hashes[variable] = actual
    return actual_hashes


def _assert_matches_reference(rows: list[dict]) -> dict[str, float]:
    """Ensure all five existing families reproduce the published selected rows."""
    saved = pd.read_csv(REFERENCE_TABLE)
    frame = pd.DataFrame(rows)
    deltas = []
    for _, old in saved[saved.horizon_h.isin(SELECTED_HORIZONS)].iterrows():
        family = OLD_TO_NEW[old.model]
        new = frame[(frame.variable == old.variable)
                    & (frame.horizon_h == old.horizon_h)
                    & (frame.model == family)]
        if len(new) != 1:
            raise AssertionError(f"missing comparison row for {old.variable}/{old.model}/{old.horizon_h}")
        new = new.iloc[0]
        for metric in ("crps", "mae_q50", "pinball_mean", "coverage90", "width90"):
            delta = abs(float(new[metric]) - float(old[metric]))
            deltas.append(delta)
            if delta > 2e-6:
                raise AssertionError(
                    f"existing {metric} mismatch for {old.variable}/{old.model}/h={old.horizon_h}: {delta}"
                )
    return {"max_abs_metric_difference": max(deltas), "comparisons_checked": len(deltas)}


def run() -> dict:
    source_manifest = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
    forecast_hashes = _check_source_artifacts(source_manifest)
    data = pd.read_csv(INPUT, parse_dates=["date"], float_precision="round_trip")
    if len(data) != 8_760:
        raise AssertionError(f"expected 8760 input rows, got {len(data)}")
    targets = np.arange(EVAL_START, len(data), dtype=int)
    if len(targets) != N_TARGETS:
        raise AssertionError("unexpected common target panel size")
    if source_manifest["input"]["target_indices"] != [168, 8759]:
        raise AssertionError("unexpected source-manifest target range")

    rows: list[dict] = []
    daily_scores_by_variable: dict[str, dict[str, np.ndarray]] = {}
    window_count_min = None
    window_count_max = None
    h24_persistence_equal = True
    for variable, column in VARIABLE_COLUMNS.items():
        y = data[column].to_numpy(dtype=float)
        archive_path = ROOT / source_manifest["forecast_arrays"][variable]["path"]
        with np.load(archive_path) as archive:
            raw = archive["raw"].copy()
            adaptive = archive["adaptive_cqr"].copy()
            hour_season = archive["empirical"].copy()
        expected_shape = (N_TARGETS, 24, len(Q))
        if raw.shape != expected_shape or adaptive.shape != expected_shape:
            raise AssertionError(f"unexpected model forecast shape for {variable}")
        if hour_season.shape != (N_TARGETS, len(Q)):
            raise AssertionError(f"unexpected empirical forecast shape for {variable}")
        if not np.isfinite(raw).all() or not np.isfinite(adaptive).all() or not np.isfinite(hour_season).all():
            raise AssertionError(f"non-finite frozen forecasts for {variable}")

        target_hour_persistence = y[targets - 24]
        target_hour_7day_mean = np.column_stack(
            [y[targets - 24 * day] for day in range(1, 8)]
        ).mean(axis=1)
        min_origin = int(targets[0] - max(HORIZONS))
        max_origin = int(targets[-1] - min(HORIZONS))
        origin_grid = np.arange(min_origin, max_origin + 1, dtype=int)
        origin_distributions, origin_counts = origin_empirical_quantiles(y, origin_grid)
        count_min, count_max = int(origin_counts.min()), int(origin_counts.max())
        window_count_min = count_min if window_count_min is None else min(window_count_min, count_min)
        window_count_max = count_max if window_count_max is None else max(window_count_max, count_max)
        origin_grid_start = int(origin_grid[0])
        daily_crps = {
            family: np.empty((N_DAYS, len(HORIZONS)), dtype=float)
            for family in FAMILY_ORDER
        }

        for horizon in HORIZONS:
            origins = targets - horizon
            if np.any(targets - 24 > origins):
                raise AssertionError("target-hour references contain an input later than the origin")
            origin_positions = origins - origin_grid_start
            if np.any(origin_positions < 0) or np.any(origin_positions >= len(origin_grid)):
                raise AssertionError("origin lookup escaped its cached range")
            origin_persistence = y[origins]
            origin_empirical = origin_distributions[origin_positions]
            sample_counts = origin_counts[origin_positions]
            h24_persistence_equal &= bool(
                horizon != 24 or np.array_equal(origin_persistence, target_hour_persistence)
            )

            forecasts = {
                "target_hour_persistence": point_quantiles(target_hour_persistence),
                "target_hour_7day_mean": point_quantiles(target_hour_7day_mean),
                "hour_season_empirical": hour_season,
                "origin_persistence": point_quantiles(origin_persistence),
                "origin_90d_empirical": origin_empirical,
                "boosted_quantile": raw[:, horizon - 1, :],
                "adaptive_cqr": adaptive[:, horizon - 1, :],
            }
            metrics = {
                family: score_forecast(y[targets], forecasts[family])
                for family in FAMILY_ORDER
            }
            for family in FAMILY_ORDER:
                target_crps = core.crps(y[targets], forecasts[family])
                daily_crps[family][:, horizon - 1] = target_crps.reshape(N_DAYS, 24).mean(axis=1)
            target_ref = metrics["target_hour_persistence"]["crps"]
            origin_ref = metrics["origin_persistence"]["crps"]
            for family in FAMILY_ORDER:
                score = metrics[family]
                rows.append({
                    "variable": variable,
                    "unit": UNITS[variable],
                    "horizon_h": horizon,
                    "model": family,
                    "n": N_TARGETS,
                    **score,
                    "coverage90_error_pp": 100.0 * (score["coverage90"] - 0.90),
                    "crps_skill_vs_target_hour_persistence_pct": 100.0 * (1.0 - score["crps"] / target_ref),
                    "crps_skill_vs_origin_persistence_pct": 100.0 * (1.0 - score["crps"] / origin_ref),
                    "is_dirac_point_forecast": family in DIRAC_FAMILIES,
                    "origin_empirical_window_hours_min": int(sample_counts.min()) if family == "origin_90d_empirical" else "",
                    "origin_empirical_window_hours_max": int(sample_counts.max()) if family == "origin_90d_empirical" else "",
                })
        daily_scores_by_variable[variable] = daily_crps

    if not h24_persistence_equal:
        raise AssertionError("at h=24, origin persistence must equal previous-day same-hour persistence")
    comparison = pd.DataFrame(rows)
    if len(comparison) != 3 * 24 * len(FAMILY_ORDER):
        raise AssertionError("unexpected number of forecast-family rows")
    old_families = comparison[comparison.model.isin(OLD_TO_NEW.values())]
    invariant = old_families[old_families.model.isin((
        "target_hour_persistence", "target_hour_7day_mean", "hour_season_empirical"
    ))]
    spread = invariant.groupby(["variable", "model"]).crps.agg(lambda x: float(x.max() - x.min()))
    if np.any(spread.to_numpy() > 1e-12):
        raise AssertionError("target-hour reference scores should be horizon-invariant on common targets")

    reference_check = _assert_matches_reference(rows)
    bootstrap_metadata = []
    bootstrap_daily_parts = []
    for variable in VARIABLE_COLUMNS:
        daily = daily_scores_by_variable[variable]
        origin_reference = daily["origin_persistence"]
        for family in FAMILY_ORDER:
            if family == "origin_persistence":
                continue
            difference = daily[family] - origin_reference
            bootstrap_daily_parts.append(difference)
            for index, horizon in enumerate(HORIZONS):
                bootstrap_metadata.append({
                    "variable": variable,
                    "model": family,
                    "baseline": "origin_persistence",
                    "contrast": f"{family}_minus_origin_persistence",
                    "horizon_h": horizon,
                    "point_estimate_crps_difference": float(difference[:, index].mean()),
                    "interpretation": "negative favors model; positive favors origin persistence",
                })
    bootstrap_daily = np.concatenate(bootstrap_daily_parts, axis=1)
    if bootstrap_daily.shape != (N_DAYS, 3 * (len(FAMILY_ORDER) - 1) * len(HORIZONS)):
        raise AssertionError("unexpected origin-baseline bootstrap endpoint shape")
    bootstrap_frames = []
    for block_days in BLOCK_DAYS:
        seed = BOOTSTRAP_SEED + block_days
        counts, _ = core.moving_block_counts(N_DAYS, block_days, BOOTSTRAP_REPLICATES, seed)
        bootstrap_frames.append(uncertainty.bootstrap_family(
            bootstrap_metadata,
            bootstrap_daily,
            counts,
            block_days=block_days,
            seed=seed,
            family_name="origin_updated_crps_432_endpoint_family",
        ))
    bootstrap = pd.concat(bootstrap_frames, ignore_index=True)
    expected_family_size = 3 * (len(FAMILY_ORDER) - 1) * len(HORIZONS)
    if len(bootstrap) != expected_family_size * len(BLOCK_DAYS):
        raise AssertionError("unexpected number of bootstrap interval rows")
    if set(bootstrap.family_size.astype(int)) != {expected_family_size}:
        raise AssertionError("bootstrap multiplicity family has an unexpected endpoint count")
    if set(bootstrap.block_days.astype(int)) != set(BLOCK_DAYS):
        raise AssertionError("bootstrap output has unexpected block lengths")
    if set(bootstrap.replicates.astype(int)) != {BOOTSTRAP_REPLICATES}:
        raise AssertionError("bootstrap output has an unexpected replicate count")
    bootstrap.to_csv(BOOTSTRAP_OUTPUT, index=False, float_format="%.10f")
    comparison.to_csv(OUTPUT_CSV, index=False, float_format="%.10g")
    source_code_hash = sha256(Path(__file__))
    output_hash = sha256(OUTPUT_CSV)
    bootstrap_hash = sha256(BOOTSTRAP_OUTPUT)
    selected = comparison[comparison.horizon_h.isin(SELECTED_HORIZONS)]
    report_lines = [
        "# Origin-updated baseline comparison",
        "",
        "This no-refit analysis compares the three original target-hour references with two forecasts that explicitly update through the forecast origin. The evaluation retains the common 8,592 target hours at every horizon h=1,…,24.",
        "",
        "## Forecast definitions",
        "",
        "- **Target-hour persistence:** the previous-day observation, y[t−24].",
        "- **Target-hour seven-day mean:** the mean of y[t−24], …, y[t−168].",
        "- **Hour-by-season empirical:** the frozen STEP 2b empirical quantiles, using up to 90 days of same-hour, same-season values and the declared same-hour fallback.",
        "- **Origin persistence:** the latest observation available at issuance, y[o]=y[t−h]. It equals target-hour persistence at h=24, and differs for shorter horizons.",
        "- **Origin 90-day empirical:** empirical q=.05,…,.95 quantiles of all hourly observations in [max(0,o−2159), o], inclusive. This is an unconditional rolling empirical reference, not an hour- or season-conditioned model; its window expands during startup.",
        "- **Boosted quantile** and **adaptive CQR:** the committed frozen per-target STEP 2b arrays; no model was retrained.",
        "",
        "The first three target-hour references are causal for every h≤24 because their data end no later than t−24≤o. Their forecasts are horizon-invariant on a common target because they use the same target-hour history. The two new references instead use information through the issuance origin. All point forecasts are scored as Dirac distributions (CRPS=MAE, zero width); interval coverage for them is only an exact-hit diagnostic, not a calibration claim.",
        "",
        "## Provenance and checks",
        "",
        f"- Cleaned input SHA-256: `{EXPECTED_INPUT_SHA256}`.",
        f"- Frozen full-horizon forecast hashes: PV `{forecast_hashes['pv']}`, load `{forecast_hashes['load']}`, price `{forecast_hashes['price']}`; all match `full_horizon_forecast_manifest.json`.",
        f"- Every row has n={N_TARGETS}; horizons 1–24 use targets 168–8759. Origin range is {min_origin}–{max_origin}; the rolling empirical window contains {window_count_min}–{window_count_max} observed hours and always ends at the origin.",
        f"- Recalculation check: {reference_check['comparisons_checked']} published metrics for the five original families at h={','.join(map(str, SELECTED_HORIZONS))} agree within 2×10⁻⁶; maximum absolute difference {reference_check['max_abs_metric_difference']:.3g}.",
        "- At h=24, origin persistence is exactly the previous-day same-hour value; the implementation asserts equality. The three target-hour reference CRPS values are constant across h on the common target panel.",
        "",
        "## Interpretation boundary",
        "",
        "CRPS differences from origin persistence are also reported with paired non-circular moving-block intervals: 5,000 resamples of 358 complete target days at 7- and 14-day block lengths. The same resampled days are used for all endpoints. Pointwise 95% percentile intervals are accompanied by a 95% max-|t| simultaneous family across all 432 variable × contrast × horizon endpoints, separately for each block length. These are conditional on the realized 2023 panel and frozen forecasts; they exclude training/model-selection uncertainty, do not establish transfer to another site or year, and remain sensitive to the chosen block length and seasonal nonstationarity.",
        "",
        "The complete 504-row table, including CRPS, q50 MAE, mean pinball, inclusive 90% coverage, interval width, and skill against both persistence references, is `forecast_family_comparison_origin_updated.csv`.",
        "",
    ]
    selected_bootstrap = bootstrap[
        bootstrap.model.isin(("boosted_quantile", "adaptive_cqr"))
        & (bootstrap.horizon_h == 1)
    ]
    report_lines += [
        "Selected h=1 CRPS differences (model − origin persistence; negative favors the named model):",
        "",
        "| Variable | Model | Block days | Point difference | Simultaneous 95% CI |",
        "|---|---|---:|---:|---:|",
    ]
    for _, result in selected_bootstrap.sort_values(["variable", "model", "block_days"]).iterrows():
        report_lines.append(
            f"| {result.variable} | {result.model} | {int(result.block_days)} | "
            f"{result.point_estimate_crps_difference:.6f} | "
            f"[{result.max_t_simultaneous_95_lower:.6f}, {result.max_t_simultaneous_95_upper:.6f}] |"
        )
    report_lines += [
        "",
        "`origin_updated_baseline_crps_bootstrap.csv` contains all six non-origin families, three variables, 24 horizons, and both block lengths. Max-|t| correction spans the full 432-endpoint family for each block length; it does not adjust across every analysis in the paper.",
        "",
    ]
    OUTPUT_REPORT.write_text("\n".join(report_lines), encoding="utf-8")
    manifest = {
        "analysis": "origin-updated baseline comparison; no model fitting",
        "input_path": str(INPUT.relative_to(ROOT)),
        "input_sha256": EXPECTED_INPUT_SHA256,
        "forecast_manifest_path": str(SOURCE_MANIFEST.relative_to(ROOT)),
        "forecast_sha256": forecast_hashes,
        "source_code_path": str(Path(__file__).relative_to(ROOT)),
        "source_code_sha256": source_code_hash,
        "outputs": {
            str(OUTPUT_CSV.relative_to(ROOT)): {"sha256": output_hash, "rows": int(len(comparison))},
            str(BOOTSTRAP_OUTPUT.relative_to(ROOT)): {"sha256": bootstrap_hash, "rows": int(len(bootstrap))},
            str(OUTPUT_REPORT.relative_to(ROOT)): {"sha256": sha256(OUTPUT_REPORT)},
        },
        "target_indices_inclusive": [168, 8759],
        "targets_per_horizon": N_TARGETS,
        "horizons": list(HORIZONS),
        "quantiles": Q.tolist(),
        "origin_empirical_window_hours": EMPIRICAL_WINDOW_HOURS,
        "origin_empirical_window_rule": "max(0, origin-2159) through origin inclusive",
        "origin_empirical_window_observed_hours_min_max": [window_count_min, window_count_max],
        "selected_horizon_reference_check": reference_check,
        "h24_origin_persistence_equals_target_hour_persistence": h24_persistence_equal,
        "target_hour_reference_max_crps_horizon_spread": float(spread.max()),
        "bootstrap": {
            "block_days": list(BLOCK_DAYS),
            "replicates_per_block": BOOTSTRAP_REPLICATES,
            "seed_by_block_days": {str(block): BOOTSTRAP_SEED + block for block in BLOCK_DAYS},
            "complete_target_days": N_DAYS,
            "endpoint_count_per_block": expected_family_size,
            "rows_per_block": expected_family_size,
            "contrast_models": [family for family in FAMILY_ORDER if family != "origin_persistence"],
            "resampling": "paired non-circular moving blocks over complete target-day means; shared draws across endpoints",
            "intervals": "95% percentile and 95% max-|t| simultaneous per block length, studentized by endpoint bootstrap standard error",
            "contrast_baseline": "origin_persistence",
            "limits": ["conditional on frozen forecasts and realized 2023 path", "no training or model-selection uncertainty", "no inference to other years or sites", "block-length and seasonal nonstationarity remain relevant"],
        },
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }
    OUTPUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    summary = {
        "rows": len(comparison),
        "variables": list(VARIABLE_COLUMNS),
        "horizons_evaluated": list(HORIZONS),
        "displayed_horizons": [1, 24],
        "hashes_match": True,
        "reference_check": reference_check,
        "origin_window_hours": [window_count_min, window_count_max],
        "bootstrap_rows": len(bootstrap),
        "bootstrap_sha256": bootstrap_hash,
        "output_csv": str(OUTPUT_CSV),
        "output_report": str(OUTPUT_REPORT),
        "output_manifest": str(OUTPUT_MANIFEST),
    }
    return summary


def main() -> int:
    print(json.dumps(run(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
