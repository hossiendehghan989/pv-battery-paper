#!/usr/bin/env python3
"""Independent, read-only verification of supplied baseline artifacts.

The script writes exclusively below v5/baseline. It neither calls the historical
pipelines nor modifies any delivered results.
"""
from __future__ import annotations

import json
import argparse
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V5 = ROOT / "v5"
OUT = V5 / "baseline" / "baseline_metrics.json"
FORECAST = ROOT / "results" / "step2c" / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"
DATA = ROOT / "data" / "cleaned_2023_hourly.csv"
TRAJECTORIES = ROOT / "results" / "information_value_ablation_final"

LEVELS = {"50": ("q25", "q75", 0.50), "80": ("q10", "q90", 0.80), "90": ("q05", "q95", 0.90)}
CELLS = [f"A{a}B{b}C{c}" for a, b, c in product((1, 2, 3), (0, 1), (1, 2, 3))]
INPUT_EQUALITY_TOL = 1e-12
PHYSICAL_FEASIBILITY_TOL = 1e-8


def check_forecasts() -> dict:
    df = pd.read_csv(FORECAST, parse_dates=["target_timestamp", "origin_timestamp"])
    required = 3 * 4 * 8592
    out: list[dict] = []
    for (variable, horizon), group in df.groupby(["variable", "horizon_h"], sort=True):
        assert len(group) == 8592, (variable, horizon, len(group))
        assert (group["target_index"] - group["origin_index"] == horizon).all()
        assert (group["target_timestamp"] - group["origin_timestamp"] == pd.Timedelta(hours=int(horizon))).all()
        actual = group["actual"]
        for label, (lo, hi, nominal) in LEVELS.items():
            coverage = ((actual >= group[lo]) & (actual <= group[hi])).mean()
            deviation_pp = (coverage - nominal) * 100
            out.append(
                {
                    "variable": variable,
                    "horizon_h": int(horizon),
                    "nominal_level": label,
                    "n": int(len(group)),
                    "coverage": float(coverage),
                    "deviation_pp": float(deviation_pp),
                    "passes_3pp_rule": bool(abs(deviation_pp) <= 3),
                }
            )
    assert len(df) == required, len(df)
    return {
        "rows": int(len(df)),
        "checks": out,
        "n_checks": len(out),
        "all_pass_3pp": all(x["passes_3pp_rule"] for x in out),
        "max_abs_deviation_pp": max(abs(x["deviation_pp"]) for x in out),
    }


def check_trajectories() -> dict:
    data = pd.read_csv(DATA, parse_dates=["date"]).iloc[168:].reset_index(drop=True)
    results: list[dict] = []
    for cell in CELLS:
        path = TRAJECTORIES / f"{cell}.csv.gz"
        df = pd.read_csv(path, parse_dates=["date"])
        assert len(df) == len(data) == 8592, (cell, len(df))
        assert df["date"].equals(data["date"]), cell
        expected = data[["pv_kw", "load_kw", "price_eur_per_kwh"]].to_numpy(float)
        observed = df[["pv", "load", "price"]].to_numpy(float)
        assert np.allclose(observed, expected, rtol=0.0, atol=INPUT_EQUALITY_TOL), cell
        balance = df.grid + df.pv - df.curtail + df.discharge - df.load - df.charge
        previous_soc = pd.concat([pd.Series([1.2]), df.soc.iloc[:-1].reset_index(drop=True)], ignore_index=True)
        soc_residual = df.soc.reset_index(drop=True) - previous_soc - 0.95 * df.charge.reset_index(drop=True) + df.discharge.reset_index(drop=True) / 0.95
        results.append(
            {
                "cell": cell,
                "rows": int(len(df)),
                "all_solver_status_optimal": bool((df.solver_status == "optimal").all()),
                "max_abs_energy_balance_residual_kwh": float(balance.abs().max()),
                "max_abs_soc_transition_residual_kwh": float(soc_residual.abs().max()),
                "max_charge_discharge_overlap_kw": float(pd.concat([df.charge, df.discharge], axis=1).min(axis=1).max()),
                "max_charge_plus_discharge_excess_kw": float((df.charge + df.discharge - 2.4).clip(lower=0).max()),
            }
        )
    aggregate = {
        "n_cells": len(results),
        "cells": results,
        "all_optimal": all(x["all_solver_status_optimal"] for x in results),
        "max_abs_energy_balance_residual_kwh": max(x["max_abs_energy_balance_residual_kwh"] for x in results),
        "max_abs_soc_transition_residual_kwh": max(x["max_abs_soc_transition_residual_kwh"] for x in results),
        "max_charge_discharge_overlap_kw": max(x["max_charge_discharge_overlap_kw"] for x in results),
        "max_charge_plus_discharge_excess_kw": max(x["max_charge_plus_discharge_excess_kw"] for x in results),
    }
    assert aggregate["all_optimal"]
    assert aggregate["max_abs_energy_balance_residual_kwh"] <= PHYSICAL_FEASIBILITY_TOL
    assert aggregate["max_abs_soc_transition_residual_kwh"] <= PHYSICAL_FEASIBILITY_TOL
    assert aggregate["max_charge_discharge_overlap_kw"] <= PHYSICAL_FEASIBILITY_TOL
    assert aggregate["max_charge_plus_discharge_excess_kw"] <= PHYSICAL_FEASIBILITY_TOL
    return aggregate


def main(output: Path = OUT) -> None:
    forecast = check_forecasts()
    trajectory = check_trajectories()
    payload = {
        "scope": "Independent read-only v5 check of supplied forecast export and 18 serialized LP trajectories.",
        "forecast": forecast,
        "trajectories": trajectory,
        "input_equality_tolerance": INPUT_EQUALITY_TOL,
        "physical_feasibility_tolerance": PHYSICAL_FEASIBILITY_TOL,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "forecast_checks": forecast["n_checks"],
        "all_forecast_checks_pass": forecast["all_pass_3pp"],
        "max_forecast_deviation_pp": forecast["max_abs_deviation_pp"],
        "cells": trajectory["n_cells"],
        "all_cells_optimal": trajectory["all_optimal"],
        "max_balance_residual": trajectory["max_abs_energy_balance_residual_kwh"],
        "max_soc_residual": trajectory["max_abs_soc_transition_residual_kwh"],
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT, help="JSON output path; use a temporary path for a non-mutating audit.")
    args = parser.parse_args()
    main(args.out)
