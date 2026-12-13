#!/usr/bin/env python3
"""Conditional battery-parameter sensitivity for the frozen 2023 dispatch study.

Reuses committed baseline trajectories and re-optimizes the existing 18-cell
information ablation and five-policy receding-horizon experiment under a bounded
one-factor-at-a-time grid. Forecasts, data, information sets, objective,
throughput coefficient, scenario seed, and execution rules are held fixed. The
script writes only new aggregate outputs under results/revision/; historical
hourly artifacts are read but never overwritten.

Run from the repository root:
    python3 src/revision_battery_parameter_sensitivity.py --workers 4

A JSON checkpoint is updated after each completed parameter case and enables a
safe resume if a long run is interrupted. It is removed only after final output
counts and hashes validate.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
REV = ROOT / "results" / "revision"
LAMBDA = 0.01
CELL_IDS = tuple(f"A{a}B{b}C{c}" for a in (1, 2, 3) for b in (0, 1) for c in (1, 2, 3))
BASELINE_METHODS = ("stateful_rule", "no_battery")
RH_POLICIES = ("no_battery", "persistence_det", "adaptive_q50_det", "adaptive_scenario", "clairvoyant_det")
RH_PAIRS = (
    ("adaptive_scenario", "adaptive_q50_det"),
    ("adaptive_q50_det", "persistence_det"),
    ("adaptive_scenario", "persistence_det"),
    ("adaptive_q50_det", "no_battery"),
    ("adaptive_scenario", "no_battery"),
    ("persistence_det", "no_battery"),
    ("clairvoyant_det", "adaptive_scenario"),
    ("clairvoyant_det", "adaptive_q50_det"),
)
BOOTSTRAP_18_REPLICATES = 5_000
BOOTSTRAP_RH_REPLICATES = 2_000
BOOTSTRAP_BLOCK_DAYS_18 = (7, 14)
BOOTSTRAP_BLOCK_HOURS_RH = 168
RH_SEED = 20261212

BASE18 = ROOT / "results" / "information_value_ablation_final"
BASE18_MANIFEST = BASE18 / "manifest.json"
BASE18_SUMMARY = BASE18 / "summary_18_cells_and_baselines.csv"
BASE18_BOOTSTRAP = BASE18 / "paired_moving_block_bootstrap.csv"
BASE_RH_V2 = REV / "receding_horizon_lexicographic_v2"
BASE_RH_MANIFEST = BASE_RH_V2 / "manifest.json"
BASE_RH_SUMMARY = BASE_RH_V2 / "receding_horizon_summary.csv"
BASE_RH_HOURLY = BASE_RH_V2 / "receding_horizon_hourly.csv"
BASE_RH_BOOTSTRAP = BASE_RH_V2 / "receding_horizon_bootstrap.csv"
BASE_RH_DESIGN = BASE_RH_V2 / "design.md"
DATA = ROOT / "data" / "cleaned_2023_hourly.csv"
FORECAST = ROOT / "results" / "step2c" / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"

OUTPUTS = {
    "summary": REV / "battery_parameter_sensitivity_v2_summary.csv",
    "bootstrap_18cell": REV / "battery_parameter_sensitivity_v2_18cell_bootstrap.csv",
    "bootstrap_receding": REV / "battery_parameter_sensitivity_v2_receding_bootstrap.csv",
    "audit": REV / "battery_parameter_sensitivity_v2_audit.md",
    "manifest": REV / "battery_parameter_sensitivity_v2_manifest.json",
}
CHECKPOINT = REV / ".battery_parameter_sensitivity_v2_aligned_checkpoint.json"

_WORKER_DATA: pd.DataFrame | None = None
_WORKER_IVA: Any = None
_WORKER_RFA: Any = None
_BASELINE_DATA_REPLAY_VALIDATED = False


def parameter_cases() -> list[dict[str, Any]]:
    """Return the predeclared OAT grid plus one separate capacity-power case."""
    baseline = {
        "capacity_kwh": 2.4,
        "power_kw": 2.4,
        "eta_charge": 0.95,
        "eta_discharge": 0.95,
        "soc_min_fraction": 0.10,
        "soc_max_fraction": 0.90,
        "initial_soc_fraction": 0.50,
        "lambda_eur_per_kwh": LAMBDA,
    }

    def case(case_id: str, label: str, design: str, note: str, **changes: Any) -> dict[str, Any]:
        item = {**baseline, **changes}
        item.update(case_id=case_id, label=label, design=design, note=note)
        validate_case(item)
        return item

    return [
        case("baseline", "Reference", "reference", "Committed 2.4 kWh / 2.4 kW parameterization."),
        case("capacity_1p2", "Capacity 1.2 kWh", "capacity OAT", "Capacity-only low stress; power remains 2.4 kW.", capacity_kwh=1.2),
        case("capacity_7p2", "Capacity 7.2 kWh", "capacity OAT", "Three-unit capacity interpretation; aggregate power remains 2.4 kW.", capacity_kwh=7.2),
        case("power_1p2", "Power 1.2 kW", "power OAT", "Aggregate c+d limit at half the reference power.", power_kw=1.2),
        case("power_4p8", "Power 4.8 kW", "power OAT", "Aggregate c+d limit at twice the reference power.", power_kw=4.8),
        case("efficiency_0p90", "ηc=ηd=0.90", "symmetric efficiency OAT", "One-way charge and discharge efficiencies vary together.", eta_charge=0.90, eta_discharge=0.90),
        case("efficiency_0p98", "ηc=ηd=0.98", "symmetric efficiency OAT", "One-way charge and discharge efficiencies vary together.", eta_charge=0.98, eta_discharge=0.98),
        case("soc_5_95", "SOC window 5–95%", "SOC-window OAT", "Bounds are fractions of capacity; initial SOC remains 50%.", soc_min_fraction=0.05, soc_max_fraction=0.95),
        case("soc_20_80", "SOC window 20–80%", "SOC-window OAT", "Bounds are fractions of capacity; initial SOC remains 50%.", soc_min_fraction=0.20, soc_max_fraction=0.80),
        case("capacity_power_7p2", "7.2 kWh / 7.2 kW", "coupled structural stress", "Three-unit 1C-style scaling is an unverified scenario, not a sourced power rating.", capacity_kwh=7.2, power_kw=7.2),
    ]


def validate_case(case: dict[str, Any]) -> None:
    cap = float(case["capacity_kwh"])
    power = float(case["power_kw"])
    eta_c = float(case["eta_charge"])
    eta_d = float(case["eta_discharge"])
    lo = float(case["soc_min_fraction"])
    hi = float(case["soc_max_fraction"])
    initial = float(case["initial_soc_fraction"])
    if cap <= 0 or power <= 0:
        raise ValueError("capacity and aggregate power must be positive")
    if not (0 < eta_c <= 1 and 0 < eta_d <= 1):
        raise ValueError("charge and discharge efficiencies must lie in (0, 1]")
    if not (0 <= lo < initial < hi <= 1):
        raise ValueError("SOC fractions must satisfy 0 <= min < initial < max <= 1")
    if not math.isclose(float(case["lambda_eur_per_kwh"]), LAMBDA, abs_tol=1e-15):
        raise ValueError("this sensitivity holds the declared throughput proxy fixed")
    if not math.isclose(eta_c, eta_d, abs_tol=1e-15):
        raise ValueError("the declared grid varies symmetric charge/discharge efficiency only")


def soc_values(case: dict[str, Any]) -> dict[str, float]:
    validate_case(case)
    cap = float(case["capacity_kwh"])
    return {
        "soc_min_kwh": cap * float(case["soc_min_fraction"]),
        "soc_max_kwh": cap * float(case["soc_max_fraction"]),
        "initial_soc_kwh": cap * float(case["initial_soc_fraction"]),
    }


def _case_columns(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "case_id": case["case_id"],
        "case_label": case["label"],
        "design": case["design"],
        "capacity_kwh": float(case["capacity_kwh"]),
        "power_kw": float(case["power_kw"]),
        "eta_charge": float(case["eta_charge"]),
        "eta_discharge": float(case["eta_discharge"]),
        "soc_min_fraction": float(case["soc_min_fraction"]),
        "soc_max_fraction": float(case["soc_max_fraction"]),
        "initial_soc_fraction": float(case["initial_soc_fraction"]),
        **soc_values(case),
        "lambda_eur_per_kwh": LAMBDA,
        "case_note": case["note"],
    }


def _with_case(row: dict[str, Any], case: dict[str, Any], study: str) -> dict[str, Any]:
    return {**_case_columns(case), "study": study, **row}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_rh_v2_baseline() -> dict[str, Any]:
    if not BASE_RH_MANIFEST.exists():
        raise FileNotFoundError(f"missing validated v2 baseline manifest: {BASE_RH_MANIFEST}")
    manifest = json.loads(BASE_RH_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("version") != "receding_horizon_deterministic_v2":
        raise RuntimeError("receding-horizon sensitivity requires the deterministic v2 baseline")
    if manifest.get("historical_artifacts_unchanged") is not True:
        raise RuntimeError("v2 baseline does not certify unchanged historical artifacts")
    if int(manifest.get("panel", {}).get("hours", 0)) != 8569:
        raise RuntimeError("unexpected v2 receding-horizon panel length")
    diagnostics = manifest.get("diagnostics", {})
    tol = manifest.get("primary_objective_tolerance", {})
    allowed_gap = float(diagnostics.get("max_primary_tolerance_eur", float("inf"))) + float(tol.get("solver_feasibility_slack_eur", 0.0))
    if float(diagnostics.get("max_primary_objective_gap_eur", float("inf"))) > allowed_gap + 1e-12:
        raise RuntimeError("v2 baseline primary-objective gap exceeds its declared cap plus solver slack")
    if float(diagnostics.get("max_nonanticipativity_action_gap_kw", float("inf"))) > 1e-8:
        raise RuntimeError("v2 baseline violates its first-action non-anticipativity tolerance")
    for relative, expected in manifest.get("input_hashes", {}).items():
        path = ROOT / relative
        if not path.exists() or sha256(path) != expected:
            raise RuntimeError(f"v2 baseline input hash mismatch: {relative}")
    for filename, item in manifest.get("outputs", {}).items():
        path = BASE_RH_V2 / filename
        if not path.exists() or sha256(path) != item["sha256"] or path.stat().st_size != int(item["bytes"]):
            raise RuntimeError(f"v2 baseline output hash/size mismatch: {filename}")
    for filename, expected in manifest.get("historical_artifacts_sha256_before_and_after", {}).items():
        path = REV / filename
        if not path.exists() or sha256(path) != expected:
            raise RuntimeError(f"historical receding-horizon artifact changed: {filename}")
    return manifest


def input_hashes() -> dict[str, str]:
    _verify_rh_v2_baseline()
    hashes = {
        "cleaned_2023_hourly_csv": sha256(DATA),
        "frozen_h01_h06_h12_h24_forecasts": sha256(FORECAST),
        "baseline_18cell_manifest": sha256(BASE18_MANIFEST),
        "baseline_18cell_summary": sha256(BASE18_SUMMARY),
        "baseline_18cell_bootstrap": sha256(BASE18_BOOTSTRAP),
        "baseline_receding_v2_manifest": sha256(BASE_RH_MANIFEST),
        "baseline_receding_v2_summary": sha256(BASE_RH_SUMMARY),
        "baseline_receding_v2_hourly": sha256(BASE_RH_HOURLY),
        "baseline_receding_v2_bootstrap": sha256(BASE_RH_BOOTSTRAP),
        "baseline_receding_v2_design": sha256(BASE_RH_DESIGN),
        "receding_horizon_v2_solver": sha256(SRC / "revision_receding_horizon_lexicographic_v2.py"),
    }
    for method in (*CELL_IDS, *BASELINE_METHODS):
        hashes[f"baseline_18cell_hourly_{method}"] = sha256(BASE18 / f"{method}.csv.gz")
    return hashes


def _modules_18cell():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import run_final_ablation as rfa  # imports and installs the corrected LP/execution functions
    import information_value_ablation as iva
    return iva, rfa


def _apply_18cell_case(case: dict[str, Any], iva: Any, rfa: Any) -> None:
    b = soc_values(case)
    values = {
        "CAP": float(case["capacity_kwh"]),
        "P_MAX": float(case["power_kw"]),
        "ETA_C": float(case["eta_charge"]),
        "ETA_D": float(case["eta_discharge"]),
        "SOC_MIN": b["soc_min_kwh"],
        "SOC_MAX": b["soc_max_kwh"],
        "SOC0": b["initial_soc_kwh"],
    }
    for module in (iva, rfa):
        for key, value in values.items():
            setattr(module, key, value)
    iva.DEFAULT_DEG = LAMBDA


def _worker_init() -> None:
    global _WORKER_DATA, _WORKER_IVA, _WORKER_RFA
    _WORKER_IVA, _WORKER_RFA = _modules_18cell()
    _WORKER_DATA = _WORKER_IVA.load_data()


def _daily_cost(frame: pd.DataFrame) -> pd.Series:
    day = pd.to_datetime(frame["date"]).dt.normalize()
    cost = frame["price"].to_numpy(float) * frame["grid"].to_numpy(float)
    cost += LAMBDA * (frame["charge"].to_numpy(float) + frame["discharge"].to_numpy(float))
    return pd.Series(cost, index=day).groupby(level=0, sort=True).sum()


def _worker_daily_payload(frame: pd.DataFrame) -> dict[str, list[Any]]:
    daily = _daily_cost(frame)
    return {"dates": daily.index.strftime("%Y-%m-%d").tolist(), "costs": daily.to_numpy(float).tolist()}


def _daily_from_worker_payload(payload: dict[str, list[Any]]) -> pd.Series:
    dates = pd.DatetimeIndex(pd.to_datetime(payload["dates"])).normalize()
    costs = np.asarray(payload["costs"], dtype=float)
    if len(dates) != len(costs) or dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("worker daily-cost dates and values must be one-to-one and chronological")
    return pd.Series(costs, index=dates)


def _frame_checks(frame: pd.DataFrame, case: dict[str, Any], residual: float) -> dict[str, float]:
    b = soc_values(case)
    c = frame["charge"].to_numpy(float)
    d = frame["discharge"].to_numpy(float)
    soc = frame["soc"].to_numpy(float)
    grid = frame["grid"].to_numpy(float)
    curtail = frame["curtail"].to_numpy(float)
    pv = frame["pv"].to_numpy(float)
    load = frame["load"].to_numpy(float)
    no_export = max(0.0, float(-grid.min()), float((curtail - pv).max()),
                    float((d - np.maximum(0.0, load + c - pv)).max()))
    return {
        "max_power_excess_kw": max(0.0, float(np.max(c + d - float(case["power_kw"]))),),
        "max_soc_violation_kwh": max(0.0, b["soc_min_kwh"] - float(np.min(soc)), float(np.max(soc)) - b["soc_max_kwh"]),
        "max_balance_residual_kwh": float(residual),
        "max_simultaneous_charge_discharge_kw": float(np.max(np.minimum(c, d))),
        "max_no_export_violation_kw": no_export,
    }


def _trajectory_difference(current: pd.DataFrame, committed: pd.DataFrame) -> float:
    columns = ("pv", "load", "price", "charge", "discharge", "grid", "curtail", "soc")
    if len(current) != len(committed):
        raise AssertionError(f"trajectory row-count mismatch: {len(current)} vs {len(committed)}")
    if not np.array_equal(pd.to_datetime(current["date"]).to_numpy(), pd.to_datetime(committed["date"]).to_numpy()):
        raise AssertionError("trajectory timestamps differ from the committed reference")
    maximum = 0.0
    for column in columns:
        delta = float(np.max(np.abs(current[column].to_numpy(float) - committed[column].to_numpy(float))))
        maximum = max(maximum, delta)
    if maximum > 1e-8:
        raise AssertionError(f"trajectory differs from committed reference by {maximum} (absolute max)")
    return maximum


def _run_cell_worker(payload: tuple[Any, ...]) -> dict[str, Any]:
    global _WORKER_DATA, _WORKER_IVA, _WORKER_RFA
    if _WORKER_DATA is None or _WORKER_IVA is None or _WORKER_RFA is None:
        _worker_init()
    case, axes, *options = payload
    verify_committed = bool(options[0]) if options else False
    _apply_18cell_case(case, _WORKER_IVA, _WORKER_RFA)
    a, b, c = axes
    frame, summary = _WORKER_IVA.run_cell(_WORKER_DATA, f"A{a}", f"B{b}", f"C{c}", LAMBDA)
    if summary.get("solver_status_counts") != {"optimal": len(_WORKER_DATA) - _WORKER_IVA.EVAL_START}:
        raise AssertionError(f"non-optimal solver status in A{a}B{b}C{c}")
    checks = _frame_checks(frame, case, float(summary["max_energy_balance_residual"]))
    if checks["max_power_excess_kw"] > 1e-7 or checks["max_soc_violation_kwh"] > 1e-7:
        raise AssertionError(f"physical constraint failed in A{a}B{b}C{c}: {checks}")
    if checks["max_balance_residual_kwh"] > 1e-8 or checks["max_simultaneous_charge_discharge_kw"] > 1e-7:
        raise AssertionError(f"balance/complementarity check failed in A{a}B{b}C{c}: {checks}")
    if checks["max_no_export_violation_kw"] > 1e-8:
        raise AssertionError(f"no-export check failed in A{a}B{b}C{c}: {checks}")
    row = {k: v for k, v in summary.items() if k != "solver_status_counts"}
    row.update(
        policy=f"A{a}B{b}C{c}",
        modeled_total_cost_eur=float(summary["total_cost_eur"]),
        start_soc_kwh=soc_values(case)["initial_soc_kwh"],
        terminal_soc_kwh=float(frame["soc"].iloc[-1]),
        terminal_soc_change_kwh=float(frame["soc"].iloc[-1] - soc_values(case)["initial_soc_kwh"]),
        solver_status="optimal",
        solver_optimal_hours=int(len(frame)),
        artifact_source="reoptimized",
        **checks,
    )
    result = {"summary": row, **_worker_daily_payload(frame)}
    if verify_committed:
        ref = pd.read_csv(BASE18 / f"A{a}B{b}C{c}.csv.gz", parse_dates=["date"])
        result["max_hourly_reference_difference"] = _trajectory_difference(frame, ref)
    return result


def _summary_from_frame(frame: pd.DataFrame, row: dict[str, Any], case: dict[str, Any], source: str) -> dict[str, Any]:
    checks = _frame_checks(frame, case, float(row.get("max_energy_balance_residual", row.get("max_abs_balance_residual_kwh", 0.0))))
    start = soc_values(case)["initial_soc_kwh"]
    row = dict(row)
    if "modeled_total_cost_eur" not in row and "total_cost_eur" in row:
        row["modeled_total_cost_eur"] = float(row["total_cost_eur"])
    row.update(
        policy=str(row.get("method", row.get("policy"))),
        start_soc_kwh=start,
        terminal_soc_kwh=float(frame["soc"].iloc[-1]) if "soc" in frame else float(row.get("end_soc_kwh", start)),
        terminal_soc_change_kwh=(float(frame["soc"].iloc[-1]) - start) if "soc" in frame else float(row.get("end_soc_kwh", start)) - start,
        solver_status="committed_reference" if source == "committed_reference" else "not_applicable",
        solver_optimal_hours=int(row.get("hours", 0)) if source == "committed_reference" else 0,
        artifact_source=source,
        **checks,
    )
    if checks["max_no_export_violation_kw"] > 1e-8:
        raise AssertionError(f"no-export check failed for {row['policy']}: {checks}")
    return row


def _load_baseline_18(case: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, pd.Series]]:
    iva, rfa = _modules_18cell()
    _apply_18cell_case(case, iva, rfa)
    manifest = json.loads(BASE18_MANIFEST.read_text(encoding="utf-8"))
    battery = manifest["battery"]
    expected = {
        "capacity_kwh": 2.4,
        "power_kw": 2.4,
        "eta_charge": 0.95,
        "eta_discharge": 0.95,
        "soc_fraction_min": 0.10,
        "soc_fraction_max": 0.90,
        "initial_soc_fraction": 0.50,
    }
    for key, value in expected.items():
        if not math.isclose(float(battery[key]), value, abs_tol=1e-12):
            raise RuntimeError(f"committed 18-cell reference has unexpected {key}: {battery[key]}")
    source_hash = manifest.get("source_data_sha256")
    if source_hash != sha256(DATA) and not _BASELINE_DATA_REPLAY_VALIDATED:
        raise RuntimeError("manifest data hash differs; first validate all committed trajectories against the current cleaned input")
    summary = pd.read_csv(BASE18_SUMMARY).set_index("method")
    methods = (*CELL_IDS, *BASELINE_METHODS)
    if set(methods) - set(summary.index):
        raise RuntimeError("committed 18-cell summary is missing expected methods")
    rows: list[dict[str, Any]] = []
    daily: dict[str, pd.Series] = {}
    for method in methods:
        path = BASE18 / f"{method}.csv.gz"
        frame = pd.read_csv(path, parse_dates=["date"])
        if len(frame) != 8592:
            raise RuntimeError(f"committed hourly panel for {method} has {len(frame)} rows, expected 8592")
        item = summary.loc[method].to_dict()
        daily[method] = _daily_cost(frame)
        if not math.isclose(float(daily[method].sum()), float(item["total_cost_eur"]), rel_tol=0, abs_tol=1e-7):
            raise RuntimeError(f"committed hourly costs do not reproduce {method} total")
        item["method"] = method
        if method in CELL_IDS:
            item["solver_status"] = "committed_reference"
            item["solver_optimal_hours"] = int(item["hours"])
        else:
            item["solver_status"] = "not_applicable"
            item["solver_optimal_hours"] = 0
        rows.append(_summary_from_frame(frame, item, case, "committed_reference"))
    return rows, daily


def _run_18cell_case(case: dict[str, Any], workers: int) -> tuple[list[dict[str, Any]], dict[str, pd.Series]]:
    if case["case_id"] == "baseline":
        return _load_baseline_18(case)
    iva, rfa = _modules_18cell()
    _apply_18cell_case(case, iva, rfa)
    data = iva.load_data()
    axes = tuple((a, b, c) for a in (1, 2, 3) for b in (0, 1) for c in (1, 2, 3))
    result_by_name: dict[str, dict[str, Any]] = {}
    with ProcessPoolExecutor(max_workers=max(1, min(int(workers), len(axes))), initializer=_worker_init) as pool:
        futures = {
            pool.submit(_run_cell_worker, (case, abc)): f"A{abc[0]}B{abc[1]}C{abc[2]}"
            for abc in axes
        }
        for i, future in enumerate(as_completed(futures), start=1):
            name = futures[future]
            result_by_name[name] = future.result()
            print(f"[{case['case_id']}] 18-cell {i}/{len(axes)} complete: {name}", flush=True)
    rows: list[dict[str, Any]] = []
    daily: dict[str, pd.Series] = {}
    for method in CELL_IDS:
        result = result_by_name[method]
        rows.append(result["summary"])
        daily[method] = _daily_from_worker_payload(result)
    # Re-run the same simple/stateful baselines under the current bounds; no-battery remains an accounting comparator.
    _apply_18cell_case(case, iva, rfa)
    baseline_frames, baseline_summaries = iva.run_baselines(data, LAMBDA)
    for method in BASELINE_METHODS:
        frame = baseline_frames[method]
        item = next(x for x in baseline_summaries if x["method"] == method)
        row = _summary_from_frame(frame, item, case, "reoptimized" if method == "stateful_rule" else "accounting_reference")
        rows.append(row)
        daily[method] = _daily_cost(frame)
    expected_days = daily[CELL_IDS[0]].index
    for method, series in daily.items():
        if not series.index.equals(expected_days):
            raise AssertionError(f"daily-cost dates for {method} do not match the paired evaluation calendar")
    return rows, daily


def _apply_rh_case(case: dict[str, Any], rh: Any) -> None:
    b = soc_values(case)
    rh.CAP = float(case["capacity_kwh"])
    rh.PMAX = float(case["power_kw"])
    rh.ETA = float(case["eta_charge"])
    rh.S_MIN = b["soc_min_kwh"]
    rh.S_MAX = b["soc_max_kwh"]
    rh.SOC0 = b["initial_soc_kwh"]
    rh.LAMBDA = LAMBDA


def _rh_input_modules():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import revision_receding_horizon_lexicographic_v2 as rh
    return rh


def _summarize_rh_tracks(case: dict[str, Any], policies: tuple[str, ...], tracks: dict[str, dict[str, np.ndarray]], actual_price: np.ndarray, actual_pv: np.ndarray, actual_load: np.ndarray, start_soc: float, source: str) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:
    b = soc_values(case)
    rows: list[dict[str, Any]] = []
    costs: dict[str, np.ndarray] = {}
    for p in policies:
        z = tracks[p]
        soc_series = np.concatenate(([start_soc], z["soc"]))
        throughput = float((z["c"] + z["d"]).sum())
        energy_cost = float((actual_price * z["g"]).sum())
        no_export = max(0.0, float(-z["g"].min()), float((z["q"] - actual_pv).max()),
                        float((z["d"] - np.maximum(0.0, actual_load + z["c"] - actual_pv)).max()))
        row = {
            "policy": p,
            "hours": int(len(z["cost"])),
            "modeled_total_cost_eur": float(z["cost"].sum()),
            "energy_cost_eur": energy_cost,
            "throughput_proxy_eur": LAMBDA * throughput,
            "charge_kwh": float(z["c"].sum()),
            "discharge_kwh": float(z["d"].sum()),
            "throughput_kwh": throughput,
            "grid_import_kwh": float(z["g"].sum()),
            "curtailment_kwh": float(z["q"].sum()),
            "start_soc_kwh": float(start_soc),
            "end_soc_kwh": float(z["soc"][-1]),
            "terminal_soc_change_kwh": float(z["soc"][-1] - start_soc),
            "max_abs_balance_residual_kwh": float(np.abs(z["resid"]).max()),
            "max_soc_residual_kwh": float(np.abs(np.diff(soc_series) - (float(case["eta_charge"]) * z["c"] - z["d"] / float(case["eta_discharge"]))).max()),
            "max_min_cd_kw": float(np.minimum(z["c"], z["d"]).max()),
            "soc_min_kwh": float(soc_series.min()),
            "soc_max_kwh": float(soc_series.max()),
            "max_power_excess_kw": max(0.0, float((z["c"] + z["d"] - float(case["power_kw"])).max())),
            "max_soc_violation_kwh": max(0.0, b["soc_min_kwh"] - float(soc_series.min()), float(soc_series.max()) - b["soc_max_kwh"]),
            "max_no_export_violation_kw": no_export,
            "solver_status": "optimal" if source == "reoptimized" else "committed_reference",
            "solver_optimal_hours": int(len(z["cost"])) if source == "reoptimized" else 0,
            "artifact_source": source,
        }
        if not math.isclose(row["modeled_total_cost_eur"], energy_cost + LAMBDA * throughput, rel_tol=0, abs_tol=1e-7):
            raise AssertionError(f"cost components do not sum for receding policy {p}")
        if row["max_abs_balance_residual_kwh"] > 1e-8 or row["max_soc_residual_kwh"] > 1e-8:
            raise AssertionError(f"receding-horizon balance/SOC check failed for {p}: {row}")
        if row["max_power_excess_kw"] > 1e-7 or row["max_soc_violation_kwh"] > 1e-7:
            raise AssertionError(f"receding-horizon physical bound failed for {p}: {row}")
        if row["max_no_export_violation_kw"] > 1e-8:
            raise AssertionError(f"receding-horizon no-export check failed for {p}: {row}")
        if row["max_min_cd_kw"] > 1e-7:
            raise AssertionError(f"simultaneous charge/discharge detected for {p}")
        rows.append(row)
        costs[p] = z["cost"]
    return rows, costs


def _simulate_rh(case: dict[str, Any], inputs: tuple[Any, dict[str, np.ndarray], dict[str, np.ndarray]] | None = None, max_hours: int | None = None, progress: bool = False) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:
    rh = _rh_input_modules()
    _apply_rh_case(case, rh)
    data, actual, anchors = inputs if inputs is not None else rh.load_inputs()
    hours = list(range(rh.T_START, rh.T_END + 1))
    if max_hours is not None:
        if int(max_hours) < 1:
            raise ValueError("max_hours must be positive")
        hours = hours[: int(max_hours)]
    n = len(hours)
    lp_det = rh.build_lp(1)
    lp_scen = rh.build_lp(rh.S_SCEN)
    rng = np.random.default_rng(rh.SEED)
    policies = RH_POLICIES
    soc = {p: float(rh.SOC0) for p in policies}
    tracks = {p: {k: np.empty(n, dtype=float) for k in ("c", "d", "g", "q", "soc", "cost", "resid")} for p in policies}
    price_values = np.empty(n, dtype=float)
    pv_values = np.empty(n, dtype=float)
    load_values = np.empty(n, dtype=float)
    for i, t in enumerate(hours):
        pv_t, load_t, price_t = float(actual["pv"][t]), float(actual["load"][t]), float(actual["price"][t])
        price_values[i] = price_t
        pv_values[i] = pv_t
        load_values[i] = load_t
        traj = {v: rh.interp_traj(anchors[v][t - 1]) for v in anchors}
        q50 = {v: traj[v][:, 9][None, :] for v in traj}
        persist = {v: actual[v][t - 24 : t][None, :] for v in actual}
        clair = {v: actual[v][t : t + rh.H][None, :] for v in actual}
        plans = {
            "no_battery": (0.0, 0.0),
            "persistence_det": rh.solve_plan(persist["pv"], persist["load"], persist["price"], soc["persistence_det"], lp_det),
            "adaptive_q50_det": rh.solve_plan(q50["pv"], q50["load"], q50["price"], soc["adaptive_q50_det"], lp_det),
            "clairvoyant_det": rh.solve_plan(clair["pv"], clair["load"], clair["price"], soc["clairvoyant_det"], lp_det),
        }
        spv, sload, sprice = rh.scenario_trajs(traj, rng)
        plans["adaptive_scenario"] = rh.solve_plan(spv, sload, sprice, soc["adaptive_scenario"], lp_scen)
        for p in policies:
            ex = rh.execute(*plans[p], pv_t, load_t, price_t, soc[p])
            for key in ("c", "d", "g", "q", "cost", "resid"):
                tracks[p][key][i] = float(ex[key])
            tracks[p]["soc"][i] = float(ex["soc_next"])
            soc[p] = float(ex["soc_next"])
        if progress and (i + 1) % 1000 == 0:
            print(f"[{case['case_id']}] receding horizon {i+1}/{n} origins", flush=True)
    return _summarize_rh_tracks(case, policies, tracks, price_values, pv_values, load_values, soc_values(case)["initial_soc_kwh"], "reoptimized")


def _load_baseline_rh(case: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:
    manifest = _verify_rh_v2_baseline()
    if case["case_id"] != "baseline":
        raise ValueError("the v2 committed reference is valid only for the reference parameter case")
    summary = pd.read_csv(BASE_RH_SUMMARY).set_index("policy")
    hourly = pd.read_csv(BASE_RH_HOURLY)
    if len(hourly) != 8569:
        raise RuntimeError(f"unexpected v2 receding-horizon panel length: {len(hourly)}")
    expected_t = np.arange(int(manifest["panel"]["start_index"]), int(manifest["panel"]["end_index"]) + 1)
    if not np.array_equal(hourly["t"].to_numpy(int), expected_t):
        raise RuntimeError("v2 receding-horizon time indices do not match the manifest")
    if not np.array_equal(hourly["timestamp"].astype(str).to_numpy(), pd.to_datetime(hourly["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()):
        raise RuntimeError("v2 receding-horizon timestamps are not canonical hourly strings")
    b = soc_values(case)
    rows: list[dict[str, Any]] = []
    costs: dict[str, np.ndarray] = {}
    for p in RH_POLICIES:
        if p not in summary.index:
            raise RuntimeError(f"v2 receding-horizon summary is missing {p}")
        s = summary.loc[p].to_dict()
        z = {
            "c": hourly[f"{p}_c"].to_numpy(float),
            "d": hourly[f"{p}_d"].to_numpy(float),
            "g": hourly[f"{p}_g"].to_numpy(float),
            "q": hourly[f"{p}_q"].to_numpy(float),
            "soc": hourly[f"{p}_soc"].to_numpy(float),
            "cost": hourly[f"{p}_cost"].to_numpy(float),
            "resid": hourly[f"{p}_resid"].to_numpy(float),
        }
        costs[p] = z["cost"]
        soc_series = np.concatenate(([b["initial_soc_kwh"]], z["soc"]))
        row = {
            "policy": p,
            "hours": int(s["hours"]),
            "modeled_total_cost_eur": float(s["modeled_total_cost_eur"]),
            "energy_cost_eur": float(s["energy_cost_eur"]),
            "throughput_proxy_eur": float(s["throughput_proxy_eur"]),
            "charge_kwh": float(s["charge_kwh"]),
            "discharge_kwh": float(s["discharge_kwh"]),
            "throughput_kwh": float(s["throughput_kwh"]),
            "grid_import_kwh": float(s["grid_import_kwh"]),
            "curtailment_kwh": float(s["curtailment_kwh"]),
            "start_soc_kwh": float(b["initial_soc_kwh"]),
            "end_soc_kwh": float(s["end_soc_kwh"]),
            "terminal_soc_change_kwh": float(s["end_soc_kwh"] - b["initial_soc_kwh"]),
            "max_abs_balance_residual_kwh": float(s["max_abs_balance_residual_kwh"]),
            "max_soc_residual_kwh": float(np.abs(np.diff(soc_series) - (float(case["eta_charge"]) * z["c"] - z["d"] / float(case["eta_discharge"]))).max()),
            "max_min_cd_kw": float(s["max_min_cd_kw"]),
            "soc_min_kwh": float(s["soc_min_kwh"]),
            "soc_max_kwh": float(s["soc_max_kwh"]),
            "max_power_excess_kw": max(0.0, float((z["c"] + z["d"] - float(case["power_kw"])).max())),
            "max_soc_violation_kwh": max(0.0, b["soc_min_kwh"] - float(soc_series.min()), float(soc_series.max()) - b["soc_max_kwh"]),
            "max_no_export_violation_kw": max(0.0, float(-z["g"].min()),
                float((z["q"] - hourly["pv"].to_numpy(float)).max()),
                float((z["d"] - np.maximum(0.0, hourly["load"].to_numpy(float) + z["c"] - hourly["pv"].to_numpy(float))).max())),
            "solver_status": "validated_v2_reference",
            "solver_optimal_hours": 0,
            "artifact_source": "validated_v2_reference",
        }
        if not math.isclose(float(z["cost"].sum()), row["modeled_total_cost_eur"], rel_tol=0, abs_tol=1e-6):
            raise RuntimeError(f"v2 hourly costs do not reproduce receding policy {p}")
        if row["max_soc_residual_kwh"] > 1e-8 or row["max_power_excess_kw"] > 1e-7 or row["max_soc_violation_kwh"] > 1e-7 or row["max_no_export_violation_kw"] > 1e-8:
            raise RuntimeError(f"v2 baseline feasibility check failed for {p}")
        rows.append(row)
    return rows, costs


def _verify_rh_baseline_replay(rows: list[dict[str, Any]], costs: dict[str, np.ndarray], reference_rows: list[dict[str, Any]], reference_costs: dict[str, np.ndarray]) -> dict[str, Any]:
    ref = {row["policy"]: row for row in reference_rows}
    max_cost_difference = 0.0
    max_total_difference = 0.0
    for row in rows:
        p = row["policy"]
        if len(costs[p]) != len(reference_costs[p]):
            raise AssertionError(f"v2 receding baseline hourly length differs for {p}")
        hourly_difference = float(np.max(np.abs(costs[p] - reference_costs[p])))
        total_difference = float(row["modeled_total_cost_eur"] - ref[p]["modeled_total_cost_eur"])
        max_cost_difference = max(max_cost_difference, hourly_difference)
        max_total_difference = max(max_total_difference, abs(total_difference))
        if hourly_difference > 1e-8 or abs(total_difference) > 1e-5:
            raise RuntimeError(f"receding baseline replay differs from validated v2 {p}: hourly={hourly_difference}, total={total_difference}")
    return {
        "policies_matched": len(rows),
        "hours_each": int(len(next(iter(costs.values())))),
        "max_abs_hourly_cost_difference": max_cost_difference,
        "max_abs_total_cost_difference_eur": max_total_difference,
        "v2_hourly_serialization": "10 significant digits; row-wise differences within 1e-8 are accepted",
    }


def _bootstrap_18cell(daily: dict[str, pd.Series], case: dict[str, Any], n_boot: int = BOOTSTRAP_18_REPLICATES) -> pd.DataFrame:
    iva, rfa = _modules_18cell()
    _ = iva  # ensure the corrected-runner module is installed
    raw = rfa.bootstrap_rows(daily, list(CELL_IDS), n_boot=int(n_boot))
    raw = raw.rename(columns={
        "annualized_mean_difference_eur": "total_difference_eur_over_evaluation_period",
        "ci_low_eur_per_test_period": "ci_low_total_eur_over_evaluation_period",
        "ci_high_eur_per_test_period": "ci_high_total_eur_over_evaluation_period",
    })
    raw.insert(0, "study", "18cell")
    raw.insert(1, "case_id", case["case_id"])
    for key, value in _case_columns(case).items():
        if key not in raw:
            raw[key] = value
    return raw


def _bootstrap_rh(costs: dict[str, np.ndarray], case: dict[str, Any], n_boot: int = BOOTSTRAP_RH_REPLICATES) -> pd.DataFrame:
    n = len(next(iter(costs.values())))
    block = BOOTSTRAP_BLOCK_HOURS_RH
    nblocks = int(math.ceil(n / block))
    rng = np.random.default_rng(RH_SEED)
    reps = int(n_boot)
    point = {pair: float((costs[pair[0]] - costs[pair[1]]).sum()) for pair in RH_PAIRS}
    boot = {pair: np.empty(reps, dtype=float) for pair in RH_PAIRS}
    # Chunk the shared circular-index matrix to bound peak memory while preserving
    # the same RNG stream and paired block draws for every contrast.
    chunk = 200
    offsets = np.arange(block, dtype=np.int32)
    for start in range(0, reps, chunk):
        size = min(chunk, reps - start)
        starts = rng.integers(0, n, size=(size, nblocks))
        indices = ((starts[:, :, None] + offsets) % n).reshape(size, -1)[:, :n]
        for pair in RH_PAIRS:
            diff = costs[pair[0]] - costs[pair[1]]
            boot[pair][start : start + size] = diff[indices].sum(axis=1)
    rows = []
    for pair in RH_PAIRS:
        draws = boot[pair]
        rows.append({
            "study": "receding_horizon",
            "case_id": case["case_id"],
            "policy_a": pair[0],
            "policy_b": pair[1],
            "contrast": f"{pair[0]} - {pair[1]}",
            "hours": n,
            "total_difference_eur": point[pair],
            "ci95_low_total_difference_eur": float(np.percentile(draws, 2.5)),
            "ci95_high_total_difference_eur": float(np.percentile(draws, 97.5)),
            "prob_a_cheaper": float((draws < 0).mean()),
            "block_hours": block,
            "block_days": block // 24,
            "bootstrap_replicates": reps,
            "bootstrap_type": "paired circular moving blocks; common hourly indices across contrasts",
            **_case_columns(case),
        })
    return pd.DataFrame(rows)


def _verify_baseline_18_replay(workers: int) -> dict[str, Any]:
    global _BASELINE_DATA_REPLAY_VALIDATED
    iva, rfa = _modules_18cell()
    base = parameter_cases()[0]
    _apply_18cell_case(base, iva, rfa)
    data = iva.load_data()
    reference = pd.read_csv(BASE18_SUMMARY).set_index("method")
    axes = tuple((a, b, c) for a in (1, 2, 3) for b in (0, 1) for c in (1, 2, 3))
    differences: dict[str, float] = {}
    total_differences: dict[str, float] = {}
    replay_summaries: dict[str, dict[str, Any]] = {}
    started = time.time()
    with ProcessPoolExecutor(max_workers=max(1, min(int(workers), len(axes))), initializer=_worker_init) as pool:
        futures = {pool.submit(_run_cell_worker, (base, abc, True)): f"A{abc[0]}B{abc[1]}C{abc[2]}" for abc in axes}
        for i, future in enumerate(as_completed(futures), start=1):
            name = futures[future]
            result = future.result()
            replay = result["summary"]
            total_diff = float(replay["total_cost_eur"]) - float(reference.loc[name, "total_cost_eur"])
            if abs(total_diff) > 1e-8:
                raise RuntimeError(f"{name} baseline total differs from committed summary by {total_diff} EUR")
            differences[name] = float(result["max_hourly_reference_difference"])
            total_differences[name] = total_diff
            replay_summaries[name] = replay
            print(f"[baseline replay] {i}/{len(axes)} matched committed trajectory: {name}", flush=True)
    baseline_frames, baseline_summaries = iva.run_baselines(data, LAMBDA)
    for method in BASELINE_METHODS:
        frame = baseline_frames[method]
        ref_path = BASE18 / f"{method}.csv.gz"
        ref_frame = pd.read_csv(ref_path, parse_dates=["date"])
        differences[method] = _trajectory_difference(frame, ref_frame)
        replay = next(x for x in baseline_summaries if x["method"] == method)
        total_diff = float(replay["total_cost_eur"]) - float(reference.loc[method, "total_cost_eur"])
        if abs(total_diff) > 1e-8:
            raise RuntimeError(f"{method} baseline total differs from committed summary by {total_diff} EUR")
        total_differences[method] = total_diff
    if len(differences) != 20:
        raise AssertionError(f"expected 20 matched trajectories; found {len(differences)}")
    _BASELINE_DATA_REPLAY_VALIDATED = True
    a1 = reference.loc["A1B1C1"]
    manifest = json.loads(BASE18_MANIFEST.read_text(encoding="utf-8"))
    current_data_hash = sha256(DATA)
    return {
        "method": "all 18 cells plus stateful/no-battery baselines",
        "hours": 8592,
        "matched_reference_trajectories": len(differences),
        "max_abs_hourly_reference_difference": max(differences.values()),
        "replayed_total_eur": float(a1["total_cost_eur"] + total_differences["A1B1C1"]),
        "committed_total_eur": float(a1["total_cost_eur"]),
        "difference_eur": total_differences["A1B1C1"],
        "max_balance_residual_kwh": float(replay_summaries["A1B1C1"]["max_energy_balance_residual"]),
        "max_soc_residual_kwh": float(replay_summaries["A1B1C1"]["max_soc_residual_including_initial_state"]),
        "current_cleaned_data_sha256": current_data_hash,
        "manifest_source_data_sha256": manifest.get("source_data_sha256"),
        "manifest_source_data_hash_matches": manifest.get("source_data_sha256") == current_data_hash,
        "elapsed_seconds": round(time.time() - started, 3),
    }


def _verify_bootstrap_reproduction(bootstrap18: pd.DataFrame, bootstrap_rh: pd.DataFrame) -> dict[str, Any]:
    old18 = pd.read_csv(BASE18_BOOTSTRAP)
    left = bootstrap18.merge(old18, on=["contrast", "block_days"], suffixes=("_new", "_old"), validate="one_to_one")
    pairs18 = [
        ("mean_daily_difference_eur_new", "mean_daily_difference_eur_old"),
        ("total_difference_eur_over_evaluation_period", "annualized_mean_difference_eur"),
        ("ci_low_eur_per_day_new", "ci_low_eur_per_day_old"),
        ("ci_high_eur_per_day_new", "ci_high_eur_per_day_old"),
        ("ci_low_total_eur_over_evaluation_period", "ci_low_eur_per_test_period"),
        ("ci_high_total_eur_over_evaluation_period", "ci_high_eur_per_test_period"),
    ]
    max18 = 0.0
    for newcol, oldcol in pairs18:
        delta = np.max(np.abs(left[newcol].to_numpy(float) - left[oldcol].to_numpy(float)))
        max18 = max(max18, float(delta))
        if delta > 1e-8:
            raise RuntimeError(f"baseline 18-cell bootstrap replay mismatch in {newcol}: {delta}")
    oldrh = pd.read_csv(BASE_RH_BOOTSTRAP)
    oldrh["contrast"] = oldrh.policy_a.astype(str) + " - " + oldrh.policy_b.astype(str)
    leftrh = bootstrap_rh.merge(oldrh, on=["contrast"], suffixes=("_new", "_old"), validate="one_to_one")
    maxrh = 0.0
    for newcol, oldcol in (
        ("total_difference_eur", "total_diff_eur"),
        ("ci95_low_total_difference_eur", "ci95_lo_eur"),
        ("ci95_high_total_difference_eur", "ci95_hi_eur"),
        ("prob_a_cheaper_new", "prob_a_cheaper_old"),
    ):
        delta = np.max(np.abs(leftrh[newcol].to_numpy(float) - leftrh[oldcol].to_numpy(float)))
        maxrh = max(maxrh, float(delta))
        if delta > 1e-6:
            raise RuntimeError(f"baseline receding bootstrap replay mismatch in {newcol}: {delta}")
    return {"18cell_bootstrap_rows_checked": int(len(left)), "max_abs_18cell_bootstrap_difference": max18,
            "receding_bootstrap_rows_checked": int(len(leftrh)), "max_abs_receding_bootstrap_difference": maxrh}


def _native(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(v) for v in value]
    if isinstance(value, np.generic):
        return value.item()
    if value is None or isinstance(value, (str, bool, int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value
    return str(value)


def _write_checkpoint(checkpoint: dict[str, Any]) -> None:
    tmp = CHECKPOINT.with_suffix(".tmp")
    tmp.write_text(json.dumps(_native(checkpoint), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, CHECKPOINT)


def _load_checkpoint(code_hash: str, inputs: dict[str, str], resume: bool) -> dict[str, Any]:
    if CHECKPOINT.exists() and not resume:
        raise FileExistsError(f"checkpoint exists; resume it or archive it first: {CHECKPOINT}")
    if CHECKPOINT.exists():
        old = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        if old.get("source_code_sha256") != code_hash or old.get("input_hashes") != inputs:
            raise RuntimeError("checkpoint source/input hashes differ; refuse unsafe resume")
        return old
    return {"source_code_sha256": code_hash, "input_hashes": inputs, "completed_cases": {}}


def _case_results(case: dict[str, Any], workers: int, rh_inputs: tuple[Any, dict[str, np.ndarray], dict[str, np.ndarray]], progress: bool) -> dict[str, Any]:
    started = time.time()
    rows18, daily18 = _run_18cell_case(case, workers)
    bootstrap18 = _bootstrap_18cell(daily18, case)
    if case["case_id"] == "baseline":
        rh_reference_rows, rh_reference_costs = _load_baseline_rh(case)
        rh_rows, rh_costs = _simulate_rh(case, rh_inputs, progress=progress)
        receding_replay = _verify_rh_baseline_replay(rh_rows, rh_costs, rh_reference_rows, rh_reference_costs)
    else:
        rh_rows, rh_costs = _simulate_rh(case, rh_inputs, progress=progress)
        receding_replay = None
    bootstrap_rh = _bootstrap_rh(rh_costs, case)
    if case["case_id"] == "baseline":
        replay = _verify_bootstrap_reproduction(bootstrap18, bootstrap_rh)
    else:
        replay = None
    for row in rows18:
        row["study"] = "18cell"
        row.update(_case_columns(case))
    for row in rh_rows:
        row["study"] = "receding_horizon"
        row.update(_case_columns(case))
    return {
        "summary_rows": _native(rows18 + rh_rows),
        "bootstrap_18cell_rows": _native(bootstrap18.to_dict("records")),
        "bootstrap_receding_rows": _native(bootstrap_rh.to_dict("records")),
        "baseline_bootstrap_replay": replay,
        "baseline_receding_replay": receding_replay,
        "elapsed_seconds": round(time.time() - started, 2),
    }


def _rank_summary(summary: pd.DataFrame, cases: list[dict[str, Any]]) -> pd.DataFrame:
    out = summary.copy()
    out["rank_among_18_cells"] = np.nan
    out["best_overall_cell"] = ""
    out["best_implementable_cell"] = ""
    for case in cases:
        mask = (out.case_id == case["case_id"]) & (out.study == "18cell") & out.policy.isin(CELL_IDS)
        cells = out.loc[mask].sort_values(["modeled_total_cost_eur", "policy"], kind="stable")
        ranks = cells["modeled_total_cost_eur"].rank(method="min", ascending=True).astype(int)
        out.loc[cells.index, "rank_among_18_cells"] = ranks
        best_overall = str(cells.iloc[0].policy)
        implementable = cells[cells.policy.str.match(r"A[12]B[01]C[12]")]
        best_implementable = str(implementable.iloc[0].policy)
        out.loc[mask, "best_overall_cell"] = best_overall
        out.loc[mask, "best_implementable_cell"] = best_implementable
    out["rank_among_18_cells"] = out["rank_among_18_cells"].astype("Int64")
    return out


def _lookup_bootstrap(frame: pd.DataFrame, case_id: str, contrast: str, block_days: int | None = None) -> pd.Series:
    x = frame[(frame.case_id == case_id) & (frame.contrast == contrast)]
    if block_days is not None and "block_days" in x.columns:
        x = x[x.block_days.astype(int) == int(block_days)]
    if len(x) != 1:
        raise KeyError(f"expected one bootstrap row for {case_id}/{contrast}/{block_days}, got {len(x)}")
    return x.iloc[0]


def _build_audit(summary: pd.DataFrame, b18: pd.DataFrame, brh: pd.DataFrame, cases: list[dict[str, Any]], checks: dict[str, Any], hashes: dict[str, str]) -> str:
    lines = [
        "# Battery-parameter sensitivity under the frozen 2023 dispatch protocol",
        "",
        "This is a conditional model sensitivity, not a validation of the installed Porto battery. It re-optimizes the committed information-set LP and the five-policy receding-horizon design using the separately versioned deterministic v2 first-action tie-break, while holding the cleaned 2023 series, frozen forecasts, λ=€0.01/kWh throughput proxy, policy information, price convention, scenario seed, interpolation, execution rule, and lower-bound-only terminal condition fixed.",
        "",
        "## Parameter design",
        "",
        "The grid is one-factor-at-a-time around the manuscript's assumed 2.4 kWh / 2.4 kW / ηc=ηd=0.95 / 10–90% reference, with 50% initial SOC for every capacity/window. It tests 1.2 and 7.2 kWh at fixed 2.4 kW; 1.2 and 4.8 kW at fixed 2.4 kWh; symmetric ηc=ηd values 0.90 and 0.98; and 5–95% and 20–80% windows. A separate 7.2 kWh / 7.2 kW case checks a coupled three-unit, 1C-style stress scenario. The repository does not establish how many cited units serve Building N or the aggregate inverter power; none of these settings is verified here as an installed hardware specification. Asymmetric charge/discharge efficiencies and full factorial interactions are not tested.",
        "",
        "The SOC bounds are scaled as fractions of capacity, and initial SOC is fixed at 50% of the corresponding capacity. λ stays at 0.01 €/kWh; aging is a separate workstream. The single-site 18-cell panel has 8,592 hours; receding-horizon has 8,569 hours, so their absolute totals are not compared. The no-battery SOC value remains an accounting placeholder; battery-versus-no-battery costs are not terminal-inventory-neutral unless adjusted separately.",
        "",
        "| Case | Capacity / power | ηc / ηd | SOC window | Lowest 18-cell | Best implementable | A2B1C1 − A1B1C1 (€; 7d / 14d CI) | Scenario − q50 (€; 7d CI) | Scenario − persistence (€; 7d CI) |",
        "|---|---:|---:|---:|---|---|---|---|---|",
    ]
    for case in cases:
        cid = case["case_id"]
        rows = summary[(summary.case_id == cid) & (summary.study == "18cell") & summary.policy.isin(CELL_IDS)]
        rows = rows.sort_values(["modeled_total_cost_eur", "policy"], kind="stable")
        best = rows.iloc[0]
        impl = rows[rows.policy.str.match(r"A[12]B[01]C[12]")].sort_values(["modeled_total_cost_eur", "policy"], kind="stable").iloc[0]
        p7 = _lookup_bootstrap(b18, cid, "A2B1C1 - A1B1C1", 7)
        p14 = _lookup_bootstrap(b18, cid, "A2B1C1 - A1B1C1", 14)
        s_q = _lookup_bootstrap(brh, cid, "adaptive_scenario - adaptive_q50_det")
        s_p = _lookup_bootstrap(brh, cid, "adaptive_scenario - persistence_det")
        eta = f"{case['eta_charge']:.2f}/{case['eta_discharge']:.2f}"
        window = f"{100*case['soc_min_fraction']:.0f}–{100*case['soc_max_fraction']:.0f}%"
        gap = (f"{p7.total_difference_eur_over_evaluation_period:+.2f} "
               f"[{p7.ci_low_total_eur_over_evaluation_period:+.2f}, {p7.ci_high_total_eur_over_evaluation_period:+.2f}] / "
               f"[{p14.ci_low_total_eur_over_evaluation_period:+.2f}, {p14.ci_high_total_eur_over_evaluation_period:+.2f}]")
        rhq = f"{s_q.total_difference_eur:+.2f} [{s_q.ci95_low_total_difference_eur:+.2f}, {s_q.ci95_high_total_difference_eur:+.2f}]"
        rhp = f"{s_p.total_difference_eur:+.2f} [{s_p.ci95_low_total_difference_eur:+.2f}, {s_p.ci95_high_total_difference_eur:+.2f}]"
        lines.append(f"| {cid} | {case['capacity_kwh']:.1f} / {case['power_kw']:.1f} | {eta} | {window} | {best.policy} (€{best.modeled_total_cost_eur:.2f}) | {impl.policy} (€{impl.modeled_total_cost_eur:.2f}) | {gap} | {rhq} | {rhp} |")
    lines += [
        "",
        "The 18-cell bootstrap uses paired non-circular 7-/14-day moving blocks over complete daily cost totals (5,000 replicates); its reported contrast total is over the 358-day evaluation panel, not annualized. It includes all committed cell-vs-rule and information-axis contrasts. Receding-horizon intervals reuse the original paired 7-day circular hourly bootstrap (2,000 replicates). Intervals are not multiplicity-adjusted across contrasts, parameter cases, or both experiments; the 18-cell ordering is descriptive, not a formal rank test.",
        "",
        "## Reproducibility and limits",
        "",
        f"- Baseline A1B1C1 replay: {checks['baseline_18cell_replay']['replayed_total_eur']:.12f} EUR versus committed {checks['baseline_18cell_replay']['committed_total_eur']:.12f} EUR; difference {checks['baseline_18cell_replay']['difference_eur']:.3g} EUR, with max balance residual {checks['baseline_18cell_replay']['max_balance_residual_kwh']:.3g} kWh.",
        f"- Reference data provenance: the committed 18-cell manifest hash {'matches' if checks['baseline_18cell_replay']['manifest_source_data_hash_matches'] else 'differs from'} the current cleaned CSV. All {checks['baseline_18cell_replay']['matched_reference_trajectories']} saved 18-cell/simple-rule/no-battery trajectories were re-run from the current CSV and matched within {checks['baseline_18cell_replay']['max_abs_hourly_reference_difference']:.3g} maximum absolute hourly difference; the historical manifest itself was not altered.",
        f"- Receding-horizon v2 baseline replay: {checks['baseline_receding_replay']['policies_matched']} policies × {checks['baseline_receding_replay']['hours_each']} hours; maximum hourly cost difference {checks['baseline_receding_replay']['max_abs_hourly_cost_difference']:.3g} EUR and maximum total difference {checks['baseline_receding_replay']['max_abs_total_cost_difference_eur']:.3g} EUR versus validated v2 rounded outputs.",
        f"- Baseline bootstrap reproduction: {checks['baseline_bootstrap_replay']['18cell_bootstrap_rows_checked']} 18-cell rows (maximum absolute difference {checks['baseline_bootstrap_replay']['max_abs_18cell_bootstrap_difference']:.3g}) and {checks['baseline_bootstrap_replay']['receding_bootstrap_rows_checked']} receding rows (maximum absolute difference {checks['baseline_bootstrap_replay']['max_abs_receding_bootstrap_difference']:.3g}).",
        "- Feasibility checks are enforced for every re-optimized cell/policy: solver optimality, SOC bounds, aggregate c+d power cap, energy and SOC residuals, no-export execution, and no simultaneous charge/discharge. Full per-case metrics and endpoint SOC are in the summary CSV; paired intervals are in the two bootstrap CSVs.",
        "- The results are conditional on one site-year, the unresolved PV/load scale and timestamp contracts, the stated market-price proxy, and the frozen forecast/input protocol. They do not estimate an installed configuration, retail bill, or validated degradation cost; the latter remains separate.",
        "- Input hashes:",
    ]
    for name, value in hashes.items():
        lines.append(f"  - `{name}`: `{value}`")
    lines += [
        "",
        "Code: `src/revision_battery_parameter_sensitivity.py`. Versioned outputs: `battery_parameter_sensitivity_v2_summary.csv`, `battery_parameter_sensitivity_v2_18cell_bootstrap.csv`, `battery_parameter_sensitivity_v2_receding_bootstrap.csv`, and `battery_parameter_sensitivity_v2_manifest.json`.",
        "",
    ]
    return "\n".join(lines)


def _finalize(checkpoint: dict[str, Any], cases: list[dict[str, Any]], hashes: dict[str, str], checks: dict[str, Any]) -> dict[str, Any]:
    summary_rows: list[dict[str, Any]] = []
    b18_rows: list[dict[str, Any]] = []
    brh_rows: list[dict[str, Any]] = []
    for case in cases:
        result = checkpoint["completed_cases"][case["case_id"]]
        summary_rows.extend(result["summary_rows"])
        b18_rows.extend(result["bootstrap_18cell_rows"])
        brh_rows.extend(result["bootstrap_receding_rows"])
    summary = _rank_summary(pd.DataFrame(summary_rows), cases)
    b18 = pd.DataFrame(b18_rows)
    brh = pd.DataFrame(brh_rows)
    expected_summary = len(cases) * (len(CELL_IDS) + len(BASELINE_METHODS) + len(RH_POLICIES))
    expected_b18 = len(cases) * 102
    expected_brh = len(cases) * len(RH_PAIRS)
    if len(summary) != expected_summary or len(b18) != expected_b18 or len(brh) != expected_brh:
        raise AssertionError(f"unexpected output row counts: {len(summary)}, {len(b18)}, {len(brh)}")
    summary.to_csv(OUTPUTS["summary"], index=False, float_format="%.10g")
    b18.to_csv(OUTPUTS["bootstrap_18cell"], index=False, float_format="%.10g")
    brh.to_csv(OUTPUTS["bootstrap_receding"], index=False, float_format="%.10g")
    audit_text = _build_audit(summary, b18, brh, cases, checks, hashes)
    OUTPUTS["audit"].write_text(audit_text, encoding="utf-8")
    manifest = {
        "analysis": "conditional one-factor-at-a-time battery-parameter sensitivity; no forecast refitting",
        "source_code_path": "src/revision_battery_parameter_sensitivity.py",
        "source_code_sha256": sha256(Path(__file__)),
        "input_hashes": hashes,
        "panel": {"18cell_hours": 8592, "receding_horizon_hours": 8569, "site_years": 1},
        "objective": "market-price proxy energy cost plus fixed 0.01 EUR/kWh times charge+discharge throughput",
        "frozen_contract": {
            "data_and_forecasts": "committed files listed in input_hashes; no refitting",
            "information_sets_and_policy_definitions": "18-cell design unchanged; five-policy receding-horizon design uses the separately versioned deterministic lexicographic v2 solver",
            "receding_horizon_v2_manifest_sha256": hashes["baseline_receding_v2_manifest"],
            "receding_horizon_v2_solver_protocol": "primary objective cap plus configured primal-feasibility slack; then minimum first-step throughput; then minimum charge within the declared throughput band",
            "initial_soc_fraction": 0.50,
            "soc_fractions_scale_with_capacity": True,
            "terminal_rule": "lower SOC bound only; same as existing LP",
            "receding_scenario_seed": RH_SEED,
            "receding_scenarios": 20,
            "lambda_eur_per_kwh": LAMBDA,
            "three_unit_capacity_power_case_is_unverified": True,
        },
        "cases": cases,
        "bootstrap": {
            "18cell": {"block_days": list(BOOTSTRAP_BLOCK_DAYS_18), "replicates": BOOTSTRAP_18_REPLICATES, "type": "paired non-circular moving blocks over complete daily cost totals", "multiple_comparison_adjustment": False},
            "receding_horizon": {"block_days": [7], "block_hours": BOOTSTRAP_BLOCK_HOURS_RH, "replicates": BOOTSTRAP_RH_REPLICATES, "type": "paired circular moving blocks over hourly cost differences", "multiple_comparison_adjustment": False},
        },
        "baseline_checks": checks,
        "outputs": {
            path.relative_to(ROOT).as_posix(): {"sha256": sha256(path), "rows": int(pd.read_csv(path).shape[0]) if path.suffix == ".csv" else None}
            for name, path in OUTPUTS.items() if name != "manifest"
        },
        "limitations": [
            "All results are conditional on the single 2023 site-year and fixed forecast/data contract.",
            "The 2.4 kWh / 2.4 kW / efficiency / SOC reference is an assumed model setting, not a verified installed configuration; alternate values are stress scenarios.",
            "The 7.2 kWh case is not proof that all three cited units serve Building N; aggregate power is unverified.",
            "One-factor-at-a-time cases do not estimate full parameter interactions; only 7.2 kWh / 7.2 kW is an explicit coupled stress case.",
            "Symmetric charge/discharge efficiency is varied; asymmetric efficiencies are not tested.",
            "No inference is made to other years/sites, no retail-bill claim is made, and lambda is not a validated aging cost.",
            "Intervals are not multiplicity-adjusted across all contrasts and parameter cases.",
        ],
    }
    OUTPUTS["manifest"].write_text(json.dumps(_native(manifest), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    # Verify the committed-format output files before removing our temporary checkpoint.
    for name, path in OUTPUTS.items():
        if not path.exists() or path.stat().st_size == 0:
            raise AssertionError(f"missing/empty output: {path}")
    check_manifest = json.loads(OUTPUTS["manifest"].read_text(encoding="utf-8"))
    for relative, item in check_manifest["outputs"].items():
        path = ROOT / relative
        if sha256(path) != item["sha256"]:
            raise AssertionError(f"output hash mismatch: {relative}")
    return {"summary_rows": len(summary), "bootstrap_18cell_rows": len(b18), "bootstrap_receding_rows": len(brh), "manifest": str(OUTPUTS["manifest"])}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--no-resume", dest="resume", action="store_false", help="refuse an existing checkpoint")
    parser.set_defaults(resume=True)
    parser.add_argument("--no-progress", action="store_true", help="suppress per-case progress messages")
    args = parser.parse_args()
    if args.workers < 1:
        raise SystemExit("--workers must be at least 1")
    REV.mkdir(parents=True, exist_ok=True)
    cases = parameter_cases()
    hashes = input_hashes()
    code_hash = sha256(Path(__file__))
    checkpoint = _load_checkpoint(code_hash, hashes, args.resume)
    print(f"Battery sensitivity: {len(cases)} cases; {args.workers} worker(s); resume={args.resume}", flush=True)

    # Independent base-point and short execution checks before the full grid.
    checks = checkpoint.get("checks") or {}
    if "baseline_18cell_replay" not in checks:
        checks["baseline_18cell_replay"] = _verify_baseline_18_replay(args.workers)
        _write_checkpoint({**checkpoint, "checks": checks})
        print(f"Baseline 18-cell replay passed: {checks['baseline_18cell_replay']['difference_eur']:.3g} EUR difference.", flush=True)
    elif checks["baseline_18cell_replay"].get("matched_reference_trajectories") == 20:
        _BASELINE_DATA_REPLAY_VALIDATED = True
    else:
        raise RuntimeError("checkpoint lacks the required full 20-trajectory baseline replay")
    rh_inputs = _rh_input_modules().load_inputs()
    base = cases[0]
    smoke_rows, _ = _simulate_rh(base, rh_inputs, max_hours=48, progress=False)
    if len(smoke_rows) != len(RH_POLICIES) or any(int(r["hours"]) != 48 for r in smoke_rows):
        raise AssertionError("48-hour receding-horizon smoke test did not return all five policies")
    checks["receding_horizon_48_hour_smoke"] = {"policies": len(smoke_rows), "hours_each": 48, "max_balance_residual_kwh": max(float(r["max_abs_balance_residual_kwh"]) for r in smoke_rows)}
    if checks["receding_horizon_48_hour_smoke"]["max_balance_residual_kwh"] > 1e-8:
        raise AssertionError("receding-horizon smoke test failed balance residual")
    checkpoint["checks"] = checks
    _write_checkpoint(checkpoint)

    for case in cases:
        cid = case["case_id"]
        if cid in checkpoint["completed_cases"]:
            print(f"[{cid}] already complete in verified checkpoint; skipping", flush=True)
            continue
        result = _case_results(case, args.workers, rh_inputs, progress=not args.no_progress)
        checkpoint["completed_cases"][cid] = result
        if cid == "baseline":
            checks["baseline_bootstrap_replay"] = result["baseline_bootstrap_replay"]
            checks["baseline_receding_replay"] = result["baseline_receding_replay"]
        checkpoint["checks"] = checks
        _write_checkpoint(checkpoint)
        print(f"[{cid}] complete in {result['elapsed_seconds']:.1f}s; checkpointed", flush=True)

    expected_cases = {c["case_id"] for c in cases}
    if set(checkpoint["completed_cases"]) != expected_cases:
        raise AssertionError("checkpoint does not contain every declared case")
    if "baseline_bootstrap_replay" not in checkpoint.get("checks", {}):
        raise AssertionError("baseline paired-bootstrap replay was not validated")
    checks = checkpoint["checks"]
    final = _finalize(checkpoint, cases, hashes, checks)
    CHECKPOINT.unlink(missing_ok=True)
    print(json.dumps(final, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
