from pathlib import Path
import sys
import json

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import revision_full_horizon_uncertainty as analysis  # noqa: E402
import step2b_core as core  # noqa: E402
import step2b_run as runner  # noqa: E402


def test_round_trip_parser_recreates_recorded_input_hash_and_runner_signature():
    cleaned = ROOT / analysis.CLEANED_REL
    data = analysis.load_input_round_trip(cleaned)
    assert analysis.sha256(cleaned) == analysis.EXPECTED_CLEANED_SHA256
    assert runner.input_hash(data) == analysis.EXPECTED_MODEL_INPUT_HASH
    assert runner.signature(data, core.Config()) == analysis.EXPECTED_SIGNATURE
    assert len(data) == 8760
    assert data.date.is_monotonic_increasing and data.date.is_unique
    assert (data.date.diff().dropna() == __import__("pandas").Timedelta(hours=1)).all()


def test_scratch_path_validator_requires_external_non_overlapping_paths(tmp_path):
    output, runtime = analysis.validate_scratch_paths(tmp_path / "output", tmp_path / "runtime")
    assert output == (tmp_path / "output").resolve()
    assert runtime == (tmp_path / "runtime").resolve()
    with pytest.raises(ValueError, match="non-overlapping"):
        analysis.validate_scratch_paths(tmp_path / "output", tmp_path / "output" / "runtime")
    with pytest.raises(ValueError, match="outside"):
        analysis.validate_scratch_paths(analysis.ROOT / "scratch", tmp_path / "runtime")
    with pytest.raises(ValueError, match="outside"):
        analysis.validate_scratch_paths(tmp_path / "output", analysis.ROOT / "results" / "step2c")


def test_default_vs_round_trip_parser_diagnostic_is_column_specific():
    diagnostics = analysis.parser_diagnostics(ROOT / analysis.CLEANED_REL)
    assert diagnostics["pv"]["different_values"] == 0
    assert diagnostics["load"]["different_values"] == 0
    assert 0 <= diagnostics["price"]["different_values"] <= 8760
    assert all(np.isfinite(row["max_absolute_difference"]) for row in diagnostics.values())


def test_recorded_price_completion_is_the_verified_round_trip_hash():
    completion = json.loads((ROOT / "results/step2b/price_completion.json").read_text())
    assert completion["signature"] == analysis.EXPECTED_SIGNATURE
    assert completion["forecast_artifact_sha256"] == analysis.EXPECTED_FORECAST_SHA256["price"]


@pytest.mark.parametrize("block_days", analysis.BLOCK_LENGTHS)
def test_max_t_family_intervals_are_deterministic_and_include_point_estimates(block_days):
    rng = np.random.default_rng(29000 + block_days)
    daily = rng.normal(size=(analysis.N_DAYS, 3))
    metadata = [{"endpoint": f"metric_{i}"} for i in range(daily.shape[1])]
    counts, indices = core.moving_block_counts(
        analysis.N_DAYS, block_days, 300, seed=51000 + block_days
    )
    assert indices.shape == (300, analysis.N_DAYS)
    first = analysis.bootstrap_family(
        metadata,
        daily,
        counts,
        block_days=block_days,
        seed=51000 + block_days,
        family_name="unit_test_family",
    )
    second = analysis.bootstrap_family(
        metadata,
        daily,
        counts,
        block_days=block_days,
        seed=51000 + block_days,
        family_name="unit_test_family",
    )
    assert len(first) == 3
    assert first.equals(second)
    for row in first.itertuples(index=False):
        point = daily[:, int(row.endpoint.split("_")[-1])].mean()
        assert row.max_t_simultaneous_95_lower <= point <= row.max_t_simultaneous_95_upper
        assert np.isfinite(row.pointwise_percentile_95_lower)
        assert np.isfinite(row.pointwise_percentile_95_upper)
