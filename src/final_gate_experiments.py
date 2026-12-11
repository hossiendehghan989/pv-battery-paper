from pathlib import Path
import json, time, re
import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'cleaned_2023_hourly.csv'
OMIE=ROOT/'data'/'omie_official'
OUT=ROOT/'results'/'final_gates'; OUT.mkdir(parents=True,exist_ok=True)
CAP=2.4; P_MAX=2.4; ETA_C=.95; ETA_D=.95; SOC_MIN=.1*CAP; SOC_MAX=.9*CAP; SOC0=.5*CAP; H=7

def load_data(scale=1000):
    d=pd.read_csv(DATA,parse_dates=['date']).sort_values('date').reset_index(drop=True)
    # cleaned pv_kw/load_kw already contain the documented raw/1000 working scale.
    # scale=1000 reproduces the base model; scale=1 deliberately restores raw magnitude.
    factor=1000.0/scale
    d['pv']=d['pv_kw']*factor
    d['load']=d['load_kw']*factor
    d['price']=d['price_eur_per_kwh']
    d['day']=d.date.dt.date
    return d

def forecast(d, target, scale=1000):
    h=d[d.date<pd.Timestamp(target)].tail(24*H)
    p=h.groupby(h.date.dt.hour)[['pv','load','price']].mean().reindex(range(24)).reset_index(drop=True)
    return p

def solve_lp(f, soc, deg=.01, terminal='initial'):
    n=len(f); nc=n; nd=n; ng=n; nq=n; ns=n+1
    off_c=0; off_d=off_c+nc; off_g=off_d+nd; off_q=off_g+ng; off_s=off_q+nq; N=off_s+ns
    c=np.zeros(N); c[off_g:off_g+ng]=f.price.to_numpy(); c[off_c:off_c+nc]=deg; c[off_d:off_d+nd]=deg
    Aeq=[]; beq=[]
    for t in range(n):
        row=np.zeros(N); row[off_g+t]=1; row[off_q+t]=-1; row[off_c+t]=-1; row[off_d+t]=1
        Aeq.append(row); beq.append(float(f.load.iloc[t]-f.pv.iloc[t]))
        row=np.zeros(N); row[off_s+t+1]=1; row[off_s+t]=-1; row[off_c+t]=-ETA_C; row[off_d+t]=1/ETA_D
        Aeq.append(row); beq.append(0)
    row=np.zeros(N); row[off_s]=1; Aeq.append(row); beq.append(soc)
    A_ub=[]; b_ub=[]
    if terminal=='initial':
        row=np.zeros(N); row[off_s+n]=1; Aeq.append(row); beq.append(soc)
    elif terminal=='min':
        row=np.zeros(N); row[off_s+n]=-1; A_ub.append(row); b_ub.append(-SOC_MIN)
    bounds=[(0,P_MAX)]*nc+[(0,P_MAX)]*nd+[(0,None)]*ng+[(0,None)]*nq+[(SOC_MIN,SOC_MAX)]*ns
    bounds[off_s]=(soc,soc)
    res=linprog(c,A_ub=np.array(A_ub) if A_ub else None,b_ub=np.array(b_ub) if A_ub else None,A_eq=np.array(Aeq),b_eq=np.array(beq),bounds=bounds,method='highs')
    if not res.success: raise RuntimeError(res.message)
    return [(res.x[off_c+t],res.x[off_d+t]) for t in range(n)]

def simulate(actual, plan=None, soc=SOC0, deg=.01, rule=False):
    rows=[]
    for i,(_,r) in enumerate(actual.iterrows()):
        pv=float(r.pv); load=float(r.load)
        if rule:
            net=pv-load; c=min(max(net,0),P_MAX,max(0,(SOC_MAX-soc)/ETA_C)); d=min(max(-net,0),P_MAX,max(0,(soc-SOC_MIN)*ETA_D))
        else:
            cp,dp=plan[i]; c=min(cp,P_MAX,max(0,(SOC_MAX-soc)/ETA_C)); d=min(dp,P_MAX,max(0,(soc-SOC_MIN)*ETA_D))
        grid=max(0,load+c-pv-d); cur=max(0,pv-load-c+d); soc=soc+ETA_C*c-d/ETA_D
        rows.append([r.date,float(r.price),c,d,grid,cur,soc])
    return pd.DataFrame(rows,columns=['date','price','charge','discharge','grid','curtail','soc'])

