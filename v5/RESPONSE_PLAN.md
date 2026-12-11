# Response to Reviewer 2

The review’s verdict—**recommend no submission**—is accepted. The package is retained as a protocol, screening and software foundation. It must not be presented as an externally validated Applied Energy study.

| Reviewer finding | Response taken in v5 | Status |
|---|---|---|
| Cohort is zero; no empirical multi-site study exists. | Preserved the stop rule, stated no-submission status in entry points, and retained the 49-row evidence matrix. | Resolved as disclosure; empirical gap remains blocking. |
| Gate-1 and Ausgrid licence `pass` wording was too permissive. | Preserved the original matrix, added `conservative_gate_qc.py`, and created `site_gate_final_matrix.csv` with three statuses reduced to `not_attempted`. | Resolved; no eligibility conclusion changed. |
| Local preregistration hash is not an independent registration and is under-specified. | Did not alter the frozen text; added `PREREGISTRATION_LOCK_RECORD.md` and `PRE_ACTIVATION_REQUIREMENTS.md`. | Disclosed; future v6 preregistration/independent archive required. |
| `execute_first_action` mishandled non-hourly intervals and permitted caller-supplied simultaneous actions. | Added `interval_hours`, power-to-energy clipping, finite/range checks and a simultaneous-action rejection. Added 15-minute and invalid-action regression tests. | Resolved in the current software core; 5/5 tests pass. |
| “Budgeted robust MPC” was not implemented. | Renamed the implemented wrapper to `solve_conservative_path_mpc` and documented it as a conservative path comparator. The frozen preregistration is not changed. | Disclosed; a genuine robust comparator or time-stamped successor protocol is required before activation. |
| Forecast pipeline, scenario generator, comparator workflow, statistical inference and export/aging cases are missing. | Recorded them as non-executed in the acceptance audit and pre-activation requirements; no result was invented. | Blocking until eligible cohort/data exist. |
| README overstated self-contained reproducibility; default audit rewrote artifacts. | Corrected the README. `verify_baseline.py --out` and the Makefile now use a temporary output directory for audit runs. | Resolved for non-mutating checks; end-to-end standalone reproducibility remains blocked by missing cohort and parent dependency. |
| Number/reference traces and release manifest were incomplete. | Updated number trace, inherited-reference status, claims table and full release manifest. | Partial: no new article DOI ledger can exist without a new manuscript. |

The only defensible next research move is the price-first search described in `PRE_ACTIVATION_REQUIREMENTS.md`. It must precede raw downloads and model fitting, and it must use a separately time-stamped successor protocol if the price gate or other estimand changes.
