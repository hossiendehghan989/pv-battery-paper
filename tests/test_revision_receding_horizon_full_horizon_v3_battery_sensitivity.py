from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_full_horizon_v3 as v3
import revision_receding_horizon_full_horizon_v3_battery_sensitivity as sensitivity


def _hourly_costs(days: int, policy_shift: dict[str, float] | None = None, daily_shift: float = 0.0) -> pd.DataFrame:
    hours = days * 24
    frame = pd.DataFrame({"timestamp": pd.date_range("2023-01-08", periods=hours, freq="h")})
    day = np.repeat(np.arange(days, dtype=float), 24)
    hour = np.tile(np.arange(24, dtype=float), days)
    for index, policy in enumerate(v3.POLICIES):
        shift = float((policy_shift or {}).get(policy, 0.0))
        daily_effect = 0.0 if policy == "no_battery" else daily_shift
        frame[f"{policy}_cost"] = 1.0 + index + 0.001 * hour + 0.002 * day + shift + daily_effect * (day % 5)
    return frame


def _synthetic_case_result(case: dict) -> dict:
    soc0 = float(case["capacity_kwh"]) * float(case["initial_soc_fraction"])
    times = pd.date_range("2023-01-08", periods=v3.N_HOURS, freq="h")
    t = np.arange(v3.T_START, v3.T_END + 1, dtype=int)
    hourly = pd.DataFrame({
        "t": t,
        "origin_index": t - 1,
        "timestamp": times,
        "pv": np.zeros(v3.N_HOURS),
        "load": np.zeros(v3.N_HOURS),
        "price": np.zeros(v3.N_HOURS),
        "forecast_version_pv": np.ones(v3.N_HOURS, dtype=int),
        "forecast_version_load": np.ones(v3.N_HOURS, dtype=int),
        "forecast_version_price": np.ones(v3.N_HOURS, dtype=int),
    })
    for policy in v3.POLICIES:
        for suffix in ("c", "d", "g", "q", "resid", "cost"):
            hourly[f"{policy}_{suffix}"] = 0.0
        hourly[f"{policy}_soc"] = soc0
    with sensitivity._override_solver_parameters(case):
        summary = v3._summary(hourly)
        bootstrap = v3._bootstrap(hourly)
    return {
        "hourly": hourly,
        "summary": summary,
        "bootstrap": bootstrap,
        "solver_diagnostics": {
            "lp_plans": v3.N_HOURS * (len(v3.POLICIES) - 1),
            "max_nonanticipativity_action_gap_kw": 0.0,
            "max_primary_objective_gap_eur": 0.0,
            "max_primary_tolerance_eur": 0.0,
        },
        "forecast_versions": {name: [1] for name in v3.VARIABLES},
        "elapsed_seconds": 1.0,
    }


def test_parameter_grid_is_manifest_bound_and_uses_a_separate_v3_namespace():
    grid = sensitivity._grid_contract()
    cases = grid["cases"]
    assert len(cases) == 10
    assert len(cases[1:]) == 9
    assert cases[0]["case_id"] == "baseline"
    assert sensitivity.OUT != v3.OUT
    assert sensitivity.OUT not in [Path(path) for path in sensitivity.parameter_grid.OUTPUTS.values()]
    assert sensitivity.CHECKPOINT not in {
        ROOT / "results/revision/.battery_parameter_sensitivity_checkpoint.json",
        ROOT / "results/revision/.battery_parameter_sensitivity_v2_checkpoint.json",
    }


def test_solver_parameter_overrides_restore_globals_even_after_failure():
    case = sensitivity._parameter_cases()[1]
    solver = v3.solver
    keys = ("CAP", "PMAX", "ETA", "S_MIN", "S_MAX", "SOC0", "LAMBDA", "SEED", "S_SCEN")
    before = {key: getattr(solver, key) for key in keys}
    with pytest.raises(RuntimeError, match="synthetic failure"):
        with sensitivity._override_solver_parameters(case):
            assert solver.CAP == case["capacity_kwh"]
            assert solver.PMAX == case["power_kw"]
            assert solver.ETA == case["eta_charge"]
            assert solver.S_MIN == case["capacity_kwh"] * case["soc_min_fraction"]
            assert solver.S_MAX == case["capacity_kwh"] * case["soc_max_fraction"]
            assert solver.SOC0 == case["capacity_kwh"] * case["initial_soc_fraction"]
            assert solver.LAMBDA == case["lambda_eur_per_kwh"]
            assert solver.SEED == before["SEED"]
            assert solver.S_SCEN == before["S_SCEN"]
            raise RuntimeError("synthetic failure")
    assert {key: getattr(solver, key) for key in keys} == before


