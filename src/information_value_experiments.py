from pathlib import Path
import json
import time
import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cleaned_2023_hourly.csv"
OUT = ROOT / "results" / "information_value"
OUT.mkdir(parents=True, exist_ok=True)

CAP = 2.4
P_MAX = 2.4
ETA_C = 0.95
ETA_D = 0.95
SOC_MIN = 0.1 * CAP
SOC_MAX = 0.9 * CAP
SOC0 = 0.5 * CAP
DEG = 0.01
HISTORY_DAYS = 7


def load_data():
    d = pd.read_csv(DATA, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    d["day"] = d.date.dt.date
    d["hour"] = d.date.dt.hour
    d["pv"] = d.pv_kw.astype(float)
    d["load"] = d.load_kw.astype(float)
    d["price"] = d.price_eur_per_kwh.astype(float)
    d["key"] = d.date
    return d


def solve_lp(forecast, soc, terminal="min"):
    n = len(forecast)
    oc, od, og, oq, os = 0, n, 2*n, 3*n, 4*n
    N = os + n + 1
    obj = np.zeros(N)
    obj[og:og+n] = forecast.price.to_numpy()
    obj[oc:oc+n] = DEG
    obj[od:od+n] = DEG
    Aeq, beq = [], []
    for t in range(n):
        row = np.zeros(N)
        row[og+t] = 1; row[oq+t] = -1; row[oc+t] = -1; row[od+t] = 1
        Aeq.append(row); beq.append(float(forecast.load.iloc[t] - forecast.pv.iloc[t]))
        row = np.zeros(N)
        row[os+t+1] = 1; row[os+t] = -1; row[oc+t] = -ETA_C; row[od+t] = 1/ETA_D
        Aeq.append(row); beq.append(0.0)
    row = np.zeros(N); row[os] = 1
    Aeq.append(row); beq.append(float(soc))
    Aub, bub = [], []
    if terminal == "min":
        row = np.zeros(N); row[os+n] = -1
        Aub.append(row); bub.append(-SOC_MIN)
    elif terminal == "initial":
        row = np.zeros(N); row[os+n] = 1
        Aeq.append(row); beq.append(float(soc))
    bounds = [(0, P_MAX)] * n + [(0, P_MAX)] * n + [(0, None)] * n + [(0, None)] * n + [(SOC_MIN, SOC_MAX)] * (n+1)
    bounds[os] = (float(soc), float(soc))
    res = linprog(obj, A_ub=np.array(Aub) if Aub else None, b_ub=np.array(bub) if Aub else None,
                  A_eq=np.array(Aeq), b_eq=np.array(beq), bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(res.message)
    return float(res.x[oc]), float(res.x[od])


def seven_day_mean(d, ts):
    hist = d[d.date < ts].tail(24 * HISTORY_DAYS)
    g = hist.groupby(hist.date.dt.hour)[["pv", "load", "price"]].mean().reindex(range(24))
    return g.reset_index(drop=True)


def horizon_forecast(d, idx, mode):
    ts = d.loc[idx, "date"]
    mean = seven_day_mean(d, ts)
    rows = []
    for k in range(24):
        j = idx + k
        if j >= len(d):
            j = len(d) - 1
        hour = (ts + pd.Timedelta(hours=k)).hour
        if mode == "oracle":
            pv, load = d.loc[j, "pv"], d.loc[j, "load"]
        elif mode == "nowcast_aligned":
            if k == 0:
                pv, load = d.loc[idx, "pv"], d.loc[idx, "load"]
            else:
                pv, load = mean.loc[hour, "pv"], mean.loc[hour, "load"]
        elif mode == "persistence":
            # Previous-day same-hour persistence is available before the target hour.
            prev = d[d.date == (ts + pd.Timedelta(hours=k) - pd.Timedelta(days=1))]
            if len(prev):
                pv, load = prev.iloc[0][["pv", "load"]]
            else:
                pv, load = mean.loc[hour, "pv"], mean.loc[hour, "load"]
        elif mode == "seven_day_mean":
            pv, load = mean.loc[hour, "pv"], mean.loc[hour, "load"]
        else:
            raise ValueError(mode)
        # Price is kept at the history-only mean for every non-oracle method.
        price = d.loc[j, "price"] if mode == "oracle" else mean.loc[hour, "price"]
        rows.append((pv, load, price))
    return pd.DataFrame(rows, columns=["pv", "load", "price"])


def execute_hour(r, action, soc):
    c_plan, d_plan = action
    c = min(c_plan, P_MAX, max(0.0, (SOC_MAX - soc) / ETA_C))
    dis = min(d_plan, P_MAX, max(0.0, (soc - SOC_MIN) * ETA_D))
    grid = max(0.0, float(r.load) + c - float(r.pv) - dis)
    cur = max(0.0, float(r.pv) - float(r.load) - c + dis)
    soc_new = soc + ETA_C*c - dis/ETA_D
    return c, dis, grid, cur, soc_new


def run_receding(d, mode):
    rows = []
    soc = SOC0
    solves = []
    first_eval = HISTORY_DAYS * 24
    for idx in range(first_eval, len(d)):
        t0 = time.perf_counter()
        f = horizon_forecast(d, idx, mode)
        action = solve_lp(f, soc, terminal="min")
        solves.append(time.perf_counter() - t0)
        r = d.loc[idx]
        c, dis, grid, cur, soc = execute_hour(r, action, soc)
        rows.append({"date": r.date, "price": r.price, "pv": r.pv, "load": r.load,
                     "charge": c, "discharge": dis, "grid": grid, "curtail": cur, "soc": soc})
    out = pd.DataFrame(rows)
    energy = float((out.price * out.grid).sum())
    throughput = float((out.charge + out.discharge).sum())
    summary = {
        "method": mode,
        "hours": int(len(out)),
        "days": int(out.date.dt.date.nunique()),
        "energy_cost_eur": energy,
        "degradation_cost_eur": DEG * throughput,
        "total_cost_eur": energy + DEG * throughput,
        "grid_import_kwh": float(out.grid.sum()),
        "curtailment_kwh": float(out.curtail.sum()),
        "throughput_kwh": throughput,
        "min_soc_kwh": float(out.soc.min()),
        "max_soc_kwh": float(out.soc.max()),
        "mean_solve_seconds": float(np.mean(solves)),
        "p95_solve_seconds": float(np.quantile(solves, 0.95)),
        "terminal_rule": "SOC lower bound only; first action executed",
        "information_contract": {
            "oracle": "realized future PV, load, and price; benchmark upper bound only",
            "nowcast_aligned": "current-hour realized PV/load; future seven-day mean; history-only price",
            "persistence": "previous-day same-hour PV/load; history-only price",
            "seven_day_mean": "preceding seven observed days by hour",
        }[mode],
    }
    out.to_csv(OUT / f"{mode}_receding_horizon.csv", index=False)
    return summary


def run_stateful_day_ahead(d):
    rows = []
    soc = SOC0
    solve_times = []
    days = sorted(d.day.unique())
    for di, day in enumerate(days):
        if di < HISTORY_DAYS:
            continue
        actual = d[d.day == day].reset_index(drop=True)
        f24 = seven_day_mean(d, pd.Timestamp(day))
        # Corrected stateful day-ahead: carry realized SOC and use lower-bound-only terminal rule.
        t0 = time.perf_counter()
        plan = [solve_lp(f24, soc, terminal="min")]
        # Solve once for the whole 24-hour horizon by directly using all actions from a vector LP.
        # The helper below solves the complete horizon and returns all charge/discharge actions.
        actions = solve_full_day(f24, soc)
        solve_times.append(time.perf_counter() - t0)
        for k, r in actual.iterrows():
            c, dis, grid, cur, soc = execute_hour(r, actions[k], soc)
            rows.append({"date": r.date, "price": r.price, "pv": r.pv, "load": r.load,
                         "charge": c, "discharge": dis, "grid": grid, "curtail": cur, "soc": soc})
    out = pd.DataFrame(rows)
    energy = float((out.price*out.grid).sum()); thr = float((out.charge+out.discharge).sum())
    summary = {"method": "stateful_day_ahead_terminal_min", "hours": len(out), "days": int(out.date.dt.date.nunique()),
               "energy_cost_eur": energy, "degradation_cost_eur": DEG*thr, "total_cost_eur": energy+DEG*thr,
               "grid_import_kwh": float(out.grid.sum()), "curtailment_kwh": float(out.curtail.sum()),
               "throughput_kwh": thr, "min_soc_kwh": float(out.soc.min()), "max_soc_kwh": float(out.soc.max()),
               "mean_solve_seconds": float(np.mean(solve_times)),
               "terminal_rule": "SOC lower bound only; realized SOC carried across days"}
    out.to_csv(OUT / "stateful_day_ahead_terminal_min.csv", index=False)
    return summary


def solve_full_day(f, soc):
    n = len(f); oc, od, og, oq, os = 0, n, 2*n, 3*n, 4*n; N = os+n+1
    obj = np.zeros(N); obj[og:og+n] = f.price.to_numpy(); obj[oc:oc+n] = DEG; obj[od:od+n] = DEG
    Aeq=[]; beq=[]
    for t in range(n):
        row=np.zeros(N); row[og+t]=1; row[oq+t]=-1; row[oc+t]=-1; row[od+t]=1; Aeq.append(row); beq.append(float(f.load.iloc[t]-f.pv.iloc[t]))
        row=np.zeros(N); row[os+t+1]=1; row[os+t]=-1; row[oc+t]=-ETA_C; row[od+t]=1/ETA_D; Aeq.append(row); beq.append(0.)
    row=np.zeros(N); row[os]=1; Aeq.append(row); beq.append(float(soc))
    row=np.zeros(N); row[os+n]=-1
    Aub=np.array([row]); bub=np.array([-SOC_MIN])
    bounds=[(0,P_MAX)]*n+[(0,P_MAX)]*n+[(0,None)]*n+[(0,None)]*n+[(SOC_MIN,SOC_MAX)]*(n+1); bounds[os]=(float(soc),float(soc))
    res=linprog(obj,A_ub=Aub,b_ub=bub,A_eq=np.array(Aeq),b_eq=np.array(beq),bounds=bounds,method='highs')
    if not res.success: raise RuntimeError(res.message)
    return [(float(res.x[oc+t]),float(res.x[od+t])) for t in range(n)]


def main():
    d = load_data()
    summaries = [run_receding(d, m) for m in ["oracle", "nowcast_aligned", "persistence", "seven_day_mean"]]
    summaries.append(run_stateful_day_ahead(d))
    (OUT / "summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
