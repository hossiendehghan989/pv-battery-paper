#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva
import run_final_ablation as final
OUT=ROOT/'results'/'v3_tiebreak'; JOBS=OUT/'jobs'
CELLS=['A1B0C1','A1B1C1','A1B1C2','A2B0C1','A2B1C1','A2B1C3','A3B1C3']

def variants():
    out=[
      {'name':'det_eps_1e-9','eps':1e-9,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs'},
      {'name':'det_eps_1e-10','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs'},
      {'name':'det_eps_1e-11','eps':1e-11,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs'},
      {'name':'det_flip_c','eps':1e-10,'sign_c':-1,'sign_d':1,'reverse':False,'swap':False,'method':'highs'},
      {'name':'det_flip_d','eps':1e-10,'sign_c':1,'sign_d':-1,'reverse':False,'swap':False,'method':'highs'},
      {'name':'det_reverse_time','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':True,'swap':False,'method':'highs'},
      {'name':'det_swap_direction','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':True,'method':'highs'},
      {'name':'det_highs_ds','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs-ds'},
      {'name':'det_highs_ipm','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs-ipm'},
      {'name':'det_presolve_off','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs','presolve':False},
    ]
    out += [{'name':f'random_seed_{s}','eps':1e-10,'sign_c':1,'sign_d':1,'reverse':False,'swap':False,'method':'highs','random':True,'seed':s} for s in range(10)]
    return out

def solve_variant(forecast,soc,deg,v):
    n=len(forecast);oc,od,og,oq,os=0,n,2*n,3*n,4*n;N=os+n+1
    obj=np.zeros(N);obj[og:og+n]=forecast.price.to_numpy(float);obj[oc:oc+n]=deg;obj[od:od+n]=deg
    order=(np.arange(n,dtype=float)+1.)/n
    if v.get('reverse'): order=order[::-1]
    if v.get('swap'): order_d=order[::-1]
    else: order_d=order
    if v.get('random'):
        rng=np.random.default_rng(int(v['seed'])); rc=rng.uniform(-1,1,n);rd=rng.uniform(-1,1,n)
    else: rc=np.zeros(n);rd=np.zeros(n)
    obj[oc:oc+n]+=float(v['sign_c'])*float(v['eps'])*(order+rc)
    obj[od:od+n]+=float(v['sign_d'])*float(v['eps'])*(order_d+rd)
    Aeq=[];beq=[];Aub=[];bub=[]
    for t in range(n):
      row=np.zeros(N);row[og+t]=1;row[oq+t]=-1;row[oc+t]=-1;row[od+t]=1;Aeq.append(row);beq.append(float(forecast.load.iloc[t]-forecast.pv.iloc[t]))
      row=np.zeros(N);row[os+t+1]=1;row[os+t]=-1;row[oc+t]=-iva.ETA_C;row[od+t]=1/iva.ETA_D;Aeq.append(row);beq.append(0.)
      row=np.zeros(N);row[oc+t]=1;row[od+t]=1;Aub.append(row);bub.append(iva.P_MAX)
      row=np.zeros(N);row[oq+t]=1;Aub.append(row);bub.append(float(forecast.pv.iloc[t]))
    row=np.zeros(N);row[os]=1;Aeq.append(row);beq.append(float(soc));row=np.zeros(N);row[os+n]=-1;Aub.append(row);bub.append(-iva.SOC_MIN)
    bounds=[(0,iva.P_MAX)]*n+[(0,iva.P_MAX)]*n+[(0,None)]*n+[(0,None)]*n+[(iva.SOC_MIN,iva.SOC_MAX)]*(n+1);bounds[os]=(float(soc),float(soc))
    options={'presolve':v.get('presolve',True)}
    res=linprog(obj,A_ub=np.asarray(Aub),b_ub=np.asarray(bub),A_eq=np.asarray(Aeq),b_eq=np.asarray(beq),bounds=bounds,method=v.get('method','highs'),options=options)
    if not res.success: raise RuntimeError(res.message)
    return float(res.x[oc]),float(res.x[od])

def run_job(cell,v):
    start=time.time();d=iva.load_data();a,b,c=cell[:2],cell[2:4],cell[4:]
    rows=[];soc=iva.SOC0
    for idx in range(iva.EVAL_START,len(d)):
      f=iva.forecast_at(d,idx,a,b=='B1',c);act=solve_variant(f,soc,iva.DEFAULT_DEG,v);r=final.execute_feasible(d.loc[idx],act,soc);soc=float(r['soc']);rows.append(r)
    x=pd.DataFrame(rows);energy=float((x.price*x.grid).sum());thr=float((x.charge+x.discharge).sum());
    return {'cell':cell,'variant':v['name'],'total_cost_eur':energy+iva.DEFAULT_DEG*thr,'energy_cost_eur':energy,'throughput_kwh':thr,'solver_status_counts':{'optimal':len(x)},'wall_seconds':time.time()-start,'trajectory_sha256':hashlib.sha256(x[['charge','discharge','soc']].to_csv(index=False,float_format='%.12g').encode()).hexdigest()}

def job_wrap(args): return run_job(*args)

def aggregate():
    rows=[]
    for p in JOBS.glob('*.json'):
      try: rows.append(json.loads(p.read_text()))
      except Exception: pass
    if not rows:return
    raw=pd.DataFrame(rows).sort_values(['cell','variant']);raw.to_csv(OUT/'variant_costs.csv',index=False)
    stats=raw.groupby('cell').total_cost_eur.agg(['min','max','std','mean']).reset_index();stats['range_eur']=stats['max']-stats['min'];stats.to_csv(OUT/'spread_by_cell.csv',index=False)
    pairs=[('A2B1C1','A1B1C1','price_A2_minus_A1'),('A1B1C1','A1B0C1','nowcast_B1_minus_B0'),('A2B1C3','A2B1C1','future_C3_minus_C1'),('A1B1C2','A1B1C1','future_C2_minus_C1')]
    out=[]
    for l,r,label in pairs:
      wide=raw.pivot(index='variant',columns='cell',values='total_cost_eur');diff=(wide[l]-wide[r]).dropna();sp=float(diff.max()-diff.min()) if len(diff) else None
      out.append({'contrast':label,'left':l,'right':r,'min_difference_eur':float(diff.min()),'max_difference_eur':float(diff.max()),'range_eur':sp,'difference_smaller_than_tie_break_range':False if sp is None else bool(abs(diff.mean())<sp)})
    # each cell vs stateful rule: use stored final result
    st=pd.read_csv(ROOT/'results/information_value_ablation_final/stateful_rule.csv.gz');state=float((st.price*st.grid).sum()+iva.DEFAULT_DEG*(st.charge+st.discharge).sum())
    for cell in CELLS:
      diff=raw.loc[raw.cell==cell,'total_cost_eur']-state
      sp=float(diff.max()-diff.min());out.append({'contrast':f'{cell}_minus_stateful_rule','left':cell,'right':'stateful_rule','min_difference_eur':float(diff.min()),'max_difference_eur':float(diff.max()),'range_eur':sp,'difference_smaller_than_tie_break_range':bool(abs(diff.mean())<sp)})
    pd.DataFrame(out).to_csv(OUT/'pairwise_contrast_spreads.csv',index=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=os.cpu_count() or 1);ap.add_argument('--estimate-only',action='store_true');args=ap.parse_args();JOBS.mkdir(parents=True,exist_ok=True)
    vs=variants();jobs=[]
    for cell in CELLS:
      for v in vs:
       path=JOBS/f'{cell}__{v["name"]}.json'
       if not path.exists():jobs.append((cell,v))
    if args.estimate_only:
      t=time.time();run_job(CELLS[0],vs[0]);print(json.dumps({'one_cell_seconds':time.time()-t,'pending_jobs':len(jobs)}));return
    log=OUT/'progress.log';log.write_text(f'start pending={len(jobs)} workers={args.workers}\n')
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
      futs={pool.submit(job_wrap,j):j for j in jobs}
      done=0
      for f in as_completed(futs):
       cell,v=futs[f];done+=1
       try:
        r=f.result();(JOBS/f'{cell}__{v["name"]}.json').write_text(json.dumps(r,indent=2));status='OK'
       except Exception as e:
        (JOBS/f'{cell}__{v["name"]}.failed.json').write_text(json.dumps({'cell':cell,'variant':v['name'],'error':str(e)},indent=2));status='FAIL'
       with log.open('a') as h:h.write(f'{done}/{len(jobs)} {cell} {v["name"]} {status}\n')
    aggregate();print(f'completed={done} pending_after={len(list(JOBS.glob("*.json")))}')
if __name__=='__main__':main()
