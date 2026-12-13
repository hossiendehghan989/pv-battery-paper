from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_full_horizon_v3 as v3
import revision_receding_horizon_full_horizon_v3_battery_sensitivity as paired_helper
import revision_receding_horizon_full_horizon_v3_terminal_balanced as balanced


def test_terminal_bound_changes_only_each_scenario_terminal_soc():
    horizon = 2
    variables_per_scenario = 5 * horizon + 1
    bounds = [(0.0, None)] * (2 * variables_per_scenario)
    for scenario, start_soc in enumerate((0.8, 1.7)):
        offset = scenario * variables_per_scenario
        bounds[offset + 4 * horizon] = (start_soc, start_soc)
        bounds[offset + 5 * horizon] = (v3.solver.S_MIN, v3.solver.S_MAX)
    changed, targets = balanced._balanced_bounds(bounds, len(bounds), horizon)

    assert targets == [0.8, 1.7]
    assert len(changed) == len(bounds)
    for scenario, target in enumerate(targets):
        offset = scenario * variables_per_scenario
        terminal_index = offset + 5 * horizon
        assert changed[terminal_index] == (target, target)
    changed_indices = [index for index, (old, new) in enumerate(zip(bounds, changed)) if old != new]
    assert changed_indices == [5 * horizon, variables_per_scenario + 5 * horizon]
    assert bounds[5 * horizon] == (v3.solver.S_MIN, v3.solver.S_MAX)


def test_terminal_bound_requires_fixed_origin_soc():
    horizon = 2
    variables_per_scenario = 5 * horizon + 1
    bounds = [(0.0, None)] * variables_per_scenario
    bounds[4 * horizon] = (0.8, 1.0)
    with pytest.raises(ValueError, match="fixed bound"):
        balanced._balanced_bounds(bounds, len(bounds), horizon)


def test_terminal_solver_wrapper_restores_original_and_counts_scenario_checks(monkeypatch):
    solver = v3.solver
    original = solver.lexicographic_lp
    seen = {}

    def fake_lexicographic(primary, **kwargs):
        seen["bounds"] = list(kwargs["bounds"])
        vector = np.zeros(len(primary), dtype=float)
        for index, bound in enumerate(kwargs["bounds"]):
            if bound[0] is not None:
                vector[index] = float(bound[0])
        return SimpleNamespace(x=vector), {"synthetic": True}

    monkeypatch.setattr(solver, "lexicographic_lp", fake_lexicographic)
    stats = balanced._empty_terminal_stats()
    nvars = 2 * (5 * solver.H + 1)
    bounds = [(0.0, None)] * nvars
    for scenario, start_soc in enumerate((0.9, 1.6)):
        offset = scenario * (5 * solver.H + 1)
        bounds[offset + 4 * solver.H] = (start_soc, start_soc)
        bounds[offset + 5 * solver.H] = (solver.S_MIN, solver.S_MAX)

    with balanced._terminal_balance_solver(stats):
        solver.lexicographic_lp(np.zeros(nvars), bounds=bounds)
        assert seen["bounds"][5 * solver.H] == (0.9, 0.9)
        assert seen["bounds"][(5 * solver.H + 1) + 5 * solver.H] == (1.6, 1.6)
    assert solver.lexicographic_lp is fake_lexicographic
    assert stats == {"lp_plans": 1, "scenario_terminal_checks": 2, "max_terminal_gap_kwh": 0.0}
    monkeypatch.setattr(solver, "lexicographic_lp", original)


def _checkpoint_state() -> dict:
    header = balanced._header_bytes()
    return {
        "schema_version": balanced.SCHEMA,
        "status": "running",
        "protocol_sha256": "test-protocol",
        "protocol": {"source_sha256": balanced._source_hashes()},
        "header_bytes": len(header),
        "header_sha256": hashlib.sha256(header).hexdigest(),
        "chunks": [],
        "next_panel_offset": 0,
        "soc": {policy: float(v3.solver.SOC0) for policy in v3.POLICIES},
        "solver_diagnostics": {"lp_plans": 0},
        "terminal_constraint_stats": balanced._empty_terminal_stats(),
    }


def test_resume_truncates_only_uncommitted_tail_in_progress_file(tmp_path):
    progress = tmp_path / "progress.csv"
    progress.write_bytes(balanced._header_bytes() + b"uncommitted-tail\n")
    state = _checkpoint_state()
    frame = balanced._validate_progress(progress, state, "test-protocol")

    assert len(frame) == 0
    assert progress.read_bytes() == balanced._header_bytes()


def test_resume_rejects_a_tampered_committed_chunk(tmp_path):
    progress = tmp_path / "progress.csv"
    header = balanced._header_bytes()
    payload = b"invalid,committed,rows\n" * 24
    progress.write_bytes(header + payload)
    state = _checkpoint_state()
    state["chunks"] = [{
        "start_byte": len(header),
        "end_byte": len(header) + len(payload),
        "rows": 24,
        "sha256": "not-the-chunk-hash",
    }]
    state["next_panel_offset"] = 24
    state["solver_diagnostics"]["lp_plans"] = 24 * (len(v3.POLICIES) - 1)
    state["terminal_constraint_stats"]["lp_plans"] = state["solver_diagnostics"]["lp_plans"]
    state["terminal_constraint_stats"]["scenario_terminal_checks"] = 24 * 27
    with pytest.raises(RuntimeError, match="chunk hash mismatch"):
        balanced._validate_progress(progress, state, "test-protocol")
    assert progress.read_bytes() == header + payload


