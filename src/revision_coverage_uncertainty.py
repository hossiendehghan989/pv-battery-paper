"""Within-2023 block-bootstrap intervals for frozen adaptive-CQR coverage.

This script does not fit models, fetch data, or alter existing STEP 2b/2c
artifacts. It uses the committed selected-horizon STEP 2c prediction export and
the project's existing non-circular moving-block resampler.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from step2b_core import NOMINAL, Q, central_interval, moving_block_counts  # noqa: E402

FORECAST_REL = Path("results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz")
CLEANED_REL = Path("data/cleaned_2023_hourly.csv")
OUT_REL = Path("results/revision/coverage_deviation_block_bootstrap.csv")
REPORT_REL = Path("results/revision/coverage_uncertainty_assessment.md")
HORIZONS = (1, 6, 12, 24)
VARIABLES = ("pv", "load", "price")
BLOCK_LENGTHS = (7, 14)
REPLICATES = 1000
BASE_SEED = 20261026
EVAL_START = 168
N_EVAL = 8592
N_DAYS = N_EVAL // 24
ACTUAL_COLUMN = {"pv": "pv_kw", "load": "load_kw", "price": "price_eur_per_kwh"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifact_provenance() -> tuple[str, str]:
    forecast_path = ROOT / FORECAST_REL
    cleaned_path = ROOT / CLEANED_REL
    forecast_hash = sha256(forecast_path)
    cleaned_hash = sha256(cleaned_path)

    manifest = pd.read_csv(ROOT / "results/step2c/artifact_manifest.csv")
    matches = manifest[manifest["relative_path"] == FORECAST_REL.as_posix()]
    assert len(matches) == 1
    assert int(matches.iloc[0]["bytes"]) == forecast_path.stat().st_size
    assert matches.iloc[0]["sha256"] == forecast_hash

    reproduction = json.loads((ROOT / "results/step2c/reproduction_hashes.json").read_text())
    assert reproduction["forecast_export_sha256"] == forecast_hash

    provenance = pd.read_csv(ROOT / "results/revision/forecast_input_provenance.csv")
    matches = provenance[provenance["selected_quantile_export"] == FORECAST_REL.as_posix()]
    assert len(matches) == 1
    row = matches.iloc[0]
    assert row["selected_quantile_export_sha256"] == forecast_hash
    assert row["cleaned_input"] == CLEANED_REL.as_posix()
    assert row["cleaned_input_sha256"] == cleaned_hash
    return forecast_hash, cleaned_hash


def daily_coverage_rates(covered: np.ndarray, timestamps: pd.Series | pd.DatetimeIndex) -> np.ndarray:
    """Average hourly inclusive-coverage indicators within complete calendar days."""
    values = np.asarray(covered, dtype=float)
    times = pd.DatetimeIndex(pd.to_datetime(timestamps))
    assert values.ndim == 1 and len(values) == len(times)
    assert len(values) % 24 == 0
    assert np.all(np.diff(times.asi8) == pd.Timedelta(hours=1).value)
    day_ids, counts = np.unique(times.normalize().asi8, return_counts=True)
    assert len(day_ids) == len(values) // 24 and np.all(counts == 24)
    assert times[0].hour == 0 and times[-1].hour == 23
    return values.reshape(-1, 24).mean(axis=1)


def inclusive_coverage(actual: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """Return inclusive hourly coverage indicators for aligned arrays."""
    y, lo, hi = (np.asarray(x, dtype=float) for x in (actual, lower, upper))
    assert y.shape == lo.shape == hi.shape
    assert np.isfinite(y).all() and np.isfinite(lo).all() and np.isfinite(hi).all()
    assert np.all(lo <= hi)
    return ((y >= lo) & (y <= hi)).astype(float)


def coverage_deviation_interval(
    daily_rates: np.ndarray, nominal: float, counts: np.ndarray
) -> tuple[float, float, float]:
    """Return observed deviation and percentile interval in percentage points."""
    daily = np.asarray(daily_rates, dtype=float)
    assert daily.ndim == 1 and len(daily) == counts.shape[1]
    assert np.isfinite(daily).all() and np.all((0 <= daily) & (daily <= 1))
    observed_error = 100.0 * (float(daily.mean()) - nominal)
    bootstrap_rates = counts @ daily / len(daily)
    bootstrap_errors = 100.0 * (bootstrap_rates - nominal)
    low, high = np.quantile(bootstrap_errors, [0.025, 0.975])
    return observed_error, float(low), float(high)


def _read_frozen_panel() -> tuple[pd.DataFrame, dict[tuple[str, int], pd.DataFrame]]:
    panel = pd.read_csv(ROOT / FORECAST_REL, compression="gzip")
    q_columns = [f"q{int(round(float(q) * 100)):02d}" for q in Q]
    required = {
        "target_timestamp", "target_index", "origin_timestamp", "origin_index",
        "variable", "model", "horizon_h", "actual", *q_columns,
    }
    assert required.issubset(panel.columns)
    assert len(panel) == len(VARIABLES) * len(HORIZONS) * N_EVAL
    assert set(panel["variable"]) == set(VARIABLES)
    assert set(panel["horizon_h"].astype(int)) == set(HORIZONS)
    assert set(panel["model"]) == {"adaptive_cqr"}

    cleaned = pd.read_csv(ROOT / CLEANED_REL)
    assert len(cleaned) == 8760
    cleaned_dates = pd.to_datetime(cleaned["date"])
    expected_indices = np.arange(EVAL_START, 8760, dtype=int)
    reference = pd.read_csv(ROOT / "results/step2c/primary_calibration_verdicts_step2c.csv")
    groups: dict[tuple[str, int], pd.DataFrame] = {}

    for (variable, horizon), group in panel.groupby(["variable", "horizon_h"], sort=True):
        horizon = int(horizon)
        group = group.sort_values("target_index").reset_index(drop=True)
        target_indices = group["target_index"].to_numpy(dtype=int)
        assert np.array_equal(target_indices, expected_indices)
        assert np.array_equal(group["origin_index"].to_numpy(dtype=int), target_indices - horizon)
        target_times = pd.to_datetime(group["target_timestamp"])
        origin_times = pd.to_datetime(group["origin_timestamp"])
        assert np.array_equal(target_times.to_numpy(), cleaned_dates.iloc[target_indices].to_numpy())
        assert np.array_equal(
            origin_times.to_numpy(), cleaned_dates.iloc[target_indices - horizon].to_numpy()
        )
        raw_actual = cleaned[ACTUAL_COLUMN[variable]].to_numpy(dtype=float)[target_indices]
        actual = group["actual"].to_numpy(dtype=float)
        np.testing.assert_allclose(actual, raw_actual, rtol=0.0, atol=1e-7)
        pred = group[q_columns].to_numpy(dtype=float)
        assert np.isfinite(pred).all()
        assert np.all(np.diff(pred, axis=1) >= -1e-7)
        if variable in ("pv", "load"):
            assert np.all(pred >= -1e-7)

        for nominal in NOMINAL:
            lower, upper = central_interval(pred, float(nominal))
            covered = inclusive_coverage(actual, lower, upper)
            observed = float(covered.mean())
            expected_row = reference[
                (reference["variable"] == variable)
                & (reference["model"] == "adaptive_cqr")
                & (reference["horizon_h"] == horizon)
            ]
            assert len(expected_row) == 1
            field = f"coverage{int(round(float(nominal) * 100))}"
            np.testing.assert_allclose(
                observed, float(expected_row.iloc[0][field]), rtol=0.0, atol=2e-7
            )
        groups[(variable, horizon)] = group
    return panel, groups


def summarize_existing_all_horizon_bootstrap() -> tuple[pd.DataFrame, list[str]]:
    path = ROOT / "results/step2b/bootstrap_comparisons.csv"
    boot = pd.read_csv(path)
    metrics = sorted(boot["metric"].unique().tolist())
    assert len(boot) == 32256
    assert set(boot["horizon_h"].astype(int)) == set(range(1, 25))
    assert set(boot["block_days"].astype(int)) == set(BLOCK_LENGTHS)
    assert set(boot["replicates"].astype(int)) == {REPLICATES}
    assert set(boot["n_days"].astype(int)) == {358}
    models = {"adaptive_cqr", "boosted_quantile", "hour_season_empirical", "persistence", "seven_day_mean"}
    baselines = {"persistence", "seven_day_mean"}
    assert set(boot["model"]) == models and set(boot["baseline"]) == baselines
    observed_pairs = set(zip(boot["model"], boot["baseline"]))
    expected_pairs = {(model, baseline) for model in models for baseline in baselines if model != baseline}
    assert observed_pairs == expected_pairs
    assert {"crps", "coverage50", "coverage80", "coverage90"}.issubset(metrics)

    summaries = []
    for baseline in ("persistence", "seven_day_mean"):
        for block_days in BLOCK_LENGTHS:
            rows = boot[
                (boot["model"] == "adaptive_cqr")
                & (boot["baseline"] == baseline)
                & (boot["metric"] == "crps")
                & (boot["block_days"] == block_days)
            ]
            assert len(rows) == 3 * 24
            lower = rows["ci95_lower"].to_numpy(dtype=float)
            upper = rows["ci95_upper"].to_numpy(dtype=float)
            summaries.append(
                {
                    "baseline": baseline,
                    "block_days": block_days,
                    "n_variable_horizon_intervals": len(rows),
                    "ci_entirely_below_zero": int(np.sum(upper < 0)),
                    "ci_includes_zero": int(np.sum((lower <= 0) & (upper >= 0))),
                    "ci_entirely_above_zero": int(np.sum(lower > 0)),
                }
            )
    return pd.DataFrame(summaries), metrics


def _build_report(
    output: pd.DataFrame,
    existing_crps: pd.DataFrame,
    metrics: list[str],
    forecast_hash: str,
    cleaned_hash: str,
) -> str:
    lines = [
        "# Coverage and score uncertainty: what the frozen artifacts support",
        "",
        "## Existing STEP 2b intervals",
        "",
        f"`results/step2b/bootstrap_comparisons.csv` contains 32,256 pointwise 95% percentile intervals. It covers all 24 horizons and three variables. For each point baseline (persistence and seven-day mean), the four other model entries are compared with it; self-comparisons are omitted. The {len(metrics)} metrics are CRPS, q50 MAE, mean pinball, 19 quantile-specific pinball losses, 50/80/90% coverage differences, and 50/80/90% width differences. Each interval uses 1,000 paired non-circular moving-block resamples of 358 complete evaluation days, with 7- or 14-day blocks. “Paired” means model and baseline are evaluated on the same resampled days.",
        "",
        "These are model-minus-point-baseline intervals, not intervals for coverage minus its nominal level and not direct adaptive-CQR-versus-boosted-quantile CRPS intervals. For adaptive CQR versus the two point baselines, the existing pointwise CRPS interval counts are:",
        "",
        "| Baseline | Block days | Entirely below zero | Includes zero | Entirely above zero |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in existing_crps.itertuples(index=False):
        lines.append(
            f"| {row.baseline.replace('_', ' ')} | {row.block_days} | "
            f"{row.ci_entirely_below_zero}/72 | {row.ci_includes_zero}/72 | "
            f"{row.ci_entirely_above_zero}/72 |"
        )
    lines += [
        "",
        "These counts summarize 72 separate variable-by-horizon intervals per row; they are not multiplicity-adjusted evidence or a joint test. Coverage differences against zero-width point forecasts describe relative empirical coverage only and do not assess nominal calibration.",
        "",
        "## Added coverage-deviation intervals from frozen predictions",
        "",
        f"The added calculation uses the committed STEP 2c adaptive-CQR quantile archive (SHA-256 `{forecast_hash}`) and unchanged cleaned input (SHA-256 `{cleaned_hash}`). The archive has 8,592 target-level forecasts per variable for h=1, 6, 12, and 24 only. Target/origin alignment and actual values were checked against the cleaned input, quantile monotonicity was checked, and selected-horizon empirical coverage was matched to the committed calibration artifact. This verifies the frozen archive against the working-scale columns, not the underlying PV/load source-unit or measurement semantics, which remain unresolved. No forecast was refit or post-processed.",
        "",
        f"For each variable, selected horizon, and nominal central level (50%, 80%, 90%), inclusive hourly coverage indicators were averaged within each of the 358 complete target days. The project's existing non-circular moving-block-count routine was then applied to those daily rates (1,000 replicates; block lengths 7 and 14 days; seed 20261026 + block length). The reported intervals are pointwise 95% percentile ranges for coverage deviation from nominal, in percentage points. Full 50/80/90% results are in `results/revision/coverage_deviation_block_bootstrap.csv` ({len(output)} rows).",
        "",
        "### 90% coverage deviation at selected horizons",
        "",
        "| Variable | h | Observed deviation (pp) | 7-day pointwise 95% interval (pp) | 14-day pointwise 95% interval (pp) |",
        "|---|---:|---:|---:|---:|",
    ]
    subset = output[output["nominal_coverage"] == 0.90].sort_values(["variable", "horizon_h"])
    for (variable, horizon), interval_rows in subset.groupby(["variable", "horizon_h"], sort=True):
        by_block = {int(row.block_days): row for row in interval_rows.itertuples(index=False)}
        estimate = float(interval_rows["coverage_error_pp"].iloc[0])
        row7, row14 = by_block[7], by_block[14]
        lines.append(
            f"| {variable} | {horizon} | {estimate:+.2f} | "
            f"[{row7.ci95_lower_error_pp:+.2f}, {row7.ci95_upper_error_pp:+.2f}] | "
            f"[{row14.ci95_lower_error_pp:+.2f}, {row14.ci95_upper_error_pp:+.2f}] |"
        )
    lines += [
        "",
        "## Scope and full-horizon supplement",
        "",
        "These selected-horizon intervals describe within-panel temporal-block resampling variability conditional on the frozen 2023 forecasts and the realized adaptive-CQR path. They do not include training, model-selection, or forecast-generation uncertainty; do not support inference to another year or site; and are pointwise, not simultaneous. Horizons share targets, coverage levels are nested, and variables are correlated. Seven- versus fourteen-day blocks are a dependence-sensitivity check, not proof that one block length is correct; seasonal nonstationarity may also affect interpretation.",
        "",
        "The former limitation that full-horizon intervals were unavailable is superseded by the hash-verified reconstruction in `results/revision/full_horizon_uncertainty_assessment.md`. All three STEP 2b per-target forecast archives now match their frozen completion hashes; the companion analysis reports all-24-horizon coverage-deviation and direct paired adaptive-CQR-versus-boosted-quantile CRPS intervals. Historical V3 forecasts were not substituted. The full-horizon code, archive hashes, endpoint results, and remaining inferential limits are documented in `src/revision_full_horizon_uncertainty.py` and its output manifest.",
        "",
        "Reproduce the selected-horizon component with `python3 src/revision_coverage_uncertainty.py`; it writes only the selected-horizon CSV and this report. Reproduce the all-horizon arrays and uncertainty analysis with the commands in `results/revision/full_horizon_uncertainty_assessment.md`.",
        "",
    ]
    return "\n".join(lines)


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    forecast_hash, cleaned_hash = verify_artifact_provenance()
    _, groups = _read_frozen_panel()
    rows = []
    counts_by_block = {
        block_days: moving_block_counts(N_DAYS, block_days, REPLICATES, BASE_SEED + block_days)[0]
        for block_days in BLOCK_LENGTHS
    }
    for (variable, horizon), group in sorted(groups.items()):
        actual = group["actual"].to_numpy(dtype=float)
        q_columns = [f"q{int(round(float(q) * 100)):02d}" for q in Q]
        pred = group[q_columns].to_numpy(dtype=float)
        timestamps = pd.to_datetime(group["target_timestamp"])
        for nominal in NOMINAL:
            lower, upper = central_interval(pred, float(nominal))
            covered = inclusive_coverage(actual, lower, upper)
            daily = daily_coverage_rates(covered, timestamps)
            observed_coverage = float(covered.mean())
            for block_days in BLOCK_LENGTHS:
                seed = BASE_SEED + block_days
                error, lo, hi = coverage_deviation_interval(
                    daily, float(nominal), counts_by_block[block_days]
                )
                rows.append(
                    {
                        "variable": variable,
                        "model": "adaptive_cqr",
                        "horizon_h": horizon,
                        "nominal_coverage": float(nominal),
                        "n_hours": N_EVAL,
                        "n_days": N_DAYS,
                        "observed_coverage": observed_coverage,
                        "coverage_error_pp": error,
                        "block_days": block_days,
                        "replicates": REPLICATES,
                        "seed": seed,
                        "ci95_lower_error_pp": lo,
                        "ci95_upper_error_pp": hi,
                        "interval_type": "pointwise percentile; frozen predictions; within-2023 block resampling",
                    }
                )
    output = pd.DataFrame(rows).sort_values(
        ["variable", "horizon_h", "nominal_coverage", "block_days"]
    )
    assert len(output) == len(VARIABLES) * len(HORIZONS) * len(NOMINAL) * len(BLOCK_LENGTHS)
    assert output["n_hours"].eq(N_EVAL).all() and output["n_days"].eq(N_DAYS).all()
    assert output[["ci95_lower_error_pp", "ci95_upper_error_pp"]].notna().all().all()

    existing_crps, metrics = summarize_existing_all_horizon_bootstrap()
    output_path = ROOT / OUT_REL
    report_path = ROOT / REPORT_REL
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False, float_format="%.10f")
    report_path.write_text(
        _build_report(output, existing_crps, metrics, forecast_hash, cleaned_hash),
        encoding="utf-8",
    )
    print(
        f"Wrote {len(output)} selected-horizon coverage-deviation intervals; "
        f"forecast SHA-256={forecast_hash}; existing all-horizon bootstrap metrics={len(metrics)}; "
        f"outputs: {OUT_REL}, {REPORT_REL}"
    )
    return output, existing_crps


if __name__ == "__main__":
    run()