def metrics(x,deg=.01):
    energy=float((x.price*x.grid).sum()); thr=float((x.charge+x.discharge).sum())
    return dict(energy_cost_eur=energy,degradation_cost_eur=deg*thr,total_cost_eur=energy+deg*thr,grid_import_kwh=float(x.grid.sum()),curtailment_kwh=float(x.curtail.sum()),throughput_kwh=thr,min_soc_kwh=float(x.soc.min()),max_soc_kwh=float(x.soc.max()))

def run_daily_lp(scale=1000,deg=.01):
    d=load_data(scale); outs=[]; solves=[]; ruleouts=[]; nobat=[]
    days=sorted(d.day.unique())
    for di,day in enumerate(days):
        if di<H: continue
        actual=d[d.day==day].reset_index(drop=True); f=forecast(d,day,scale)
        t=time.perf_counter(); plan=solve_lp(f,SOC0,deg,'initial'); solves.append(time.perf_counter()-t)
        outs.append(simulate(actual,plan,SOC0,deg)); ruleouts.append(simulate(actual,None,SOC0,deg,True));
        nb=actual.copy(); nb['price']=actual.price; nb['charge']=0.; nb['discharge']=0.; nb['grid']=np.maximum(0,nb.load-nb.pv); nb['curtail']=np.maximum(0,nb.pv-nb.load); nb['soc']=SOC0; nobat.append(nb[['date','price','charge','discharge','grid','curtail','soc']])
    return pd.concat(outs),pd.concat(ruleouts),pd.concat(nobat),solves

def run_rh(scale=1000,deg=.01):
    d=load_data(scale); days=sorted(d.day.unique()); rows=[]; soc=SOC0; solves=[]
    for di,day in enumerate(days):
        if di<H: continue
        actual=d[d.day==day].reset_index(drop=True)
        # True hourly first-action execution: solve a fresh 24-hour forecast at each hour and execute only action 0.
        for k in range(24):
            ts=pd.Timestamp(day)+pd.Timedelta(hours=k)
            hist=d[d.date<ts]
            if len(hist)<24*H: continue
            hh=hist.tail(24*H); f=hh.groupby(hh.date.dt.hour)[['pv','load','price']].mean().reindex(range(24)).reset_index(drop=True)
            # forecasts for future hours are matched by hour; roll current hour to first index
            hor=f.iloc[k:].copy()
            for h2 in range(k): hor.loc[len(hor)]=f.iloc[h2]
            hor=hor.reset_index(drop=True)
            t=time.perf_counter(); plan=solve_lp(hor,soc,deg,'min'); solves.append(time.perf_counter()-t)
            rr=actual.iloc[[k]].copy(); sim=simulate(rr,[plan[0]],soc,deg); row=sim.iloc[0]; soc=float(row.soc)
            rows.append(row)
    out=pd.DataFrame(rows)
    return out,solves

def price_audit():
    d=pd.read_csv(DATA,parse_dates=['date']); z=d[d.price_eur_per_kwh==0].copy(); rec=[]
    for _,r in z.iterrows():
        fn=OMIE/f"marginalpdbcpt_{r.date:%Y%m%d}.1"; val=None; found=False
        if fn.exists():
            for line in fn.read_text(errors='ignore').splitlines()[1:]:
                parts=line.strip().split(';')
                if len(parts)>=6:
                    try:
                        if int(parts[1])==r.date.month and int(parts[2])==r.date.day and int(parts[3])==r.date.hour+1:
                            val=float(parts[4]); found=True; break
                    except: pass
        rec.append({'timestamp':r.date,'dataset_price_eur_per_kwh':r.price_eur_per_kwh,'omie_file':str(fn.name),'omie_found':found,'omie_pt_price_raw':val,'omie_zero':bool(found and abs(val)<1e-12)})
    out=pd.DataFrame(rec); out.to_csv(OUT/'zero_price_omie_audit.csv',index=False); return out

