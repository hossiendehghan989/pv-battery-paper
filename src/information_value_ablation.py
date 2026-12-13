from __future__ import annotations

"""Three-axis information-value ablation for the PV-battery prototype.

All cells use the same hourly receding-horizon simulator. Existing result files
are never touched; outputs are written below results/information_value_ablation/.
"""
from pathlib import Path
from itertools import product
import gzip
import json
import time
from typing import Iterable
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cleaned_2023_hourly.csv"
OUT = ROOT / "results" / "information_value_ablation"
OUT.mkdir(parents=True, exist_ok=True)

CAP, P_MAX = 2.4, 2.4
ETA_C = ETA_D = 0.95
SOC_MIN, SOC_MAX, SOC0 = 0.1 * CAP, 0.9 * CAP, 0.5 * CAP
HISTORY_DAYS = 7
EVAL_START = HISTORY_DAYS * 24
DEFAULT_DEG = 0.01
SEED = 20231025
PRICE_PUBLICATION_HOUR = 13

AXES = {
    "A1": "history_only",
    "A2": "known_day_ahead",
    "A3": "oracle_price",
    "B0": "no_current_nowcast",
    "B1": "current_nowcast",
    "C1": "seven_day_mean",
    "C2": "persistence",
    "C3": "oracle_future_pv_load",
}


