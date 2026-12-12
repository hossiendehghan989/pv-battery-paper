#!/usr/bin/env python3
"""Forecast-driven receding-horizon scheduling experiment (revision round).

Purpose
-------
Give the manuscript forecast-to-control evidence under the exact physical
execution contract of manuscript Section 4, using only existing artifacts:
the frozen adaptive-CQR quantile export (h = 1/6/12/24) and the cleaned
2023 hourly series. No refitting, no external data.

Design (fixed before running)
-----------------------------
- Execution panel: hours t = 168..8736 inclusive (8,569 hours). The common
  forecast panel is 168..8759 (8,592 targets); the last 23 hours are dropped
  because a 24-step plan issued at origin t-1 needs the h=24 anchor target
  t+23, which exists only for t <= 8736. All policies share this panel.
- Planning: 24-step LP at each hourly origin, first action executed,
  realized SOC carried forward (receding horizon with feedback).
- Forecast trajectory completion: the frozen export contains only horizons
  1/6/12/24, i.e. steps k = 0/5/11/23 of a plan issued at origin t-1.
  Intermediate steps are completed by linear interpolation of each quantile
  level across k, then clipped at zero and re-sorted per step. This is a
  declared construction, not a refit; it is a limitation of the experiment.
- Policies:
  * no_battery        : zero actions (accounting baseline).
  * persistence_det   : deterministic LP, forecast = previous-day same-hour
                        actuals for PV, load and price (causal for k <= 23).
  * adaptive_q50_det  : deterministic LP on interpolated q50 trajectories.
  * adaptive_scenario : two-stage stochastic LP, S = 20 scenarios.
                        Scenarios are quantile trajectories: stratified
                        levels u = (i+0.5)/S, one level per variable held
                        constant across all 24 steps (comonotonic within a
                        variable, preserving temporal rank dependence),
                        paired across variables by a seeded permutation
                        (independence across variables -- stated limitation).
                        Only the executed first action is common across
                        scenarios (non-anticipativity); later steps are
                        scenario recourse. Objective = mean scenario cost.
  * clairvoyant_det   : deterministic LP on realized future values;
                        finite-horizon clairvoyant comparator, not a bound
                        on any deployable policy and not a global optimum.
- Physical contract (manuscript Sec. 4): capacity 2.4 kWh, Pmax 2.4 kW,
  eta_c = eta_d = 0.95, SOC in [0.24, 2.16] kWh, initial SOC 1.2 kWh,
  terminal planned SOC >= 0.24 kWh, lambda = 0.01 EUR/kWh throughput proxy,
  no export: executed discharge clipped to max(0, load + charge - PV).
- Realized modeled cost per hour: price * grid_import + lambda*(c + d_exec).
  This is a market-price proxy total, never a retail bill saving.
- Uncertainty: paired circular block bootstrap of hourly cost differences,
  7-day (168 h) blocks, 2,000 replicates, seed 20261212.

Outputs (results/revision/):
  receding_horizon_hourly.csv   per-hour executed actions and costs
  receding_horizon_summary.csv  per-policy totals and feasibility checks
  receding_horizon_bootstrap.csv paired differences with bootstrap CIs
  receding_horizon_design.md    design, limitations, headline numbers

Run from the repository root:  python3 src/revision_receding_horizon.py
Optional smoke test:           RH_LIMIT=48 python3 src/revision_receding_horizon.py
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "cleaned_2023_hourly.csv"
FORECAST = ROOT / "results" / "step2c" / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"
OUT = ROOT / "results" / "revision"

H = 24
T_START, T_END = 168, 8736  # inclusive execution hours
CAP, PMAX = 2.4, 2.4
ETA = 0.95
S_MIN, S_MAX, SOC0 = 0.24, 2.16, 1.2
LAMBDA = 0.01
S_SCEN = 20
SEED = 20261212
ANCHOR_K = np.array([0, 5, 11, 23])  # steps for h = 1/6/12/24 at origin t-1
QCOLS = [f"q{int(q*100):02d}" for q in np.arange(0.05, 1.0, 0.05)]
QLEVELS = np.arange(0.05, 1.0, 0.05)


# ---------------------------------------------------------------- LP builder
def build_lp(n_scen: int):
    """Constant constraint structure; only RHS/objective/bounds change.

    Variable order per scenario: c(H), d(H), g(H), q(H), s(H+1).
    """
    nv_s = 4 * H + (H + 1)
    nv = n_scen * nv_s

    def idx(s, block, k):
        return s * nv_s + block * H + k  # blocks 0=c 1=d 2=g 3=q; s block offset 4H

    rows, cols, vals = [], [], []
    r = 0
    # balance: g - q + d - c = load - pv
    for s in range(n_scen):
        for k in range(H):
            for block, coef in ((2, 1.0), (3, -1.0), (1, 1.0), (0, -1.0)):
                rows.append(r); cols.append(idx(s, block, k)); vals.append(coef)
            r += 1
    # SOC: s_{k+1} - s_k - eta c_k + d_k/eta = 0
    for s in range(n_scen):
        base = s * nv_s + 4 * H
        for k in range(H):
            rows += [r, r, r, r]
            cols += [base + k + 1, base + k, idx(s, 0, k), idx(s, 1, k)]
            vals += [1.0, -1.0, -ETA, 1.0 / ETA]
            r += 1
    # non-anticipativity of executed action
    for s in range(1, n_scen):
        for block in (0, 1):
            rows += [r, r]; cols += [idx(s, block, 0), idx(0, block, 0)]
            vals += [1.0, -1.0]; r += 1
    a_eq = sparse.csr_matrix((vals, (rows, cols)), shape=(r, nv))

    rows, cols, vals = [], [], []
    r = 0
    for s in range(n_scen):  # c + d <= PMAX
        for k in range(H):
            rows += [r, r]; cols += [idx(s, 0, k), idx(s, 1, k)]
            vals += [1.0, 1.0]; r += 1
    a_ub = sparse.csr_matrix((vals, (rows, cols)), shape=(r, nv))
    b_ub = np.full(r, PMAX)
    return a_eq, a_ub, b_ub, nv_s


def solve_plan(pv, load, price, soc, lp):
    """pv/load/price: (n_scen, H) planned trajectories. Returns (c0, d0)."""
    a_eq, a_ub, b_ub, nv_s = lp
    n_scen = pv.shape[0]
    b_eq = np.zeros(a_eq.shape[0])
    b_eq[: n_scen * H] = (load - pv).ravel()
    obj = np.zeros(n_scen * nv_s)
    bounds = [(0.0, None)] * (n_scen * nv_s)
    for s in range(n_scen):
        base = s * nv_s
        obj[base: base + H] = LAMBDA / n_scen
        obj[base + H: base + 2 * H] = LAMBDA / n_scen
        obj[base + 2 * H: base + 3 * H] = price[s] / n_scen
        for k in range(H):  # curtailment bounded by planned PV
            bounds[base + 3 * H + k] = (0.0, float(pv[s, k]))
        for k in range(H + 1):
            bounds[base + 4 * H + k] = (S_MIN, S_MAX)
        bounds[base + 4 * H] = (soc, soc)
    res = linprog(obj, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"LP failed: {res.message}")
    return float(res.x[0]), float(res.x[H])


# ------------------------------------------------------------------- inputs
def load_inputs():
    data = pd.read_csv(DATA)
    assert len(data) == 8760
    actual = {v: data[c].to_numpy(float) for v, c in
              (("pv", "pv_kw"), ("load", "load_kw"), ("price", "price_eur_per_kwh"))}
    fc = pd.read_csv(FORECAST)
    # anchors[variable][origin] -> (4 anchors, 19 quantiles), origin = t-1
    anchors = {}
    for var in ("pv", "load", "price"):
        sub = fc[fc.variable == var]
        arr = np.full((8760, 4, len(QCOLS)), np.nan)
        for j, h in enumerate((1, 6, 12, 24)):
            s = sub[sub.horizon_h == h].sort_values("origin_index")
            arr[s.origin_index.to_numpy(int), j, :] = s[QCOLS].to_numpy(float)
        anchors[var] = arr
    return data, actual, anchors


def interp_traj(anchor_q):
    """(4,19) anchor quantiles -> (H,19) interpolated, clipped, re-sorted."""
    out = np.empty((H, anchor_q.shape[1]))
    for j in range(anchor_q.shape[1]):
        out[:, j] = np.interp(np.arange(H), ANCHOR_K, anchor_q[:, j])
    np.clip(out, 0.0, None, out=out)
    out.sort(axis=1)
    return out


def scenario_trajs(traj_by_var, rng):
    """Stratified comonotonic quantile trajectories, independent pairing."""
    levels = (np.arange(S_SCEN) + 0.5) / S_SCEN
    scen = {}
    for var, traj in traj_by_var.items():
        perm = rng.permutation(S_SCEN)
        u = levels[perm]
        # inverse CDF per step from the 19-quantile grid (linear, flat tails)
        vals = np.empty((S_SCEN, H))
        for k in range(H):
            vals[:, k] = np.interp(u, QLEVELS, traj[k])
        scen[var] = np.clip(vals, 0.0, None)
    return scen["pv"], scen["load"], scen["price"]


# ---------------------------------------------------------------- execution
def execute(c_plan, d_plan, pv_t, load_t, price_t, soc):
    d_exec = min(d_plan, max(0.0, load_t + c_plan - pv_t))
    # keep SOC feasible under clipping (d_exec <= d_plan only helps the floor;
    # charge was planned against soc, so the ceiling already holds)
    g = max(0.0, load_t + c_plan - pv_t - d_exec)
    q = max(0.0, pv_t + d_exec - load_t - c_plan)
    soc_next = soc + ETA * c_plan - d_exec / ETA
    cost = price_t * g + LAMBDA * (c_plan + d_exec)
    resid = (g + pv_t - q + d_exec) - (load_t + c_plan)
    return dict(c=c_plan, d=d_exec, g=g, q=q, soc_next=soc_next,
                cost=cost, resid=resid)


def main():
    t0 = time.time()
    limit = int(os.environ.get("RH_LIMIT", "0"))
    data, actual, anchors = load_inputs()
    hours = list(range(T_START, T_END + 1))
    if limit:
        hours = hours[:limit]
    lp_det = build_lp(1)
    lp_scen = build_lp(S_SCEN)
    rng = np.random.default_rng(SEED)
    policies = ["no_battery", "persistence_det", "adaptive_q50_det",
                "adaptive_scenario", "clairvoyant_det"]
    soc = {p: SOC0 for p in policies}
    recs = []
    for i, t in enumerate(hours):
        pv_t, load_t, price_t = (actual["pv"][t], actual["load"][t],
                                 actual["price"][t])
        traj = {v: interp_traj(anchors[v][t - 1]) for v in anchors}
        q50 = {v: traj[v][:, 9][None, :] for v in traj}  # q50 column index
        persist = {v: actual[v][t - 24: t][None, :] for v in actual}
        clair = {v: actual[v][t: t + H][None, :] for v in actual}
        plans = {
            "no_battery": (0.0, 0.0),
            "persistence_det": solve_plan(persist["pv"], persist["load"],
                                          persist["price"], soc["persistence_det"], lp_det),
            "adaptive_q50_det": solve_plan(q50["pv"], q50["load"], q50["price"],
                                           soc["adaptive_q50_det"], lp_det),
            "clairvoyant_det": solve_plan(clair["pv"], clair["load"],
                                          clair["price"], soc["clairvoyant_det"], lp_det),
        }
        spv, sload, sprice = scenario_trajs(traj, rng)
        plans["adaptive_scenario"] = solve_plan(spv, sload, sprice,
                                                soc["adaptive_scenario"], lp_scen)
        row = {"t": t, "timestamp": data.date[t], "pv": pv_t,
               "load": load_t, "price": price_t}
        for p in policies:
            ex = execute(*plans[p], pv_t, load_t, price_t, soc[p])
            soc[p] = ex["soc_next"]
            row[f"{p}_c"] = ex["c"]; row[f"{p}_d"] = ex["d"]
            row[f"{p}_g"] = ex["g"]; row[f"{p}_q"] = ex["q"]
            row[f"{p}_soc"] = ex["soc_next"]; row[f"{p}_cost"] = ex["cost"]
            row[f"{p}_resid"] = ex["resid"]
        recs.append(row)
        if (i + 1) % 1000 == 0:
            print(f"{i+1}/{len(hours)} origins, {time.time()-t0:.0f}s", flush=True)
    df = pd.DataFrame(recs)
    OUT.mkdir(parents=True, exist_ok=True)
    if limit:
        print(df[[c for c in df.columns if c.endswith("_cost")]].sum())
        print(f"smoke {len(hours)} origins in {time.time()-t0:.1f}s")
        return
    df.to_csv(OUT / "receding_horizon_hourly.csv", index=False,
              float_format="%.10g")

    # summary
    rows = []
    for p in policies:
        rows.append(dict(
            policy=p, hours=len(df),
            modeled_total_cost_eur=df[f"{p}_cost"].sum(),
            energy_cost_eur=(df.price * df[f"{p}_g"]).sum(),
            throughput_proxy_eur=LAMBDA * (df[f"{p}_c"] + df[f"{p}_d"]).sum(),
            charge_kwh=df[f"{p}_c"].sum(), discharge_kwh=df[f"{p}_d"].sum(),
            throughput_kwh=(df[f"{p}_c"] + df[f"{p}_d"]).sum(),
            grid_import_kwh=df[f"{p}_g"].sum(),
            curtailment_kwh=df[f"{p}_q"].sum(),
            end_soc_kwh=df[f"{p}_soc"].iloc[-1],
            max_abs_balance_residual_kwh=df[f"{p}_resid"].abs().max(),
            max_min_cd_kw=np.minimum(df[f"{p}_c"], df[f"{p}_d"]).max(),
            soc_min_kwh=df[f"{p}_soc"].min(), soc_max_kwh=df[f"{p}_soc"].max(),
        ))
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "receding_horizon_summary.csv", index=False,
                float_format="%.10g")
    print(summ.to_string())

    # paired circular block bootstrap (7-day blocks)
    rng_b = np.random.default_rng(SEED)
    n, block, reps = len(df), 168, 2000
    nblocks = int(np.ceil(n / block))
    starts = rng_b.integers(0, n, size=(reps, nblocks))
    idx = (starts[:, :, None] + np.arange(block)) % n
    idx = idx.reshape(reps, -1)[:, :n]
    pairs = [("adaptive_scenario", "adaptive_q50_det"),
             ("adaptive_q50_det", "persistence_det"),
             ("adaptive_scenario", "persistence_det"),
             ("adaptive_q50_det", "no_battery"),
             ("adaptive_scenario", "no_battery"),
             ("persistence_det", "no_battery"),
             ("clairvoyant_det", "adaptive_scenario"),
             ("clairvoyant_det", "adaptive_q50_det")]
    brows = []
    for a, b in pairs:
        diff = (df[f"{a}_cost"] - df[f"{b}_cost"]).to_numpy()
        boot = diff[idx].sum(axis=1)
        brows.append(dict(policy_a=a, policy_b=b,
                          total_diff_eur=diff.sum(),
                          ci95_lo_eur=np.percentile(boot, 2.5),
                          ci95_hi_eur=np.percentile(boot, 97.5),
                          prob_a_cheaper=float((boot < 0).mean())))
    boot_df = pd.DataFrame(brows)
    boot_df.to_csv(OUT / "receding_horizon_bootstrap.csv", index=False,
                   float_format="%.10g")
    print(boot_df.to_string())
    print(f"done {len(hours)} origins in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
