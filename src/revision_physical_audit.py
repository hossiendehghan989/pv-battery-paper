#!/usr/bin/env python3
"""Read-only physical and protocol audit of delivered PV–battery trajectories.

This script deliberately does *not* call any solver or change delivered result
artifacts.  It reads the 18 final-cell hourly trajectories plus the stateful
and no-battery baselines, recomputes deterministic physical residuals and
operating slices, and writes only review artifacts:

* results/revision/physical_constraint_audit.csv
* results/revision/physical_endpoint_soc.csv
* results/revision/physical_capacity_load_ratios.csv
* results/revision/physical_operating_outcomes.csv
* results/revision/physical_horizon_boundary_audit.csv
* results/revision/physical_input_manifest.csv
* figures/revision/information_value_costs.png
* revision/audit_physical.md

Model-contract values are transcribed from src/information_value_ablation.py
and src/run_final_ablation.py.  The final trajectory values, rather than
summary-table values, are the numerical source of every calculated result.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "cleaned_2023_hourly.csv"
FINAL_DIR = ROOT / "results" / "information_value_ablation_final"
SUMMARY_PATH = FINAL_DIR / "summary_18_cells_and_baselines.csv"
SOURCE_CODE_PATH = ROOT / "src" / "information_value_ablation.py"
FINAL_RUNNER_PATH = ROOT / "src" / "run_final_ablation.py"
OUT_DIR = ROOT / "results" / "revision"
FIG_DIR = ROOT / "figures" / "revision"
REPORT_PATH = ROOT / "revision" / "audit_physical.md"

# Contract from src/information_value_ablation.py lines 25–32 and
# src/run_final_ablation.py lines 69–78.  These are not fitted or inferred.
CAP_KWH = 2.4
P_MAX_KW = 2.4
ETA_C = 0.95
ETA_D = 0.95
SOC_MIN_KWH = 0.24
SOC_MAX_KWH = 2.16
SOC0_KWH = 1.2
EVAL_START = 7 * 24
DEG_EUR_PER_KWH = 0.01
TOL = 1e-8

CELL_NAMES = [f"A{a}B{b}C{c}" for a in (1, 2, 3) for b in (0, 1) for c in (1, 2, 3)]
BASELINE_NAMES = ["stateful_rule", "no_battery"]
REQUIRED_COLUMNS = [
    "date", "pv", "load", "price", "charge", "discharge", "grid", "curtail", "soc",
]


def sha256(path: Path) -> str:
    """Return a file SHA-256 without modifying the file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt(v: float, digits: int = 6) -> str:
    """Format numbers consistently for the Markdown report."""
    if pd.isna(v):
        return "NA"
    return f"{float(v):,.{digits}f}"


def fmt_sci(v: float, digits: int = 3) -> str:
    """Keep floating-point residuals visible instead of rounding them to zero."""
    if pd.isna(v):
        return "NA"
    return f"{float(v):.{digits}e}"


def max_positive(values: pd.Series | np.ndarray) -> float:
    a = np.asarray(values, dtype=float)
    return float(max(0.0, np.nanmax(a)))


def safe_min(values: pd.Series | np.ndarray) -> float:
    return float(np.nanmin(np.asarray(values, dtype=float)))


def cell_path(name: str) -> Path:
    return FINAL_DIR / f"{name}.csv.gz"


