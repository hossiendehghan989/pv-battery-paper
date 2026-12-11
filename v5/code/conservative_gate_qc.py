#!/usr/bin/env python3
"""Create the v5 final eligibility matrix without overwriting the research matrix.

Reviewer-2 quality control treats an HTTP ETag as a retrieval validator, not the
cryptographic raw-file hash required by Gate 1, and treats a generic research-use
statement as insufficient for Gate 2's explicit reuse licence requirement.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

V5 = Path(__file__).resolve().parents[1]
SOURCE = V5 / "external_research" / "site_gate_research_matrix.csv"
TARGET = V5 / "external_research" / "site_gate_final_matrix.csv"
SUMMARY = V5 / "external_research" / "screening_summary_final.json"

CORRECTIONS = {
    ("04_low_carbon_london", 1): "Raw-file URL and HTTP ETag were documented, but no completed SHA-256 audit exists; ETag is not a cryptographic file hash.",
    ("UKPN-PV-2013-2014", 1): "Raw-file URL and HTTP ETag were documented, but no completed SHA-256 audit exists; ETag is not a cryptographic file hash.",
    ("ausgrid_solar_home_aemo_nsw", 2): "A data note mentions research/policy use, but a named licence and derivative/redistribution rights for the third-party copy were not evidenced.",
}


def main() -> None:
    data = pd.read_csv(SOURCE)
    data.insert(data.columns.get_loc("gate_status") + 1, "original_gate_status", data["gate_status"])
    data.insert(data.columns.get_loc("original_gate_status") + 1, "qa_adjusted", False)
    data.insert(data.columns.get_loc("qa_adjusted") + 1, "qa_note", "")
    for (candidate, gate), note in CORRECTIONS.items():
        mask = (data.candidate_id == candidate) & (data.gate_no == gate)
        assert mask.sum() == 1
        data.loc[mask, "gate_status"] = "not_attempted"
        data.loc[mask, "qa_adjusted"] = True
        data.loc[mask, "qa_note"] = note
    assert len(data) == 49 and data.candidate_id.nunique() == 7
    assert not data.eligible.astype(str).str.lower().eq("true").any()
    assert not data.eligible_candidate.astype(str).str.lower().eq("true").any()
    data.to_csv(TARGET, index=False)
    summary = {
        "candidate_count": int(data.candidate_id.nunique()),
        "gate_assessment_count": int(len(data)),
        "status_counts_after_reviewer2_qc": {str(k): int(v) for k, v in data.gate_status.value_counts().items()},
        "qa_adjustments": int(data.qa_adjusted.sum()),
        "eligible_candidate_count": 0,
        "eligible_count": 0,
        "source_matrix": SOURCE.name,
        "final_matrix": TARGET.name,
    }
    SUMMARY.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
