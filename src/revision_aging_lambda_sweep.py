#!/usr/bin/env python3
"""Aging-coefficient (lambda) sweep for the receding-horizon experiment.

Re-runs the Section 5.4 experiment (src/revision_receding_horizon.py) at
throughput coefficients spanning illustrative pack-only combinations plus
higher stress-test values documented in results/revision/aging_lambda_derivation.md.
The sweep tests modeled ranking sensitivity; it does not estimate a unit-specific
battery cost or replace the declared lambda = 0.01 EUR/kWh proxy.

Identical panel, policies, scenario seed, and bootstrap design as the
original run; only LAMBDA changes. Run from the repository root:

    python3 src/revision_aging_lambda_sweep.py            # full grid
    RH_LAMBDAS=0.02,0.05 python3 src/revision_aging_lambda_sweep.py

Outputs: results/revision/aging_lambda_sweep.csv (per lambda x policy totals)
         results/revision/aging_lambda_bootstrap.csv (paired contrasts)
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import revision_receding_horizon as rh

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "revision"
POLICIES = ["no_battery", "persistence_det", "adaptive_q50_det",
            "adaptive_scenario", "clairvoyant_det"]
PAIRS = [("adaptive_scenario", "adaptive_q50_det"),
         ("adaptive_scenario", "persistence_det"),
         ("adaptive_q50_det", "persistence_det"),
         ("persistence_det", "no_battery"),
         ("adaptive_scenario", "no_battery")]


def run_lambda(lam: float, data, actual, anchors) -> pd.DataFrame:
    rh.LAMBDA = lam
    hours = list(range(rh.T_START, rh.T_END + 1))
    lp_det = rh.build_lp(1)
    lp_scen = rh.build_lp(rh.S_SCEN)
    rng = np.random.default_rng(rh.SEED)
    soc = {p: rh.SOC0 for p in POLICIES}
    recs = []
    for t in hours:
        pv_t, load_t, price_t = (actual["pv"][t], actual["load"][t],
                                 actual["price"][t])
        traj = {v: rh.interp_traj(anchors[v][t - 1]) for v in anchors}
        q50 = {v: traj[v][:, 9][None, :] for v in traj}
        persist = {v: actual[v][t - 24: t][None, :] for v in actual}
        clair = {v: actual[v][t: t + rh.H][None, :] for v in actual}
        plans = {
            "no_battery": (0.0, 0.0),
            "persistence_det": rh.solve_plan(
                persist["pv"], persist["load"], persist["price"],
                soc["persistence_det"], lp_det),
            "adaptive_q50_det": rh.solve_plan(
                q50["pv"], q50["load"], q50["price"],
                soc["adaptive_q50_det"], lp_det),
            "clairvoyant_det": rh.solve_plan(
                clair["pv"], clair["load"], clair["price"],
                soc["clairvoyant_det"], lp_det),
        }
        spv, sload, sprice = rh.scenario_trajs(traj, rng)
        plans["adaptive_scenario"] = rh.solve_plan(
            spv, sload, sprice, soc["adaptive_scenario"], lp_scen)
        row = {"t": t, "price": price_t}
        for p in POLICIES:
            ex = rh.execute(*plans[p], pv_t, load_t, price_t, soc[p])
            soc[p] = ex["soc_next"]
            row[f"{p}_c"] = ex["c"]; row[f"{p}_d"] = ex["d"]
            row[f"{p}_g"] = ex["g"]; row[f"{p}_cost"] = ex["cost"]
            row[f"{p}_soc"] = ex["soc_next"]
        recs.append(row)
    return pd.DataFrame(recs)


def main() -> None:
    lambdas = [float(x) for x in
               os.environ.get("RH_LAMBDAS",
                              "0.01,0.02,0.03,0.05,0.08,0.11,0.14").split(",")]
    data, actual, anchors = rh.load_inputs()
    summ_rows, boot_rows = [], []
    for lam in lambdas:
        t0 = time.time()
        df = run_lambda(lam, data, actual, anchors)
        for p in POLICIES:
            summ_rows.append(dict(
                lambda_eur_per_kwh=lam, policy=p, hours=len(df),
                modeled_total_cost_eur=df[f"{p}_cost"].sum(),
                energy_cost_eur=(df.price * df[f"{p}_g"]).sum(),
                throughput_cost_eur=lam * (df[f"{p}_c"] + df[f"{p}_d"]).sum(),
                charge_kwh=df[f"{p}_c"].sum(),
                discharge_kwh=df[f"{p}_d"].sum(),
                throughput_kwh=(df[f"{p}_c"] + df[f"{p}_d"]).sum(),
                grid_import_kwh=df[f"{p}_g"].sum(),
                end_soc_kwh=df[f"{p}_soc"].iloc[-1],
            ))
        rng_b = np.random.default_rng(rh.SEED)
        n, block, reps = len(df), 168, 2000
        nblocks = int(np.ceil(n / block))
        starts = rng_b.integers(0, n, size=(reps, nblocks))
        idx = ((starts[:, :, None] + np.arange(block)) % n).reshape(reps, -1)[:, :n]
        for a, b in PAIRS:
            diff = (df[f"{a}_cost"] - df[f"{b}_cost"]).to_numpy()
            boot = diff[idx].sum(axis=1)
            boot_rows.append(dict(
                lambda_eur_per_kwh=lam, policy_a=a, policy_b=b,
                total_diff_eur=diff.sum(),
                ci95_lo_eur=np.percentile(boot, 2.5),
                ci95_hi_eur=np.percentile(boot, 97.5),
                prob_a_cheaper=float((boot < 0).mean()),
            ))
        print(f"lambda={lam}: {time.time()-t0:.0f}s", flush=True)
        pd.DataFrame(summ_rows).to_csv(
            OUT / "aging_lambda_sweep.csv", index=False, float_format="%.10g")
        pd.DataFrame(boot_rows).to_csv(
            OUT / "aging_lambda_bootstrap.csv", index=False, float_format="%.10g")
    print(pd.DataFrame(summ_rows).pivot(
        index="lambda_eur_per_kwh", columns="policy",
        values="modeled_total_cost_eur").to_string())
    print(pd.DataFrame(boot_rows).to_string())


if __name__ == "__main__":
    main()
