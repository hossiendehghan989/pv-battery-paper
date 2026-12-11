"""Fixed-action price replay for the 8 Porto zero-price mismatches; no re-optimization."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'results/v2_data_price_audit/zero_price_period_offsets.csv'
BASE=ROOT/'results/information_value_ablation_final'
OUT=ROOT/'results/v2_data_price_audit'
CELLS=['A1B1C1','A2B0C1','A2B1C1','A3B1C3','stateful_rule','no_battery']

def main():
    z=pd.read_csv(AUDIT,parse_dates=['timestamp'])
    mismatch=z[~z.direct_zero_match][['timestamp','portugal_direct_eur_mwh']].copy()
    assert len(mismatch)==8
    rows=[]
    for cell in CELLS:
        d=pd.read_csv(BASE/f'{cell}.csv.gz',parse_dates=['date'])
        d=d.merge(mismatch,left_on='date',right_on='timestamp',how='left')
        delta_price=d.portugal_direct_eur_mwh.fillna(0)/1000
        delta=float((delta_price*d.grid).sum())
        old=float((d.price*d.grid).sum()+0.01*(d.charge+d.discharge).sum())
        rows.append({'cell':cell,'fixed_action_old_total_eur':old,'fixed_action_portugal_reprice_total_eur':old+delta,'fixed_action_cost_change_eur':delta,'rows_changed':int(d.portugal_direct_eur_mwh.notna().sum()),'reoptimized':False})
    pd.DataFrame(rows).to_csv(OUT/'fixed_action_portugal_price_replay.csv',index=False)
    print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
