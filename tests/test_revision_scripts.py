"""Artifact checks for the 2026-12-12 revision scripts.

These tests pin the committed outputs of src/build_omie_ledger.py,
src/revision_receding_horizon.py, and src/revision_unit_plausibility.py so a
reviewer running the suite detects any drift between the manuscript numbers
and the artifacts. They read committed CSVs only; the scripts themselves are
exercised by the README reproduction commands.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rows(rel):
    with open(ROOT / rel, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_omie_ledger_complete_and_exact():
    rows = _rows("data/external/omie_2023_price_ledger.csv")
    assert len(rows) == 8760
    assert all(r["exact_match"] == "1" for r in rows)
    assert rows[0]["dataset_timestamp"] == "2023-01-01 00:00:00"
    assert rows[-1]["dataset_timestamp"] == "2023-12-31 23:00:00"
    # DST delivery days: 23 periods on 2023-03-26, 25 on 2023-10-29.
    from collections import Counter

    per_day = Counter(r["omie_delivery_date"] for r in rows)
    assert per_day["2023-03-26"] == 23
    assert per_day["2023-10-29"] == 25
    assert sum(1 for v in per_day.values() if v == 24) == 363


def test_receding_horizon_summary_totals():
    rows = {r["policy"]: r for r in _rows(
        "results/revision/receding_horizon_summary.csv")}
    assert set(rows) == {"no_battery", "persistence_det", "adaptive_q50_det",
                         "adaptive_scenario", "clairvoyant_det"}
    for r in rows.values():
        assert int(r["hours"]) == 8569
        assert float(r["max_abs_balance_residual_kwh"]) < 1e-12
        assert float(r["max_min_cd_kw"]) == 0.0
    total = {k: float(v["modeled_total_cost_eur"]) for k, v in rows.items()}
    assert abs(total["persistence_det"] - 1446.19) < 0.01
    assert abs(total["adaptive_q50_det"] - 1461.34) < 0.01
    assert abs(total["adaptive_scenario"] - 1454.50) < 0.01
    assert abs(total["clairvoyant_det"] - 1428.09) < 0.01
    # Scenario policy beats its own median but trails persistence.
    assert total["adaptive_scenario"] < total["adaptive_q50_det"]
    assert total["persistence_det"] < total["adaptive_scenario"]


def test_unit_plausibility_bounds():
    vals = {r["quantity"]: float(r["value"]) for r in _rows(
        "results/revision/unit_plausibility.csv")}
    assert vals["n_hours"] == 8760
    assert vals["pv_raw_max"] == 5429
    assert abs(vals["pv_annual_energy_raw_div_1000"] - 6263.31) < 0.01
    assert abs(vals["load_annual_energy_raw_div_1000"] - 22024.9) < 0.05
    # Literal-kW reading is arithmetically excluded vs the 7.5 kW peak.
    assert vals["literal_kw_pv_max_over_7p5kw_peak"] > 700
    assert 0.7 < vals["pv_max_over_7p5kw_peak"] < 0.75
