# Reviewer-2 gate-semantics quality-control addendum

The independently prepared `site_gate_research_matrix.csv` is preserved unchanged as the original 49-row screening record. Reviewer 2 found three statuses whose wording did not meet the literal frozen gate definitions, even though none affects the cohort-zero conclusion. `code/conservative_gate_qc.py` produces the authoritative `site_gate_final_matrix.csv` from that preserved input.

| Candidate and gate | Original status | Final QC status | Reason |
|---|---:|---:|---|
| Low Carbon London — Gate 1 | pass | not_attempted | URL, size/ETag and resource identity were recorded, but the complete raw file was not downloaded and SHA-256 was not calculated. HTTP ETag is not a cryptographic raw-file hash. |
| UK Power Networks — Gate 1 | pass | not_attempted | The same URL/ETag-versus-SHA-256 distinction applies. |
| Ausgrid — Gate 2 | pass | not_attempted | The evidence describes intended research/policy use but does not establish a named licence or derivative/redistribution right for the accessible third-party copy. |

After correction the final matrix still contains 49 assessments for seven candidates, all `eligible_candidate=false` and all `eligible=false`. The corrections make the screening more conservative: they do not create any new pass, fail or eligible site-year. `site_gate_final_matrix.csv` and `screening_summary_final.json` are the files to cite for the v5 cohort decision; the earlier matrix is retained to preserve provenance.
