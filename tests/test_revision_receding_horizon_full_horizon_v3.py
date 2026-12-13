from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_full_horizon_v3 as v3


def _synthetic_archives(n_rows: int = 24) -> dict[str, dict[str, np.ndarray]]:
    q_index = np.arange(len(v3.Q), dtype=float)
    arrays = {}
    for variable_index, variable in enumerate(v3.VARIABLES):
        raw = np.empty((n_rows, v3.H, len(v3.Q)), dtype=float)
        adaptive = np.empty_like(raw)
        empirical = np.empty((n_rows, len(v3.Q)), dtype=float)
        for row in range(n_rows):
            for horizon_col in range(v3.H):
                cell = variable_index * 1_000 + row * 10 + horizon_col
                raw[row, horizon_col] = cell + q_index / 100
                adaptive[row, horizon_col] = cell + 100 + q_index / 100
            empirical[row] = variable_index * 1_000 + row + q_index / 100
        arrays[variable] = {
            "raw": raw,
            "adaptive_cqr": adaptive,
            "empirical": empirical,
            "versions": np.full((n_rows, v3.H), 17 + variable_index, dtype=np.int32),
        }
    return arrays


def test_forecasts_use_target_horizon_diagonal_for_one_origin():
    arrays = _synthetic_archives()
    origin = v3.TARGET_START - 1
    paths, versions = v3.select_quantile_paths(arrays, origin)

    expected_targets = origin + v3.HORIZONS
    expected_rows = expected_targets - v3.TARGET_START
    expected_cols = v3.HORIZONS - 1
    for variable_index, variable in enumerate(v3.VARIABLES):
        expected_raw = arrays[variable]["raw"][expected_rows, expected_cols]
        expected_adaptive = arrays[variable]["adaptive_cqr"][expected_rows, expected_cols]
        expected_empirical = arrays[variable]["empirical"][expected_rows]
        np.testing.assert_array_equal(paths["boosted_quantile"][variable], expected_raw)
        np.testing.assert_array_equal(paths["adaptive_cqr"][variable], expected_adaptive)
        np.testing.assert_array_equal(paths["hour_season_empirical"][variable], expected_empirical)
        assert versions[variable] == 17 + variable_index


def test_forecast_diagonal_rejects_mixed_model_versions():
    arrays = _synthetic_archives()
    arrays["pv"]["versions"][12, 12] += 1
    with pytest.raises(AssertionError, match="share one model version"):
        v3.select_quantile_paths(arrays, v3.TARGET_START - 1)


def test_deterministic_baselines_use_no_observations_after_origin():
    origin = 300
    targets = origin + v3.HORIZONS
    actual = {variable: np.arange(900, dtype=float) for variable in v3.VARIABLES}
    changed_future = {variable: values.copy() for variable, values in actual.items()}
    for values in changed_future.values():
        values[origin + 1 :] = 1_000_000.0

    original_paths = v3.deterministic_baselines(actual, origin, targets)
    changed_paths = v3.deterministic_baselines(changed_future, origin, targets)
    assert original_paths.keys() == changed_paths.keys()
    for policy in original_paths:
        for variable in v3.VARIABLES:
            np.testing.assert_array_equal(
                original_paths[policy][variable], changed_paths[policy][variable]
            )
    np.testing.assert_array_equal(
        original_paths["target_hour_persistence_det"]["pv"], targets - 24
    )
    np.testing.assert_array_equal(
        original_paths["origin_persistence_det"]["pv"], np.full(v3.H, origin)
    )
    expected_week = np.stack([targets - 24 * lag for lag in range(1, 8)], axis=1).mean(axis=1)
    np.testing.assert_array_equal(original_paths["seven_day_mean_det"]["pv"], expected_week)


def test_deterministic_baselines_reject_non_diagonal_targets():
    targets = v3.TARGET_START + v3.HORIZONS
    targets[5] += 1
    with pytest.raises(ValueError, match="consecutive h=1..24"):
        v3.deterministic_baselines(
            {variable: np.arange(1_000, dtype=float) for variable in v3.VARIABLES},
            origin=v3.TARGET_START,
            targets=targets,
        )


def test_non_circular_bootstrap_indices_stay_within_observed_days_and_blocks():
    n_days, block_days = 11, 4
    indices = v3.noncircular_block_indices(
        n_days=n_days, block_days=block_days, replicates=250, seed=1234
    )
    repeat = v3.noncircular_block_indices(
        n_days=n_days, block_days=block_days, replicates=250, seed=1234
    )
    np.testing.assert_array_equal(indices, repeat)
    assert indices.shape == (250, n_days)
    assert int(indices.min()) >= 0
    assert int(indices.max()) < n_days
    # Each sampled segment is consecutive and cannot wrap from the final day.
    chunks = [indices[:, :4], indices[:, 4:8], indices[:, 8:11]]
    for chunk in chunks:
        if chunk.shape[1] > 1:
            np.testing.assert_array_equal(np.diff(chunk, axis=1), 1)


def test_full_length_bootstrap_block_is_exactly_non_circular():
    indices = v3.noncircular_block_indices(
        n_days=7, block_days=7, replicates=3, seed=8
    )
    expected = np.tile(np.arange(7), (3, 1))
    np.testing.assert_array_equal(indices, expected)


def test_output_collision_guard_does_not_create_or_replace_paths(tmp_path):
    absent = tmp_path / "new-results"
    v3.assert_output_path_unused(absent)
    assert not absent.exists()

    existing_file = tmp_path / "existing-file"
    existing_file.write_text("preserve", encoding="utf-8")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        v3.assert_output_path_unused(existing_file)
    assert existing_file.read_text(encoding="utf-8") == "preserve"

    existing_dir = tmp_path / "existing-dir"
    existing_dir.mkdir()
    (existing_dir / "sentinel").write_text("preserve", encoding="utf-8")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        v3.assert_output_path_unused(existing_dir)
    assert (existing_dir / "sentinel").read_text(encoding="utf-8") == "preserve"


def test_output_collision_guard_detects_broken_symlink(tmp_path):
    link = tmp_path / "broken-link"
    link.symlink_to(tmp_path / "missing-target")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        v3.assert_output_path_unused(link)
