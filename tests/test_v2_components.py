from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import information_value_ablation as iva


def test_smoke_ablation_runs_all_18_cells():
    from smoke_ablation import main
    main()


def test_price_rule_training_split_and_metrics_inputs_are_finite():
    d=iva.load_data()
    train=d.iloc[iva.EVAL_START:iva.EVAL_START+60*24]
    test=d.iloc[iva.EVAL_START+60*24:]
    assert len(train)==60*24
    assert len(test)==298*24
    assert train.date.max()<test.date.min()
    assert np.isfinite(train.price.to_numpy()).all()


def test_forecast_changes_only_under_authorized_future_oracle_axis():
    d=iva.load_data();idx=iva.EVAL_START+100
    for c in ['C1','C2']:
        f=iva.forecast_at(d,idx,'A1',False,c)
        altered=d.copy();altered.loc[idx+1:,'pv']+=2.;altered.loc[idx+1:,'load']+=3.
        g=iva.forecast_at(altered,idx,'A1',False,c)
        assert np.allclose(f[['pv','load']].to_numpy(),g[['pv','load']].to_numpy())
    f=iva.forecast_at(d,idx,'A1',False,'C3')
    altered=d.copy();altered.loc[idx+1:,'pv']+=2.;altered.loc[idx+1:,'load']+=3.
    g=iva.forecast_at(altered,idx,'A1',False,'C3')
    assert not np.allclose(f.loc[1:,['pv','load']].to_numpy(),g.loc[1:,['pv','load']].to_numpy())


def test_price_publication_cutoff_contract_is_explicit():
    d=iva.load_data()
    before=int(d.index[d.date==pd.Timestamp('2023-02-10 12:00:00')][0])
    after=int(d.index[d.date==pd.Timestamp('2023-02-10 13:00:00')][0])
    fb=iva.forecast_at(d,before,'A2',False,'C1')
    fa=iva.forecast_at(d,after,'A2',False,'C1')
    nxt=d.loc[before,'date'].normalize()+pd.Timedelta(days=1)
    k=int((nxt-d.loc[before,'date']).total_seconds()//3600)
    hist=iva.historical_hourly(d,d.loc[before,'date'])
    assert fb.loc[k,'price']==hist.loc[nxt.hour,'price']
    nxt2=d.loc[after,'date'].normalize()+pd.Timedelta(days=1)
    k2=int((nxt2-d.loc[after,'date']).total_seconds()//3600)
    assert fa.loc[k2,'price']==d.loc[after+k2,'price']


def test_tie_break_runner_declares_eight_deterministic_and_ten_seeded_variants():
    import v2_experiments as v2
    variants=v2.build_tie_break_variants()
    assert len(variants)==18
    assert len({v['name'] for v in variants})==18
    assert all(not v.get('random',False) for v in variants[:8])
    random=variants[8:]
    assert all(v.get('random',False) for v in random)
    assert [v['seed'] for v in random]==list(range(10))
    assert any(v.get('reverse') for v in variants[:8])
    assert any(v.get('swap') for v in variants[:8])
    assert any(v.get('presolve') is False for v in variants[:8])
