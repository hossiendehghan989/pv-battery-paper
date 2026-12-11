#!/usr/bin/env python3
"""V2 tie-break sensitivity and price-aware baseline experiments.

All outputs go to results/v2_*; source legacy artifacts are read-only.
"""
from __future__ import annotations
import argparse, importlib.util, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva

CELLS=['A1B0C1','A1B1C1','A1B1C2','A2B0C1','A2B1C1','A2B1C3','A3B1C3']
BASE=ROOT/'results'/'information_value_ablation_final'
OUT=ROOT/'results'/'v2_tiebreak_price_baselines'


def load_final_module():
    spec=importlib.util.spec_from_file_location('run_final_ablation_v2',ROOT/'src'/'run_final_ablation.py')
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m


def solve_variant(args):
    variant, cell = args
    m=load_final_module()
    # Variant tuple documents a distinct, bounded secondary objective. Economic
    # objective is unperturbed in reported costs. Random variants are seeded.
    name=variant['name']; eps=variant['eps']; rev=variant.get('reverse',False); swap=variant.get('swap',False); seed=variant.get('seed',20231025)
    def solve(forecast,soc,deg):
        n=len(forecast); oc,od,og,oq,os=0,n,2*n,3*n,4*n; N=os+n+1
        obj=np.zeros(N);obj[og:og+n]=forecast.price.to_numpy(float)
        obj[oc:oc+n]=deg;obj[od:od+n]=deg
        rng=np.random.default_rng(seed)
        q=np.arange(n,dtype=float);q=(n-q if rev else q+1)/n
        r=rng.uniform(-1,1,size=(2,n)) if variant.get('random') else np.zeros((2,n))
        # Mixed signs and magnitudes span 1e-12..1e-7 per horizon coefficient.
        e=float(eps)
        obj[oc:oc+n]+=e*(q+r[0])
        obj[od:od+n]+=e*((q if swap else q[::-1])+r[1])
        Aeq=[];beq=[];Aub=[];bub=[]
        for t in range(n):
            row=np.zeros(N);row[og+t]=1;row[oq+t]=-1;row[oc+t]=-1;row[od+t]=1;Aeq.append(row);beq.append(float(forecast.load.iloc[t]-forecast.pv.iloc[t]))
            row=np.zeros(N);row[os+t+1]=1;row[os+t]=-1;row[oc+t]=-iva.ETA_C;row[od+t]=1/iva.ETA_D;Aeq.append(row);beq.append(0.)
            row=np.zeros(N);row[oc+t]=1;row[od+t]=1;Aub.append(row);bub.append(iva.P_MAX)
            row=np.zeros(N);row[oq+t]=1;Aub.append(row);bub.append(float(forecast.pv.iloc[t]))
        row=np.zeros(N);row[os]=1;Aeq.append(row);beq.append(float(soc))
        row=np.zeros(N);row[os+n]=-1;Aub.append(row);bub.append(-iva.SOC_MIN)
        bounds=[(0,iva.P_MAX)]*n+[(0,iva.P_MAX)]*n+[(0,None)]*n+[(0,None)]*n+[(iva.SOC_MIN,iva.SOC_MAX)]*(n+1);bounds[os]=(float(soc),float(soc))
        from scipy.optimize import linprog
        options={'threads':1,'random_seed':int(seed)}
        if variant.get('presolve') is not None:options['presolve']=variant['presolve']
        res=linprog(obj,A_ub=np.asarray(Aub),b_ub=np.asarray(bub),A_eq=np.asarray(Aeq),b_eq=np.asarray(beq),bounds=bounds,method='highs',options=options)
        if not res.success: raise RuntimeError(f'{name}/{cell}: {res.message}')
        return (float(res.x[oc]),float(res.x[od])),'optimal',0.
    iva.solve_lp=solve
    iva.execute=m.execute_feasible
    iva.summarize=m.summarize_corrected
    iva.OUT=OUT/'tmp'
    a,b,c=cell[:2],cell[2:4],cell[4:]
    x,s=iva.run_cell(iva.load_data(),a,b,c)
    return {'variant':name,'cell':cell,'total_cost_eur':float(s['total_cost_eur']),'energy_cost_eur':float(s['energy_cost_eur']),'throughput_kwh':float(s['throughput_kwh']),'trajectory_sha256':__import__('hashlib').sha256(x[['charge','discharge','soc']].to_csv(index=False,float_format='%.12g').encode()).hexdigest()}


