"""Reproduce and analyze full-horizon STEP 2b uncertainty without changing STEP 2b.

The wrapper explicitly uses pandas' round-trip CSV parser. In the current
sandbox this reproduces the recorded model-input hash and runner signature,
where pandas' default parser does not. Model code, cleaned data, historical
outputs, and logs are not modified.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import step2b_core as core  # noqa: E402
import step2b_run as runner  # noqa: E402

VARIABLES = ("pv", "load", "price")
HORIZONS = tuple(range(1, 25))
SELECTED_HORIZONS = (1, 6, 12, 24)
BLOCK_LENGTHS = (7, 14)
REPLICATES = 5000
BASE_SEED = 20261026
EVAL_START = 168
N_EVAL = 8592
N_DAYS = 358
CLEANED_REL = Path("data/cleaned_2023_hourly.csv")
FORECAST_DIR_REL = Path("results/revision/full_horizon_forecasts")
FORECAST_MANIFEST_REL = Path("results/revision/full_horizon_forecast_manifest.json")
SELECTED_EXPORT_REL = Path("results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz")
COVERAGE_OUT_REL = Path("results/revision/full_horizon_coverage_block_bootstrap.csv")
CRPS_OUT_REL = Path("results/revision/adaptive_vs_boosted_crps_block_bootstrap.csv")
REPORT_REL = Path("results/revision/full_horizon_uncertainty_assessment.md")
ANALYSIS_MANIFEST_REL = Path("results/revision/full_horizon_uncertainty_manifest.json")
ACTUAL_COLUMN = {"pv": "pv", "load": "load", "price": "price"}
EXPECTED_CLEANED_SHA256 = "7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878"
EXPECTED_MODEL_INPUT_HASH = "adc3a632cc5eb19fe7a11cd7c75f548647970878114f208ba8a4a7fa2ca17969"
EXPECTED_SIGNATURE = "e49916047c5b6661662c263a38a75f76d97c24fdba220766635562b02e640b56"
EXPECTED_FORECAST_SHA256 = {
    "pv": "55b6cdb3016a0482d081051646c60a7f7a47bbff732d352f4c3669ce6b381364",
    "load": "cb527359cb90ffdf7e61ce759d30b976c5d5f8d45cf83fd7effa96299dcf3bda",
    "price": "d3d3a50ec967cab6661e4e68f8ce28185db0e5f9d462b1345b458c4441458707",
}
Q = core.Q
NOMINAL = core.NOMINAL
Q_COLUMNS = [f"q{int(round(float(q) * 100)):02d}" for q in Q]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_input_round_trip(path: Path) -> pd.DataFrame:
    """Load modeling columns with explicit round-trip float parsing."""
    data = pd.read_csv(
        path,
        usecols=["date", "pv_kw", "load_kw", "price_eur_per_kwh"],
        float_precision="round_trip",
    )
    data["date"] = pd.to_datetime(data["date"])
    assert data.date.is_monotonic_increasing and data.date.is_unique
    assert (data.date.diff().dropna() == pd.Timedelta(hours=1)).all()
    data = data.rename(
        columns={"pv_kw": "pv", "load_kw": "load", "price_eur_per_kwh": "price"}
    )
    assert np.isfinite(data[list(VARIABLES)].to_numpy()).all()
    return data


def dependency_versions() -> dict[str, str]:
    packages = ("numpy", "pandas", "scipy", "lightgbm", "scikit-learn", "threadpoolctl", "pytest")
    result = {"python": platform.python_version()}
    for package in packages:
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = "not-installed"
    return result


def _validate_npz(path: Path, variable: str) -> None:
    with np.load(path, allow_pickle=False) as archive:
        assert set(archive.files) == {"raw", "adaptive_cqr", "empirical", "versions"}
        raw, adaptive, empirical, versions = (archive[k] for k in ("raw", "adaptive_cqr", "empirical", "versions"))
        assert raw.shape == adaptive.shape == (N_EVAL, 24, len(Q))
        assert empirical.shape == (N_EVAL, len(Q))
        assert versions.shape == (N_EVAL, 24)
        assert np.issubdtype(versions.dtype, np.integer)
        assert np.isfinite(raw).all() and np.isfinite(adaptive).all() and np.isfinite(empirical).all()
        assert np.all(np.diff(raw, axis=-1) >= -1e-6)
        assert np.all(np.diff(adaptive, axis=-1) >= -1e-6)
        if variable in ("pv", "load"):
            assert np.all(raw >= -1e-7) and np.all(adaptive >= -1e-7)


def parser_diagnostics(path: Path) -> dict:
    """Quantify default-vs-round-trip parser differences for provenance only."""
    default = core.load_input(path)
    round_trip = load_input_round_trip(path)
    diagnostics = {}
    for variable in VARIABLES:
        left = default[variable].to_numpy(dtype=float)
        right = round_trip[variable].to_numpy(dtype=float)
        different = left != right
        diagnostics[variable] = {
            "different_values": int(different.sum()),
            "max_absolute_difference": float(np.max(np.abs(left - right))),
        }
    return diagnostics


def validate_scratch_paths(output_dir: Path, runtime_dir: Path) -> tuple[Path, Path]:
    """Require separate scratch paths that cannot overlap repository artifacts."""
    output = Path(output_dir).expanduser().resolve()
    runtime = Path(runtime_dir).expanduser().resolve()
    if output == runtime or output in runtime.parents or runtime in output.parents:
        raise ValueError("Output and runtime paths must be distinct and non-overlapping.")
    repository = ROOT.resolve()
    for path in (output, runtime):
        if path == repository or repository in path.parents or path in repository.parents:
            raise ValueError("Output and runtime paths must be outside and disjoint from the repository.")
    return output, runtime


def reproduce_and_capture(output_dir: Path, runtime_dir: Path) -> dict:
    """Run STEP 2b serially with explicit parsing, verify hashes, and preserve arrays."""
    output_dir, runtime_dir = validate_scratch_paths(output_dir, runtime_dir)

    cleaned_path = ROOT / CLEANED_REL
    cleaned_hash = sha256(cleaned_path)
    assert cleaned_hash == EXPECTED_CLEANED_SHA256
    data = load_input_round_trip(cleaned_path)
    original_manifest = read_json(ROOT / "results/step2b/manifest.json")
    assert len(data) == 8760
    assert runner.input_hash(data) == EXPECTED_MODEL_INPUT_HASH
    assert original_manifest["input_model_columns_only_sha256"] == EXPECTED_MODEL_INPUT_HASH
    assert runner.signature(data, core.Config()) == EXPECTED_SIGNATURE
    assert {row["signature"] for row in original_manifest["completions"]} == {EXPECTED_SIGNATURE}

    original_loader = runner.load_input
    runner.load_input = lambda _path: data.copy(deep=False)
    records = {}
    try:
        for variable in VARIABLES:
            expected = EXPECTED_FORECAST_SHA256[variable]
            original_completion = read_json(ROOT / f"results/step2b/{variable}_completion.json")
            assert original_completion["signature"] == EXPECTED_SIGNATURE
            assert original_completion["forecast_artifact_sha256"] == expected
            record = runner.run_variable(
                variable, ROOT, output_dir, runtime_dir, core.Config()
            )
            source = runtime_dir / f"{variable}_forecasts.npz"
            digest = sha256(source)
            print(
                f"REPRO_CHECK {variable} sha256={digest} expected={expected} bytes={source.stat().st_size}",
                flush=True,
            )
            if record["signature"] != EXPECTED_SIGNATURE or digest != expected:
                raise RuntimeError(
                    f"{variable} reproduction did not match the committed signature and forecast hash."
                )
            _validate_npz(source, variable)
            records[variable] = {
                "sha256": digest,
                "bytes": source.stat().st_size,
                "signature": record["signature"],
            }
    finally:
        runner.load_input = original_loader

    forecast_dir = ROOT / FORECAST_DIR_REL
    forecast_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {}
    for variable in VARIABLES:
        source = runtime_dir / f"{variable}_forecasts.npz"
        destination = forecast_dir / source.name
        expected = EXPECTED_FORECAST_SHA256[variable]
        if destination.exists():
            if sha256(destination) != expected:
                raise RuntimeError(f"Refusing to overwrite a different committed archive: {destination}")
        else:
            shutil.copyfile(source, destination)
        assert sha256(destination) == expected
        _validate_npz(destination, variable)
        artifacts[variable] = {
            "path": (FORECAST_DIR_REL / destination.name).as_posix(),
            "sha256": expected,
            "bytes": destination.stat().st_size,
            "runner_signature": records[variable]["signature"],
        }

    source_hashes = {
        "step2b_run.py": sha256(ROOT / "src/step2b_run.py"),
        "step2b_core.py": sha256(ROOT / "src/step2b_core.py"),
    }
    manifest = {
        "scope": "Hash-verified reproduction of STEP 2b per-target arrays for the committed 2023 input.",
        "input": {
            "path": CLEANED_REL.as_posix(),
            "file_sha256": cleaned_hash,
            "model_columns_hash": EXPECTED_MODEL_INPUT_HASH,
            "target_indices": [EVAL_START, 8759],
            "targets_per_horizon": N_EVAL,
        },
        "parser_correction": {
            "explicit_float_precision": "round_trip",
            "reason": "pandas default parsing in the current environment changed selected price floats and the model-input hash; explicit round-trip parsing reproduces the committed input hash and runner signature.",
            "default_vs_round_trip": parser_diagnostics(cleaned_path),
        },
        "code": {
            "runner_source_sha256": source_hashes["step2b_run.py"],
            "core_source_sha256": source_hashes["step2b_core.py"],
            "runner_signature": EXPECTED_SIGNATURE,
            "config": runner.asdict(core.Config()),
        },
        "execution": {
            "entrypoint": "step2b_run.run_variable",
            "variable_order": list(VARIABLES),
            "workers": 1,
            "model_threads": 1,
            "packages_installed": False,
        },
        "environment": dependency_versions(),
        "forecast_arrays": artifacts,
        "selected_horizon_source": {
            "path": SELECTED_EXPORT_REL.as_posix(),
            "sha256": sha256(ROOT / SELECTED_EXPORT_REL),
            "horizons": list(SELECTED_HORIZONS),
        },
    }
    manifest_path = ROOT / FORECAST_MANIFEST_REL
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("ALL_FORECAST_HASHES_MATCH", flush=True)
    return manifest


def load_archived_forecasts() -> tuple[dict[str, dict[str, np.ndarray]], dict, pd.DataFrame, str]:
    cleaned_path = ROOT / CLEANED_REL
    cleaned_hash = sha256(cleaned_path)
    assert cleaned_hash == EXPECTED_CLEANED_SHA256
    data = load_input_round_trip(cleaned_path)
    assert len(data) == 8760 and len(data) - EVAL_START == N_EVAL
    assert (data.date.diff().dropna() == pd.Timedelta(hours=1)).all()
    manifest_path = ROOT / FORECAST_MANIFEST_REL
    manifest = read_json(manifest_path)
    assert manifest["input"]["file_sha256"] == cleaned_hash
    assert manifest["input"]["model_columns_hash"] == runner.input_hash(data) == EXPECTED_MODEL_INPUT_HASH
    assert manifest["code"]["runner_signature"] == EXPECTED_SIGNATURE
    assert manifest["code"]["runner_source_sha256"] == sha256(ROOT / "src/step2b_run.py")
    assert manifest["code"]["core_source_sha256"] == sha256(ROOT / "src/step2b_core.py")

    arrays: dict[str, dict[str, np.ndarray]] = {}
    for variable in VARIABLES:
        path = ROOT / manifest["forecast_arrays"][variable]["path"]
        expected = EXPECTED_FORECAST_SHA256[variable]
        completion = read_json(ROOT / f"results/step2b/{variable}_completion.json")
        assert completion["signature"] == EXPECTED_SIGNATURE
        assert completion["forecast_artifact_sha256"] == expected
        assert manifest["forecast_arrays"][variable]["sha256"] == expected
        assert sha256(path) == expected
        _validate_npz(path, variable)
        with np.load(path, allow_pickle=False) as archive:
            arrays[variable] = {key: archive[key].copy() for key in archive.files}
    return arrays, manifest, data, cleaned_hash


def verify_selected_export(arrays: dict[str, dict[str, np.ndarray]], data: pd.DataFrame) -> str:
    path = ROOT / SELECTED_EXPORT_REL
    digest = sha256(path)
    reproduction = read_json(ROOT / "results/step2c/reproduction_hashes.json")
    assert reproduction["forecast_export_sha256"] == digest
    inventory = pd.read_csv(ROOT / "results/step2c/artifact_manifest.csv")
    matches = inventory[inventory["relative_path"] == SELECTED_EXPORT_REL.as_posix()]
    assert len(matches) == 1
    assert int(matches.iloc[0]["bytes"]) == path.stat().st_size
    assert matches.iloc[0]["sha256"] == digest
    panel = pd.read_csv(path, compression="gzip")
    assert len(panel) == 3 * len(SELECTED_HORIZONS) * N_EVAL
    assert set(panel["variable"]) == set(VARIABLES)
    assert set(panel["horizon_h"].astype(int)) == set(SELECTED_HORIZONS)
    assert set(panel["model"]) == {"adaptive_cqr"}
    targets = np.arange(EVAL_START, 8760, dtype=int)
    times = data.date.to_numpy()

    for (variable, horizon), group in panel.groupby(["variable", "horizon_h"], sort=True):
        horizon = int(horizon)
        group = group.sort_values("target_index").reset_index(drop=True)
        np.testing.assert_array_equal(group.target_index.to_numpy(dtype=int), targets)
        np.testing.assert_array_equal(group.origin_index.to_numpy(dtype=int), targets - horizon)
        np.testing.assert_array_equal(pd.to_datetime(group.target_timestamp).to_numpy(), times[targets])
        np.testing.assert_array_equal(pd.to_datetime(group.origin_timestamp).to_numpy(), times[targets - horizon])
        actual = data[ACTUAL_COLUMN[variable]].to_numpy(dtype=float)[targets]
        np.testing.assert_allclose(group.actual.to_numpy(dtype=float), actual, rtol=0.0, atol=1e-12)
        exported = group[Q_COLUMNS].to_numpy(dtype=np.float64).astype(np.float32)
        expected = arrays[variable]["adaptive_cqr"][:, horizon - 1, :].astype(np.float32)
        np.testing.assert_array_equal(exported, expected)
    return digest


def _validate_point_summaries(variable: str, arrays: dict[str, np.ndarray], data: pd.DataFrame) -> None:
    score_table = pd.read_csv(ROOT / "results/step2b/scores.csv")
    coverage_table = pd.read_csv(ROOT / "results/step2b/coverage_width.csv")
    actual = data[ACTUAL_COLUMN[variable]].to_numpy(dtype=float)[EVAL_START:]
    raw, adaptive = arrays["raw"], arrays["adaptive_cqr"]

    for horizon in HORIZONS:
        k = horizon - 1
        for model, prediction in (("boosted_quantile", raw[:, k, :]), ("adaptive_cqr", adaptive[:, k, :])):
            row = score_table[
                (score_table.variable == variable)
                & (score_table.model == model)
                & (score_table.horizon_h.astype(int) == horizon)
            ]
            assert len(row) == 1
            observed = float(core.crps(actual, prediction).mean())
            np.testing.assert_allclose(observed, float(row.iloc[0].crps), rtol=0.0, atol=2e-10)
        for nominal in NOMINAL:
            lower, upper = core.central_interval(adaptive[:, k, :], float(nominal))
            observed = float(((actual >= lower) & (actual <= upper)).mean())
            row = coverage_table[
                (coverage_table.variable == variable)
                & (coverage_table.model == "adaptive_cqr")
                & (coverage_table.horizon_h.astype(int) == horizon)
                & np.isclose(coverage_table.nominal, float(nominal))
            ]
            assert len(row) == 1
            np.testing.assert_allclose(observed, float(row.iloc[0].coverage), rtol=0.0, atol=2e-12)


def make_daily_endpoints(
    arrays: dict[str, dict[str, np.ndarray]], data: pd.DataFrame
) -> tuple[list[dict], np.ndarray, list[dict], np.ndarray]:
    coverage_meta: list[dict] = []
    coverage_daily: list[np.ndarray] = []
    crps_meta: list[dict] = []
    crps_daily: list[np.ndarray] = []

    for variable in VARIABLES:
        actual = data[ACTUAL_COLUMN[variable]].to_numpy(dtype=float)[EVAL_START:]
        assert actual.shape == (N_EVAL,)
        forecasts = arrays[variable]
        for horizon in HORIZONS:
            k = horizon - 1
            raw = forecasts["raw"][:, k, :]
            adaptive = forecasts["adaptive_cqr"][:, k, :]
            raw_score = core.crps(actual, raw)
            adaptive_score = core.crps(actual, adaptive)
            difference = adaptive_score - raw_score
            raw_mean, adaptive_mean = float(raw_score.mean()), float(adaptive_score.mean())
            crps_meta.append(
                {
                    "variable": variable,
                    "contrast": "adaptive_cqr_minus_boosted_quantile",
                    "horizon_h": horizon,
                    "adaptive_cqr_crps": adaptive_mean,
                    "boosted_quantile_crps": raw_mean,
                    "point_estimate_crps_difference": adaptive_mean - raw_mean,
                    "interpretation": "negative favors adaptive_cqr; positive favors boosted_quantile",
                }
            )
            crps_daily.append(difference.reshape(N_DAYS, 24).mean(axis=1))

            for nominal in NOMINAL:
                lower, upper = core.central_interval(adaptive, float(nominal))
                covered = ((actual >= lower) & (actual <= upper)).astype(float)
                observed = float(covered.mean())
                daily_rates = covered.reshape(N_DAYS, 24).mean(axis=1)
                coverage_meta.append(
                    {
                        "variable": variable,
                        "model": "adaptive_cqr",
                        "horizon_h": horizon,
                        "nominal_coverage": float(nominal),
                        "observed_coverage": observed,
                        "coverage_error_pp": 100.0 * (observed - float(nominal)),
                        "point_within_3pp": bool(abs(observed - float(nominal)) <= 0.030000000000001),
                    }
                )
                coverage_daily.append(100.0 * (daily_rates - float(nominal)))
        _validate_point_summaries(variable, forecasts, data)

    coverage_matrix = np.column_stack(coverage_daily)
    crps_matrix = np.column_stack(crps_daily)
    assert coverage_matrix.shape == (N_DAYS, 216)
    assert crps_matrix.shape == (N_DAYS, 72)
    assert np.isfinite(coverage_matrix).all() and np.isfinite(crps_matrix).all()
    return coverage_meta, coverage_matrix, crps_meta, crps_matrix


def bootstrap_family(
    metadata: list[dict],
    daily_values: np.ndarray,
    counts: np.ndarray,
    *,
    block_days: int,
    seed: int,
    family_name: str,
) -> pd.DataFrame:
    values = np.asarray(daily_values, dtype=float)
    assert values.shape == (N_DAYS, len(metadata))
    assert counts.ndim == 2 and counts.shape[1] == N_DAYS
    point = values.mean(axis=0)
    draws = counts @ values / N_DAYS
    standard_error = draws.std(axis=0, ddof=1)
    percentile = np.quantile(draws, [0.025, 0.975], axis=0)
    varying = standard_error > 0
    studentized = np.zeros_like(draws)
    studentized[:, varying] = np.abs((draws[:, varying] - point[varying]) / standard_error[varying])
    critical = float(np.quantile(studentized.max(axis=1), 0.95))
    simultaneous_low = point - critical * standard_error
    simultaneous_high = point + critical * standard_error
    return pd.DataFrame(
        [
            {
                **meta,
                "family": family_name,
                "family_size": len(metadata),
                "block_days": block_days,
                "replicates": len(counts),
                "seed": seed,
                "complete_target_days": N_DAYS,
                "bootstrap_standard_error": float(standard_error[i]),
                "pointwise_percentile_95_lower": float(percentile[0, i]),
                "pointwise_percentile_95_upper": float(percentile[1, i]),
                "max_t_critical_95": critical,
                "max_t_simultaneous_95_lower": float(simultaneous_low[i]),
                "max_t_simultaneous_95_upper": float(simultaneous_high[i]),
                "interval_method": "non-circular moving-block bootstrap of complete target-day means; common resamples; max-|t| studentized by bootstrap standard error",
            }
            for i, meta in enumerate(metadata)
        ]
    )


def coverage_tolerance_summary(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for block_days in BLOCK_LENGTHS:
        for nominal in NOMINAL:
            subset = frame[(frame.block_days == block_days) & np.isclose(frame.nominal_coverage, float(nominal))]
            lower = subset.max_t_simultaneous_95_lower.to_numpy(dtype=float)
            upper = subset.max_t_simultaneous_95_upper.to_numpy(dtype=float)
            entirely_within = (lower >= -3.0) & (upper <= 3.0)
            entirely_outside = (lower > 3.0) | (upper < -3.0)
            rows.append(
                {
                    "block_days": block_days,
                    "nominal": f"{int(nominal * 100)}%",
                    "point_estimates_within_3pp": int(subset.point_within_3pp.sum()),
                    "simultaneous_intervals_entirely_within_3pp": int(entirely_within.sum()),
                    "simultaneous_intervals_entirely_outside_3pp": int(entirely_outside.sum()),
                    "simultaneous_intervals_overlapping_tolerance_boundary": int((~entirely_within & ~entirely_outside).sum()),
                    "simultaneous_intervals_excluding_zero": int(((lower > 0) | (upper < 0)).sum()),
                    "endpoints": len(subset),
                }
            )
    return pd.DataFrame(rows)


def crps_interval_summary(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for block_days in BLOCK_LENGTHS:
        subset = frame[frame.block_days == block_days]
        for interval, low_col, high_col in (
            ("pointwise", "pointwise_percentile_95_lower", "pointwise_percentile_95_upper"),
            ("max_t_simultaneous", "max_t_simultaneous_95_lower", "max_t_simultaneous_95_upper"),
        ):
            lower = subset[low_col].to_numpy(dtype=float)
            upper = subset[high_col].to_numpy(dtype=float)
            rows.append(
                {
                    "block_days": block_days,
                    "interval": interval,
                    "entirely_below_zero": int((upper < 0).sum()),
                    "includes_zero": int(((lower <= 0) & (upper >= 0)).sum()),
                    "entirely_above_zero": int((lower > 0).sum()),
                    "endpoints": len(subset),
                }
            )
    return pd.DataFrame(rows)


def markdown_table(frame: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(map(str, frame.columns)) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    for row in frame.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, (float, np.floating)) else str(v) for v in row) + " |")
    return "\n".join(lines)


def build_report(
    coverage: pd.DataFrame,
    crps_frame: pd.DataFrame,
    forecast_manifest: dict,
    cleaned_hash: str,
    selected_export_hash: str,
) -> str:
    coverage_summary = coverage_tolerance_summary(coverage)
    crps_summary = crps_interval_summary(crps_frame)
    lines = [
        "# Full-horizon uncertainty for frozen STEP 2b forecasts",
        "",
        "## Reproduction and validation",
        "",
        "The per-target arrays were regenerated from the committed cleaned 2023 input with the unchanged STEP 2b runner, core code, configuration, and exact recorded runner signature. Explicit `float_precision=round_trip` parsing restores the model-input hash recorded by the original run. In the current environment the pandas default parser changes some price floats at machine precision; this parser correction does not modify the source CSV or the historical STEP 2b code, results, or logs. All three forecast NPZ SHA-256 values match the committed completion records exactly.",
        "",
        f"Cleaned input SHA-256: `{cleaned_hash}`. Selected STEP 2c archive SHA-256: `{selected_export_hash}`. The h=1, 6, 12, and 24 adaptive quantiles, actuals, and target/origin alignment match the committed selected-horizon export. For every variable and all 24 horizons, adaptive-CQR coverage and both models' CRPS point estimates match the committed STEP 2b aggregate tables.",
        "",
        "| Variable | Forecast NPZ SHA-256 | Bytes |",
        "|---|---|---:|",
    ]
    for variable in VARIABLES:
        artifact = forecast_manifest["forecast_arrays"][variable]
        lines.append(f"| {variable} | `{artifact['sha256']}` | {artifact['bytes']} |")
    env = forecast_manifest["environment"]
    lines += [
        "",
        "The exact environment versions and parser-difference counts are in `results/revision/full_horizon_forecast_manifest.json`. No package installation or external data download was used.",
        "",
        "## Coverage deviation from nominal",
        "",
        "The coverage family contains 216 endpoints (three variables × 24 horizons × three nominal levels). Inclusive hourly coverage indicators were averaged within each of 358 complete target days. For each block length, 5,000 non-circular moving-block resamples were generated once and shared across all coverage endpoints and CRPS contrasts. The CSV contains pointwise 95% percentile intervals and 95% max-t simultaneous intervals across the complete 216-endpoint coverage family.",
        "",
        "The ±3 percentage-point rule is a descriptive tolerance on point estimates, not a hypothesis test. The table reports how many point estimates meet it and how many simultaneous intervals lie wholly within it, wholly outside it, or overlap a tolerance boundary. These counts are summaries of dependent endpoints, not independent passes.",
        "",
        markdown_table(coverage_summary),
        "",
        "## Paired adaptive-CQR versus boosted-quantile CRPS",
        "",
        "The contrast is CRPS(adaptive CQR) − CRPS(boosted quantile) at each target, using the project's bounded piecewise-linear inverse-CDF CRPS. Paired hourly differences were averaged by target day and resampled using the same daily indices as all other endpoints. Negative differences favor adaptive CQR; positive differences favor boosted quantile. The CSV reports pointwise percentile and 95% max-t simultaneous intervals across the 72 variable × horizon CRPS endpoints.",
        "",
        markdown_table(crps_summary),
        "",
        "## Scope and limitations",
        "",
        "These are within-2023 temporal-block intervals conditional on the hash-verified frozen forecasts and realized adaptive-CQR path. They do not include training, model-selection, or forecast-generation uncertainty, and do not support inference to another year or site. Complete-day resampling preserves within-day dependence; 7- and 14-day blocks are a dependence-sensitivity check, not proof of the correct block length. Seasonal nonstationarity and dependence across horizons, variables, and nested coverage levels remain relevant. Max-t adjustment is applied separately to the prespecified 216-endpoint coverage family and 72-endpoint CRPS family; it does not remove those limitations. PV/load remain on the repository's working scale pending source-unit and interval-meaning confirmation.",
        "",
        "Reproduce forecasts with `python3 src/revision_full_horizon_uncertainty.py --reproduce --output <fresh-output-dir> --runtime <fresh-runtime-dir> --reproduce-only`, using separate scratch paths outside and disjoint from the repository. This mode captures arrays in `results/revision/full_horizon_forecasts/` and writes `results/revision/full_horizon_forecast_manifest.json`. Then run `python3 src/revision_full_horizon_uncertainty.py` to reproduce both interval CSVs, this report, and the analysis manifest. The wrapper refuses scratch paths that could overlap repository artifacts; it does not overwrite historical STEP 2b/2c outputs.",
        "",
        f"Outputs: `{COVERAGE_OUT_REL.as_posix()}`, `{CRPS_OUT_REL.as_posix()}`, and `{ANALYSIS_MANIFEST_REL.as_posix()}`.",
        "",
    ]
    return "\n".join(lines)


def run_analysis() -> tuple[pd.DataFrame, pd.DataFrame]:
    arrays, forecast_manifest, data, cleaned_hash = load_archived_forecasts()
    selected_export_hash = verify_selected_export(arrays, data)
    coverage_meta, coverage_daily, crps_meta, crps_daily = make_daily_endpoints(arrays, data)
    coverage_frames, crps_frames = [], []
    for block_days in BLOCK_LENGTHS:
        seed = BASE_SEED + block_days
        counts, _ = core.moving_block_counts(N_DAYS, block_days, REPLICATES, seed)
        coverage_frames.append(
            bootstrap_family(
                coverage_meta, coverage_daily, counts,
                block_days=block_days, seed=seed,
                family_name="coverage_deviation_216_endpoints",
            )
        )
        crps_frames.append(
            bootstrap_family(
                crps_meta, crps_daily, counts,
                block_days=block_days, seed=seed,
                family_name="adaptive_minus_boosted_crps_72_endpoints",
            )
        )
    coverage = pd.concat(coverage_frames, ignore_index=True)
    crps_frame = pd.concat(crps_frames, ignore_index=True)
    assert len(coverage) == 216 * len(BLOCK_LENGTHS)
    assert len(crps_frame) == 72 * len(BLOCK_LENGTHS)
    assert coverage[["pointwise_percentile_95_lower", "max_t_simultaneous_95_upper"]].notna().all().all()
    assert crps_frame[["pointwise_percentile_95_lower", "max_t_simultaneous_95_upper"]].notna().all().all()

    coverage_path, crps_path = ROOT / COVERAGE_OUT_REL, ROOT / CRPS_OUT_REL
    report_path, manifest_path = ROOT / REPORT_REL, ROOT / ANALYSIS_MANIFEST_REL
    coverage.to_csv(coverage_path, index=False, float_format="%.10f")
    crps_frame.to_csv(crps_path, index=False, float_format="%.10f")
    report_path.write_text(
        build_report(coverage, crps_frame, forecast_manifest, cleaned_hash, selected_export_hash),
        encoding="utf-8",
    )
    manifest = {
        "scope": "Conditional within-2023 temporal-block uncertainty for hash-verified frozen STEP 2b forecasts.",
        "forecast_manifest_sha256": sha256(ROOT / FORECAST_MANIFEST_REL),
        "cleaned_input_sha256": cleaned_hash,
        "selected_horizon_export_sha256": selected_export_hash,
        "variables": list(VARIABLES),
        "horizons": list(HORIZONS),
        "coverage_nominal_levels": list(map(float, NOMINAL)),
        "coverage_endpoints": len(coverage_meta),
        "crps_endpoints": len(crps_meta),
        "complete_target_days": N_DAYS,
        "block_days": list(BLOCK_LENGTHS),
        "replicates_per_block": REPLICATES,
        "seed_by_block_days": {str(block): BASE_SEED + block for block in BLOCK_LENGTHS},
        "resampling": "non-circular moving-block counts over complete target days; identical resamples across all endpoints and both families",
        "pointwise_intervals": "95% bootstrap percentile",
        "simultaneous_intervals": "95% max-|t|, studentized by each endpoint's bootstrap standard error; separate 216-coverage and 72-CRPS families per block length",
        "coverage_output": {"path": COVERAGE_OUT_REL.as_posix(), "sha256": sha256(coverage_path), "rows": len(coverage)},
        "crps_output": {"path": CRPS_OUT_REL.as_posix(), "sha256": sha256(crps_path), "rows": len(crps_frame)},
        "report_output": {"path": REPORT_REL.as_posix(), "sha256": sha256(report_path)},
        "limits": [
            "conditional on frozen forecasts and realized adaptive-CQR path",
            "no training, model-selection, or forecast-generation uncertainty",
            "no inference to other years or sites",
            "7/14-day blocks are sensitivity choices, not proof of correct block length",
            "seasonal nonstationarity and dependent endpoints remain relevant",
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"WROTE coverage_rows={len(coverage)} crps_rows={len(crps_frame)}", flush=True)
    return coverage, crps_frame


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reproduce", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--reproduce-only", action="store_true")
    args = parser.parse_args()
    if args.reproduce:
        if args.output is None or args.runtime is None:
            parser.error("--reproduce requires --output and --runtime scratch paths")
        manifest = reproduce_and_capture(args.output, args.runtime)
        print("REPRODUCED " + ", ".join(f"{v}={manifest['forecast_arrays'][v]['sha256']}" for v in VARIABLES), flush=True)
        if args.reproduce_only:
            return 0
    elif args.reproduce_only or args.output is not None or args.runtime is not None:
        parser.error("--output/--runtime/--reproduce-only require --reproduce")
    run_analysis()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
