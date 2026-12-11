from pathlib import Path
import json, time
import pandas as pd
import numpy as np
from pyomo.environ import *

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/cleaned_2023_hourly.csv'; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
df=pd.read_csv(DATA,parse_dates=['date']).sort_values('date').reset_index(drop=True); df['day']=df.date.dt.date
CAP=2.4; P_MAX=2.4; ETA_C=ETA_D=.95; Smin=.1*CAP; Smax=.9*CAP; S0=.5*CAP; DEG=.01; H=7
solver=SolverFactory('highs')

def scenario_days(target_day):
    hist=df[df.date<pd.Timestamp(target_day)].tail(24*H)
    return [g.sort_values('date').reset_index(drop=True) for _,g in hist.groupby(hist.date.dt.date)]

def common_schedule(target, mode):
    scens=scenario_days(target); S=len(scens); n=24
    # Scenario data: exact prior-day trajectories; no target-day information.
    m=ConcreteModel(); m.T=RangeSet(0,n-1); m.S=RangeSet(0,S-1)
    m.c=Var(m.T,domain=NonNegativeReals,bounds=(0,P_MAX)); m.d=Var(m.T,domain=NonNegativeReals,bounds=(0,P_MAX)); m.s=Var(m.T,domain=NonNegativeReals,bounds=(Smin,Smax)); m.s0=Var(domain=NonNegativeReals)
    m.g=Var(m.S,m.T,domain=NonNegativeReals); m.cur=Var(m.S,m.T,domain=NonNegativeReals); m.ss=Var(m.S,RangeSet(0,n),domain=NonNegativeReals,bounds=(Smin,Smax))
    m.ss_init=Constraint(m.S,rule=lambda mm,s:mm.ss[s,0]==S0)
    m.ss_end=Constraint(m.S,rule=lambda mm,s:mm.ss[s,n]==S0)
    def bal(mm,s,t):
        r=scens[s].iloc[t]
        return mm.g[s,t]+float(r.pv_kw)-mm.cur[s,t]+mm.d[t]==float(r.load_kw)+mm.c[t]
    m.bal=Constraint(m.S,m.T,rule=bal)
    m.pv=Constraint(m.S,m.T,rule=lambda mm,s,t:mm.cur[s,t]<=float(scens[s].iloc[t].pv_kw))
    m.soc=Constraint(m.S,m.T,rule=lambda mm,s,t:mm.ss[s,t+1]==mm.ss[s,t]+ETA_C*mm.c[t]-mm.d[t]/ETA_D)
    scen_cost=[sum(float(scens[s].iloc[t].price_eur_per_kwh)*m.g[s,t] for t in range(n)) for s in range(S)]
    deg=sum(DEG*(m.c[t]+m.d[t]) for t in range(n))
    if mode=='stochastic':
        m.o=Objective(expr=sum(scen_cost)/S+deg,sense=minimize)
    else:
        m.eta=Var(domain=NonNegativeReals)
        m.worst=Constraint(m.S,rule=lambda mm,s:mm.eta>=scen_cost[s])
        m.o=Objective(expr=m.eta+deg,sense=minimize)
    res=solver.solve(m,tee=False)
    if str(res.solver.termination_condition)!='optimal': raise RuntimeError(res.solver.termination_condition)
    return [(float(value(m.c[t])),float(value(m.d[t]))) for t in range(n)]

def execute(actual,plan):
    soc=S0; out=[]
    for t,(_,r) in enumerate(actual.iterrows()):
        cp,dp=plan[t]; c=min(cp,P_MAX,max(0,(Smax-soc)/ETA_C)); d=min(dp,P_MAX,max(0,(soc-Smin)*ETA_D))
        grid=max(0,float(r.load_kw)+c-float(r.pv_kw)-d); cur=max(0,float(r.pv_kw)-float(r.load_kw)-c+d); soc=soc+ETA_C*c-d/ETA_D
        out.append([r.date,float(r.pv_kw),float(r.load_kw),float(r.price_eur_per_kwh),c,d,grid,cur,soc])
    return pd.DataFrame(out,columns=['date','pv_kw','load_kw','price','charge_kw','discharge_kw','grid_kw','curtail_kw','soc_kwh'])

def rule(actual):
    soc=S0; out=[]
    for _,r in actual.iterrows():
        net=float(r.pv_kw)-float(r.load_kw); c=min(max(net,0),P_MAX,max(0,(Smax-soc)/ETA_C)); d=min(max(-net,0),P_MAX,max(0,(soc-Smin)*ETA_D)); grid=max(0,float(r.load_kw)+c-float(r.pv_kw)-d); cur=max(0,float(r.pv_kw)-float(r.load_kw)-c+d); soc=soc+ETA_C*c-d/ETA_D; out.append([r.date,float(r.pv_kw),float(r.load_kw),float(r.price_eur_per_kwh),c,d,grid,cur,soc])
    return pd.DataFrame(out,columns=['date','pv_kw','load_kw','price','charge_kw','discharge_kw','grid_kw','curtail_kw','soc_kwh'])

def metrics(x,name):
    return {'method':name,'hours':len(x),'energy_cost_eur':float((x.price*x.grid_kw).sum()),'degradation_cost_eur':float(DEG*(x.charge_kw+x.discharge_kw).sum()),'total_cost_eur':float((x.price*x.grid_kw).sum()+DEG*(x.charge_kw+x.discharge_kw).sum()),'grid_import_kwh':float(x.grid_kw.sum()),'curtailment_kwh':float(x.curtail_kw.sum()),'throughput_kwh':float((x.charge_kw+x.discharge_kw).sum())}

outputs={'rule_based':[],'stochastic':[],'robust':[]}; times={'stochastic':[],'robust':[]}
for i,(day_key,day) in enumerate(df.groupby('day',sort=True)):
    if i<H: continue
    outputs['rule_based'].append(rule(day))
    for mode in ['stochastic','robust']:
        t=time.perf_counter(); plan=common_schedule(day_key,mode); times[mode].append(time.perf_counter()-t); outputs[mode].append(execute(day,plan))
summary={'assumptions':{'capacity_kwh':CAP,'power_kw':P_MAX,'history_days':H,'scenario_source':'seven complete immediately preceding observed days','nonanticipativity':'common charge/discharge schedule across scenarios; scenario-specific grid/curtailment/SOC','evaluation_days':len(outputs['rule_based']),'daily_reset':True,'degradation_proxy_eur_per_kwh':DEG},'metrics':[metrics(pd.concat(v,ignore_index=True),k) for k,v in outputs.items()],'solve_time_seconds':{k:{'mean':float(np.mean(v)),'p95':float(np.quantile(v,.95))} for k,v in times.items()},'interpretation':'Research benchmark only; not final claims. Robust objective minimizes worst historical-scenario energy cost plus throughput proxy.'}
for k,v in outputs.items(): pd.concat(v,ignore_index=True).to_csv(OUT/f'{k}_scenario_benchmark_2p4kwh.csv',index=False)
(OUT/'stochastic_robust_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2))