def build_tie_break_variants():
    """Return the prespecified deterministic and randomized perturbations."""
    return [
      {'name':'v00_reference','eps':1e-10},
      {'name':'v01_small_1e-12','eps':1e-12},
      {'name':'v02_mid_1e-9','eps':1e-9},
      {'name':'v03_large_1e-8','eps':1e-8},
      {'name':'v04_reverse_time','eps':1e-10,'reverse':True},
      {'name':'v05_swap_direction','eps':1e-10,'swap':True},
      {'name':'v06_reverse_and_swap','eps':1e-10,'reverse':True,'swap':True},
      {'name':'v07_presolve_off','eps':1e-10,'presolve':False},
    ]+[{'name':f'random_seed_{s}','eps':1e-10,'random':True,'seed':s} for s in range(10)]


def run_tiebreak(workers=6):
    # Eight deterministic/solver-option variants plus ten seeded random variants.
    variants=build_tie_break_variants()
    jobs=[(v,c) for v in variants for c in CELLS]
    OUT.mkdir(parents=True,exist_ok=True)
    started=time.time(); rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs=[pool.submit(solve_variant,j) for j in jobs]
        for i,f in enumerate(as_completed(futs),1):
            rows.append(f.result())
            if i%14==0:print(f'tie-break jobs {i}/{len(jobs)}',flush=True)
    raw=pd.DataFrame(rows).sort_values(['cell','variant'])
    raw.to_csv(OUT/'tie_break_variant_costs.csv',index=False)
    stats=raw.groupby('cell').total_cost_eur.agg(['min','max','std','mean']).reset_index().rename(columns={'std':'sd'})
    stats['spread_eur']=stats['max']-stats['min'];stats.to_csv(OUT/'tie_break_spread_by_cell.csv',index=False)
    pairs=[('A1B1C2','A1B1C1','C2_vs_C1'),('A2B1C1','A1B1C1','price_A2_vs_A1_B1C1'),('A1B1C1','A1B0C1','nowcast_B1_vs_B0'),('A2B1C3','A2B1C1','future_C3_vs_C1')]
    contrasts=[]
    for l,r,label in pairs:
        wide=raw.pivot(index='variant',columns='cell',values='total_cost_eur')
        d=wide[l]-wide[r]
        contrasts.append({'contrast':label,'left':l,'right':r,'mean_difference_eur':float(d.mean()),'min_difference_eur':float(d.min()),'max_difference_eur':float(d.max()),'difference_range_eur':float(d.max()-d.min()),'left_right_individual_spread_sum_eur':float(stats.set_index('cell').loc[l,'spread_eur']+stats.set_index('cell').loc[r,'spread_eur'])})
    pd.DataFrame(contrasts).to_csv(OUT/'tie_break_pairwise_contrasts.csv',index=False)
    (OUT/'tie_break_run.json').write_text(json.dumps({'variants':len(variants),'deterministic_variants':8,'random_seeds':10,'cells':CELLS,'jobs':len(jobs),'wall_seconds':time.time()-started,'note':'All perturbations are secondary objectives; reported cost excludes perturbation.'},indent=2)+'\n')
    return raw,stats


def execute_baseline_row(row, action, soc):
    m=load_final_module()
    return m.execute_feasible(row,action,soc)


