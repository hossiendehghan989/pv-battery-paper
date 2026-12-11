from pathlib import Path
import json
import time
import pandas as pd
import numpy as np
from pyomo.environ import ConcreteModel, RangeSet, Var, NonNegativeReals, Constraint, Objective, minimize, SolverFactory, value

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'cleaned_2023_hourly.csv'
OUT = ROOT / 'results'
OUT.mkdir(exist_ok=True)

df = pd.read_csv(DATA, parse_dates=['date']).sort_values('date').reset_index(drop=True)
df['day'] = df['date'].dt.date
# Explicit working assumptions, aligned with the measured BESS capacity reported by the source article.
CAP, P_MAX, ETA_C, ETA_D = 2.4, 2.4, 0.95, 0.95
SOC_MIN, SOC_MAX, SOC_INITIAL = .10*CAP, .90*CAP, .50*CAP
DEG_COST = .01
N_HISTORY_DAYS = 7
solver = SolverFactory('highs')

# Forecast the next day only from the previous seven observed days at matching hours.
def forecast_day(history, target_day):
    h = history.copy()
    if len(h) < 24*N_HISTORY_DAYS:
        return None
    recent = h.tail(24*N_HISTORY_DAYS).copy()
    # With contiguous hourly data, tail is exactly seven days. No target-day values enter.
    pred = recent.groupby(recent['date'].dt.hour)[['pv_kw','load_kw','price_eur_per_kwh']].mean().reindex(range(24))
    pred = pred.reset_index(drop=True)
    pred['date'] = pd.date_range(pd.Timestamp(target_day), periods=24, freq='h')
    return pred

def solve_forecast(forecast, soc0):
    n = len(forecast)
    m = ConcreteModel(); m.T = RangeSet(0,n-1)
    m.c=Var(m.T,domain=NonNegativeReals,bounds=(0,P_MAX)); m.d=Var(m.T,domain=NonNegativeReals,bounds=(0,P_MAX)); m.g=Var(m.T,domain=NonNegativeReals); m.cur=Var(m.T,domain=NonNegativeReals)
    m.s=Var(RangeSet(0,n),domain=NonNegativeReals,bounds=(SOC_MIN,SOC_MAX)); m.s[0].fix(soc0); m.s[n].fix(soc0)
    m.b=Constraint(m.T,rule=lambda mm,t:mm.g[t]+float(forecast.iloc[t].pv_kw)-mm.cur[t]+mm.d[t]==float(forecast.iloc[t].load_kw)+mm.c[t])
    m.pv=Constraint(m.T,rule=lambda mm,t:mm.cur[t]<=float(forecast.iloc[t].pv_kw))
    m.soc=Constraint(m.T,rule=lambda mm,t:mm.s[t+1]==mm.s[t]+ETA_C*mm.c[t]-mm.d[t]/ETA_D)
    m.o=Objective(expr=sum(float(forecast.iloc[t].price_eur_per_kwh)*m.g[t]+DEG_COST*(m.c[t]+m.d[t]) for t in range(n)),sense=minimize)
    result=solver.solve(m,tee=False)
    if str(result.solver.termination_condition)!='optimal': raise RuntimeError(result.solver.termination_condition)
    return [(float(value(m.c[t])),float(value(m.d[t]))) for t in range(n)]

def simulate_planned_day(actual, plan, soc0):
    soc=soc0; rows=[]
    for t,(_,r) in enumerate(actual.iterrows()):
        c_plan,d_plan=plan[t]
        # Actual execution clips discharge to physically available energy. Grid covers
        # any shortfall in PV for a planned charge; this is a conservative recourse rule.
        charge=min(c_plan, P_MAX, max(0,(SOC_MAX-soc)/ETA_C))
        discharge=min(d_plan, P_MAX, max(0,(soc-SOC_MIN)*ETA_D))
        grid=max(0,float(r.load_kw)+charge-float(r.pv_kw)-discharge)
        cur=max(0,float(r.pv_kw)-float(r.load_kw)-charge+discharge)
        soc=soc+ETA_C*charge-discharge/ETA_D
        rows.append([r.date,float(r.pv_kw),float(r.load_kw),float(r.price_eur_per_kwh),charge,discharge,grid,cur,soc])
    return pd.DataFrame(rows,columns=['date','pv_kw','load_kw','price','charge_kw','discharge_kw','grid_kw','curtail_kw','soc_kwh'])