def test_checkpoint_atomic_replace_failure_preserves_previous_state(tmp_path, monkeypatch):
    checkpoint = tmp_path / "checkpoint.json"
    sensitivity._atomic_write_json(checkpoint, {"status": "old"})
    original = checkpoint.read_text(encoding="utf-8")

    def fail_replace(*args, **kwargs):
        raise OSError("synthetic replace failure")

    monkeypatch.setattr(sensitivity.os, "replace", fail_replace)
    with pytest.raises(OSError, match="synthetic replace failure"):
        sensitivity._atomic_write_json(checkpoint, {"status": "new"})
    assert checkpoint.read_text(encoding="utf-8") == original
    assert not list(tmp_path.glob(".checkpoint.json.tmp.*"))


def test_checkpoint_refuses_protocol_or_protected_snapshot_changes():
    preflight = {
        "protocol": {
            "protocol_name": "test",
            "parameter_cases": [{"case_id": "baseline"}, {"case_id": "case_x"}],
        },
        "protocol_sha256": "protocol-hash",
        "protected_snapshot": {"data.csv": "data-hash"},
    }
    state = sensitivity._new_checkpoint(preflight)
    sensitivity._validate_checkpoint(state, preflight)
    changed_protocol = {**preflight, "protocol_sha256": "changed"}
    with pytest.raises(RuntimeError, match="protocol hashes differ"):
        sensitivity._validate_checkpoint(state, changed_protocol)
    changed_snapshot = {**preflight, "protected_snapshot": {"data.csv": "changed"}}
    with pytest.raises(RuntimeError, match="protected input snapshot differs"):
        sensitivity._validate_checkpoint(state, changed_snapshot)


def test_paired_bootstrap_returns_both_families_with_common_deterministic_blocks():
    baseline = _hourly_costs(28)
    case_a = _hourly_costs(
        28,
        {"adaptive_scenario": 0.03, "adaptive_q50_det": 0.01},
        daily_shift=0.002,
    )
    case_b = _hourly_costs(
        28,
        {"boosted_q50_det": 0.02},
        daily_shift=-0.001,
    )
    kwargs = {"block_days": (2, 3), "replicates": 60, "seed": 17}
    result = sensitivity.paired_sensitivity_bootstrap(
        baseline,
        {"case_a": case_a, "case_b": case_b},
        **kwargs,
    )
    repeat = sensitivity.paired_sensitivity_bootstrap(
        baseline,
        {"case_a": case_a, "case_b": case_b},
        **kwargs,
    )
    pd.testing.assert_frame_equal(result, repeat)
    assert len(result) == (2 * len(v3.POLICIES) + 2 * len(v3.CONTRASTS)) * 2
    assert set(result["family"]) == {"policy_cost_change", "policy_contrast_change"}
    assert set(result["block_days"]) == {2, 3}
    direct = result[result.family == "policy_cost_change"]
    did = result[result.family == "policy_contrast_change"]
    assert set(direct.family_size) == {2 * len(v3.POLICIES)}
    assert set(did.family_size) == {2 * len(v3.CONTRASTS)}
    zero = direct[(direct.case_id == "case_a") & (direct.policy == "no_battery")]
    assert np.allclose(zero.point_total_difference_eur.to_numpy(float), 0.0)
    assert np.allclose(zero.max_t_simultaneous_95_lower_eur.to_numpy(float), 0.0)
    assert np.allclose(zero.max_t_simultaneous_95_upper_eur.to_numpy(float), 0.0)
    assert result["replicates"].eq(60).all()


