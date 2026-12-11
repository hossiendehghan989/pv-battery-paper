#!/usr/bin/env python3
"""Fast small smoke ablation: one rolling origin, all 18 information cells."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva


def main():
    d=iva.load_data(); idx=iva.EVAL_START
    rows=[]
    for a in ['A1','A2','A3']:
      for b in ['B0','B1']:
       for c in ['C1','C2','C3']:
        f=iva.forecast_at(d,idx,a,b=='B1',c)
        act,status,_=iva.solve_lp(f,iva.SOC0,iva.DEFAULT_DEG)
        r=iva.execute(d.loc[idx],act,iva.SOC0)
        assert status=='optimal'
        assert 0<=r['grid'] and 0<=r['curtail']<=r['pv']+1e-8
        assert iva.SOC_MIN-1e-8<=r['soc']<=iva.SOC_MAX+1e-8
        assert r['discharge']<=max(0,r['load']+r['charge']-r['pv'])+1e-8
        rows.append({'cell':a+b+c,'status':status,'charge':r['charge'],'discharge':r['discharge'],'soc':r['soc']})
    assert len(rows)==18 and np.isfinite([x['soc'] for x in rows]).all()
    print(f'SMOKE_OK cells={len(rows)} origin={d.loc[idx,"date"]}')
if __name__=='__main__':main()