def load_data() -> pd.DataFrame:
    d = pd.read_csv(DATA, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    d["day"] = d.date.dt.date
    d["hour"] = d.date.dt.hour
    d["pv"] = d.pv_kw.astype(float)
    d["load"] = d.load_kw.astype(float)
    d["price"] = d.price_eur_per_kwh.astype(float)
    if len(d) != 8760 or d.date.duplicated().any():
        raise ValueError("Expected 8,760 unique hourly observations")
    if not np.allclose(d.date.diff().dropna().dt.total_seconds() / 3600, 1):
        raise ValueError("Input time series is not strictly hourly")
    return d


def historical_hourly(d: pd.DataFrame, ts: pd.Timestamp) -> pd.DataFrame:
    """Seven complete observed days strictly before ts, grouped by local hour."""
    hist = d[d.date < ts].tail(24 * HISTORY_DAYS)
    if len(hist) != 24 * HISTORY_DAYS:
        raise ValueError(f"Insufficient history at {ts}")
    g = hist.groupby(hist.date.dt.hour)[["pv", "load", "price"]].mean()
    return g.reindex(range(24)).reset_index(drop=True)


def previous_day_value(d: pd.DataFrame, ts: pd.Timestamp, col: str, fallback: pd.DataFrame) -> float:
    target = ts - pd.Timedelta(days=1)
    x = d.loc[d.date == target, col]
    return float(x.iloc[0]) if len(x) else float(fallback.loc[ts.hour, col])


def forecast_at(d: pd.DataFrame, idx: int, price_axis: str, nowcast: bool, future_mode: str) -> pd.DataFrame:
    """Create a 24-hour information set at idx; no target value leaks by default."""
    ts = pd.Timestamp(d.loc[idx, "date"])
    hist = historical_hourly(d, ts)
    rows = []
    for k in range(24):
        target_ts = ts + pd.Timedelta(hours=k)
        j = min(idx + k, len(d) - 1)
        # PV/load information: B1 grants only the current realized hour;
        # C3 grants realized future values, subject to B0 withholding k=0.
        if k == 0 and nowcast:
            pv, load = float(d.loc[idx, "pv"]), float(d.loc[idx, "load"])
        elif k >= 1 and future_mode == "C3":
            pv, load = float(d.loc[j, "pv"]), float(d.loc[j, "load"])
        elif future_mode == "C2":
            pv = previous_day_value(d, target_ts, "pv", hist)
            load = previous_day_value(d, target_ts, "load", hist)
        else:
            pv, load = float(hist.loc[target_ts.hour, "pv"]), float(hist.loc[target_ts.hour, "load"])

        # Price information. A2 treats next-day prices as known from 13:00 on
        # the fixed-UTC+1 dataset-label clock.
        if price_axis == "A3":
            price = float(d.loc[j, "price"])
        elif price_axis == "A2":
            same_day_known = target_ts.date() == ts.date() and target_ts >= ts
            next_day_known = (target_ts.date() == (ts + pd.Timedelta(days=1)).date()
                              and ts.hour >= PRICE_PUBLICATION_HOUR)
            price = float(d.loc[j, "price"]) if (same_day_known or next_day_known) else float(hist.loc[target_ts.hour, "price"])
        else:
            price = float(hist.loc[target_ts.hour, "price"])
        rows.append((target_ts, pv, load, price))
    return pd.DataFrame(rows, columns=["date", "pv", "load", "price"])


def solve_lp(forecast: pd.DataFrame, soc: float, deg: float) -> tuple[tuple[float, float], str, float]:
    """Solve a constrained LP and return first (charge, discharge), status, seconds."""
    n = len(forecast)
    oc, od, og, oq, os = 0, n, 2*n, 3*n, 4*n
    N = os + n + 1
    obj = np.zeros(N)
    obj[og:og+n] = forecast.price.to_numpy()
    obj[oc:oc+n] = deg; obj[od:od+n] = deg
    Aeq, beq, Aub, bub = [], [], [], []
    for t in range(n):
        row = np.zeros(N); row[og+t] = 1; row[oq+t] = -1; row[oc+t] = -1; row[od+t] = 1
        Aeq.append(row); beq.append(float(forecast.load.iloc[t] - forecast.pv.iloc[t]))
        row = np.zeros(N); row[os+t+1] = 1; row[os+t] = -1; row[oc+t] = -ETA_C; row[od+t] = 1/ETA_D
        Aeq.append(row); beq.append(0.0)
        # Prevent simultaneous charging/discharging in the continuous relaxation.
        row = np.zeros(N); row[oc+t] = 1; row[od+t] = 1
        Aub.append(row); bub.append(P_MAX)
        row = np.zeros(N); row[oq+t] = 1
        Aub.append(row); bub.append(float(forecast.pv.iloc[t]))
    row = np.zeros(N); row[os] = 1; Aeq.append(row); beq.append(float(soc))
    row = np.zeros(N); row[os+n] = -1; Aub.append(row); bub.append(-SOC_MIN)
    bounds = [(0, P_MAX)]*n + [(0, P_MAX)]*n + [(0, None)]*n + [(0, None)]*n + [(SOC_MIN, SOC_MAX)]*(n+1)
    bounds[os] = (float(soc), float(soc))
    t0 = time.perf_counter()
    res = linprog(obj, A_ub=np.asarray(Aub), b_ub=np.asarray(bub), A_eq=np.asarray(Aeq), b_eq=np.asarray(beq), bounds=bounds, method="highs")
    elapsed = time.perf_counter() - t0
    status = "optimal" if res.success else str(res.message)
    if not res.success:
        raise RuntimeError(f"Non-optimal LP status at {forecast.date.iloc[0]}: {res.message}")
    return (float(res.x[oc]), float(res.x[od])), status, elapsed


def execute(r: pd.Series, action: tuple[float, float], soc: float) -> dict:
    cp, dp = action
    c = min(cp, P_MAX, max(0.0, (SOC_MAX - soc) / ETA_C))
    dis = min(dp, max(0.0, P_MAX-c), max(0.0, (soc - SOC_MIN) * ETA_D))
    # Enforce the realized no-export contract. A forecast-feasible discharge
    # must not be executed beyond the actual net-load deficit or be relabelled
    # as PV curtailment.
    dis = min(dis, max(0.0, float(r.load) + c - float(r.pv)))
    grid = max(0.0, float(r.load) + c - float(r.pv) - dis)
    cur = max(0.0, float(r.pv) - float(r.load) - c + dis)
    soc_new = soc + ETA_C*c - dis/ETA_D
    return {"date": r.date, "pv": r.pv, "load": r.load, "price": r.price,
            "charge": c, "discharge": dis, "grid": grid, "curtail": cur, "soc": soc_new}


def run_cell(d: pd.DataFrame, a: str, b: str, c: str, deg: float = DEFAULT_DEG) -> tuple[pd.DataFrame, dict]:
    rows, solves, statuses = [], [], []
    soc = SOC0
    for idx in range(EVAL_START, len(d)):
        f = forecast_at(d, idx, a, b == "B1", c)
        action, status, elapsed = solve_lp(f, soc, deg)
        row = execute(d.loc[idx], action, soc)
        soc = float(row["soc"])
        row.update(cell=f"{a}{b}{c}", price_axis=a, nowcast_axis=b, future_axis=c,
                   solve_seconds=elapsed, solver_status=status)
        rows.append(row); solves.append(elapsed); statuses.append(status)
    x = pd.DataFrame(rows)
    summary = summarize(x, f"{a}{b}{c}", deg)
    summary.update({"price_axis": a, "nowcast_axis": b, "future_axis": c,
                    "mean_solve_seconds": float(np.mean(solves)),
                    "p95_solve_seconds": float(np.quantile(solves, .95)),
                    "solver_status_counts": dict(pd.Series(statuses).value_counts())})
    return x, summary


def run_cell_job(args):
    return run_cell(*args)


def run_baselines(d: pd.DataFrame, deg: float = DEFAULT_DEG) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    # Only the stateful PV-surplus/load-deficit rule is a headline simple
    # comparator. The price-threshold policy is calibrated on a separate
    # 60-day training split in run_final_ablation.py and is intentionally not
    # exposed here as the old, same-hour-price rule.
    outs = {"no_battery": [], "stateful_rule": []}
    soc_rule = SOC0
    for idx in range(EVAL_START, len(d)):
        r = d.loc[idx]
        # Stateful PV-surplus / load-deficit rule with realized current hour.
        net = float(r.pv - r.load)
        act_rule = (min(max(net, 0), P_MAX, max(0, (SOC_MAX-soc_rule)/ETA_C)),
                    min(max(-net, 0), P_MAX, max(0, (soc_rule-SOC_MIN)*ETA_D)))
        rr = execute(r, act_rule, soc_rule); soc_rule = rr["soc"]; rr.update(method="stateful_rule")
        outs["stateful_rule"].append(rr)
        nb = {"date": r.date, "pv": r.pv, "load": r.load, "price": r.price,
              "charge": 0., "discharge": 0., "grid": max(0., r.load-r.pv),
              "curtail": max(0., r.pv-r.load), "soc": SOC0, "method": "no_battery"}
        outs["no_battery"].append(nb)
    frames = {k: pd.DataFrame(v) for k,v in outs.items()}
    return frames, [summarize(x, k, deg) for k,x in frames.items()]


def summarize(x: pd.DataFrame, method: str, deg: float = DEFAULT_DEG) -> dict:
    thr = float((x.charge + x.discharge).sum())
    return {"method": method, "hours": int(len(x)), "days": int(x.date.dt.date.nunique()),
            "energy_cost_eur": float((x.price*x.grid).sum()), "degradation_proxy_eur": deg*thr,
            "total_cost_eur": float((x.price*x.grid).sum() + deg*thr),
            "grid_import_kwh": float(x.grid.sum()), "curtailment_kwh": float(x.curtail.sum()),
            "throughput_kwh": thr, "min_soc_kwh": float(x.soc.min()), "max_soc_kwh": float(x.soc.max()),
            "max_energy_balance_residual": float(np.max(np.abs(x.grid + x.pv - x.curtail + x.discharge - x.load - x.charge))),
            "max_soc_residual": float(np.max(np.abs(x.soc.diff().fillna(0) - (ETA_C*x.charge - x.discharge/ETA_D))))}


def daily_costs(x: pd.DataFrame) -> pd.Series:
    return x.assign(day=x.date.dt.date).groupby("day").apply(lambda z: (z.price*z.grid).sum() + DEFAULT_DEG*(z.charge+z.discharge).sum(), include_groups=False)


def moving_block_ci(diff: np.ndarray, block: int, n_boot: int = 5000, seed: int = SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed + block)
    n = len(diff); blocks = [diff[i:i+block] for i in range(n-block+1)]
    means = np.empty(n_boot)
    for b in range(n_boot):
        sample = []
        while len(sample) < n:
            sample.extend(blocks[int(rng.integers(0, len(blocks)))])
        means[b] = np.mean(sample[:n])
    return float(np.quantile(means, .025)), float(np.quantile(means, .975))


def write_compressed(x: pd.DataFrame, name: str) -> None:
    path = OUT / f"{name}.csv.gz"
    x.to_csv(path, index=False, compression="gzip")


def price_corrected(d: pd.DataFrame) -> pd.DataFrame:
    """Apply the existing official audit values to the ten mismatches only."""
    audit = ROOT / "results" / "final_gates" / "zero_price_omie_audit.csv"
    if not audit.exists():
        return d.copy()
    a = pd.read_csv(audit, parse_dates=["timestamp"])
    # The legacy audit is intentionally not used as a DST correction. This robustness
    # branch applies only explicit nonzero OMIE values at matching source timestamps.
    out = d.copy()
    for _, r in a[a.omie_found.astype(bool) & ~a.omie_zero.astype(bool)].iterrows():
        mask = out.date == r.timestamp
        if mask.any() and pd.notna(r.omie_pt_price_raw):
            out.loc[mask, "price"] = float(r.omie_pt_price_raw) / 1000.0
    return out


def main() -> None:
    """Compatibility entry point; run the audit and write-once final pipeline."""
    from audit_reference_gap import run_audit
    run_audit()
    from run_final_ablation import main as final_main
    final_main()

if __name__ == "__main__":
    main()