def test_paired_bootstrap_rejects_misaligned_timestamps():
    baseline = _hourly_costs(28)
    alternate = _hourly_costs(28)
    alternate.loc[0, "timestamp"] = pd.Timestamp("2023-01-08 01:00:00")
    with pytest.raises(ValueError, match="timestamps differ"):
        sensitivity.paired_sensitivity_bootstrap(
            baseline,
            {"case_x": alternate},
            block_days=(2,),
            replicates=20,
        )


def test_case_bundle_is_atomic_and_resumes_only_after_hash_validation(tmp_path, monkeypatch):
    case = sensitivity._parameter_cases()[1]
    cases_dir = tmp_path / "cases"
    cases_dir.mkdir()
    monkeypatch.setattr(sensitivity, "ROOT", tmp_path)
    monkeypatch.setattr(sensitivity, "CASES_DIR", cases_dir)
    result = _synthetic_case_result(case)
    with sensitivity._override_solver_parameters(case):
        record = sensitivity._write_case_bundle(case, result, "protocol-hash")
        manifest = sensitivity._verify_case_bundle(case, record, "protocol-hash")
    assert manifest["case_id"] == case["case_id"]
    assert record["case_dir"] == (cases_dir / case["case_id"]).relative_to(tmp_path).as_posix()
    assert set(manifest["artifacts"]) == {"hourly.csv", "summary.csv", "bootstrap.csv"}

    artifact = cases_dir / case["case_id"] / "summary.csv"
    artifact.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="artifact hash/size mismatch"):
        with sensitivity._override_solver_parameters(case):
            sensitivity._verify_case_bundle(case, record, "protocol-hash")


def test_full_baseline_replay_validator_checks_reference_artifacts(tmp_path, monkeypatch):
    case = sensitivity._parameter_cases()[0]
    result = _synthetic_case_result(case)
    expected_inputs = {"cleaned_input": "frozen-input-hash"}
    result["input_hashes"] = expected_inputs
    manifest = {
        "forecast_alignment": {"forecast_versions_by_variable": result["forecast_versions"]}
    }
    baseline_manifest_path = tmp_path / "manifest.json"
    baseline_manifest_path.write_text("synthetic baseline manifest\n", encoding="utf-8")
    summary_path = tmp_path / "summary.csv"
    bootstrap_path = tmp_path / "bootstrap.csv"
    result["summary"].to_csv(summary_path, index=False, float_format="%.10g")
    result["bootstrap"].to_csv(bootstrap_path, index=False, float_format="%.10g")
    monkeypatch.setattr(sensitivity, "BASELINE_MANIFEST", baseline_manifest_path)
    monkeypatch.setattr(sensitivity, "BASELINE_SUMMARY", summary_path)
    monkeypatch.setattr(sensitivity, "BASELINE_BOOTSTRAP", bootstrap_path)
    monkeypatch.setattr(
        sensitivity,
        "_baseline_contract",
        lambda: (manifest, result["hourly"].copy(), expected_inputs),
    )
    monkeypatch.setattr(v3, "simulate", lambda progress=False: result)

    replay = sensitivity._verify_full_baseline_replay(progress=False)
    assert replay["passed"] is True
    assert replay["hours"] == v3.N_HOURS
    assert replay["lp_plans"] == v3.N_HOURS * (len(v3.POLICIES) - 1)
    assert replay["max_abs_bootstrap_difference"] == 0.0


def test_summary_comparison_checks_start_and_terminal_inventory_metrics():
    case = sensitivity._parameter_cases()[0]
    result = _synthetic_case_result(case)
    altered = result["summary"].copy()
    altered.loc[0, "start_soc_kwh"] += 0.1
    with pytest.raises(AssertionError, match="start_soc_kwh"):
        sensitivity._assert_summary_matches(altered, result["summary"])


