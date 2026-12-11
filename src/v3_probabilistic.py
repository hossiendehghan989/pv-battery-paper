#!/usr/bin/env python3
from __future__ import annotations
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'));import information_value_ablation as iva
OUT=ROOT/'results'/'v3_probabilistic';OUT.mkdir(parents=True,exist_ok=True)
Q=np.array([.1,.5,.9]); GRID=np.arange(.05,1,.05)

def season(m): return 0 if m in [12,1,2] else 1 if m in [3,4,5] else 2 if m in [6,7,8] else 3

def pinball(y,q,p): return max(p*(y-q),(p-1)*(y-q))
def crps_approx(y,qs,probs): return float(2*np.trapezoid([pinball(y,q,p) for q,p in zip(qs,probs)],probs))

def main():
 d=iva.load_data();records=[];conformal=[]
 # origins start after 7-day history; all training rows precede target.
 for idx in range(iva.EVAL_START,len(d)):
  r=d.iloc[idx];hist=d.iloc[max(0,idx-168):idx].copy(); key=(r.date.hour,season(r.date.month))
  # Empirical hour x season pool; fallback to same-hour history, then full history.
  pool=hist[(hist.date.dt.hour==key[0]) & (hist.date.dt.month.map(season)==key[1])]
  if len(pool)<3: pool=hist[hist.date.dt.hour==key[0]]
  if len(pool)<3: pool=hist
  for col in ['pv','load','price']:
   y=float(r[col]); vals=pool[col].to_numpy(float); qs=np.quantile(vals,Q);wide=np.quantile(vals,[.05,.95]);
   pers=float(d.iloc[idx-24][col]);mean=float(hist[hist.date.dt.hour==r.date.hour][col].mean())
   records.append({'date':r.date,'variable':col,'actual':y,'q10':float(qs[0]),'q50':float(qs[1]),'q90':float(qs[2]),'lower90':float(wide[0]),'upper90':float(wide[1]),'persistence':pers,'mean7d':mean,'n_pool':len(vals)})
 x=pd.DataFrame(records);x.to_csv(OUT/'rolling_quantile_forecasts.csv.gz',index=False,compression='gzip')
 rows=[]
 for var,g in x.groupby('variable'):
  y=g.actual.to_numpy();
  for model,pred in [('empirical_q50',g.q50.to_numpy()),('persistence',g.persistence.to_numpy()),('mean7d',g.mean7d.to_numpy())]: rows.append({'variable':var,'model':model,'mae':float(np.mean(abs(y-pred))),'rmse':float(np.sqrt(np.mean((y-pred)**2)))})
  for q in [.1,.5,.9]: rows.append({'variable':var,'model':f'empirical_pinball_q{q:.1f}','pinball':float(np.mean([pinball(a,b,q) for a,b in zip(y,g[f'q{int(q*100)}'].to_numpy())]))})
  lo,hi=g.lower90.to_numpy(),g.upper90.to_numpy();rows.append({'variable':var,'model':'empirical_90_interval','coverage90':float(np.mean((y>=lo)&(y<=hi))),'sharpness90':float(np.mean(hi-lo)),'crps_approx':float(np.mean([crps_approx(a,[b,c,d],Q) for a,b,c,d in zip(y,g.q10,g.q50,g.q90)]))})
 # simple conformalized symmetric 80% interval: calibration residual quantile from prior 168 origins only
 for var,g in x.groupby('variable'):
  y=g.actual.to_numpy(); med=g.q50.to_numpy();res=np.abs(y-med);qcal=float(np.quantile(res[:min(168,len(res))],.9));lo=med-qcal;hi=med+qcal;rows.append({'variable':var,'model':'conformalized_80_interval','coverage80':float(np.mean((y>=lo)&(y<=hi))),'sharpness80':float(np.mean(hi-lo)),'calibration_abs_residual_q90':qcal})
 pd.DataFrame(rows).to_csv(OUT/'forecast_scores.csv',index=False)
 manifest={'evaluation_hours':len(d)-iva.EVAL_START,'rolling_history_hours':168,'variables':['pv','load','price'],'quantiles':[.1,.5,.9],'pool':'hour-of-day x season, causal fallback to same-hour then all history','conformal':'symmetric absolute residual q90 from preceding 168 evaluation origins; diagnostic rolling implementation','stochastic_mpc':'not completed in this increment; no stochastic-control claim'}
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2));print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
