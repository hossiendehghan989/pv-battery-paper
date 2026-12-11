"""Audit raw OMIE period alignment for all dataset-zero prices, preserving unresolved DST cases."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'cleaned_2023_hourly.csv'
OMIE=ROOT/'data'/'omie_official'
OUT=ROOT/'results'/'v2_data_price_audit'; OUT.mkdir(parents=True,exist_ok=True)

def day_prices(ts):
    p=OMIE/f'marginalpdbcpt_{ts:%Y%m%d}.1'
    out={}
    if p.exists():
        for s in p.read_text(errors='ignore').splitlines()[1:]:
            a=s.split(';')
            if len(a)>=6:
                try: out[int(a[3])]={'spain':float(a[4]),'portugal':float(a[5])}
                except (ValueError,IndexError): pass
    return out

def main():
    d=pd.read_csv(DATA,parse_dates=['date'])
    assert not d.date.duplicated().any()
    assert (d.date.diff().dropna()==pd.Timedelta(hours=1)).all()
    z=d[d.price_eur_per_kwh==0]
    rows=[]
    for r in z.itertuples():
        q=day_prices(r.date); h=r.date.hour+1
        rec={'timestamp':r.date.isoformat(sep=' '),'dataset_zero':True,'official_period_count':len(q)}
        for lag in [-2,-1,0,1,2]:
            rec[f'portugal_period_shift_{lag:+d}_eur_mwh']=q.get(h+lag,{}).get('portugal')
        rec['spain_direct_eur_mwh']=q.get(h,{}).get('spain')
        rec['portugal_direct_eur_mwh']=q.get(h,{}).get('portugal')
        rec['direct_zero_match']=q.get(h,{}).get('portugal')==0
        rec['neighbor_zero_match']=any(q.get(h+l,{}).get('portugal')==0 for l in [-1,1])
        rec['period_25_day']=len(q)==25
        rows.append(rec)
    x=pd.DataFrame(rows); x.to_csv(OUT/'zero_price_period_offsets.csv',index=False)
    # Compare the full 2023 series to both official geographic price columns and
    # neighboring hourly periods. Values in the project are EUR/kWh; OMIE is EUR/MWh.
    full=[]; paired=[]
    for area,col in [('portugal',5),('spain',4)]:
        price_map={}
        for fn in OMIE.glob('marginalpdbcpt_2023*.1'):
            for s in fn.read_text(errors='ignore').splitlines()[1:]:
                a=s.split(';')
                if len(a)>=6:
                    try: price_map[(int(a[1]),int(a[2]),int(a[3]))]=float(a[col])
                    except (ValueError,IndexError): pass
        for lag in [-1,0,1]:
            diffs=[]
            for r in d.itertuples():
                v=price_map.get((r.date.month,r.date.day,r.date.hour+1+lag))
                if v is not None: diffs.append(abs(float(r.price_eur_per_kwh)*1000-v))
            full.append({'area':area,'official_period_shift':lag,'matched_records':len(diffs),'within_0.005_eur_per_mwh':sum(v<=0.005 for v in diffs),'within_0.01_eur_per_mwh':sum(v<=0.01 for v in diffs),'mean_absolute_error_eur_per_mwh':sum(diffs)/len(diffs) if diffs else None})
        common={0:[],1:[]}
        for r in d.itertuples():
            h=r.date.hour+1
            same=price_map.get((r.date.month,r.date.day,h))
            nxt=price_map.get((r.date.month,r.date.day,h+1))
            if same is not None and nxt is not None:
                observed=float(r.price_eur_per_kwh)*1000
                common[0].append(abs(observed-same));common[1].append(abs(observed-nxt))
        paired.append({'area':area,'paired_common_records':len(common[0]),'same_period_mae_eur_per_mwh':sum(common[0])/len(common[0]),'next_period_mae_eur_per_mwh':sum(common[1])/len(common[1]),'same_period_within_0.01':sum(v<=0.01 for v in common[0]),'next_period_within_0.01':sum(v<=0.01 for v in common[1]),'scope_note':'Within-date period h and h+1 only; day-end and 23/25-period/DST semantics are not resolved.'})
    pd.DataFrame(full).to_csv(OUT/'full_series_price_alignment.csv',index=False)
    pd.DataFrame(paired).to_csv(OUT/'paired_hour_shift_comparison.csv',index=False)
    mismatch=x[~x.direct_zero_match]
    summary={'data_hours':len(d),'duplicate_timestamps':int(d.date.duplicated().sum()),'hourly_gaps':int((d.date.diff().dropna()!=pd.Timedelta(hours=1)).sum()),'dataset_zero_records':len(x),'direct_portugal_zero_matches':int(x.direct_zero_match.sum()),'direct_portugal_nonzero_mismatches':len(mismatch),'mismatch_with_zero_in_adjacent_portugal_period':int(mismatch.neighbor_zero_match.sum()),'mismatch_official_period_counts':{str(k):int(v) for k,v in mismatch.official_period_count.value_counts().to_dict().items()},'all_zero_records_by_period_count':{str(k):int(v) for k,v in x.official_period_count.value_counts().to_dict().items()},'offset_counts_on_mismatches':{str(lag):int((mismatch[f'portugal_period_shift_{lag:+d}_eur_mwh']==0).sum()) for lag in [-2,-1,0,1,2]},'interpretation':'Portugal column (second official price column) is used because site is in Porto; Spain is retained separately. All eight zero-price mismatches have a zero in the next Portugal period. On 8,326 paired within-date records, a +1 official-period comparison improves Portugal alignment (MAE 4.72 vs 6.02 EUR/MWh; 4,829 vs 3,531 records within 0.01 EUR/MWh), but exact same-period matches for 62/70 dataset zeros conflict with a blanket correction. This is evidence consistent with a systematic timestamp-label shift, not sufficient proof to alter all prices; naive timestamps, day-end, DST and the 23/25-period dates remain unresolved.'}
    summary['full_series_alignment'] = full
    summary['paired_common_hour_shift'] = paired
    (OUT/'time_price_audit_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
