#!/usr/bin/env python3
from __future__ import annotations
import json,sys,time
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva
import run_final_ablation as final
OUT=ROOT/'results'/'v3_price_sensitivity';OUT.mkdir(parents=True,exist_ok=True)
KEYS=['A1B1C1','A2B0C1','A2B1C1','A3B1C3']

def official_maps():
 maps={a:{} for a in ['pt','es']};counts=[]
 for fn in (ROOT/'data'/'omie_official').glob('marginalpdbcpt_2023*.1'):
  for s in fn.read_text(errors='ignore').splitlines()[1:]:
   a=s.split(';')
   if len(a)>=6:
    try:
     key=(int(a[1]),int(a[2]),int(a[3]));maps['es'][key]=float(a[4])/1000.;maps['pt'][key]=float(a[5])/1000.
    except: pass
 return maps

def make_prices(d,maps,kind):
 out=d.copy();matched=0;flags=[]
 for i,r in out.iterrows():
  if kind=='P0': val=float(r.price)
  else:
   dt=pd.Timestamp(r.date);shift=0 if kind in ['P1','P3'] else 1
   area='pt' if kind in ['P1','P2'] else 'es'; key=(dt.month,dt.day,dt.hour+1+shift);val=maps[area].get(key,float(r.price))
   if key in maps[area]: matched+=1
   else: flags.append(str(dt))
  out.loc[i,'price']=val
 out['price_source']=kind;return out,matched,flags

def shifted(d,h):
 out=d.copy();out['price']=d.price.shift(-h).fillna(d.price.iloc[-1]).to_numpy();out['price_source']=f'shift_{h:+d}h';return out

def diagnostics(d,maps):
 rows=[]
 for area in ['pt','es']:
  for shift in [-1,0,1]:
   dif=[]; byhour=[]; bymonth=[]
   for r in d.itertuples():
    v=maps[area].get((r.date.month,r.date.day,r.date.hour+1+shift))
    if v is not None:
     x=abs(float(r.price)*1000-v*1000);dif.append(x);byhour.append((r.date.hour,x));bymonth.append((r.date.month,x))
   rows.append({'area':area,'shift_periods':shift,'matched':len(dif),'mae_eur_mwh':float(np.mean(dif)),'within_0_01_eur_mwh':int(sum(x<=.01 for x in dif)),'mean_price_dataset_eur_mwh':float(d.price.mean()*1000),'mean_price_official_eur_mwh':float(np.mean([maps[area].get((r.date.month,r.date.day,r.date.hour+1+shift),np.nan)*1000 for r in d.itertuples()]))})
 for group,col in [('hour','hour'),('month','month')]:
  for area in ['pt','es']:
   for shift in [0,1]:
    vals={}
    for r in d.itertuples():
     v=maps[area].get((r.date.month,r.date.day,r.date.hour+1+shift))
     if v is not None:
      k=(r.date.hour if col=='hour' else r.date.month);vals.setdefault(k,[]).append(abs(r.price*1000-v*1000))
    for k,x in vals.items():rows.append({'dimension':group,'area':area,'shift_periods':shift,'level':k,'matched':len(x),'mae_eur_mwh':float(np.mean(x)),'within_0_01_eur_mwh':int(sum(z<=.01 for z in x))})
 return pd.DataFrame(rows)

def run_cell(d,a,b,c):
 soc=iva.SOC0;rows=[]
 for idx in range(iva.EVAL_START,len(d)):
  f=iva.forecast_at(d,idx,a,b=='B1',c);act,_,_=final.solve_lp_tiebreak(f,soc,iva.DEFAULT_DEG);r=final.execute_feasible(d.loc[idx],act,soc);soc=float(r['soc']);rows.append(r)
 x=pd.DataFrame(rows);return {'total_cost_eur':float((x.price*x.grid).sum()+iva.DEFAULT_DEG*(x.charge+x.discharge).sum()),'energy_cost_eur':float((x.price*x.grid).sum()),'throughput_kwh':float((x.charge+x.discharge).sum())}

def main():
 d=iva.load_data();maps=official_maps();diagnostics(d,maps).to_csv(OUT/'alignment_diagnostic.csv',index=False)
 series={};meta={}
 for k in ['P0','P1','P2','P3']:
  series[k],m,f=make_prices(d,maps,k);meta[k]={'matched_official':m,'unmatched_kept_dataset':len(f),'first_unmatched':f[:10]}
 for h in [-1,1]:series[f'S{h:+d}']=shifted(d,h);meta[f'S{h:+d}']={'whole_dataset_price_shift_hours':h}
 (OUT/'series_manifest.json').write_text(json.dumps(meta,indent=2))
 rows=[]
 for name,frame in series.items():
  for cell in KEYS:
   s=run_cell(frame,*[cell[:2],cell[2:4],cell[4:]]);s.update({'series':name,'cell':cell});rows.append(s);pd.DataFrame(rows).to_csv(OUT/'optimized_key_cells_checkpoint.csv',index=False)
 pd.DataFrame(rows).to_csv(OUT/'optimized_key_cells.csv',index=False)
 print('DONE',len(rows))
if __name__=='__main__':main()
