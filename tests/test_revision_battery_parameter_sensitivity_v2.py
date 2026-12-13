from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_battery_parameter_sensitivity as sensitivity


def test_versioned_receding_baseline_manifest_and_artifacts_validate():
    manifest = sensitivity._verify_rh_v2_baseline()
    case = sensitivity.parameter_cases()[0]
    rows, costs = sensitivity._load_baseline_rh(case)

    assert manifest["version"] == "receding_horizon_deterministic_v2"
    assert manifest["panel"]["hours"] == 8569
    assert len(rows) == len(sensitivity.RH_POLICIES) == 5
    assert all(len(costs[policy]) == 8569 for policy in sensitivity.RH_POLICIES)
    assert all(row["artifact_source"] == "validated_v2_reference" for row in rows)


def test_v2_receding_bootstrap_reproduces_saved_reference():
    case = sensitivity.parameter_cases()[0]
    _, costs = sensitivity._load_baseline_rh(case)
    replay = sensitivity._bootstrap_rh(costs, case)
    reference = pd.read_csv(sensitivity.BASE_RH_BOOTSTRAP)
    reference["contrast"] = reference.policy_a.astype(str) + " - " + reference.policy_b.astype(str)
    joined = replay.merge(reference, on="contrast", suffixes=("_new", "_old"), validate="one_to_one")

    comparisons = (
        ("total_difference_eur", "total_diff_eur"),
        ("ci95_low_total_difference_eur", "ci95_lo_eur"),
        ("ci95_high_total_difference_eur", "ci95_hi_eur"),
        ("prob_a_cheaper_new", "prob_a_cheaper_old"),
    )
    assert len(joined) == len(sensitivity.RH_PAIRS)
    for new, old in comparisons:
        np.testing.assert_allclose(joined[new].to_numpy(float), joined[old].to_numpy(float), rtol=0.0, atol=1e-6)


def test_48_hour_sensitivity_replay_matches_v2_reference_costs():
    case = sensitivity.parameter_cases()[0]
    rh = sensitivity._rh_input_modules()
    inputs = rh.load_inputs()
    rows, costs = sensitivity._simulate_rh(case, inputs, max_hours=48, progress=False)
    reference = pd.read_csv(sensitivity.BASE_RH_HOURLY, nrows=48)

    assert len(rows) == len(sensitivity.RH_POLICIES) == 5
    for policy in sensitivity.RH_POLICIES:
        np.testing.assert_allclose(
            costs[policy], reference[f"{policy}_cost"].to_numpy(float), rtol=0.0, atol=1e-8
        )


def test_worker_daily_costs_keep_calendar_alignment_for_paired_bootstrap():
    dates = pd.date_range("2023-01-01", periods=14, freq="D")
    frame = pd.DataFrame(
        {
            "date": dates,
            "price": np.arange(1.0, 15.0),
            "grid": np.ones(14),
            "charge": np.full(14, 0.1),
            "discharge": np.zeros(14),
        }
    )
    rebuilt = sensitivity._daily_from_worker_payload(sensitivity._worker_daily_payload(frame))
    assert rebuilt.index.equals(sensitivity._daily_cost(frame).index)

    daily = {
        cell: pd.Series(np.arange(14, dtype=float) + i, index=dates)
        for i, cell in enumerate(sensitivity.CELL_IDS)
    }
    daily[sensitivity.CELL_IDS[0]] = rebuilt
    daily["stateful_rule"] = pd.Series(np.zeros(14), index=dates)
    _, rfa = sensitivity._modules_18cell()
    result = rfa.bootstrap_rows(daily, list(sensitivity.CELL_IDS), n_boot=8)
    assert len(result) == 102
    assert set(result["paired_days"]) == {14}
