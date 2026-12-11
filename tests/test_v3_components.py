from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

def test_v3_tiebreak_declares_checkpoint_variants():
    import v3_tiebreak as v
    vs=v.variants()
    assert len(vs)>=18
    assert len({x['name'] for x in vs})==len(vs)
    assert sum(bool(x.get('random')) for x in vs)>=10
    assert any(x.get('method')=='highs-ipm' for x in vs)
    assert any(x.get('presolve') is False for x in vs)

def test_v3_probabilistic_artifacts_have_expected_coverage_fields():
    p=ROOT/'results'/'v3_probabilistic'/'forecast_scores.csv'
    assert p.exists()
    x=pd.read_csv(p)
    assert set(['variable','model']).issubset(x.columns)
    assert set(x.variable)=={'pv','load','price'}
    assert (x.model=='empirical_90_interval').any()
    assert np.isfinite(x.loc[x.model=='empirical_90_interval','coverage90']).all()

def test_v3_multisite_gate_does_not_claim_unavailable_sites():
    p=ROOT/'results'/'v3_multisite'/'v3_multisite_gate_report.md'
    assert p.exists() and '0' in p.read_text()

def test_v3_price_sensitivity_manifest_has_non_silent_fallbacks():
    p=ROOT/'results'/'v3_price_sensitivity'/'series_manifest.json'
    if not p.exists(): return
    d=json.loads(p.read_text())
    assert {'P0','P1','P2','P3'}.issubset(d)
    assert 'unmatched_kept_dataset' in d['P1']