def test_resume_preflight_requires_reserve_not_complete_grid_estimate(tmp_path, monkeypatch):
    root = tmp_path
    out = root / "sensitivity"
    out.mkdir()
    checkpoint = out / "checkpoint.json"
    checkpoint.write_text("{}\n", encoding="utf-8")
    baseline_manifest = root / "baseline.json"
    baseline_manifest.write_text(
        json.dumps({"outputs": {"receding_horizon_hourly.csv": {"bytes": 100}}}),
        encoding="utf-8",
    )
    protocol = {"parameter_cases": [{"case_id": "baseline"}, {"case_id": "case_a"}]}
    monkeypatch.setattr(sensitivity, "ROOT", root)
    monkeypatch.setattr(sensitivity, "OUT", out)
    monkeypatch.setattr(sensitivity, "CHECKPOINT", checkpoint)
    monkeypatch.setattr(sensitivity, "BASELINE_MANIFEST", baseline_manifest)
    monkeypatch.setattr(sensitivity, "_protocol_descriptor", lambda: protocol)
    monkeypatch.setattr(sensitivity, "_protected_snapshot", lambda: {})
    monkeypatch.setattr(
        sensitivity,
        "_disk_estimate",
        lambda count, baseline_bytes: {
            "free_bytes": sensitivity.MIN_FREE_BYTES + 1,
            "estimated_additional_bytes": 123,
            "minimum_free_reserve_bytes": sensitivity.MIN_FREE_BYTES,
            "required_free_bytes": sensitivity.MIN_FREE_BYTES + 100,
        },
    )

    result = sensitivity._preflight(run_full=True, resume=True)
    assert result["case_count"] == 1
    assert result["disk"]["free_bytes"] < result["disk"]["required_free_bytes"]


def test_resume_preflight_rejects_symlinked_output_namespace(tmp_path, monkeypatch):
    target = tmp_path / "outside"
    target.mkdir()
    out = tmp_path / "sensitivity"
    out.symlink_to(target, target_is_directory=True)
    monkeypatch.setattr(sensitivity, "OUT", out)
    monkeypatch.setattr(sensitivity, "CHECKPOINT", out / "checkpoint.json")
    with pytest.raises(RuntimeError, match="symlinked"):
        sensitivity._preflight(run_full=True, resume=True)


def test_orphan_reconciliation_rejects_symlinked_case_directory(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    cases_dir = tmp_path / "cases"
    cases_dir.symlink_to(outside, target_is_directory=True)
    monkeypatch.setattr(sensitivity, "CASES_DIR", cases_dir)
    preflight = {"protocol": {"parameter_cases": [{"case_id": "baseline"}, {"case_id": "case_a"}]}}
    with pytest.raises(RuntimeError, match="symlinked case-output directory"):
        sensitivity._reconcile_orphans({}, preflight)


def test_max_t_monte_carlo_bracket_matches_binomial_order_statistics():
    from scipy.stats import binom

    values = np.arange(1_000, dtype=float)
    lower, upper = sensitivity._quantile_mc_bracket(values, 0.95)
    low_rank = max(1, int(binom.ppf(0.025, len(values), 0.95)))
    high_rank = min(len(values), int(binom.ppf(0.975, len(values), 0.95)) + 1)
    assert lower == values[low_rank - 1]
    assert upper == values[high_rank - 1]
    assert sensitivity._quantile_mc_bracket(np.zeros(1_000), 0.95) == (0.0, 0.0)


def test_direct_and_difference_in_differences_signs_are_explicit():
    baseline = _hourly_costs(28)
    alternate = _hourly_costs(
        28,
        {"adaptive_scenario": 0.01, "adaptive_q50_det": 0.03},
    )
    result = sensitivity.paired_sensitivity_bootstrap(
        baseline,
        {"case_sign": alternate},
        block_days=(7,),
        replicates=80,
        seed=23,
    )
    direct = result[
        (result.family == "policy_cost_change")
        & (result.policy == "adaptive_scenario")
    ].iloc[0]
    assert direct.point_total_difference_eur == pytest.approx(28 * 24 * 0.01)
    assert direct.negative_favors_case is True
    did = result[
        (result.family == "policy_contrast_change")
        & (result.policy_a == "adaptive_scenario")
        & (result.policy_b == "adaptive_q50_det")
    ].iloc[0]
    assert did.point_total_difference_eur == pytest.approx(28 * 24 * (0.01 - 0.03))
    assert did.negative_favors_policy_a_change is True