def simulate_rule(actual, soc0):
    soc=soc0; rows=[]
    for _,r in actual.iterrows():
        net=float(r.pv_kw)-float(r.load_kw)
        c=min(max(net,0),P_MAX,max(0,(SOC_MAX-soc)/ETA_C))
        d=min(max(-net,0),P_MAX,max(0,(soc-SOC_MIN)*ETA_D))
        grid=max(0,float(r.load_kw)+c-float(r.pv_kw)-d)
        cur=max(0,float(r.pv_kw)-float(r.load_kw)-c+d)
        soc=soc+ETA_C*c-d/ETA_D
        rows.append([r.date,float(r.pv_kw),float(r.load_kw),float(r.price_eur_per_kwh),c,d,grid,cur,soc])
    return pd.DataFrame(rows,columns=['date','pv_kw','load_kw','price','charge_kw','discharge_kw','grid_kw','curtail_kw','soc_kwh'])

def metrics(x, name):
    return {'method':name,'hours':int(len(x)),'energy_cost_eur':float((x.price*x.grid_kw).sum()),'degradation_cost_eur':float(DEG_COST*(x.charge_kw+x.discharge_kw).sum()),'total_cost_eur':float((x.price*x.grid_kw).sum()+DEG_COST*(x.charge_kw+x.discharge_kw).sum()),'grid_import_kwh':float(x.grid_kw.sum()),'curtailment_kwh':float(x.curtail_kw.sum()),'throughput_kwh':float((x.charge_kw+x.discharge_kw).sum()),'min_soc_kwh':float(x.soc_kwh.min()),'max_soc_kwh':float(x.soc_kwh.max())}

all_opt=[]; all_rule=[]; solve_seconds=[]
soc_opt=SOC_INITIAL
soc_rule=SOC_INITIAL
# First 7 days are burn-in. Every later day uses only the preceding 7 observed days.
for day_i,(day_key,day) in enumerate(df.groupby('day',sort=True)):
    if day_i < N_HISTORY_DAYS: continue
    history=df[df['date'] < pd.Timestamp(day_key)]
    f=forecast_day(history,day_key)
    t0=time.perf_counter(); plan=solve_forecast(f,soc_opt); solve_seconds.append(time.perf_counter()-t0)
    # Stateful execution: the realized terminal SOC becomes the next day's initial SOC.
    # The optimization still targets the current initial SOC at the end of its 24h horizon
    # to reduce end-of-horizon depletion bias.
    opt_day=simulate_planned_day(day,plan,soc_opt); all_opt.append(opt_day); soc_opt=float(opt_day.soc_kwh.iloc[-1])
    rule_day=simulate_rule(day,soc_rule); all_rule.append(rule_day); soc_rule=float(rule_day.soc_kwh.iloc[-1])

opt=pd.concat(all_opt,ignore_index=True); rule=pd.concat(all_rule,ignore_index=True)
opt.to_csv(OUT/'stateful_day_ahead_lp_2p4kwh.csv',index=False); rule.to_csv(OUT/'stateful_day_ahead_rule_2p4kwh.csv',index=False)
summary={'assumptions':{'capacity_kwh':CAP,'power_kw':P_MAX,'eta_charge':ETA_C,'eta_discharge':ETA_D,'soc_bounds_fraction':[.10,.90],'history_days':N_HISTORY_DAYS,'forecast':'mean of previous 7 observed days by hour','evaluation_days':int(opt.date.dt.date.nunique()),'price_evaluation':'realized observed price','terminal_soc_in_optimization':'equal to each day initial SOC','note':'stateful realized SOC is carried across evaluated days; 7-day warm-up remains'},'metrics':[metrics(rule,'stateful_rule_based'),metrics(opt,'stateful_day_ahead_lp_with_persistence_forecast')],'mean_solve_seconds':float(np.mean(solve_seconds)),'p95_solve_seconds':float(np.quantile(solve_seconds,.95))}
(OUT/'stateful_day_ahead_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
