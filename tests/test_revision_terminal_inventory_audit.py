from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_terminal_inventory_audit as audit


def test_frozen_v3_inventory_gaps_are_hash_verified_and_accounted():
    manifest, rows, hashes = audit.load_audit()
    by_policy = {row["policy"]: row for row in rows}

    assert manifest["version"] == "receding_horizon_full_horizon_v3"
    assert len(rows) == 9
    assert hashes["manifest.json"] == audit.PINNED_V3_MANIFEST_SHA256
    assert len([row for row in rows if row["policy"] != "no_battery" and row["initial_minus_end_soc_kwh"] > 0.95]) == 7
    assert by_policy["no_battery"]["initial_minus_end_soc_kwh"] == 0.0
    assert by_policy["no_battery"]["no_battery_minus_policy_modeled_cost_eur"] == 0.0
    assert "placeholder" in by_policy["no_battery"]["path_type"]
    assert by_policy["target_hour_persistence_det"]["initial_minus_end_soc_kwh"] == pytest.approx(0.96, abs=1e-6)
    assert by_policy["origin_persistence_det"]["initial_minus_end_soc_kwh"] == pytest.approx(0.145305313, abs=1e-8)
    assert by_policy["adaptive_scenario"]["no_battery_minus_policy_modeled_cost_eur"] == pytest.approx(28.586937, abs=1e-6)


def test_accounting_rows_keep_no_battery_placeholder_separate_from_physical_soc():
    summary = {
        "no_battery": {
            "hours": "1", "start_soc_kwh": "1.2", "end_soc_kwh": "1.2",
            "terminal_soc_change_kwh": "0", "modeled_total_cost_eur": "100",
            "charge_kwh": "0", "discharge_kwh": "0",
        },
        "battery": {
            "hours": "1", "start_soc_kwh": "1.2", "end_soc_kwh": "0.24",
            "terminal_soc_change_kwh": "-0.96", "modeled_total_cost_eur": "90",
            "charge_kwh": "0", "discharge_kwh": "0.912",
        },
    }
    hourly = {
        "no_battery": {"rows": 1, "last_soc_kwh": 1.2, "charge_kwh": 0.0, "discharge_kwh": 0.0, "modeled_total_cost_eur": 100.0},
        "battery": {"rows": 1, "last_soc_kwh": 0.24, "charge_kwh": 0.0, "discharge_kwh": 0.912, "modeled_total_cost_eur": 90.0},
    }

    rows = audit.build_accounting_rows(
        summary, hourly, policy_order=("no_battery", "battery"), initial_soc_kwh=1.2, eta=0.95
    )
    by_policy = {row["policy"]: row for row in rows}

    assert by_policy["no_battery"]["initial_minus_end_soc_kwh"] == 0.0
    assert "no physical battery" in by_policy["no_battery"]["path_type"]
    assert by_policy["battery"]["initial_minus_end_soc_kwh"] == pytest.approx(0.96)
    assert by_policy["battery"]["no_battery_minus_policy_modeled_cost_eur"] == pytest.approx(10.0)


def test_accounting_rejects_terminal_soc_that_does_not_match_saved_flows():
    summary = {
        "no_battery": {
            "hours": "1", "start_soc_kwh": "1.2", "end_soc_kwh": "1.2",
            "terminal_soc_change_kwh": "0", "modeled_total_cost_eur": "100",
            "charge_kwh": "0", "discharge_kwh": "0",
        },
        "battery": {
            "hours": "1", "start_soc_kwh": "1.2", "end_soc_kwh": "0.5",
            "terminal_soc_change_kwh": "-0.7", "modeled_total_cost_eur": "90",
            "charge_kwh": "0", "discharge_kwh": "0",
        },
    }
    hourly = {
        "no_battery": {"rows": 1, "last_soc_kwh": 1.2, "charge_kwh": 0.0, "discharge_kwh": 0.0, "modeled_total_cost_eur": 100.0},
        "battery": {"rows": 1, "last_soc_kwh": 0.5, "charge_kwh": 0.0, "discharge_kwh": 0.0, "modeled_total_cost_eur": 90.0},
    }

    with pytest.raises(AssertionError, match="aggregate SOC transition"):
        audit.build_accounting_rows(
            summary, hourly, policy_order=("no_battery", "battery"), initial_soc_kwh=1.2, eta=0.95
        )
