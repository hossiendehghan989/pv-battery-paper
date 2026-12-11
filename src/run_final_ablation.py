#!/usr/bin/env python3
"""Run the corrected three-axis PV-battery information-value ablation.

The run is intentionally write-once: it refuses to replace an existing final
output folder. Use a fresh project copy for a full reproduction.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product, permutations
import json, os, sys, warnings, time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog, OptimizeWarning

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva

OUT=ROOT/'results'/'information_value_ablation_final'
SEED=20231025
TIE_EPS_THROUGHPUT=1e-10
TIE_EPS_TIME=1e-12
TIE_EPS_DIRECTION=1e-13
CAP,P_MAX=iva.CAP,iva.P_MAX
ETA_C,ETA_D=iva.ETA_C,iva.ETA_D
SOC_MIN,SOC_MAX,SOC0=iva.SOC_MIN,iva.SOC_MAX,iva.SOC0
N_EVAL=len(iva.load_data())-iva.EVAL_START


def solve_lp_tiebreak(forecast:pd.DataFrame,soc:float,deg:float):
    """Economic LP plus a bounded deterministic secondary throughput ordering.

    Perturbation is at most ~1e-8 EUR per 24-hour horizon, far below reported
    precision. HiGHS uses one thread and a fixed random seed; the secondary
    objective favors less throughput, then earlier charge and discharge order.
    Reported cost always excludes the perturbation.
    """
    n=len(forecast); oc,od,og,oq,os=0,n,2*n,3*n,4*n; N=os+n+1
    obj=np.zeros(N); obj[og:og+n]=forecast.price.to_numpy(float)
    obj[oc:oc+n]=deg+TIE_EPS_THROUGHPUT
    obj[od:od+n]=deg+TIE_EPS_THROUGHPUT
    # Lower-order deterministic ordering among minimum-throughput solutions.
    order=(np.arange(n,dtype=float)+1.0)/n
    obj[oc:oc+n]+=TIE_EPS_TIME*order
    obj[od:od+n]+=TIE_EPS_DIRECTION*order
    Aeq=[];beq=[];Aub=[];bub=[]
    for t in range(n):
        row=np.zeros(N);row[og+t]=1;row[oq+t]=-1;row[oc+t]=-1;row[od+t]=1
        Aeq.append(row);beq.append(float(forecast.load.iloc[t]-forecast.pv.iloc[t]))
        row=np.zeros(N);row[os+t+1]=1;row[os+t]=-1;row[oc+t]=-ETA_C;row[od+t]=1/ETA_D
        Aeq.append(row);beq.append(0.)
        row=np.zeros(N);row[oc+t]=1;row[od+t]=1;Aub.append(row);bub.append(P_MAX)
        row=np.zeros(N);row[oq+t]=1;Aub.append(row);bub.append(float(forecast.pv.iloc[t]))
    row=np.zeros(N);row[os]=1;Aeq.append(row);beq.append(float(soc))
    row=np.zeros(N);row[os+n]=-1;Aub.append(row);bub.append(-SOC_MIN)
    bounds=[(0,P_MAX)]*n+[(0,P_MAX)]*n+[(0,None)]*n+[(0,None)]*n+[(SOC_MIN,SOC_MAX)]*(n+1)
    bounds[os]=(float(soc),float(soc))
    t0=time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',OptimizeWarning)
        res=linprog(obj,A_ub=np.asarray(Aub),b_ub=np.asarray(bub),A_eq=np.asarray(Aeq),b_eq=np.asarray(beq),bounds=bounds,method='highs',options={'threads':1,'random_seed':SEED})
    elapsed=time.perf_counter()-t0
    if not res.success: raise RuntimeError(f'Non-optimal corrected LP at {forecast.date.iloc[0]}: {res.message}')
    return (float(res.x[oc]),float(res.x[od])),'optimal',elapsed


def execute_feasible(r,action,soc):
    cp,dp=map(float,action)
    c=min(cp,P_MAX,max(0.,(SOC_MAX-soc)/ETA_C))
    # No export: actual discharge may not exceed the realized net load deficit.
    realized_deficit=max(0.,float(r.load)+c-float(r.pv))
    dis=min(dp,P_MAX,max(0.,(soc-SOC_MIN)*ETA_D),realized_deficit)
    grid=max(0.,float(r.load)+c-float(r.pv)-dis)
    cur=max(0.,float(r.pv)-float(r.load)-c+dis)
    soc_new=soc+ETA_C*c-dis/ETA_D
    return {'date':r.date,'pv':float(r.pv),'load':float(r.load),'price':float(r.price),'charge':c,'discharge':dis,'grid':grid,'curtail':cur,'soc':soc_new}


def summarize_corrected(x:pd.DataFrame,method:str,deg:float=iva.DEFAULT_DEG)->dict:
    throughput=float((x.charge+x.discharge).sum())
    soc_prev=x.soc.shift(1); soc_prev.iloc[0]=SOC0
    residual=x.soc-soc_prev-(ETA_C*x.charge-x.discharge/ETA_D)
    return {'method':method,'hours':int(len(x)),'days':int(x.date.dt.date.nunique()),
        'energy_cost_eur':float((x.price*x.grid).sum()),'degradation_proxy_eur':float(deg*throughput),
        'total_cost_eur':float((x.price*x.grid).sum()+deg*throughput),'grid_import_kwh':float(x.grid.sum()),
        'curtailment_kwh':float(x.curtail.sum()),'throughput_kwh':throughput,
        'min_soc_kwh':float(x.soc.min()),'max_soc_kwh':float(x.soc.max()),
        'max_energy_balance_residual':float((x.grid+x.pv-x.curtail+x.discharge-x.load-x.charge).abs().max()),
        'max_soc_residual_including_initial_state':float(residual.abs().max()),
        'curtail_gt_realized_pv_hours':int((x.curtail>x.pv+1e-8).sum()),
        'simultaneous_charge_discharge_hours':int(((x.charge>1e-8)&(x.discharge>1e-8)).sum())}


# Patch reusable, tested forecast construction and receding-horizon loop to use
# this run's physical execution, constrained LP and corrected residual reporting.
iva.solve_lp=solve_lp_tiebreak
iva.execute=execute_feasible
iva.summarize=summarize_corrected
iva.OUT=OUT


def daily_series(x):
    y=x.copy();y['day']=y.date.dt.normalize()
    y['total_cost']=y.price*y.grid+iva.DEFAULT_DEG*(y.charge+y.discharge)
    return y.groupby('day',sort=True).total_cost.sum()


def moving_block_ci(diff:np.ndarray,block:int,n_boot:int=5000,seed:int=SEED):
    diff=np.asarray(diff,dtype=float);n=len(diff)
    if n<block: raise ValueError('Block exceeds paired-series length')
    rng=np.random.default_rng(seed+block)
    n_blocks=int(np.ceil(n/block));offset=np.arange(block)
    means=np.empty(n_boot)
    for lo in range(0,n_boot,250):
        m=min(250,n_boot-lo)
        starts=rng.integers(0,n-block+1,size=(m,n_blocks))
        indices=(starts[:,:,None]+offset).reshape(m,-1)[:,:n]
        means[lo:lo+m]=diff[indices].mean(axis=1)
    return float(np.quantile(means,.025)),float(np.quantile(means,.975))


def bootstrap_rows(daily,cells,n_boot=5000):
    pairs=[]
    for cell in cells: pairs.append((cell,'stateful_rule','cell_vs_stateful_rule'))
    for b in ['B0','B1']:
        for c in ['C1','C2','C3']: pairs.append((f'A2{b}{c}',f'A1{b}{c}','price_information_A2_minus_A1'))
    for a in ['A1','A2','A3']:
        for c in ['C1','C2','C3']: pairs.append((f'{a}B1{c}',f'{a}B0{c}','nowcast_B1_minus_B0'))
    for a in ['A1','A2','A3']:
        for b in ['B0','B1']:
            for c in ['C2','C3']: pairs.append((f'{a}{b}{c}',f'{a}{b}C1',f'forecast_{c}_minus_C1'))
    for b in ['B0','B1']:
        for c in ['C1','C2','C3']: pairs.append((f'A2{b}{c}',f'A3{b}{c}','publication_assumption_A2_minus_A3'))
    rows=[]
    for ix,(left,right,family) in enumerate(pairs):
        diff=(daily[left]-daily[right]).dropna().to_numpy(float)
        for block in [7,14]:
            lo,hi=moving_block_ci(diff,block,n_boot,SEED+ix*1009)
            rows.append({'family':family,'contrast':f'{left} - {right}','left':left,'right':right,
                'paired_days':len(diff),'mean_daily_difference_eur':float(diff.mean()),
                'annualized_mean_difference_eur':float(diff.sum()),'block_days':block,
                'bootstrap_resamples':n_boot,'seed':SEED+ix*1009,'ci_low_eur_per_day':lo,'ci_high_eur_per_day':hi,
                'ci_low_eur_per_test_period':lo*len(diff),'ci_high_eur_per_test_period':hi*len(diff)})
    return pd.DataFrame(rows)


def compute_marginals(summary):
    costs=summary.set_index('method').total_cost_eur
    rows=[]
    for axis,levels,levels_all in [('price_axis',['A1','A2','A3'],['A1','A2','A3']),('nowcast_axis',['B0','B1'],['B0','B1']),('future_axis',['C1','C2','C3'],['C1','C2','C3'])]:
        values={}
        for level in levels_all:
            selected=[]
            for method in costs.index:
                if not method.startswith('A') or len(method)!=6: continue
                if axis=='price_axis' and method[:2]==level: selected.append(float(costs[method]))
                elif axis=='nowcast_axis' and method[2:4]==level: selected.append(float(costs[method]))
                elif axis=='future_axis' and method[4:6]==level: selected.append(float(costs[method]))
            values[level]=float(np.mean(selected))
        ref=values[levels_all[0]]
        for level in levels_all:
            rows.append({'axis':axis,'level':level,'cells_averaged':6 if axis!='nowcast_axis' else 9,
                         'mean_total_cost_eur':values[level],'cost_change_vs_reference_level_eur':values[level]-ref,
                         'saving_vs_reference_level_eur':ref-values[level]})
    return pd.DataFrame(rows)


def compute_shapley(costs,no_battery):
    start={'A':'A1','B':'B0','C':'C1'};end={'A':'A3','B':'B1','C':'C3'}
    contributions={a:[] for a in 'ABC'}
    for order in permutations('ABC'):
        cur=start.copy(); before=float(costs[f"{cur['A']}{cur['B']}{cur['C']}"])
        for a in order:
            cur[a]=end[a];after=float(costs[f"{cur['A']}{cur['B']}{cur['C']}"])
            contributions[a].append(before-after);before=after
    oracle=float(costs['A3B1C3']);saving=float(no_battery-oracle)
    rows=[]
    for a,name in [('A','price information A1 to A3'),('B','current PV/load nowcast B0 to B1'),('C','future PV/load forecast C1 to C3')]:
        v=float(np.mean(contributions[a]))
        rows.append({'axis':a,'attribution':name,'cost_reduction_eur':v,'share_of_oracle_vs_no_battery_saving_pct':100*v/saving})
    return pd.DataFrame(rows)


def tune_price_rule(d):
    train=d.iloc[:60*24].copy()
    qgrid=[10,20,30,40,50,60,70,80,90]
    best=None;records=[]
    def sim(frame,low,high,initial=SOC0):
        soc=float(initial);out=[]
        for r in frame.itertuples(index=False):
            net=float(r.pv-r.load)
            if r.price<=low:
                c=min(P_MAX,max(0.,(SOC_MAX-soc)/ETA_C));dis=0.
            elif r.price>=high:
                c=0.;dis=min(P_MAX,max(0.,(soc-SOC_MIN)*ETA_D),max(0.,-net))
            elif net>0:
                c=min(P_MAX,max(0.,net),max(0.,(SOC_MAX-soc)/ETA_C));dis=0.
            else:c=dis=0.
            z=execute_feasible(r,(c,dis),soc);soc=z['soc'];out.append(z)
        return pd.DataFrame(out),soc
    prices=train.price.to_numpy(float)
    qvals={q:float(np.quantile(prices,q/100)) for q in qgrid}
    for p_low,p_high in product(qgrid,qgrid):
        low,high=qvals[p_low],qvals[p_high]
        if high<=low+1e-12:continue
        x,_=sim(train,low,high,SOC0)
        s=summarize_corrected(x,f'cal_{p_low}_{p_high}')
        records.append({'charge_percentile':p_low,'discharge_percentile':p_high,'charge_threshold_eur_per_kwh':low,'discharge_threshold_eur_per_kwh':high,'training_total_cost_eur':s['total_cost_eur']})
    if not records:raise RuntimeError('No feasible distinct low/high thresholds in calibration data')
    tuned=pd.DataFrame(records).sort_values(['training_total_cost_eur','charge_percentile','discharge_percentile'],kind='stable').reset_index(drop=True)
    winner=tuned.iloc[0]
    # Frozen parameters are tested only after the 60-day calibration window.
    test=d.iloc[60*24:].copy();test.loc[:,'date']=pd.to_datetime(test.date)
    eval_frame,soc_end=sim(test,float(winner.charge_threshold_eur_per_kwh),float(winner.discharge_threshold_eur_per_kwh),SOC0)
    eval_frame['method']='price_threshold_rule_calibrated'
    no_battery=pd.DataFrame({'date':test.date,'pv':test.pv,'load':test.load,'price':test.price,
        'charge':0.,'discharge':0.,'grid':np.maximum(0.,test.load.to_numpy()-test.pv.to_numpy()),
        'curtail':np.maximum(0.,test.pv.to_numpy()-test.load.to_numpy()),'soc':SOC0})
    out={'thresholds':{'calibration_days':60,'charge_percentile':int(winner.charge_percentile),'charge_eur_per_kwh':float(winner.charge_threshold_eur_per_kwh),'discharge_percentile':int(winner.discharge_percentile),'discharge_eur_per_kwh':float(winner.discharge_threshold_eur_per_kwh),'calibration_grid_percentiles':qgrid},
        'training_best_cost_eur':float(winner.training_total_cost_eur),'evaluation_days':int(eval_frame.date.dt.date.nunique()),
        'evaluation_start':str(eval_frame.date.min()),'evaluation_end':str(eval_frame.date.max()),
        'initial_soc_at_test_start_kwh':SOC0,'terminal_soc_kwh':float(eval_frame.soc.iloc[-1]),
        'price_threshold_rule_test':summarize_corrected(eval_frame,'price_threshold_rule_calibrated'),
        'no_battery_same_test_window':summarize_corrected(no_battery,'no_battery_same_test_window'),
        'worse_than_no_battery':bool(summarize_corrected(eval_frame,'x')['total_cost_eur']>summarize_corrected(no_battery,'x')['total_cost_eur']),
        'headline_eligible':False,'policy_note':'Thresholds are selected on the first 60 days only, frozen, then tested on the remaining 305 days; this heuristic is excluded from headline ranking regardless of outcome.'}
    OUT.mkdir(parents=True,exist_ok=True)
    tuned.to_csv(OUT/'price_threshold_calibration_grid.csv',index=False)
    eval_frame.to_csv(OUT/'price_threshold_rule_test.csv',index=False)
    (OUT/'price_threshold_rule.json').write_text(json.dumps(out,indent=2)+'\n')
    return out


def apply_omie_correction(d):
    audit=pd.read_csv(ROOT/'results'/'final_gates'/'zero_price_omie_audit.csv',parse_dates=['timestamp'])
    corrected=d.copy(); changes=[]
    mismatches=audit[audit.omie_found.astype(bool)&~audit.omie_zero.astype(bool)]
    if len(mismatches)!=10:raise AssertionError(f'Expected the audited ten OMIE mismatches, found {len(mismatches)}')
    for r in mismatches.itertuples(index=False):
        m=corrected.date==pd.Timestamp(r.timestamp)
        if int(m.sum())!=1:raise AssertionError(f'OMIE timestamp not unique in source data: {r.timestamp}')
        old=float(corrected.loc[m,'price'].iloc[0]);new=float(r.omie_pt_price_raw)/1000.
        corrected.loc[m,'price']=new
        changes.append({'timestamp':str(r.timestamp),'dataset_price_eur_per_kwh':old,'omie_price_raw_eur_per_mwh':float(r.omie_pt_price_raw),'omie_price_eur_per_kwh':new})
    return corrected,changes


def run_key_cells(d,keys,deg=iva.DEFAULT_DEG):
    outs={};summ=[]
    with ProcessPoolExecutor(max_workers=min(4,len(keys))) as pool:
        results=list(pool.map(iva.run_cell_job,[(d,a,b,c,deg) for a,b,c in keys]))
    for (a,b,c),(x,s) in zip(keys,results):
        cell=f'{a}{b}{c}';outs[cell]=x;summ.append(s)
    return outs,summ


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--audit-json',default=None,help='Path to a completed audit JSON. Default is the new audit output.')
    ap.add_argument('--workers',type=int,default=min(4,os.cpu_count() or 1))
    ap.add_argument('--bootstrap-resamples',type=int,default=5000)
    args=ap.parse_args()
    if OUT.exists() and any(p.name!='audit' for p in OUT.iterdir()):
        raise FileExistsError(f'Refusing to overwrite existing final results: {OUT}. Start from a fresh project copy.')
    OUT.mkdir(parents=True,exist_ok=True)
    audit_path=Path(args.audit_json) if args.audit_json else ROOT/'results'/'information_value_ablation_final'/'audit'/'reference_gap_audit.json'
    if not audit_path.exists():raise FileNotFoundError(f'Run src/audit_reference_gap.py first; audit file missing: {audit_path}')
    audit=json.loads(audit_path.read_text())
    if not audit.get('degeneracy_hypothesis_supported',False):raise AssertionError('Reference-gate requires successful documented degeneracy audit.')
    d=iva.load_data()
    cells=list(product(['A1','A2','A3'],['B0','B1'],['C1','C2','C3']))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        res=list(pool.map(iva.run_cell_job,[(d,*cell,iva.DEFAULT_DEG) for cell in cells]))
    cell_frames={};summaries=[]
    for cell,(x,s) in zip(cells,res):
        name=''.join(cell);cell_frames[name]=x;s['solver_status_counts']={'optimal':int(len(x))};summaries.append(s)
        x.to_csv(OUT/f'{name}.csv.gz',index=False,compression='gzip')
    # Exact repeat of the reference cell proves deterministic total serialization.
    repeated,repeat_summary=iva.run_cell(d,'A1','B1','C1',iva.DEFAULT_DEG)
    ref_summary=next(q for q in summaries if q['method']=='A1B1C1')
    rep_hex=float(repeat_summary['total_cost_eur']).hex();base_hex=float(ref_summary['total_cost_eur']).hex()
    reproducibility={'cell':'A1B1C1','run_1_total_cost_eur':float(ref_summary['total_cost_eur']),'run_2_total_cost_eur':float(repeat_summary['total_cost_eur']),'run_1_float_hex':base_hex,'run_2_float_hex':rep_hex,'byte_identical_total_costs':base_hex==rep_hex,'tie_break':{'throughput_perturbation_eur_per_kwh':TIE_EPS_THROUGHPUT,'time_order_perturbation':TIE_EPS_TIME,'direction_order_perturbation':TIE_EPS_DIRECTION,'highs_threads':1,'highs_random_seed':SEED}}
    if not reproducibility['byte_identical_total_costs']:raise AssertionError('Tie-break reproducibility check failed')
    (OUT/'determinism_check.json').write_text(json.dumps(reproducibility,indent=2)+'\n')
    if any(s.get('solver_status_counts')!={'optimal':N_EVAL} for s in summaries):raise AssertionError('A cell did not have optimal status for all hours')
    checks={q['method']:float(q['total_cost_eur']) for q in summaries}
    ref={'A1B1C1':1439.9041159986675,'A3B1C3':1429.31506709131}
    assertions={'A3B1C3_matches_oracle_within_0_05':abs(checks['A3B1C3']-ref['A3B1C3'])<=.05,
        'A1B1C1_matches_legacy_within_0_6':abs(checks['A1B1C1']-ref['A1B1C1'])<=.6,
        'degeneracy_audit_supports_nonunique_optima':bool(audit['degeneracy_hypothesis_supported']),
        'all_18_cells_optimal_all_hours':all(s['solver_status_counts']=={'optimal':N_EVAL} for s in summaries)}
    if not all(assertions.values()):raise AssertionError(f'Final ablation quality gates failed: {assertions}; totals={checks}')
    (OUT/'reference_gate_assertions.json').write_text(json.dumps({'passed':True,'new_totals_eur':checks,'reference_values_eur':ref,'assertions':assertions,'tolerances_eur':{'A3B1C3':.05,'A1B1C1_vs_legacy':.6}},indent=2)+'\n')

    # Save final 18-cell table and rerun common baselines on the corrected realized dispatch.
    # Existing simple-rule routine yields the documented stateful rule and no-battery; ignore its old threshold rule.
    base_frames,base_summ=iva.run_baselines(d)
    for key,x in base_frames.items():
        if key in {'stateful_rule','no_battery'}:
            cell_frames[key]=x
            x.to_csv(OUT/f'{key}.csv.gz',index=False,compression='gzip')
    summaries.extend(s for s in base_summ if s['method'] in {'stateful_rule','no_battery'})
    summary=pd.DataFrame(summaries)
    summary.to_csv(OUT/'summary_18_cells_and_baselines.csv',index=False)
    # Post-assertion analyses use the one, corrected 18-cell trajectory set.
    daily={k:daily_series(v) for k,v in cell_frames.items()}
    for name in ['stateful_rule','no_battery']:
        daily[name]=daily_series(cell_frames[name])
    boot=bootstrap_rows(daily,[f''.join(c) for c in cells],args.bootstrap_resamples)
    boot.to_csv(OUT/'paired_moving_block_bootstrap.csv',index=False)
    marg=compute_marginals(summary);marg.to_csv(OUT/'marginal_axis_effects.csv',index=False)
    costs=summary.set_index('method').total_cost_eur
    shap=compute_shapley(costs,float(costs['no_battery']));shap.to_csv(OUT/'shapley_attribution.csv',index=False)

    # Degradation sensitivity re-optimizes key cells; rule trajectory is fixed and costs are rescored.
    deg_rows=[];keys=[('A1','B1','C1'),('A2','B0','C1'),('A2','B1','C1'),('A3','B1','C3')]
    jobs=[(d,a,b,c,deg) for deg in [0.,.005,.01,.02,.05] for a,b,c in keys]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:deg_results=list(pool.map(iva.run_cell_job,jobs))
    rule=cell_frames['stateful_rule']
    for (jd,a,b,c,deg),(x,s) in zip(jobs,deg_results):
        method=f'{a}{b}{c}';deg_rows.append({'method':method,'degradation_eur_per_kwh':deg,'total_cost_eur':float(s['total_cost_eur']),'throughput_kwh':float(s['throughput_kwh']),'solver_status_counts':{'optimal':int(len(x))}})
        x.to_csv(OUT/f'sensitivity_{method}_deg_{deg:g}.csv.gz',index=False,compression='gzip')
    rule_thr=float((rule.charge+rule.discharge).sum());rule_energy=float((rule.price*rule.grid).sum())
    for deg in [0.,.005,.01,.02,.05]:deg_rows.append({'method':'stateful_rule','degradation_eur_per_kwh':deg,'total_cost_eur':rule_energy+deg*rule_thr,'throughput_kwh':rule_thr,'solver_status_counts':None})
    degdf=pd.DataFrame(deg_rows);degdf['rank_within_degradation']=degdf.groupby('degradation_eur_per_kwh').total_cost_eur.rank(method='min').astype(int)
    degdf.to_csv(OUT/'degradation_sensitivity.csv',index=False)
    ranking=degdf.sort_values(['degradation_eur_per_kwh','rank_within_degradation']).groupby('degradation_eur_per_kwh').method.apply(list).to_dict()
    (OUT/'degradation_ranking.json').write_text(json.dumps({'rankings_by_degradation_eur_per_kwh':{str(k):v for k,v in ranking.items()},'any_full_ranking_change':len({tuple(v) for v in ranking.values()})>1,'top_two_order_ever_changes':len({tuple(v[:2]) for v in ranking.values()})>1,'note':'Ranks cover four key LP cells and the fixed stateful-rule trajectory; the heuristic is excluded.'},indent=2)+'\n')

    # OMIE-10 robustness uses the locally audited values only; this does not close source metadata questions.
    dc,changes=apply_omie_correction(d)
    pkeys=keys
    price_frames,price_summ=run_key_cells(dc,pkeys,iva.DEFAULT_DEG)
    pd.DataFrame([{'method':s['method'],'original_total_cost_eur':checks[s['method']],'omie_corrected_total_cost_eur':float(s['total_cost_eur']),'change_eur':float(s['total_cost_eur'])-checks[s['method']],'corrected_timestamps':len(changes)} for s in price_summ]).to_csv(OUT/'omie_10_robustness.csv',index=False)
    for k,x in price_frames.items():x.to_csv(OUT/f'{k}_omie10.csv.gz',index=False,compression='gzip')
    (OUT/'omie_10_replacements.json').write_text(json.dumps({'source':'results/final_gates/zero_price_omie_audit.csv','replacements':changes,'caveat':'This sensitivity adopts the supplied local OMIE audit values; the ten mismatches and source/time-zone interpretation remain unresolved.'},indent=2)+'\n')

    # Seasonal descriptions and headroom use only matched 358-day corrected test trajectories.
    season_rows=[]
    season_keys=['A1B1C1','A2B0C1','A2B1C1','A3B1C3','stateful_rule','no_battery']
    season_names={12:'winter',1:'winter',2:'winter',3:'spring',4:'spring',5:'spring',6:'summer',7:'summer',8:'summer',9:'autumn',10:'autumn',11:'autumn'}
    for method in season_keys:
        x=cell_frames[method].copy();x['season']=x.date.dt.month.map(season_names)
        for season,g in x.groupby('season',sort=True):
            c=float((g.price*g.grid).sum()+iva.DEFAULT_DEG*(g.charge+g.discharge).sum())
            season_rows.append({'method':method,'season':season,'hours':len(g),'total_cost_eur':c,'mean_daily_cost_eur':c/g.date.dt.date.nunique(),'grid_import_kwh':float(g.grid.sum()),'throughput_kwh':float((g.charge+g.discharge).sum())})
    pd.DataFrame(season_rows).to_csv(OUT/'seasonal_comparison.csv',index=False)
    implementable=[f'A{a}B{b}C{c}' for a in [1,2] for b in [0,1] for c in [1,2]]
    best=min(implementable,key=lambda m:float(costs[m]));no_bat=float(costs['no_battery']);oracle=float(costs['A3B1C3']);oracle_save=no_bat-oracle
    head=[]
    for label,method in [('no_battery','no_battery'),('stateful_rule','stateful_rule'),('best_implementable_cell',best),('oracle','A3B1C3')]:
        saving=no_bat-float(costs[method]);head.append({'step':label,'method':method,'total_cost_eur':float(costs[method]),'saving_vs_no_battery_eur':saving,'share_of_oracle_vs_no_battery_saving_pct':100*saving/oracle_save})
    pd.DataFrame(head).to_csv(OUT/'headroom.csv',index=False)

    threshold=tune_price_rule(d)
    (OUT/'price_threshold_rule_report.md').write_text(
        '# Calibrated price-threshold heuristic (diagnostic only)\n\n'
        f"Charge when observed price is at or below the first-60-day {threshold['thresholds']['charge_percentile']}th percentile ({threshold['thresholds']['charge_eur_per_kwh']:.6f} EUR/kWh); discharge when price is at or above the {threshold['thresholds']['discharge_percentile']}th percentile ({threshold['thresholds']['discharge_eur_per_kwh']:.6f} EUR/kWh), subject to SOC and no-export limits. The thresholds were frozen before the remaining {threshold['evaluation_days']}-day evaluation. It was {'worse' if threshold['worse_than_no_battery'] else 'not worse'} than no battery over that holdout and is excluded from headline comparisons.\n\n"
        'The first 60 days are calibration only and are not used in this heuristic holdout comparison. Its terminal SOC and 0.01 EUR/kWh throughput proxy are reported; this is not a validated tariff/aging model.\n')

    manifest={'experiment':'corrected physical three-axis information-value ablation','seed':SEED,'evaluation_hours':N_EVAL,'evaluation_days':358,'battery':{'capacity_kwh':CAP,'power_kw':P_MAX,'eta_charge':ETA_C,'eta_discharge':ETA_D,'soc_fraction_min':.1,'soc_fraction_max':.9,'initial_soc_fraction':.5,'export':False},'degradation_proxy_eur_per_kwh':iva.DEFAULT_DEG,'price_publication_hour_local_assumption':13,'axes':iva.AXES,'terminal_rule':'SOC lower bound only; executed state is carried continuously','execution_rule':'realized discharge is clipped to net-load deficit to prevent export and battery dumping mislabeled as PV curtailment','tie_break':reproducibility['tie_break'],'solver':'SciPy linprog / HiGHS; pinned dependencies in requirements.txt; one solver thread','bootstrap':{'type':'paired moving-block bootstrap','block_days':[7,14],'resamples':args.bootstrap_resamples,'seed':SEED,'IID_intervals_used':False},'results_folder':'results/information_value_ablation_final','source_data_sha256':__import__('hashlib').sha256((ROOT/'data'/'cleaned_2023_hourly.csv').read_bytes()).hexdigest(),'audit':{'divergent_action_hours':audit['divergent_hours'],'diagnosis':audit['diagnosis']},'historical_zero_price_mismatches':10,'outputs_overwritten':False}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('FINAL TOTALS')
    print(summary[['method','total_cost_eur','energy_cost_eur','degradation_proxy_eur','throughput_kwh']].to_string(index=False))
    print('GATES',json.dumps(assertions));print('BEST_IMPLEMENTABLE',best);print('OUTPUTS',OUT)

if __name__=='__main__':main()
