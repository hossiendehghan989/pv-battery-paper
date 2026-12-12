import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import revision_origin_updated_baselines as analysis  # noqa: E402


def test_origin_empirical_window_boundaries_and_causality():
    values = np.arange(2500, dtype=float)
    origins = np.array([0, 1, 2159, 2160, 2300])
    quantiles, counts = analysis.origin_empirical_quantiles(values, origins)

    np.testing.assert_array_equal(counts, [1, 2, 2160, 2160, 2160])
    for index, origin in enumerate(origins):
        start = max(0, int(origin) - analysis.EMPIRICAL_WINDOW_HOURS + 1)
        expected_history = values[start : origin + 1]
        np.testing.assert_allclose(
            quantiles[index], np.quantile(expected_history, analysis.Q, method="linear")
        )

        altered_future = values.copy()
        altered_future[origin + 1 :] += 1_000_000
        altered, _ = analysis.origin_empirical_quantiles(altered_future, np.array([origin]))
        np.testing.assert_array_equal(altered[0], quantiles[index])


def test_all_evaluated_origins_are_causal_and_h24_persistence_is_identical():
    data = pd.read_csv(analysis.INPUT, float_precision="round_trip")
    targets = np.arange(analysis.EVAL_START, len(data), dtype=int)
    assert len(targets) == analysis.N_TARGETS

    for horizon in analysis.HORIZONS:
        origins = targets - horizon
        assert np.all(origins < targets)
        assert np.all(targets - 24 <= origins)
        for column in analysis.VARIABLE_COLUMNS.values():
            observed = data[column].to_numpy(dtype=float)
            origin_persistence = observed[origins]
            assert len(origin_persistence) == analysis.N_TARGETS
            if horizon == 24:
                np.testing.assert_array_equal(origin_persistence, observed[targets - 24])


def test_generated_outputs_hashes_shapes_and_h24_identity():
    manifest = json.loads(analysis.OUTPUT_MANIFEST.read_text(encoding="utf-8"))
    comparison = pd.read_csv(analysis.OUTPUT_CSV)
    bootstrap = pd.read_csv(analysis.BOOTSTRAP_OUTPUT)
    expected_models = set(analysis.FAMILY_ORDER)
    expected_endpoints = 3 * (len(expected_models) - 1) * len(analysis.HORIZONS)

    assert len(comparison) == 3 * len(expected_models) * len(analysis.HORIZONS) == 504
    assert set(comparison.variable) == set(analysis.VARIABLE_COLUMNS)
    assert set(comparison.model) == expected_models
    assert set(comparison.horizon_h.astype(int)) == set(analysis.HORIZONS)
    assert not comparison.duplicated(["variable", "model", "horizon_h"]).any()

    assert len(bootstrap) == expected_endpoints * len(analysis.BLOCK_DAYS) == 864
    assert set(bootstrap.block_days.astype(int)) == set(analysis.BLOCK_DAYS)
    assert set(bootstrap.family_size.astype(int)) == {432}
    assert set(bootstrap.replicates.astype(int)) == {analysis.BOOTSTRAP_REPLICATES}
    assert set(bootstrap.model) == expected_models - {"origin_persistence"}
    assert not bootstrap.duplicated(["variable", "model", "horizon_h", "block_days"]).any()
    assert np.isfinite(
        bootstrap[[
            "point_estimate_crps_difference",
            "pointwise_percentile_95_lower",
            "pointwise_percentile_95_upper",
            "max_t_simultaneous_95_lower",
            "max_t_simultaneous_95_upper",
        ]].to_numpy(dtype=float)
    ).all()

    for relative, actual_rows in (
        (analysis.OUTPUT_CSV.relative_to(ROOT).as_posix(), len(comparison)),
        (analysis.BOOTSTRAP_OUTPUT.relative_to(ROOT).as_posix(), len(bootstrap)),
    ):
        record = manifest["outputs"][relative]
        path = ROOT / relative
        assert record["rows"] == actual_rows
        assert record["sha256"] == analysis.sha256(path)
    assert manifest["source_code_sha256"] == analysis.sha256(Path(analysis.__file__))
    assert manifest["bootstrap"]["endpoint_count_per_block"] == 432
    assert manifest["bootstrap"]["replicates_per_block"] == 5000
    assert manifest["horizons"] == list(analysis.HORIZONS)

    h24 = comparison[comparison.horizon_h == 24]
    for variable in analysis.VARIABLE_COLUMNS:
        rows = h24[h24.variable == variable].set_index("model")
        assert rows.loc["target_hour_persistence", "crps"] == rows.loc["origin_persistence", "crps"]
    identity = bootstrap[
        (bootstrap.model == "target_hour_persistence") & (bootstrap.horizon_h == 24)
    ]
    assert len(identity) == 3 * len(analysis.BLOCK_DAYS)
    for column in (
        "point_estimate_crps_difference",
        "pointwise_percentile_95_lower",
        "pointwise_percentile_95_upper",
        "max_t_simultaneous_95_lower",
        "max_t_simultaneous_95_upper",
    ):
        np.testing.assert_array_equal(identity[column].to_numpy(dtype=float), 0.0)