def test_resume_accepts_a_valid_complete_day_chunk(tmp_path):
    t = np.arange(v3.T_START, v3.T_START + 24, dtype=int)
    frame = pd.DataFrame({
        "t": t,
        "origin_index": t - 1,
        "timestamp": pd.date_range("2023-01-08", periods=24, freq="h"),
        "pv": 0.0,
        "load": 0.0,
        "price": 0.0,
        "forecast_version_pv": 1,
        "forecast_version_load": 1,
        "forecast_version_price": 1,
    })
    for policy in v3.POLICIES:
        for suffix in ("c", "d", "g", "q", "cost", "resid"):
            frame[f"{policy}_{suffix}"] = 0.0
        frame[f"{policy}_soc"] = v3.solver.SOC0
    frame = frame[balanced.HOURLY_COLUMNS]
    payload = frame.to_csv(index=False, header=False, float_format="%.10g", lineterminator="\n").encode("utf-8")
    header = balanced._header_bytes()
    progress = tmp_path / "progress.csv"
    progress.write_bytes(header + payload)
    state = _checkpoint_state()
    state["next_panel_offset"] = 24
    state["chunks"] = [{
        "start_byte": len(header),
        "end_byte": len(header) + len(payload),
        "rows": 24,
        "sha256": hashlib.sha256(payload).hexdigest(),
    }]
    state["solver_diagnostics"]["lp_plans"] = 24 * (len(v3.POLICIES) - 1)
    state["terminal_constraint_stats"]["lp_plans"] = state["solver_diagnostics"]["lp_plans"]
    state["terminal_constraint_stats"]["scenario_terminal_checks"] = 24 * 27

    restored = balanced._validate_progress(progress, state, "test-protocol")
    assert len(restored) == 24
    assert pd.to_datetime(restored.timestamp).equals(pd.to_datetime(frame.timestamp))
    for column in balanced.HOURLY_COLUMNS:
        if column == "timestamp":
            continue
        np.testing.assert_allclose(
            restored[column].to_numpy(dtype=float), frame[column].to_numpy(dtype=float),
            rtol=0.0, atol=1e-12, err_msg=column,
        )


def test_fresh_namespace_is_claimed_before_lock_and_initialized(tmp_path, monkeypatch):
    out = tmp_path / "terminal-balanced"
    work = out / "work"
    monkeypatch.setattr(balanced, "OUT", out)
    monkeypatch.setattr(balanced, "WORK", work)
    monkeypatch.setattr(balanced, "LOCK", out / ".runner.lock")
    monkeypatch.setattr(balanced, "PROGRESS_CSV", work / "progress_hourly.csv")
    monkeypatch.setattr(balanced, "CHECKPOINT", work / "checkpoint.json")
    monkeypatch.setattr(balanced, "FINAL", out / "final")
    out.mkdir()
    preflight = {
        "protocol_sha256": "test-protocol",
        "protocol": {"source_sha256": balanced._source_hashes()},
        "protected_snapshot": {},
    }

    with balanced._exclusive_run_lock():
        state = balanced._initialize_namespace(preflight, {"passed": True})

    assert state["status"] == "running"
    assert balanced.CHECKPOINT.is_file()
    assert balanced.PROGRESS_CSV.read_bytes() == balanced._header_bytes()


def _synthetic_cost_panel(days: int, offset: float = 0.0) -> pd.DataFrame:
    hours = days * 24
    frame = pd.DataFrame({"timestamp": pd.date_range("2023-01-08", periods=hours, freq="h")})
    day = np.repeat(np.arange(days, dtype=float), 24)
    hour = np.tile(np.arange(24, dtype=float), days)
    for index, policy in enumerate(v3.POLICIES):
        frame[f"{policy}_cost"] = index + 0.01 * day + 0.001 * hour + offset * (index + 1)
    return frame


def test_paired_bootstrap_has_complete_families_and_direct_change_sign():
    baseline = _synthetic_cost_panel(4)
    alternate = _synthetic_cost_panel(4, offset=0.02)
    paired = paired_helper.paired_sensitivity_bootstrap(
        baseline,
        {"terminal_balanced": alternate},
        block_days=(1, 2),
        replicates=80,
        seed=42,
    )

    assert len(paired) == (len(v3.POLICIES) + len(v3.CONTRASTS)) * 2
    assert set(paired.family) == {"policy_cost_change", "policy_contrast_change"}
    assert set(paired.block_days) == {1, 2}
    direct = paired[(paired.family == "policy_cost_change") & (paired.policy == "adaptive_scenario")]
    assert np.allclose(direct.point_total_difference_eur.to_numpy(float), 4 * 24 * 0.02 * (v3.POLICIES.index("adaptive_scenario") + 1))
    assert (paired.pointwise_percentile_95_lower_eur <= paired.pointwise_percentile_95_upper_eur).all()
    assert (paired.max_t_simultaneous_95_lower_eur <= paired.max_t_simultaneous_95_upper_eur).all()