def simulate_rule(d, low, high, mode, k=None, train_only=False, params=None):
    m=load_final_module();soc=iva.SOC0; rows=[]
    train_days=60; eval_start=iva.EVAL_START
    # Threshold history starts from data preceding the formal evaluation; all
    # calibration/fitting uses only first 60 evaluation days.
    hist_prices=[]
    for ix in range(eval_start,len(d)):
        r=d.iloc[ix];price=float(r.price);net=float(r.pv-r.load)
        if mode=='rolling_percentile':
            qlow,qhigh=low,high
            past=d.iloc[max(0,ix-30*24):ix].price.to_numpy(float)
            if len(past)>=24: lo,hi=np.quantile(past,[qlow,qhigh])
            else:lo,hi=(float(low),float(high))
            if net>0:
                c=min(net,iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif price<=lo:
                c=min(iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif price>=hi:
                c=0.;dis=min(iva.P_MAX,max(0.,(soc-iva.SOC_MIN)*iva.ETA_D),max(0.,-net))
            else:c=dis=0.
        elif mode=='daily_rank':
            day=r.date.normalize();ixs=np.flatnonzero(d.date.dt.normalize().to_numpy()==day.to_datetime64())
            dayprice=d.price.to_numpy(float)[ixs];rank=np.argsort(dayprice,kind='stable');kk=min(int(k or 0),len(rank)//2)
            rankpos=int(np.flatnonzero(ixs==ix)[0])
            if net>0:
                c=min(net,iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif rankpos in set(rank[:kk]):c=min(iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif rankpos in set(rank[-kk:]) if kk else False:c=0.;dis=min(iva.P_MAX,max(0.,(soc-iva.SOC_MIN)*iva.ETA_D),max(0.,-net))
            else:c=dis=0.
        elif mode=='two_param':
            # Parametric threshold fractions: low/high historical percentile; PV surplus always takes priority.
            ql,qh=params
            past=d.iloc[max(0,ix-30*24):ix].price.to_numpy(float)
            lo,hi=np.quantile(past,[ql,qh]) if len(past)>=24 else (np.quantile(d.iloc[:eval_start+60*24].price,ql),np.quantile(d.iloc[:eval_start+60*24].price,qh))
            if net>0:c=min(net,iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif price<=lo:c=min(iva.P_MAX,max(0.,(iva.SOC_MAX-soc)/iva.ETA_C));dis=0.
            elif price>=hi:c=0.;dis=min(iva.P_MAX,max(0.,(soc-iva.SOC_MIN)*iva.ETA_D),max(0.,-net))
            else:c=dis=0.
        out=m.execute_feasible(r,(c,dis),soc);soc=out['soc'];out['method']=mode;rows.append(out)
    return pd.DataFrame(rows)


def day_costs(x):
    z=x.copy();z['day']=pd.to_datetime(z.date).dt.normalize();z['daily_total']=z.price*z.grid+iva.DEFAULT_DEG*(z.charge+z.discharge)
    return z.groupby('day').daily_total.sum()


def ci(diff,block,seed,nboot=5000):
    rng=np.random.default_rng(seed);a=np.asarray(diff,float);n=len(a);nb=int(np.ceil(n/block));offs=np.arange(block);vals=np.empty(nboot)
    for start in range(0,nboot,250):
        m=min(250,nboot-start);s=rng.integers(0,n-block+1,(m,nb));ix=(s[:,:,None]+offs).reshape(m,-1)[:,:n];vals[start:start+m]=a[ix].mean(axis=1)
    return float(np.quantile(vals,.025)),float(np.quantile(vals,.975))


def run_baselines():
    d=iva.load_data();OUT.mkdir(parents=True,exist_ok=True)
    train=d.iloc[iva.EVAL_START:iva.EVAL_START+60*24].copy()
    keys=['A1B0C1','A1B1C1','A2B1C1','A2B1C3','A3B1C3','stateful_rule','no_battery']
    frames={}
    for key in keys:
        p=BASE/(f'{key}.csv.gz' if key.startswith('A') else f'{key}.csv.gz')
        if p.exists():frames[key]=pd.read_csv(p,parse_dates=['date'])
    # Calibration candidates use first 60 evaluation days only, SOC starts at SOC0.
    threshold_candidates=[(.1,.75),(.2,.8),(.25,.75),(.3,.7),(.4,.8)]
    candidates=[]
    for ql,qh in threshold_candidates:
        x=simulate_rule(d,ql,qh,'rolling_percentile');tc=day_costs(x).iloc[:60].sum();candidates.append((tc,ql,qh))
    _,ql_best,qh_best=min(candidates)
    rule=simulate_rule(d,ql_best,qh_best,'rolling_percentile');rule['method']='rolling_percentile_rule'
    ks=[0,1,2,3,4,5,6,8,10,12]
    kr=[]
    for k in ks:
        x=simulate_rule(d,None,None,'daily_rank',k=k);kr.append((day_costs(x).iloc[:60].sum(),k))
    _,kbest=min(kr);rank=simulate_rule(d,None,None,'daily_rank',k=kbest);rank['method']='perfect_hindsight_daily_price_rank'
    grid=[(.1,.7),(.1,.8),(.2,.7),(.2,.8),(.25,.75),(.3,.7),(.3,.8),(.4,.8)]
    gr=[]
    for pars in grid:
        x=simulate_rule(d,None,None,'two_param',params=pars);gr.append((day_costs(x).iloc[:60].sum(),pars))
    _,bestpars=min(gr);two=simulate_rule(d,None,None,'two_param',params=bestpars);two['method']='two_parameter_threshold'
    for name,x in [('rolling_percentile_rule',rule),('perfect_hindsight_daily_price_rank',rank),('two_parameter_threshold',two)]:
        x.to_csv(OUT/f'{name}.csv.gz',index=False,compression='gzip');frames[name]=x
    # Simple references loaded from immutable existing final artifacts.
    for key in ['A1B0C1','A1B1C1','A2B1C1','A2B1C3','A3B1C3','stateful_rule','no_battery']:
        if key not in frames:
            path=BASE/(f'{key}.csv.gz');
            if path.exists():frames[key]=pd.read_csv(path,parse_dates=['date'])
    summaries=[]
    for name,x in frames.items():
        if len(x)!=8592:continue
        summaries.append({'method':name,'total_cost_eur':float((x.price*x.grid).sum()+iva.DEFAULT_DEG*(x.charge+x.discharge).sum()),'energy_cost_eur':float((x.price*x.grid).sum()),'throughput_kwh':float((x.charge+x.discharge).sum()),'training_days':60,'evaluation_days':358,'price_rule_params':json.dumps({'rolling_percentiles':[ql_best,qh_best]} if name=='rolling_percentile_rule' else {'k':kbest} if name=='perfect_hindsight_daily_price_rank' else {'quantiles':bestpars} if name=='two_parameter_threshold' else {})})
    sm=pd.DataFrame(summaries);sm.to_csv(OUT/'price_aware_baseline_summary.csv',index=False)
    refs=['stateful_rule','A1B1C1','A2B1C1','A3B1C3','no_battery'];boot=[]
    for name,x in frames.items():
        if name not in ['rolling_percentile_rule','perfect_hindsight_daily_price_rank','two_parameter_threshold']:continue
        a=day_costs(x)
        for ref in refs:
            b=day_costs(frames[ref]);diff=(a-b).dropna().to_numpy(float)
            for block in [7,14]:
                lo,hi=ci(diff,block,20261025+len(boot)*17)
                boot.append({'policy':name,'reference':ref,'mean_daily_difference_eur':float(diff.mean()),'ci_low_eur_per_day':lo,'ci_high_eur_per_day':hi,'block_days':block,'resamples':5000,'n_days':len(diff)})
    pd.DataFrame(boot).to_csv(OUT/'price_aware_baseline_block_bootstrap.csv',index=False)
    meta={'calibration_window_first_60_evaluation_days':True,'rolling_percentiles':{'chosen':[ql_best,qh_best],'candidate_grid':threshold_candidates,'lookback_days':30,'pv_surplus_priority':True},'daily_rank':{'chosen_k':int(kbest),'candidate_k':ks,'uses_realized_same_day_price_ranking':'hindsight; conditional A2/A3 comparator only'},'two_parameter':{'chosen_quantiles':bestpars,'candidate_grid':grid,'rolling_lookback_days':30},'full_evaluation_days':358,'bootstrap_blocks_days':[7,14],'bootstrap_resamples':5000,'warning':'Calibration performance on first 60 days is in-sample; all parameters frozen after day 60. Perfect daily ranking is non-deployable. Stateful SOC is carried continuously through the reported 8,592 h.'}
    (OUT/'price_aware_baselines.json').write_text(json.dumps(meta,indent=2)+'\n')
    return sm


def main():
    ap=argparse.ArgumentParser();ap.add_argument('task',choices=['tie-break','baselines','all']);ap.add_argument('--workers',type=int,default=min(6,os.cpu_count() or 1));args=ap.parse_args()
    if args.task in ('tie-break','all'):run_tiebreak(args.workers)
    if args.task in ('baselines','all'):run_baselines()
if __name__=='__main__':main()
