from pathlib import Path
import json
import time
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pyomo.environ import ConcreteModel, RangeSet, Var, NonNegativeReals, Constraint, Objective, minimize, SolverFactory, value

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Dataset.xlsx"
OUT = ROOT / "results"
FIG = ROOT / "figures"
CLEAN = ROOT / "data" / "cleaned_2023_hourly.csv"
OUT.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)

# -----------------------------
# 1) Read only the real time-series rows
# -----------------------------
df = pd.read_excel(DATA, sheet_name="2023 data", usecols="A:F")
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df = df.dropna(subset=["Date"]).copy()
df = df.sort_values("Date").drop_duplicates("Date", keep="first")
num_cols = [c for c in df.columns if c != "Date"]
for c in num_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=num_cols).reset_index(drop=True)

# The workbook labels PV/load as kW, but observed values (e.g. load ~2,300)
# are implausible as kW for a single residential system. Preserve raw values and
# explicitly create a kW interpretation by dividing by 1000.
df["pv_kw"] = df["PV generation (kW)"] / 1000.0
df["load_kw"] = df["Consumption (kW)"] / 1000.0
df["price_eur_per_kwh"] = df["Energy price (EUR/kWh)"]
df["date"] = df["Date"].dt.strftime("%Y-%m-%d %H:%M:%S")
out_cols = ["date", "pv_kw", "load_kw", "price_eur_per_kwh", "PV generation (kW)", "Consumption (kW)", "Consumption (pu)", "Energy price (EUR/MWh)"]
df[out_cols].to_csv(CLEAN, index=False)

# Diagnostics
interval_hours = df["Date"].diff().dropna().dt.total_seconds() / 3600
zeros = {c: int((df[c] == 0).sum()) for c in ["pv_kw", "load_kw", "price_eur_per_kwh"]}
diagnostics = {
    "source": str(DATA),
    "cleaned_rows": int(len(df)),
    "start": str(df["Date"].min()),
    "end": str(df["Date"].max()),
    "duplicate_dates_removed": int(len(pd.to_datetime(pd.read_excel(DATA, sheet_name="2023 data", usecols="A")["Date"], errors="coerce").dropna()) - len(df)),
    "missing_numeric_after_cleaning": {c: int(df[c].isna().sum()) for c in num_cols},
    "time_step_hours_min": float(interval_hours.min()),
    "time_step_hours_max": float(interval_hours.max()),
    "raw_value_ranges": {c: {"min": float(df[c].min()), "max": float(df[c].max())} for c in num_cols},
    "zero_counts_after_cleaning": zeros,
    "unit_assumption": "Raw PV and consumption columns are divided by 1000 because values are labelled kW but magnitudes are consistent with W-scale observations. This must be confirmed from the dataset documentation or authors before publication.",
    "model_assumptions": {
        "battery_capacity_kwh": 10.0,
        "battery_power_kw": 5.0,
        "charge_efficiency": 0.95,
        "discharge_efficiency": 0.95,
        "initial_and_terminal_soc_fraction": 0.50,
        "grid_export": False,
        "degradation_cost_eur_per_kwh_throughput": 0.01,
        "daily_reset": True,
    },
}
(OUT / "diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")

# -----------------------------
# 2) Heuristic and LP optimizer
# -----------------------------
CAP = 10.0
P_MAX = 5.0
ETA_C = 0.95
ETA_D = 0.95
SOC0 = 0.5 * CAP
DEG_COST = 0.01


def heuristic(day):
    soc = SOC0
    rows = []
    for _, r in day.iterrows():
        pv, load, price = r.pv_kw, r.load_kw, r.price_eur_per_kwh
        net = pv - load
        charge = min(max(net, 0), P_MAX, max(0, (CAP - soc) / ETA_C))
        discharge = min(max(-net, 0), P_MAX, max(0, (soc - 0.1 * CAP) * ETA_D))
        grid = max(0, load + charge - pv - discharge)
        soc_next = soc + ETA_C * charge - discharge / ETA_D
        rows.append((r.Date, pv, load, price, charge, discharge, grid, soc_next, price * grid + DEG_COST * (charge + discharge)))
        soc = soc_next
    return pd.DataFrame(rows, columns=["Date","pv_kw","load_kw","price","charge_kw","discharge_kw","grid_kw","soc_kwh","cost_eur"])


def optimize_day(day):
    n = len(day)
    m = ConcreteModel()
    m.T = RangeSet(0, n-1)
    m.charge = Var(m.T, domain=NonNegativeReals, bounds=(0, P_MAX))
    m.discharge = Var(m.T, domain=NonNegativeReals, bounds=(0, P_MAX))
    m.grid = Var(m.T, domain=NonNegativeReals)
    m.curtail = Var(m.T, domain=NonNegativeReals)
    m.soc = Var(RangeSet(0, n), domain=NonNegativeReals, bounds=(0.1 * CAP, 0.9 * CAP))
    m.soc[0].fix(SOC0)
    m.soc[n].fix(SOC0)
    def balance(mm, t):
        r = day.iloc[t]
        return mm.grid[t] + r.pv_kw - mm.curtail[t] + mm.discharge[t] == r.load_kw + mm.charge[t]
    m.balance = Constraint(m.T, rule=balance)
    def pv_limit(mm, t):
        return mm.curtail[t] <= day.iloc[t].pv_kw
    m.pv_limit = Constraint(m.T, rule=pv_limit)
    def soc_rule(mm, t):
        return mm.soc[t+1] == mm.soc[t] + ETA_C * mm.charge[t] - mm.discharge[t] / ETA_D
    m.soc_transition = Constraint(m.T, rule=soc_rule)
    m.obj = Objective(expr=sum(day.iloc[t].price_eur_per_kwh * m.grid[t] + DEG_COST * (m.charge[t] + m.discharge[t]) for t in range(n)), sense=minimize)
    solver = SolverFactory("highs")
    start = time.perf_counter()
    result = solver.solve(m, tee=False)
    elapsed = time.perf_counter() - start
    if str(result.solver.termination_condition) not in {"optimal", "feasible"}:
        raise RuntimeError(f"Solver failed: {result.solver.termination_condition}")
    rows = []
    for t in range(n):
        r = day.iloc[t]
        rows.append((r.Date, r.pv_kw, r.load_kw, r.price_eur_per_kwh, value(m.charge[t]), value(m.discharge[t]), value(m.grid[t]), value(m.curtail[t]), value(m.soc[t+1]), value(m.obj) / n, elapsed))
    return pd.DataFrame(rows, columns=["Date","pv_kw","load_kw","price","charge_kw","discharge_kw","grid_kw","curtail_kw","soc_kwh","objective_share_eur","solve_seconds"]), float(value(m.obj)), elapsed


