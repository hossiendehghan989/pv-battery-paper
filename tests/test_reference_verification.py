from pathlib import Path
import re
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def test_every_doi_in_manuscript_reference_list_is_in_verification_csv():
    text=(ROOT/'paper'/'manuscript_full_draft.md').read_text()
    dois={x.lower() for x in re.findall(r'https?://doi\.org/([^\s)]+)',text,re.I)}
    verified=pd.read_csv(ROOT/'research'/'reference_verification.csv')
    listed=set(str(x).lower() for x in verified.doi if str(x).strip() and str(x).lower()!='nan')
    assert dois <= listed