def stats_seasonal():
    files={'rule':'rolling_day_ahead_rule_2p4kwh.csv','deterministic':'rolling_day_ahead_lp_2p4kwh.csv','stochastic':'stochastic_scenario_benchmark_2p4kwh.csv','robust':'robust_scenario_benchmark_2p4kwh.csv'}
    daily={}
    for name,fn in files.items():
        x=pd.read_csv(ROOT/'results'/fn,parse_dates=['date']); x['cost']=x.price*x.grid_kw+.01*(x.charge_kw+x.discharge_kw); x['day']=x.date.dt.date; daily[name]=x.groupby('day').cost.sum()
    base=daily['rule']; rows=[]; rng=np.random.default_rng(7)
    for name,s in daily.items():
        diff=(s-base).dropna().to_numpy();
        if name=='rule': diff=np.zeros(len(base))
        boots=[]
        for _ in range(3000): boots.append(rng.choice(diff,len(diff),replace=True).mean())
        rows.append({'method':name,'n_days':len(diff),'mean_daily_cost_difference_vs_rule':float(diff.mean()),'median_daily_difference':float(np.median(diff)),'bootstrap_ci_low':float(np.quantile(boots,.025)),'bootstrap_ci_high':float(np.quantile(boots,.975))})
    out=pd.DataFrame(rows); out.to_csv(OUT/'paired_daily_bootstrap.csv',index=False)
    sx=pd.DataFrame({'day':list(base.index),'rule_cost':base.values});
    for name,s in daily.items(): sx[name]=s.reindex(base.index).values
    sx['date']=pd.to_datetime(sx.day.astype(str)); sx['season']=sx.date.dt.month.map(lambda m:'winter' if m in [1,2,12] else 'spring' if m in [3,4,5] else 'summer' if m in [6,7,8] else 'autumn');
    season=[]
    for sea,g in sx.groupby('season'):
        for name in files:
            season.append({'season':sea,'method':name,'days':len(g),'mean_cost':float(g[name].mean()),'mean_difference_vs_rule':float((g[name]-g.rule_cost).mean())})
    pd.DataFrame(season).to_csv(OUT/'seasonal_costs.csv',index=False)

def main():
    audit=price_audit();
    daily_results=[]
    for scale in [1000,1]:
        lp,rule,nb,sol=run_daily_lp(scale,.01)
        for name,x in [('deterministic_lp',lp),('rule_based',rule),('no_battery',nb)]: daily_results.append({'scale_divisor':scale,'method':name,**metrics(x)})
    pd.DataFrame(daily_results).to_csv(OUT/'scale_sensitivity.csv',index=False)
    rh,sol=run_rh(1000,.01); rh.to_csv(OUT/'receding_horizon_hourly.csv',index=False); (OUT/'receding_horizon_summary.json').write_text(json.dumps({'hours':len(rh),'days':int(rh.date.dt.date.nunique()),'metrics':metrics(rh),'mean_solve_seconds':float(np.mean(sol)),'p95_solve_seconds':float(np.quantile(sol,.95)),'terminal_rule':'SOC lower bound only; first action executed at each hour'},indent=2))
    degrows=[]
    for deg in [0,.005,.01,.02,.05]:
        lp,rule,nb,sol=run_daily_lp(1000,deg); degrows.append({'deg_cost_per_kwh':deg,'method':'deterministic_lp',**metrics(lp,deg)}); degrows.append({'deg_cost_per_kwh':deg,'method':'rule_based',**metrics(rule,deg)})
    pd.DataFrame(degrows).to_csv(OUT/'degradation_sensitivity.csv',index=False)
    stats_seasonal()
    summary={'omie_zero_records':int(len(audit)),'omie_files_matched':int(audit.omie_found.sum()),'omie_zero_matches':int(audit.omie_zero.sum()),'omie_nonzero_matches':int((audit.omie_found & ~audit.omie_zero).sum()),'note':'A zero-price claim is validated only where the official OMIE daily file was available and timestamp/period matched.'}
    (OUT/'gate_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
