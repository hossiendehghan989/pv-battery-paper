from pathlib import Path
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import v2_time_unit_audit as audit


def test_source_hourly_series_has_no_duplicate_or_missing_hour_but_is_naive():
    d=pd.read_csv(ROOT/'data/cleaned_2023_hourly.csv',parse_dates=['date'])
    assert len(d)==8760
    assert not d.date.duplicated().any()
    assert (d.date.diff().dropna()==pd.Timedelta(hours=1)).all()
    assert d.date.dt.tz is None


def test_official_file_parser_uses_portuguese_second_price_column(tmp_path):
    # Keep the parser contract test independent of omitted raw OMIE files.
    audit.OMIE=tmp_path
    lines=['date;month;day;period;spain;portugal']
    for period in range(25):
        es=0.02
        pt=0.0 if period==4 else 0.02
        lines.append(f'2023;10;29;{period};{es};{pt}')
    (tmp_path/'marginalpdbcpt_20231029.1').write_text('\n'.join(lines)+'\n')
    prices=audit.day_prices(pd.Timestamp('2023-10-29 02:00:00'))
    assert len(prices)==25
    assert prices[3]['spain']==0.02
    assert prices[3]['portugal']==0.02
    assert prices[4]['portugal']==0.0


def test_zero_price_mismatch_count_for_porto_uses_portugal_series():
    d=pd.read_csv(ROOT/'results/v2_data_price_audit/zero_price_period_offsets.csv')
    assert len(d)==70
    assert int(d.direct_zero_match.sum())==62
    mismatch=d[~d.direct_zero_match]
    assert len(mismatch)==8
    assert mismatch.neighbor_zero_match.all()
