from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import information_value_ablation as iva


def test_lp_constraints_and_simulation_invariants():
    d = iva.load_data()
    f = iva.forecast_at(d, iva.EVAL_START, "A1", True, "C1")
    action, status, _ = iva.solve_lp(f, iva.SOC0, iva.DEFAULT_DEG)
    assert status == "optimal"
    assert action[0] >= -1e-9 and action[1] >= -1e-9
    assert action[0] + action[1] <= iva.P_MAX + 1e-8
    row = iva.execute(d.loc[iva.EVAL_START], action, iva.SOC0)
    balance = row["grid"] + row["pv"] - row["curtail"] + row["discharge"] - row["load"] - row["charge"]
    assert abs(balance) <= 1e-9
    assert iva.SOC_MIN - 1e-9 <= row["soc"] <= iva.SOC_MAX + 1e-9
    assert row["charge"] * row["discharge"] <= 1e-12


def test_forecast_no_leakage_except_explicit_information():
    d = iva.load_data()
    idx = iva.EVAL_START + 37
    original = iva.forecast_at(d, idx, "A1", False, "C1")
    perturbed = d.copy()
    perturbed.loc[idx:, ["pv", "load", "price"]] += 123.456
    changed = iva.forecast_at(perturbed, idx, "A1", False, "C1")
    assert np.allclose(original[["pv", "load", "price"]], changed[["pv", "load", "price"]])

    # B1 is allowed to see only current PV/load, never current price under A1.
    b1 = iva.forecast_at(d, idx, "A1", True, "C1")
    perturbed2 = d.copy()
    perturbed2.loc[idx, ["pv", "load"]] += 5
    allowed = iva.forecast_at(perturbed2, idx, "A1", True, "C1")
    assert not np.allclose(
        b1.loc[0, ["pv", "load"]].to_numpy(dtype=float),
        allowed.loc[0, ["pv", "load"]].to_numpy(dtype=float),
    )
    assert b1.loc[0, "price"] == allowed.loc[0, "price"]


def test_price_publication_contract():
    d = iva.load_data()
    idx = iva.EVAL_START + 12
    ts = d.loc[idx, "date"]
    a2_before = iva.forecast_at(d, idx, "A2", False, "C1")
    # Before 13:00, next-day prices must not be used.
    next_day = ts.normalize() + pd.Timedelta(days=1)
    k = int((next_day - ts).total_seconds() // 3600)
    hist = iva.historical_hourly(d, ts)
    assert abs(a2_before.loc[k, "price"] - hist.loc[next_day.hour, "price"]) < 1e-12
    idx2 = int(d.index[(d.date == ts.normalize() + pd.Timedelta(hours=13))][0])
    a2_after = iva.forecast_at(d, idx2, "A2", False, "C1")
    ts2 = d.loc[idx2, "date"]
    next_day2 = ts2.normalize() + pd.Timedelta(days=1)
    k2 = int((next_day2 - ts2).total_seconds() // 3600)
    assert abs(a2_after.loc[k2, "price"] - d.loc[idx2 + k2, "price"]) < 1e-12