def summarize(x, method):
    return {
        "method": method,
        "energy_cost_eur": float((x["price"] * x["grid_kw"]).sum()),
        "degradation_cost_eur": float(DEG_COST * (x["charge_kw"] + x["discharge_kw"]).sum()),
        "total_cost_eur": float((x["price"] * x["grid_kw"]).sum() + DEG_COST * (x["charge_kw"] + x["discharge_kw"]).sum()),
        "grid_import_kwh": float(x["grid_kw"].sum()),
        "pv_curtailment_kwh": float(x.get("curtail_kw", pd.Series(0, index=x.index)).sum()),
        "battery_throughput_kwh": float((x["charge_kw"] + x["discharge_kw"]).sum()),
        "min_soc_kwh": float(x["soc_kwh"].min()),
        "max_soc_kwh": float(x["soc_kwh"].max()),
    }

# Run a transparent prototype on the first complete 30 days to keep the first
# experiment small and auditable; the cleaned full year is retained for later.
df["day"] = df["Date"].dt.date
available_days = list(df.groupby("day", sort=True))
selected = available_days[:30]
all_heur, all_opt, summaries = [], [], []
for day_key, day in selected:
    h = heuristic(day)
    o, obj, elapsed = optimize_day(day)
    all_heur.append(h)
    all_opt.append(o)
    summaries.append({"date": str(day_key), "heuristic": summarize(h, "rule_based"), "optimized": summarize(o, "lp_optimized"), "lp_solve_seconds": elapsed})

heur = pd.concat(all_heur, ignore_index=True)
opt = pd.concat(all_opt, ignore_index=True)
heur.to_csv(OUT / "rule_based_30days.csv", index=False)
opt.to_csv(OUT / "lp_optimized_30days.csv", index=False)
(OUT / "comparison_30days.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")

# Aggregate summary
agg = []
for name, x in [("rule_based", heur), ("lp_optimized", opt)]:
    agg.append(summarize(x, name))
summary_df = pd.DataFrame(agg)
summary_df.to_csv(OUT / "summary_30days.csv", index=False)

# Figures: first day and aggregate daily costs
first_day = selected[0][0]
hd = heur[heur.Date.dt.date == first_day]
od = opt[opt.Date.dt.date == first_day]
fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
axes[0].plot(hd.Date, hd.load_kw, label="Load (kW)", color="#333333")
axes[0].plot(hd.Date, hd.pv_kw, label="PV (kW)", color="#e69f00")
axes[0].set_ylabel("kW"); axes[0].legend(ncol=2); axes[0].set_title(f"Prototype input and battery operation — {first_day}")
axes[1].step(hd.Date, hd.soc_kwh, where="post", label="Rule-based SOC", color="#56b4e9")
axes[1].step(od.Date, od.soc_kwh, where="post", label="LP-optimized SOC", color="#0072b2")
axes[1].set_ylabel("SOC (kWh)"); axes[1].legend()
axes[2].step(hd.Date, hd.grid_kw, where="post", label="Rule-based grid", color="#999999")
axes[2].step(od.Date, od.grid_kw, where="post", label="LP-optimized grid", color="#d55e00")
axes[2].set_ylabel("Grid import (kW)"); axes[2].legend()
fig.tight_layout(); fig.savefig(FIG / "prototype_first_day.png", dpi=180); plt.close(fig)

cost_daily = pd.DataFrame({"Date": pd.to_datetime(heur.Date.dt.date.unique())})
for name, x in [("rule_based", heur), ("lp_optimized", opt)]:
    xx = x.assign(day=x.Date.dt.date)
    cost_daily[name] = xx.groupby("day").apply(lambda z: (z.price*z.grid_kw).sum() + DEG_COST*(z.charge_kw+z.discharge_kw).sum(), include_groups=False).values
cost_daily.to_csv(OUT / "daily_costs_30days.csv", index=False)
fig, ax = plt.subplots(figsize=(12, 4.5))
ax.plot(cost_daily.Date, cost_daily.rule_based, label="Rule-based", color="#999999")
ax.plot(cost_daily.Date, cost_daily.lp_optimized, label="LP optimized", color="#0072b2")
ax.set_ylabel("Daily cost (EUR)"); ax.set_title("Daily operating cost comparison — first 30 days")
ax.legend(); fig.tight_layout(); fig.savefig(FIG / "daily_cost_comparison.png", dpi=180); plt.close(fig)

print(json.dumps({"cleaned_csv": str(CLEAN), "summary": agg, "figures": [str(FIG / "prototype_first_day.png"), str(FIG / "daily_cost_comparison.png")]}, indent=2))
