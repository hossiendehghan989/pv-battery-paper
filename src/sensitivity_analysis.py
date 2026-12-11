from pathlib import Path
import pandas as pd
import numpy as np
from pyomo.environ import ConcreteModel, RangeSet, Var, NonNegativeReals, Constraint, Objective, minimize, SolverFactory, value

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'cleaned_2023_hourly.csv'
OUT = ROOT / 'results' / 'sensitivity_30days.csv'

df = pd.read_csv(DATA, parse_dates=['date'])
df['day'] = df['date'].dt.date
# Work on the same 30-day prototype window; later this should be rolling-origin/full-year.
df = df[df['date'] < '2023-01-31'].copy()

ETA_C, ETA_D, P_MAX, SOC_FRAC, DEG_COST = 0.95, 0.95, 5.0, 0.5, 0.01
solver = SolverFactory('highs')

def solve_day(day, cap, prices):
    n = len(day)
    m = ConcreteModel(); m.T = RangeSet(0, n-1)
    m.c = Var(m.T, domain=NonNegativeReals, bounds=(0, P_MAX))
    m.d = Var(m.T, domain=NonNegativeReals, bounds=(0, P_MAX))
    m.g = Var(m.T, domain=NonNegativeReals)
    m.cur = Var(m.T, domain=NonNegativeReals)
    m.s = Var(RangeSet(0,n), domain=NonNegativeReals, bounds=(0.1*cap,0.9*cap))
    m.s[0].fix(SOC_FRAC*cap); m.s[n].fix(SOC_FRAC*cap)
    m.bal = Constraint(m.T, rule=lambda mm,t: mm.g[t] + float(day.iloc[t].pv_kw) - mm.cur[t] + mm.d[t] == float(day.iloc[t].load_kw) + mm.c[t])
    m.pv = Constraint(m.T, rule=lambda mm,t: mm.cur[t] <= float(day.iloc[t].pv_kw))
    m.soc = Constraint(m.T, rule=lambda mm,t: mm.s[t+1] == mm.s[t] + ETA_C*mm.c[t] - mm.d[t]/ETA_D)
    m.obj = Objective(expr=sum(float(prices.iloc[t])*m.g[t] + DEG_COST*(m.c[t]+m.d[t]) for t in range(n)), sense=minimize)
    res=solver.solve(m, tee=False)
    if str(res.solver.termination_condition) != 'optimal': raise RuntimeError(res.solver.termination_condition)
    return float(value(m.obj)), float(sum(value(m.g[t]) for t in range(n))), float(sum(value(m.c[t])+value(m.d[t]) for t in range(n)))

rows=[]
for mode in ['observed_zero_prices','zeros_hour_median']:
    prices = df['price_eur_per_kwh'].copy()
    if mode == 'zeros_hour_median':
        temp=df.assign(price=prices)
        med=temp[temp.price>0].groupby(temp.loc[temp.price>0,'date'].dt.hour)['price'].median()
        prices=[med.get(ts.hour, np.nan) if p==0 else p for p,ts in zip(prices,df['date'])]
        prices=pd.Series(prices,index=df.index).fillna(temp.price[temp.price>0].median())
    for cap in [2.4, 5.0, 10.0]:
        total=grid=throughput=0.0
        for _,day in df.groupby('day',sort=True):
            obj,g,th=solve_day(day,cap,prices.loc[day.index])
            total += obj; grid += g; throughput += th
        rows.append({'price_mode':mode,'battery_capacity_kwh':cap,'total_cost_eur':total,'grid_import_kwh':grid,'battery_throughput_kwh':throughput,'degradation_cost_eur':DEG_COST*throughput,'days':int(df.day.nunique())})

out=pd.DataFrame(rows); out.to_csv(OUT,index=False)
print(out.to_string(index=False))
