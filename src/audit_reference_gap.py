#!/usr/bin/env python3
"""Hour-level differential audit of the legacy and constrained A1B1C1 LPs.

Writes only to results/information_value_ablation_final/audit/.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from scipy.optimize import linprog, OptimizeWarning

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))
import information_value_ablation as iva

OUT = ROOT / "results" / "information_value_ablation_final" / "audit"
CAP, P_MAX = iva.CAP, iva.P_MAX
ETA_C, ETA_D = iva.ETA_C, iva.ETA_D
SOC_MIN, SOC_MAX = iva.SOC_MIN, iva.SOC_MAX
DEG = iva.DEFAULT_DEG
TOL = 2e-7


def build_problem(forecast: pd.DataFrame, soc: float, constrained: bool, fixed_action=None):
    n = len(forecast)
    oc, od, og, oq, os = 0, n, 2*n, 3*n, 4*n
    N = os+n+1
    obj = np.zeros(N)
    obj[og:og+n] = forecast.price.to_numpy(float)
    obj[oc:oc+n] = DEG; obj[od:od+n] = DEG
    Aeq=[]; beq=[]; Aub=[]; bub=[]
    for t in range(n):
        row=np.zeros(N); row[og+t]=1; row[oq+t]=-1; row[oc+t]=-1; row[od+t]=1
        Aeq.append(row); beq.append(float(forecast.load.iloc[t]-forecast.pv.iloc[t]))
        row=np.zeros(N); row[os+t+1]=1; row[os+t]=-1; row[oc+t]=-ETA_C; row[od+t]=1/ETA_D
        Aeq.append(row); beq.append(0.)
        if constrained:
            row=np.zeros(N); row[oc+t]=1; row[od+t]=1
            Aub.append(row); bub.append(P_MAX)
            row=np.zeros(N); row[oq+t]=1
            Aub.append(row); bub.append(float(forecast.pv.iloc[t]))
    row=np.zeros(N); row[os]=1; Aeq.append(row); beq.append(float(soc))
    row=np.zeros(N); row[os+n]=-1; Aub.append(row); bub.append(-SOC_MIN)
    bounds=[(0,P_MAX)]*n+[(0,P_MAX)]*n+[(0,None)]*n+[(0,None)]*n+[(SOC_MIN,SOC_MAX)]*(n+1)
    bounds[os]=(float(soc),float(soc))
    if fixed_action is not None:
        bounds[oc]=(float(fixed_action[0]),float(fixed_action[0]))
        bounds[od]=(float(fixed_action[1]),float(fixed_action[1]))
    return obj, Aeq, beq, Aub, bub, bounds


def solve(forecast, soc, constrained, fixed_action=None):
    obj,Aeq,beq,Aub,bub,bounds=build_problem(forecast,soc,constrained,fixed_action)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', OptimizeWarning)
        res=linprog(obj,A_ub=np.asarray(Aub),b_ub=np.asarray(bub),A_eq=np.asarray(Aeq),b_eq=np.asarray(beq),bounds=bounds,method='highs',options={'threads':1,'random_seed':20231025})
    return res,obj


def first_action(res,n):
    return [float(res.x[0]),float(res.x[n])]


def active_added_constraints(res,forecast):
    n=len(forecast);c=res.x[:n];d=res.x[n:2*n];q=res.x[3*n:4*n]
    pv=forecast.pv.to_numpy(float)
    return {
        'first_hour':{
            'charge_plus_discharge_le_pmax_active':bool(abs(c[0]+d[0]-P_MAX)<=TOL),
            'curtail_le_pv_active':bool(abs(q[0]-pv[0])<=TOL),
            'charge_plus_discharge_slack':float(P_MAX-c[0]-d[0]),
            'curtail_minus_pv_slack':float(pv[0]-q[0]),
        },
        'whole_horizon':{
            'charge_plus_discharge_le_pmax_active_hours':int((np.abs(c+d-P_MAX)<=TOL).sum()),
            'curtail_le_pv_active_hours':int((np.abs(q-pv)<=TOL).sum()),
            'max_curtail_over_pv_violation':float(np.max(q-pv)),
        }
    }


def run_audit(write=True):
    d=iva.load_data()
    legacy=pd.read_csv(ROOT/'results'/'information_value'/'nowcast_aligned_receding_horizon.csv',parse_dates=['date'])
    partial=ROOT/'results'/'information_value_ablation'/'A1B1C1.csv.gz'
    if not partial.exists():
        raise FileNotFoundError(f'Required supplied partial trajectory not found: {partial}')
    new=pd.read_csv(partial,parse_dates=['date'])
    if not legacy.date.equals(new.date) or len(legacy)!=8592:
        raise AssertionError('Legacy and supplied partial trajectories do not align over 8,592 hours')
    cols=['charge','discharge','grid','curtail','soc']
    # The decision/action comparison is based on the two controls. Differences in
    # SOC can persist after one changed action and are reported separately below.
    divergent=(legacy[['charge','discharge']]-new[['charge','discharge']]).abs().gt(1e-8).any(axis=1)
    rows=np.flatnonzero(divergent.to_numpy())
    x=legacy.copy()
    x['differs']=divergent.to_numpy()
    x['hour']=x.date.dt.hour
    summaries={
        'legacy_hours':int(len(legacy)), 'divergent_hours':int(divergent.sum()),
        'divergent_hour_of_day_counts':{str(int(k)):int(v) for k,v in x.loc[divergent].hour.value_counts().sort_index().items()},
        'all_divergences_in_hours_11_through_16':bool(x.loc[divergent,'hour'].between(11,16).all()),
        'divergent_hours_pv_greater_than_load':int((x.loc[divergent,'pv']>x.loc[divergent,'load']).sum()),
        'divergent_hours_curtailment_positive_either_trajectory':int(((legacy.loc[divergent,'curtail']>1e-9)|(new.loc[divergent,'curtail']>1e-9)).sum()),
        'divergent_hours_curtailment_positive_legacy':int((legacy.loc[divergent,'curtail']>1e-9).sum()),
        'divergent_hours_curtailment_positive_constrained':int((new.loc[divergent,'curtail']>1e-9).sum()),
        'hours_with_any_state_or_dispatch_difference':int((legacy[cols]-new[cols]).abs().gt(1e-8).any(axis=1).sum()),
        'legacy_violations_curtailment_gt_pv':int((legacy.curtail>legacy.pv+1e-8).sum()),
        'legacy_violations_charge_plus_discharge_gt_pmax':int((legacy.charge+legacy.discharge>P_MAX+1e-8).sum()),
        'reference_total_eur':float((legacy.price*legacy.grid).sum()+DEG*(legacy.charge+legacy.discharge).sum()),
        'partial_constrained_total_eur':float((new.price*new.grid).sum()+DEG*(new.charge+new.discharge).sum()),
    }
    d_idx={pd.Timestamp(t):int(i) for i,t in enumerate(d.date)}
    # Side-by-side controlled LP diagnostics use the legacy pre-action SOC as a common state.
    diagnostics=[]
    for rowno in rows[:10]:
        ts=pd.Timestamp(legacy.loc[rowno,'date']); idx=d_idx[ts]
        forecast=iva.forecast_at(d,idx,'A1',True,'C1')
        previous_soc=float(legacy.loc[rowno-1,'soc']) if rowno>0 else float(iva.SOC0)
        lres,lobj=solve(forecast,previous_soc,False)
        cres,cobj=solve(forecast,previous_soc,True)
        if not lres.success or not cres.success:
            raise RuntimeError(f'Non-optimal audit LP at {ts}: legacy={lres.message}; constrained={cres.message}')
        la=first_action(lres,len(forecast)); ca=first_action(cres,len(forecast))
        # Test whether each action, including the constrained-model action, lies on the
        # legacy optimal face when both are evaluated at one common starting SOC.
        lfix,_=solve(forecast,previous_soc,False,la)
        cfix,_=solve(forecast,previous_soc,False,ca)
        legacy_opt=float(lres.fun)
        diagnostics.append({
            'timestamp':str(ts), 'common_initial_soc':previous_soc,
            'trajectory_legacy_action':[float(legacy.loc[rowno,'charge']),float(legacy.loc[rowno,'discharge'])],
            'trajectory_constrained_action':[float(new.loc[rowno,'charge']),float(new.loc[rowno,'discharge'])],
            'controlled_legacy_lp':{'optimal':bool(lres.success),'objective_eur':float(lres.fun),'first_action':la},
            'controlled_constrained_lp':{'optimal':bool(cres.success),'objective_eur':float(cres.fun),'first_action':ca,'active_added_constraints':active_added_constraints(cres,forecast)},
            'fix_legacy_action_in_legacy_lp':{'optimal':bool(lfix.success),'objective_eur':float(lfix.fun),'legacy_optimal_action':bool(lfix.success and abs(lfix.fun-legacy_opt)<=TOL)},
            'fix_constrained_action_in_legacy_lp':{'optimal':bool(cfix.success),'objective_eur':float(cfix.fun),'legacy_optimal_action':bool(cfix.success and abs(cfix.fun-legacy_opt)<=TOL)},
        })
    summaries['first_10_divergent_hours_lp_diagnostics']=diagnostics
    both_opt=[q['fix_constrained_action_in_legacy_lp']['legacy_optimal_action'] for q in diagnostics]
    summaries['both_actions_on_legacy_optimal_face_for_all_first_10']=bool(all(both_opt))
    summaries['degeneracy_hypothesis_supported']=bool(len(diagnostics)==10 and all(both_opt) and summaries['all_divergences_in_hours_11_through_16'] and summaries['legacy_violations_curtailment_gt_pv']==0 and summaries['legacy_violations_charge_plus_discharge_gt_pmax']==0)
    summaries['diagnosis']='supported' if summaries['degeneracy_hypothesis_supported'] else 'not_confirmed'
    summaries['diagnosis_note']='Action divergence counts use charge/discharge controls; SOC/dispatch differences may persist after changed controls. Controlled first-10-hour evidence supports non-unique legacy optima when both tested actions attain the legacy optimum; it does not prove every annual divergence has the same cause.'
    if write:
        if (OUT/'reference_gap_audit.json').exists():
            raise FileExistsError(f'Refusing to overwrite existing audit evidence in {OUT}; use a fresh project copy.')
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'reference_gap_audit.json').write_text(json.dumps(summaries,indent=2)+'\n')
        pd.DataFrame(diagnostics).to_json(OUT/'first_10_divergent_hours.json',orient='records',indent=2)
        x.to_csv(OUT/'hourly_trajectory_comparison.csv',index=False)
    return summaries

if __name__=='__main__':
    result=run_audit()
    print(json.dumps({k:v for k,v in result.items() if k!='first_10_divergent_hours_lp_diagnostics'},indent=2))
    print('Detailed first-10 LP diagnostics:',OUT/'first_10_divergent_hours.json')
