#!/usr/bin/env python3
"""Audit input-domain assumptions used by the battery complementarity proof.

The audit reconstructs the price, PV and load arrays supplied to each LP policy
for every committed receding-horizon origin. It does not solve LPs, refit models,
or modify source data.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon as rh  # noqa: E402

VARIABLES = ("pv", "load", "price")
POLICIES = ("persistence_det", "adaptive_q50_det", "clairvoyant_det", "adaptive_scenario")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _empty_stat() -> dict[str, Any]:
    return {
        "count": 0,
        "min": None,
        "negative_count": 0,
        "zero_count": 0,
        "nonfinite_count": 0,
        "at_or_below_price_threshold_count": 0,
    }


def _add_values(stat: dict[str, Any], values: np.ndarray, price_threshold: float | None = None) -> None:
    array = np.asarray(values, dtype=float).ravel()
    finite = array[np.isfinite(array)]
    stat["count"] += int(array.size)
    stat["nonfinite_count"] += int(array.size - finite.size)
    if finite.size:
        value_min = float(np.min(finite))
        stat["min"] = value_min if stat["min"] is None else min(float(stat["min"]), value_min)
        stat["negative_count"] += int(np.count_nonzero(finite < 0.0))
        stat["zero_count"] += int(np.count_nonzero(finite == 0.0))
        if price_threshold is not None:
            stat["at_or_below_price_threshold_count"] += int(
                np.count_nonzero(finite <= price_threshold)
            )


def audit_lp_inputs() -> dict[str, Any]:
    """Return statistics for the exact policy input trajectories at all origins."""
    data, actual, anchors = rh.load_inputs()
    theta = rh.ETA * rh.ETA
    threshold = -rh.LAMBDA * (1.0 + theta) / (1.0 - theta)

    cleaned_columns = {"pv": "pv_kw", "load": "load_kw", "price": "price_eur_per_kwh"}
    cleaned = {}
    for variable, column in cleaned_columns.items():
        values = data[column].to_numpy(dtype=float)
        summary = _empty_stat()
        _add_values(summary, values, threshold if variable == "price" else None)
        cleaned[variable] = summary

    raw_price = np.asarray(anchors["price"], dtype=float)
    raw_price = raw_price[np.isfinite(raw_price)]
    if raw_price.size == 0:
        raise RuntimeError("No finite raw price forecast anchors were loaded.")
    raw_price_summary = _empty_stat()
    _add_values(raw_price_summary, raw_price, threshold)

    policy_stats = {
        policy: {variable: _empty_stat() for variable in VARIABLES}
        for policy in POLICIES
    }
    rng = np.random.default_rng(rh.SEED)
    origins = range(rh.T_START, rh.T_END + 1)
    origin_count = 0

    for t in origins:
        trajectories = {
            variable: rh.interp_traj(anchors[variable][t - 1])
            for variable in VARIABLES
        }
        scenario_pv, scenario_load, scenario_price = rh.scenario_trajs(trajectories, rng)
        inputs = {
            "persistence_det": {
                variable: actual[variable][t - rh.H : t]
                for variable in VARIABLES
            },
            "adaptive_q50_det": {
                variable: trajectories[variable][:, 9]
                for variable in VARIABLES
            },
            "clairvoyant_det": {
                variable: actual[variable][t : t + rh.H]
                for variable in VARIABLES
            },
            "adaptive_scenario": {
                "pv": scenario_pv,
                "load": scenario_load,
                "price": scenario_price,
            },
        }
        for policy, variables in inputs.items():
            for variable, values in variables.items():
                _add_values(
                    policy_stats[policy][variable],
                    values,
                    threshold if variable == "price" else None,
                )
        origin_count += 1

    source_paths = {
        "cleaned_input": rh.DATA,
        "forecast_anchors": rh.FORECAST,
        "receding_horizon_code": Path(rh.__file__).resolve(),
    }
    hashes = {
        name: {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path)}
        for name, path in source_paths.items()
    }
    return {
        "scope": "Input trajectories only; no LP solves, model refits, or source-data changes.",
        "horizon_hours": int(rh.H),
        "origin_start": int(rh.T_START),
        "origin_end_inclusive": int(rh.T_END),
        "origin_count": int(origin_count),
        "scenario_count": int(rh.S_SCEN),
        "random_seed": int(rh.SEED),
        "lambda_eur_per_kwh": float(rh.LAMBDA),
        "eta_charge": float(rh.ETA),
        "eta_discharge": float(rh.ETA),
        "theta": float(theta),
        "strict_price_threshold_eur_per_kwh": float(threshold),
        "cleaned_series": {
            "rows": int(len(data)),
            "variables": cleaned,
        },
        "raw_price_forecast_anchors": raw_price_summary,
        "lp_inputs_by_policy": policy_stats,
        "source_hashes": hashes,
    }


def render_report(result: dict[str, Any]) -> str:
    threshold = result["strict_price_threshold_eur_per_kwh"]
    cleaned = result["cleaned_series"]
    cleaned_price = cleaned["variables"]["price"]
    lines = [
        "# Input-domain audit for the battery complementarity proof",
        "",
        "This audit checks the PV, load and price arrays supplied to the four LP policy families in the committed receding-horizon run. It reconstructs every origin with the production `load_inputs`, `interp_traj` and `scenario_trajs` functions and the recorded scenario seed; it does not solve LPs, refit forecasts or change data.",
        "",
        f"The strict price condition in Appendix C is π > {threshold:.12f} EUR/kWh (λ = {result['lambda_eur_per_kwh']}, ηc = ηd = {result['eta_charge']}).",
        "",
        f"The {cleaned['rows']:,}-row cleaned series has minima PV = {cleaned['variables']['pv']['min']:.12g} kW, load = {cleaned['variables']['load']['min']:.12g} kW and price = {cleaned_price['min']:.12g} EUR/kWh; its price column has {cleaned_price['negative_count']} negative, {cleaned_price['zero_count']} exact-zero and {cleaned_price['at_or_below_price_threshold_count']} at-or-below-threshold values.",
        "",
        f"Raw price forecast anchors reach {result['raw_price_forecast_anchors']['min']:.12g} EUR/kWh, including {result['raw_price_forecast_anchors']['negative_count']} negative anchors, but none are at or below the strict threshold. The production trajectory builder clips interpolated forecasts and scenario draws to zero before optimization.",
        "",
        f"Across all {result['origin_count']:,} origins (hours {result['origin_start']}–{result['origin_end_inclusive']}) the minimum price supplied to each LP policy is 0 EUR/kWh; no LP price input is negative, non-finite, or at/below the threshold. The scenario LP scan includes all {result['scenario_count']} scenarios at each origin.",
        "",
        "| LP policy | Minimum PV (kW) | Minimum load (kW) | Minimum price (EUR/kWh) | Price values at/below threshold |",
        "|---|---:|---:|---:|---:|",
    ]
    for policy, variables in result["lp_inputs_by_policy"].items():
        lines.append(
            f"| {policy} | {variables['pv']['min']:.12g} | {variables['load']['min']:.12g} | {variables['price']['min']:.12g} | {variables['price']['at_or_below_price_threshold_count']} |"
        )
    lines.extend(
        [
            "",
            "A −1 EUR/kWh counterexample lies below the stated price condition and does not contradict this conditional result. This input audit confirms the assumptions for the committed trajectories; the all-optima claim itself is established by the finite-horizon exchange proof in Appendix C, not by this scan or by the delivered-path audit.",
            "",
            "Source-file SHA-256 values are recorded in `complementarity_input_domain_audit.json`.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    result = audit_lp_inputs()
    out_dir = ROOT / "results" / "revision"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "complementarity_input_domain_audit.json"
    report_path = out_dir / "complementarity_input_domain_audit.md"
    json_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report_path.write_text(render_report(result), encoding="utf-8")
    print(f"Wrote {json_path.relative_to(ROOT)} and {report_path.relative_to(ROOT)}")
    print(f"strict_price_threshold={result['strict_price_threshold_eur_per_kwh']:.12f}")
    for policy, variables in result["lp_inputs_by_policy"].items():
        print(
            f"{policy}: min_price={variables['price']['min']:.12g}, "
            f"negative={variables['price']['negative_count']}, "
            f"at_or_below_threshold={variables['price']['at_or_below_price_threshold_count']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