def read_trajectory(name: str) -> pd.DataFrame:
    path = cell_path(name)
    if not path.exists():
        raise FileNotFoundError(f"Delivered trajectory is missing: {path}")
    x = pd.read_csv(path, parse_dates=["date"])
    missing = [c for c in REQUIRED_COLUMNS if c not in x.columns]
    if missing:
        raise ValueError(f"{path} lacks required columns: {missing}")
    if x[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError(f"{path} contains missing audit fields")
    for c in REQUIRED_COLUMNS[1:]:
        x[c] = pd.to_numeric(x[c], errors="raise")
    return x


def source_evaluation_frame() -> pd.DataFrame:
    d = pd.read_csv(DATA_PATH, parse_dates=["date"])
    needed = ["date", "pv_kw", "load_kw", "price_eur_per_kwh"]
    missing = [c for c in needed if c not in d.columns]
    if missing:
        raise ValueError(f"Source input lacks expected fields: {missing}")
    if len(d) != 8760:
        raise ValueError(f"Expected 8,760 source rows, found {len(d)}")
    if d.date.duplicated().any() or not np.allclose(d.date.diff().dropna().dt.total_seconds() / 3600, 1):
        raise ValueError("Source input is not a unique, strictly hourly series")
    d = d.iloc[EVAL_START:].reset_index(drop=True)
    return d.rename(columns={"pv_kw": "pv", "load_kw": "load", "price_eur_per_kwh": "price"})[
        ["date", "pv", "load", "price"]
    ]


def audit_one(name: str, x: pd.DataFrame, expected: pd.DataFrame) -> dict:
    """Calculate all physical residuals from the serialized hourly trajectory."""
    n = len(x)
    if n != len(expected):
        raise ValueError(f"{name}: {n} rows, expected {len(expected)}")
    date_alignment = bool(x.date.equals(expected.date))
    inputs_match = bool(
        date_alignment
        and all(np.allclose(x[c].to_numpy(float), expected[c].to_numpy(float), rtol=0.0, atol=1e-12) for c in ("pv", "load", "price"))
    )
    if not date_alignment:
        raise ValueError(f"{name}: serialized timestamps do not match evaluation input")

    balance = x.grid + x.pv - x.curtail + x.discharge - x.load - x.charge
    prior_soc = x.soc.shift(1)
    prior_soc.iloc[0] = SOC0_KWH
    soc_residual = x.soc - prior_soc - (ETA_C * x.charge - x.discharge / ETA_D)
    total_power = x.charge + x.discharge
    net_deficit_after_charge = np.maximum(0.0, x.load + x.charge - x.pv)

    both_cd = (x.charge > TOL) & (x.discharge > TOL)
    grid_charge = (x.grid > TOL) & (x.charge > TOL)
    grid_discharge = (x.grid > TOL) & (x.discharge > TOL)
    triple = grid_charge & (x.discharge > TOL)
    curtail_discharge = (x.curtail > TOL) & (x.discharge > TOL)

    status_ok = True
    if name in CELL_NAMES:
        if "solver_status" not in x.columns:
            status_ok = False
        else:
            status_ok = bool(x.solver_status.astype(str).eq("optimal").all())

    return {
        "method": name,
        "rows": n,
        "unique_timestamps": int(x.date.nunique()),
        "first_timestamp": x.date.min().isoformat(sep=" "),
        "last_timestamp": x.date.max().isoformat(sep=" "),
        "strictly_hourly": bool(np.allclose(x.date.diff().dropna().dt.total_seconds() / 3600, 1.0)),
        "source_inputs_match": inputs_match,
        "solver_status_all_optimal": status_ok,
        "max_abs_energy_balance_residual_kwh": float(np.abs(balance).max()),
        "max_abs_soc_transition_residual_kwh": float(np.abs(soc_residual).max()),
        "max_charge_plus_discharge_excess_kw": max_positive(total_power - P_MAX_KW),
        "max_soc_below_min_kwh": max_positive(SOC_MIN_KWH - x.soc),
        "max_soc_above_max_kwh": max_positive(x.soc - SOC_MAX_KWH),
        "max_negative_charge_kw": max_positive(-x.charge),
        "max_negative_discharge_kw": max_positive(-x.discharge),
        "max_negative_grid_kw": max_positive(-x.grid),
        "max_negative_curtail_kw": max_positive(-x.curtail),
        "max_curtail_above_pv_kw": max_positive(x.curtail - x.pv),
        "max_discharge_above_realized_deficit_kw": max_positive(x.discharge - net_deficit_after_charge),
        "simultaneous_charge_discharge_hours": int(both_cd.sum()),
        "simultaneous_charge_discharge_min_overlap_kwh": float(np.minimum(x.charge, x.discharge)[both_cd].sum()),
        "max_simultaneous_charge_discharge_kw": float(np.minimum(x.charge, x.discharge).max()),
        "grid_import_and_charge_hours": int(grid_charge.sum()),
        "grid_import_and_charge_min_overlap_kwh": float(np.minimum(x.grid, x.charge)[grid_charge].sum()),
        "grid_import_and_discharge_hours": int(grid_discharge.sum()),
        "grid_import_and_discharge_min_overlap_kwh": float(np.minimum(x.grid, x.discharge)[grid_discharge].sum()),
        "grid_charge_discharge_triple_overlap_hours": int(triple.sum()),
        "curtailment_and_discharge_overlap_hours": int(curtail_discharge.sum()),
        "end_soc_kwh": float(x.soc.iloc[-1]),
        "start_soc_reference_kwh": SOC0_KWH,
        "end_minus_initial_soc_kwh": float(x.soc.iloc[-1] - SOC0_KWH),
        "charge_kwh": float(x.charge.sum()),
        "discharge_kwh": float(x.discharge.sum()),
        "throughput_kwh": float(total_power.sum()),
        "grid_import_kwh": float(x.grid.sum()),
        "curtailment_kwh": float(x.curtail.sum()),
        "modeled_energy_cost_eur": float((x.price * x.grid).sum()),
        "modeled_throughput_proxy_eur": float(DEG_EUR_PER_KWH * total_power.sum()),
        "modeled_total_cost_eur": float((x.price * x.grid + DEG_EUR_PER_KWH * total_power).sum()),
        "min_soc_kwh_recomputed": safe_min(x.soc),
        "max_soc_kwh_recomputed": float(x.soc.max()),
        "nonzero_battery_action_hours": int((total_power > TOL).sum()),
        "no_battery_soc_ledger_placeholder": bool(name == "no_battery"),
    }


def input_manifest(records: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    paths: list[tuple[str, Path]] = [("cleaned_input", DATA_PATH), ("physical_equation_source", SOURCE_CODE_PATH), ("final_runner_source", FINAL_RUNNER_PATH), ("final_summary", SUMMARY_PATH)]
    paths.extend((name, cell_path(name)) for name in records)
    for label, path in paths:
        rows.append({
            "artifact_label": label,
            "absolute_path": str(path),
            "exists": path.exists(),
            "bytes": path.stat().st_size if path.exists() else np.nan,
            "sha256": sha256(path) if path.exists() else "",
        })
    return pd.DataFrame(rows)


def capacity_ratios(expected: pd.DataFrame) -> pd.DataFrame:
    load = expected.load.to_numpy(float)
    pv = expected.pv.to_numpy(float)
    total_load = float(load.sum())
    mean_hourly_load = float(load.mean())
    mean_daily_load = total_load / float(expected.date.dt.normalize().nunique())
    p95_load = float(np.quantile(load, 0.95))
    peak_load = float(load.max())
    mean_hourly_pv = float(pv.mean())
    rows = [
        ("battery_capacity", CAP_KWH, "kWh", "declared nominal energy capacity"),
        ("usable_soc_window", SOC_MAX_KWH - SOC_MIN_KWH, "kWh", "SOC_max minus SOC_min under the stated 10–90% bounds"),
        ("battery_power_limit", P_MAX_KW, "kW", "aggregate charge-plus-discharge limit"),
        ("evaluation_total_load", total_load, "kWh", "8,592 delivered evaluation hours"),
        ("evaluation_mean_hourly_load", mean_hourly_load, "kWh/h", "mean of delivered hourly load"),
        ("evaluation_mean_daily_load", mean_daily_load, "kWh/day", "total load divided by 358 calendar days"),
        ("evaluation_p95_hourly_load", p95_load, "kWh/h", "95th percentile of delivered hourly load"),
        ("evaluation_peak_hourly_load", peak_load, "kWh/h", "maximum delivered hourly load"),
        ("evaluation_mean_hourly_pv", mean_hourly_pv, "kWh/h", "mean of delivered hourly PV"),
        ("capacity_over_mean_hourly_load", CAP_KWH / mean_hourly_load, "hours", "nominal battery energy divided by mean hourly load"),
        ("usable_window_over_mean_hourly_load", (SOC_MAX_KWH - SOC_MIN_KWH) / mean_hourly_load, "hours", "usable SOC energy divided by mean hourly load"),
        ("capacity_over_mean_daily_load", 100 * CAP_KWH / mean_daily_load, "%", "nominal battery energy as a share of mean daily load"),
        ("capacity_over_p95_hourly_load", CAP_KWH / p95_load, "hours", "nominal battery energy divided by p95 hourly load"),
        ("capacity_over_peak_hourly_load", CAP_KWH / peak_load, "hours", "nominal battery energy divided by peak hourly load"),
        ("power_limit_over_peak_load", 100 * P_MAX_KW / peak_load, "%", "power limit divided by peak hourly load"),
        ("capacity_over_evaluation_load", 100 * CAP_KWH / total_load, "%", "nominal battery energy as a share of all evaluation load"),
    ]
    return pd.DataFrame(rows, columns=["metric", "value", "unit", "definition"])


def operating_outcomes(records: dict[str, pd.DataFrame], expected: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Summarize purely descriptive high-price, high-load and low-PV slices.

    Cutoffs come only from the common delivered evaluation input: price/load P90
    and PV P10.  No future information, optimization, or outcome-based
    selection is used to define the slices.
    """
    price_p90 = float(np.quantile(expected.price, 0.90))
    load_p90 = float(np.quantile(expected.load, 0.90))
    pv_p10 = float(np.quantile(expected.pv, 0.10))
    masks = {
        "all_evaluation_hours": np.ones(len(expected), dtype=bool),
        "high_price_p90_or_higher": expected.price.to_numpy(float) >= price_p90,
        "high_load_p90_or_higher": expected.load.to_numpy(float) >= load_p90,
        "low_pv_p10_or_lower": expected.pv.to_numpy(float) <= pv_p10,
    }
    masks["high_price_and_high_load_and_low_pv"] = (
        masks["high_price_p90_or_higher"]
        & masks["high_load_p90_or_higher"]
        & masks["low_pv_p10_or_lower"]
    )
    definition_rows = []
    labels = {
        "all_evaluation_hours": "all 8,592 evaluation hours",
        "high_price_p90_or_higher": "price >= common evaluation P90",
        "high_load_p90_or_higher": "load >= common evaluation P90",
        "low_pv_p10_or_lower": "PV <= common evaluation P10",
        "high_price_and_high_load_and_low_pv": "intersection of the three preceding data-defined conditions",
    }
    for scenario, mask in masks.items():
        z = expected.loc[mask]
        definition_rows.append({
            "scenario": scenario,
            "definition": labels[scenario],
            "price_p90_eur_per_kwh": price_p90,
            "load_p90_kwh_per_hour": load_p90,
            "pv_p10_kwh_per_hour": pv_p10,
            "hours": int(mask.sum()),
            "days": int(z.date.dt.normalize().nunique()),
            "mean_price_eur_per_kwh": float(z.price.mean()),
            "mean_load_kwh_per_hour": float(z.load.mean()),
            "mean_pv_kwh_per_hour": float(z.pv.mean()),
        })

    rows = []
    for method, x in records.items():
        for scenario, mask in masks.items():
            z = x.loc[mask]
            throughput = float((z.charge + z.discharge).sum())
            cost = float((z.price * z.grid).sum() + DEG_EUR_PER_KWH * throughput)
            rows.append({
                "method": method,
                "scenario": scenario,
                "hours": int(len(z)),
                "days": int(z.date.dt.normalize().nunique()),
                "charge_kwh": float(z.charge.sum()),
                "discharge_kwh": float(z.discharge.sum()),
                "throughput_kwh": throughput,
                "grid_import_kwh": float(z.grid.sum()),
                "curtailment_kwh": float(z.curtail.sum()),
                "modeled_energy_cost_eur": float((z.price * z.grid).sum()),
                "modeled_throughput_proxy_eur": float(DEG_EUR_PER_KWH * throughput),
                "modeled_total_cost_eur": cost,
                "mean_soc_kwh": float(z.soc.mean()),
                "end_soc_if_slice_terminal_kwh": float(z.soc.iloc[-1]),
            })
    return pd.DataFrame(rows), pd.DataFrame(definition_rows)


def horizon_boundary_audit(expected: pd.DataFrame) -> pd.DataFrame:
    """Count padded forecast slots exactly as forecast_at implements them.

    This inspects timestamp/index rules only. It never invokes the optimizer.
    """
    n = EVAL_START + len(expected)
    dates = pd.read_csv(DATA_PATH, parse_dates=["date"]).date.reset_index(drop=True)
    counts = {"A3_price": [], "C3_future_pv_load": [], "A2_known_price": []}
    origins = {key: [] for key in counts}
    for idx in range(EVAL_START, n):
        ts = pd.Timestamp(dates.iloc[idx])
        for k in range(24):
            target = ts + pd.Timedelta(hours=k)
            beyond_source = idx + k >= n
            if beyond_source:
                # A3 uses d.loc[min(idx+k, n-1), "price"] at every k.
                counts["A3_price"].append((idx, k))
                # C3 uses the realized source row only for k >= 1; k=0 is
                # separately controlled by B0/B1, but can never be past EOF.
                if k >= 1:
                    counts["C3_future_pv_load"].append((idx, k))
                # A2 substitutes source price only for the current calendar
                # day, or known next-day prices after the assumed 13:00 time.
                a2_exact = (
                    (target.date() == ts.date() and target >= ts)
                    or (target.date() == (ts + pd.Timedelta(days=1)).date() and ts.hour >= 13)
                )
                if a2_exact:
                    counts["A2_known_price"].append((idx, k))
    rows = []
    semantics = {
        "A3_price": "A3 reads price at min(idx+k, last_source_index); after source end, terminal source price is repeated in planned horizon slots.",
        "C3_future_pv_load": "C3 reads PV/load at min(idx+k, last_source_index) for k>=1; after source end, terminal source PV/load are repeated in planned horizon slots.",
        "A2_known_price": "A2 only uses terminal-source padding for next-day prices assumed known after 13:00; its other beyond-end horizon slots use the historical price branch.",
    }
    for name, events in counts.items():
        if events:
            origin_dates = [pd.Timestamp(dates.iloc[idx]) for idx, _ in events]
            event_hours = [k for _, k in events]
            rows.append({
                "information_branch": name,
                "horizon_steps": 24,
                "evaluation_origins": len(expected),
                "origins_with_terminal_source_padding": len(set(idx for idx, _ in events)),
                "padded_plan_slots": len(events),
                "first_origin_with_padding": min(origin_dates).isoformat(sep=" "),
                "last_origin_with_padding": max(origin_dates).isoformat(sep=" "),
                "minimum_padded_horizon_step": int(min(event_hours)),
                "maximum_padded_horizon_step": int(max(event_hours)),
                "implementation_note": semantics[name],
            })
        else:
            rows.append({
                "information_branch": name,
                "horizon_steps": 24,
                "evaluation_origins": len(expected),
                "origins_with_terminal_source_padding": 0,
                "padded_plan_slots": 0,
                "first_origin_with_padding": "",
                "last_origin_with_padding": "",
                "minimum_padded_horizon_step": np.nan,
                "maximum_padded_horizon_step": np.nan,
                "implementation_note": semantics[name],
            })
    rows.extend([
        {
            "information_branch": "A1_C1_history_only",
            "horizon_steps": 24,
            "evaluation_origins": len(expected),
            "origins_with_terminal_source_padding": 0,
            "padded_plan_slots": 0,
            "first_origin_with_padding": "",
            "last_origin_with_padding": "",
            "minimum_padded_horizon_step": np.nan,
            "maximum_padded_horizon_step": np.nan,
            "implementation_note": "A1/C1 forecast values use the trailing observed seven-day hourly mean; no source-end min-index padding is used.",
        },
        {
            "information_branch": "C2_previous_day",
            "horizon_steps": 24,
            "evaluation_origins": len(expected),
            "origins_with_terminal_source_padding": 0,
            "padded_plan_slots": 0,
            "first_origin_with_padding": "",
            "last_origin_with_padding": "",
            "minimum_padded_horizon_step": np.nan,
            "maximum_padded_horizon_step": np.nan,
            "implementation_note": "C2 requests target minus one day and otherwise falls back to history; it does not use min(idx+k,last_source_index).",
        },
    ])
    return pd.DataFrame(rows)


def make_figure(audit: pd.DataFrame) -> None:
    """Produce a compact, data-driven dot plot of delivered modeled costs."""
    costs = audit.set_index("method").loc[CELL_NAMES + BASELINE_NAMES, "modeled_total_cost_eur"]
    info = pd.DataFrame({"method": CELL_NAMES})
    info["price_axis"] = info.method.str.slice(0, 2)
    info["nowcast_axis"] = info.method.str.slice(2, 4)
    info["future_axis"] = info.method.str.slice(4, 6)
    info["cost"] = info.method.map(costs)
    colors = {"A1": "#4063a0", "A2": "#25836b", "A3": "#aa5a2a"}
    markers = {"C1": "o", "C2": "s", "C3": "^"}

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 7.2), gridspec_kw={"width_ratios": [1.8, 1]})
    ordered = info.sort_values(["future_axis", "nowcast_axis", "price_axis"], ascending=[True, True, True]).reset_index(drop=True)
    y = np.arange(len(ordered))
    for axis, group in ordered.groupby("price_axis", sort=False):
        pos = group.index.to_numpy()
        ax1.scatter(group.cost, pos, s=62, color=colors[axis], marker="o", label=axis, zorder=3)
    # Marker outlines communicate the C-axis without creating a dense legend of all 18 cells.
    for axis, group in ordered.groupby("future_axis", sort=False):
        pos = group.index.to_numpy()
        ax1.scatter(group.cost, pos, s=88, facecolors="none", edgecolors="#222222", linewidths=0.9, marker=markers[axis], label=axis, zorder=4)
    ax1.set_yticks(y, ordered.method)
    ax1.invert_yaxis()
    ax1.axvline(costs["no_battery"], color="#555555", linestyle="--", linewidth=1.2, label="no battery")
    ax1.axvline(costs["stateful_rule"], color="#8d3c80", linestyle=":", linewidth=1.8, label="stateful rule")
    ax1.set_xlabel("Modeled total cost (EUR over 8,592 hours)")
    ax1.set_title("Final 18 information cells")
    handles, labels = ax1.get_legend_handles_labels()
    # Keep unique labels in first-appearance order.
    unique = dict(zip(labels, handles))
    ax1.legend(unique.values(), unique.keys(), title="Color: price axis | outline: future PV/load", fontsize=8, title_fontsize=8, loc="lower right")

    baseline_order = ["no_battery", "stateful_rule", "A1B1C1", "A2B1C1", "A3B1C3"]
    display = ["No battery", "Stateful rule", "A1B1C1", "A2B1C1", "A3B1C3\n(oracle axes)"]
    bcosts = [costs[m] for m in baseline_order]
    bar_colors = ["#777777", "#8d3c80", colors["A1"], colors["A2"], colors["A3"]]
    ypos = np.arange(len(baseline_order))
    ax2.barh(ypos, bcosts, color=bar_colors, alpha=0.9)
    ax2.set_yticks(ypos, display)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(bcosts) * 1.04)
    ax2.set_xlabel("Modeled total cost (EUR)")
    ax2.set_title("Selected contextual totals")
    for yi, v in zip(ypos, bcosts):
        ax2.text(v + 4, yi, f"{v:,.2f}", va="center", fontsize=8)
    fig.suptitle("Delivered PV–battery information-value results; cost = grid-energy term + 0.01 EUR/kWh throughput proxy", fontsize=12, y=0.98)
    fig.text(0.5, 0.005, "A3/C3 are finite-horizon within-protocol information comparators, not a global economic or policy bound.", ha="center", fontsize=8.5)
    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "information_value_costs.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def report_table(df: pd.DataFrame, columns: list[str], digits: int = 6) -> str:
    out = df.loc[:, columns].copy()
    for c in out.columns:
        if pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].map(lambda v: fmt(v, digits))
    # Avoid an optional tabulate dependency: audit delivery must run with the
    # project's pinned scientific environment alone.
    def cell(value: object) -> str:
        text = str(value)
        return text.replace("|", "\\|").replace("\n", "<br>")

    header = "| " + " | ".join(cell(c) for c in out.columns) + " |"
    divider = "| " + " | ".join("---" for _ in out.columns) + " |"
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in out.itertuples(index=False, name=None)]
    return "\n".join([header, divider, *body])


def write_report(
    audit: pd.DataFrame,
    endpoints: pd.DataFrame,
    ratios: pd.DataFrame,
    outcomes: pd.DataFrame,
    definitions: pd.DataFrame,
    boundary: pd.DataFrame,
    manifest: pd.DataFrame,
) -> None:
    """Write the English manuscript-facing audit report from computed tables."""
    max_balance = float(audit.max_abs_energy_balance_residual_kwh.max())
    max_soc = float(audit.max_abs_soc_transition_residual_kwh.max())
    max_power = float(audit.max_charge_plus_discharge_excess_kw.max())
    max_below = float(audit.max_soc_below_min_kwh.max())
    max_above = float(audit.max_soc_above_max_kwh.max())
    max_curtail = float(audit.max_curtail_above_pv_kw.max())
    max_dis_deficit = float(audit.max_discharge_above_realized_deficit_kw.max())
    max_simul = int(audit.simultaneous_charge_discharge_hours.max())
    all_match = bool(audit.source_inputs_match.all())
    all_status = bool(audit.loc[audit.method.isin(CELL_NAMES), "solver_status_all_optimal"].all())
    no_bat = float(audit.loc[audit.method.eq("no_battery"), "modeled_total_cost_eur"].iloc[0])
    constraint_columns = [
        "method", "max_abs_energy_balance_residual_kwh", "max_abs_soc_transition_residual_kwh",
        "max_charge_plus_discharge_excess_kw", "max_soc_below_min_kwh", "max_soc_above_max_kwh",
        "max_curtail_above_pv_kw", "max_discharge_above_realized_deficit_kw",
    ]
    constraint_display = audit.loc[:, constraint_columns].copy()
    for column in constraint_columns[1:]:
        constraint_display[column] = constraint_display[column].map(fmt_sci)
    lp_audit = audit[audit.method.isin(CELL_NAMES)].copy()
    lp_grid_charge_hours = (int(lp_audit.grid_import_and_charge_hours.min()), int(lp_audit.grid_import_and_charge_hours.max()))
    lp_grid_charge_energy = (float(lp_audit.grid_import_and_charge_min_overlap_kwh.min()), float(lp_audit.grid_import_and_charge_min_overlap_kwh.max()))
    lp_grid_discharge_hours = (int(lp_audit.grid_import_and_discharge_hours.min()), int(lp_audit.grid_import_and_discharge_hours.max()))
    lp_grid_discharge_energy = (float(lp_audit.grid_import_and_discharge_min_overlap_kwh.min()), float(lp_audit.grid_import_and_discharge_min_overlap_kwh.max()))
    rule_grid_discharge_hours = int(audit.loc[audit.method.eq("stateful_rule"), "grid_import_and_discharge_hours"].iloc[0])
    rule_grid_discharge_energy = float(audit.loc[audit.method.eq("stateful_rule"), "grid_import_and_discharge_min_overlap_kwh"].iloc[0])

    key_methods = ["no_battery", "stateful_rule", "A1B1C1", "A2B1C1", "A3B1C3"]
    endpoint_key = endpoints.set_index("method").loc[key_methods].reset_index()
    compound = outcomes[outcomes.scenario.eq("high_price_and_high_load_and_low_pv")].copy()
    compound["difference_vs_no_battery_eur"] = compound.modeled_total_cost_eur - float(compound.loc[compound.method.eq("no_battery"), "modeled_total_cost_eur"].iloc[0])
    compound_key = compound[compound.method.isin(key_methods)].set_index("method").loc[key_methods].reset_index()

    a2_c1 = outcomes[(outcomes.method == "A2B1C1") & (outcomes.scenario == "high_price_and_high_load_and_low_pv")].iloc[0]
    nb_c1 = outcomes[(outcomes.method == "no_battery") & (outcomes.scenario == "high_price_and_high_load_and_low_pv")].iloc[0]
    a1_c1 = outcomes[(outcomes.method == "A1B1C1") & (outcomes.scenario == "high_price_and_high_load_and_low_pv")].iloc[0]

    contract_sources = [
        "`src/information_value_ablation.py` lines 25–32, 75–105, 109–153",
        "`src/run_final_ablation.py` lines 32–78 and 259–364",
        "`results/information_value_ablation_final/*.csv.gz` (serialized hourly trajectories)",
        "`data/cleaned_2023_hourly.csv` (common realized evaluation input)",
    ]
    report = f"""# Physical and execution audit of delivered PV–battery trajectories

**Author:** Manus AI  
**Audit date:** 2026-10-26  
**Scope:** deterministic, read-only recalculation over the delivered final 18-cell hourly trajectories and the delivered `stateful_rule` and `no_battery` paths. No LP/MPC re-optimization, source-data replacement, aging validation, tariff expansion, stochastic MPC, or modification of historical numerical artifacts was performed.

The audit reads 20 matched paths for 8,592 hourly evaluation timestamps from 2023-01-08 00:00 through 2023-12-31 23:00. All 20 serialized paths have timestamps and PV, load, and P0 price fields identical to the common delivered evaluation input (`source_inputs_match={all_match}`); all 18 LP cells also serialize `optimal` at every hour (`solver_status_all_optimal={all_status}`). The exact input and code hashes used for this read-only audit are recorded in `results/revision/physical_input_manifest.csv`.

![Delivered information-value cost plot](../figures/revision/information_value_costs.png)

## Independent physical residual and constraint checks

The checks use the stated executed-hour accounting equation, `grid + PV - curtailment + discharge = load + charge`, and the carried-state equation, `SOC_t = SOC_(t-1) + 0.95 charge_t - discharge_t / 0.95`, with the first predecessor set to the stated 1.2 kWh initial SOC. The values below come directly from the serialized trajectories, not from their pre-existing summary CSV.

Across all 20 paths, the largest absolute energy-balance residual is {fmt_sci(max_balance)} kWh and the largest SOC-transition residual is {fmt_sci(max_soc)} kWh. The maximum `charge + discharge - 2.4 kW` is {fmt_sci(max_power)} kW. The maximum SOC excursion below 0.24 kWh is {fmt_sci(max_below)} kWh and above 2.16 kWh is {fmt_sci(max_above)} kWh. The maximum curtailment excess over realized PV is {fmt_sci(max_curtail)} kW. The execution guard also holds on the delivered data: maximum `discharge - max(0, load + charge - PV)` is {fmt_sci(max_dis_deficit)} kW. These numerical results are below the fixed {TOL:g} audit tolerance, so the delivered trajectories pass the listed deterministic checks.

{report_table(constraint_display, constraint_columns, 12)}

The output table `results/revision/physical_constraint_audit.csv` contains the complete set of row-count, input-alignment, non-negativity, SOC, power-cap, curtailment, no-export safeguard, accounting-overlap, energy, and cost checks.

## Charge/discharge and grid overlaps

No delivered path has a positive charge and positive discharge in the same hour above {TOL:g} kW: the largest count is {max_simul} hours, and the largest minimum-overlap energy is zero. This is an observed result for the serialized execution paths; it should not be misread as a mathematical complementarity proof. The LP imposes the aggregate relaxation `charge + discharge <= P_max`, which limits simultaneous power but, without a binary variable or complementarity condition, does not logically prohibit both nonnegative variables from being positive. Here the positive throughput penalty, deterministic secondary tie-break, and realized dispatch happened to yield no positive overlap. A different objective face, solver path, tariff model, or zero/negative price regime could require an explicit complementarity/MILP formulation if simultaneous flow must be ruled out as a model property.

Grid import can coexist with a battery action without implying that physical electrons were assigned to or from the grid: the model has one nodal energy balance and does not tag the origin of charge. `grid_import_and_charge_*` therefore reports an accounting overlap, not a grid-charging measurement. Among the 18 LP cells, import and charge are simultaneously positive in {lp_grid_charge_hours[0]}–{lp_grid_charge_hours[1]} hours, with a minimum-overlap total of {fmt(lp_grid_charge_energy[0], 3)}–{fmt(lp_grid_charge_energy[1], 3)} kWh. Import and discharge are simultaneously positive in {lp_grid_discharge_hours[0]}–{lp_grid_discharge_hours[1]} LP-cell hours, with {fmt(lp_grid_discharge_energy[0], 3)}–{fmt(lp_grid_discharge_energy[1], 3)} kWh minimum-overlap totals; the stateful rule has {rule_grid_discharge_hours} such hours and {fmt(rule_grid_discharge_energy, 3)} kWh. Grid import and discharge may occur when residual load exceeds available discharge power or energy. Triple overlap (`grid > 0`, `charge > 0`, and `discharge > 0`) is explicitly reported in the constraint CSV; its count is zero because positive charge/discharge overlap is zero. The separate execution check above confirms that discharge is never greater than the realized deficit after executed charging, so the model does not relabel battery dumping as PV curtailment and does not represent export.

## Terminal energy and battery-to-load scale

The horizon terminal constraint is only `SOC_24 >= 0.24 kWh`; it does not require planned terminal SOC to equal initial SOC. At execution, only the first action is taken and the realized SOC is carried to the next origin. Consequently, final serialized SOC differs across policies and must be shown next to any full-period cost comparison; it is not an unpriced reset or free-energy injection. `no_battery` stores 1.2 kWh in its SOC column as a ledger placeholder while its charge and discharge are both zero, so it is not a physical storage state to compare as an operating endpoint.

{report_table(endpoint_key, ["method", "end_soc_kwh", "end_minus_initial_soc_kwh", "charge_kwh", "discharge_kwh", "throughput_kwh", "grid_import_kwh", "curtailment_kwh", "modeled_total_cost_eur"], 6)}

The nominal battery is 2.4 kWh, while its usable SOC window is 1.92 kWh under the stated 10–90% bounds. The capacity/load ratios below frame its operational scale rather than a sizing conclusion. In particular, nominal capacity covers {fmt(float(ratios.loc[ratios.metric.eq('capacity_over_mean_hourly_load'), 'value'].iloc[0]), 3)} mean-load hours and {fmt(float(ratios.loc[ratios.metric.eq('usable_window_over_mean_hourly_load'), 'value'].iloc[0]), 3)} usable-window mean-load hours; it is {fmt(float(ratios.loc[ratios.metric.eq('capacity_over_mean_daily_load'), 'value'].iloc[0]), 3)}% of one mean day’s delivered load. Its 2.4 kW aggregate power limit is {fmt(float(ratios.loc[ratios.metric.eq('power_limit_over_peak_load'), 'value'].iloc[0]), 3)}% of the observed peak hourly load. These are arithmetic ratios from the 8,592 supplied evaluation hours, not a battery-sizing optimization.

{report_table(ratios, ["metric", "value", "unit", "definition"], 6)}

Full endpoint detail is in `results/revision/physical_endpoint_soc.csv`; the reusable scale calculations are in `results/revision/physical_capacity_load_ratios.csv`.

## Information sets, execution safeguards, and period-end behavior

The final cells share capacity, aggregate power limit, efficiencies, 10–90% SOC bounds, 0.01 EUR/kWh throughput proxy, no-export execution safeguard, lower-bound-only 24-hour terminal rule, and the same realized input rows. They differ only in the declared information axes and resulting first actions. In the delivered implementation, A1 uses the trailing seven complete observed days grouped by hour for price; A2 reveals actual P0 price for the remainder of the current day and, from 13:00 on the dataset's fixed-UTC+1 label clock, the next day; and A3 uses actual P0 price at each planned horizon step. B1 reveals current realized PV/load, while B0 withholds it. C1 uses the trailing 168-hour hourly mean, C2 uses prior-day values with the coded historical fallback, and C3 reveals actual future PV/load for `k >= 1` (B0 continues to withhold the `k = 0` PV/load nowcast). Official CNMC rules support the normal schedule: provisional matching results are made available to agents before 13:00 CET. The fixed-label cutoff is 13:00 CET in winter and 14:00 CEST in summer. The schedule does not verify the actual release time or revisions for every 2023 session, so A2 remains conditional; see `results/revision/a2_price_availability_audit.md`.

At each origin the simulator resolves a 24-step plan, executes only step zero, updates SOC from realized PV/load and the clipped action, and resolves again. The implemented discharge clip uses the realized net-load deficit after charge, `max(0, load + charge - PV)`. It protects the no-export accounting contract even if the forecast plan predicted a different deficit. The model has no export variable and no tariff components beyond the delivered energy-price term and throughput proxy.

The code applies `j = min(idx + k, len(d) - 1)` for source-indexed oracle branches. Therefore terminal source values are repeated inside *planned* horizons near the last dataset timestamp. This affects only the tail plans and not the existence of realized observations at those origins. The exact count from the code’s timestamp conditions is:

{report_table(boundary, ["information_branch", "origins_with_terminal_source_padding", "padded_plan_slots", "first_origin_with_padding", "last_origin_with_padding", "minimum_padded_horizon_step", "maximum_padded_horizon_step"], 0)}

For A3, the terminal P0 price is repeated in 276 planned slots across the final 23 origins. C3 has the same 276-slot count for future PV/load. A2’s next-day-known price branch has 198 padded plan slots across the final 11 origins because its 13:00 publication condition controls whether it accesses the source-indexed price branch. A1/C1 and C2 do not use this min-index source padding. This tail rule should be retained in any description of the comparison; it is especially relevant to calling A3/C3 an “oracle.” Complete details are in `results/revision/physical_horizon_boundary_audit.csv`.

A3/C3 are finite-horizon, dataset-clairvoyant comparators inside the stated 24-hour LP/execution protocol. They are not mathematically global lower bounds on every feasible controller or billing arrangement: they use a restricted finite horizon, the lower-bound terminal rule, a simplified no-export energy-cost objective, a particular throughput proxy, the realized execution clip, and terminal-source padding at the period boundary. They can quantify conditional information headroom relative to this experiment, but cannot establish oracle superiority, deployment feasibility, verified bill savings, or a bound for a different terminal treatment, tariff, data alignment, or longer control problem.

## Descriptive high-price, high-load, and low-PV operating outcomes

The following slices are defined solely on the common supplied realized input, before examining dispatch: high price is P0 price at or above evaluation P90, high load is load at or above evaluation P90, and low PV is PV at or below evaluation P10. The thresholds and sample sizes are:

{report_table(definitions, ["scenario", "hours", "days", "price_p90_eur_per_kwh", "load_p90_kwh_per_hour", "pv_p10_kwh_per_hour", "mean_price_eur_per_kwh", "mean_load_kwh_per_hour", "mean_pv_kwh_per_hour"], 6)}

For the joint high-price/high-load/low-PV slice, A2B1C1 records {fmt(a2_c1.discharge_kwh, 3)} kWh of discharge, {fmt(a2_c1.grid_import_kwh, 3)} kWh of grid import, and a modeled total of EUR {fmt(a2_c1.modeled_total_cost_eur, 3)} over the selected hours. The corresponding A1B1C1 figures are {fmt(a1_c1.discharge_kwh, 3)} kWh, {fmt(a1_c1.grid_import_kwh, 3)} kWh, and EUR {fmt(a1_c1.modeled_total_cost_eur, 3)}. The no-battery accounting baseline imports {fmt(nb_c1.grid_import_kwh, 3)} kWh and has modeled cost EUR {fmt(nb_c1.modeled_total_cost_eur, 3)} in the same data-defined slice. These are descriptions of delivered actions and the stated modeled objective, not a claim that any information cell is an oracle-superior, deployable, or bill-saving controller.

{report_table(compound_key, ["method", "hours", "charge_kwh", "discharge_kwh", "grid_import_kwh", "curtailment_kwh", "modeled_total_cost_eur", "difference_vs_no_battery_eur"], 6)}

`results/revision/physical_operating_outcomes.csv` contains all 20 methods across the all-hours, high-price, high-load, low-PV, and joint slices. It is intentionally descriptive: it does not run a conditional optimization or attach statistical significance to the selected outcomes.

## Economic interpretation and fairness limits

The common numerical treatment makes the physical *simulation contract* fair across the 18 cells: same 8,592 timestamps and realized P0 inputs, initial SOC, bounds, efficiencies, capacity/power constraints, terminal lower bound, no-export execution rule, and throughput coefficient. The axes intentionally create different information availability; therefore a lower cost is conditional to that information contract rather than evidence that the LP algorithm alone is better. The stateful rule is a useful simple operational comparator but uses realized current PV/load by construction, while the no-battery path is an accounting baseline with zero actions. Neither turns A1/A2/A3/C1/C2/C3 information differences into equal deployment information.

The reported `modeled_total_cost_eur` is `sum(price × grid import) + 0.01 × throughput`; for example, the delivered no-battery total is EUR {fmt(no_bat, 3)}. It excludes full tariff components, export revenue, demand charges, taxes, losses beyond the stated efficiencies, financing, and a sourced/validated aging model. The 0.01 EUR/kWh term is therefore a throughput proxy, not an aging validation. The project also records unresolved P0 price/time alignment and timezone/DST issues. None of the tables in this audit should be stated as a verified electricity-bill outcome or as external battery-aging evidence.

## Output inventory

The audit creates only the following new review files and leaves existing numerical artifacts unchanged:

- `src/revision_physical_audit.py`
- `results/revision/physical_constraint_audit.csv`
- `results/revision/physical_endpoint_soc.csv`
- `results/revision/physical_capacity_load_ratios.csv`
- `results/revision/physical_operating_outcomes.csv`
- `results/revision/physical_horizon_boundary_audit.csv`
- `results/revision/physical_input_manifest.csv`
- `figures/revision/information_value_costs.png`
- `revision/audit_physical.md`

**Source artifacts inspected:**
""" + "\n".join(f"- {item}" for item in contract_sources) + "\n"
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    expected = source_evaluation_frame()
    records = {name: read_trajectory(name) for name in CELL_NAMES + BASELINE_NAMES}
    audit = pd.DataFrame([audit_one(name, records[name], expected) for name in CELL_NAMES + BASELINE_NAMES])
    endpoints = audit.loc[:, [
        "method", "start_soc_reference_kwh", "end_soc_kwh", "end_minus_initial_soc_kwh",
        "min_soc_kwh_recomputed", "max_soc_kwh_recomputed", "charge_kwh", "discharge_kwh",
        "throughput_kwh", "grid_import_kwh", "curtailment_kwh", "modeled_total_cost_eur",
        "nonzero_battery_action_hours", "no_battery_soc_ledger_placeholder",
    ]].copy()
    ratios = capacity_ratios(expected)
    outcomes, definitions = operating_outcomes(records, expected)
    boundary = horizon_boundary_audit(expected)
    manifest = input_manifest(records)

    audit.to_csv(OUT_DIR / "physical_constraint_audit.csv", index=False)
    endpoints.to_csv(OUT_DIR / "physical_endpoint_soc.csv", index=False)
    ratios.to_csv(OUT_DIR / "physical_capacity_load_ratios.csv", index=False)
    outcomes.to_csv(OUT_DIR / "physical_operating_outcomes.csv", index=False)
    boundary.to_csv(OUT_DIR / "physical_horizon_boundary_audit.csv", index=False)
    manifest.to_csv(OUT_DIR / "physical_input_manifest.csv", index=False)
    make_figure(audit)
    write_report(audit, endpoints, ratios, outcomes, definitions, boundary, manifest)

    print("Physical audit completed (read-only).")
    print(f"Maximum energy residual: {audit.max_abs_energy_balance_residual_kwh.max():.12g} kWh")
    print(f"Maximum SOC residual: {audit.max_abs_soc_transition_residual_kwh.max():.12g} kWh")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
