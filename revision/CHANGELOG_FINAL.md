# Final revision changelog

**Date:** 2026-10-26

## Completed in this review

- Added `paper/manuscript_revised.md`, a coherent English journal-style benchmark/data-audit manuscript.
- Reframed the contribution around provenance, probabilistic forecast diagnostics, physical execution auditing, and the negative external-site eligibility gate.
- Added full discrete-time battery objective and constraints with `Δt`, efficiencies, SOC bounds, lower-bound-only terminal condition, realized execution, no-export guard, and explicit limitation of the aggregate charge/discharge cap.
- Added exact pooled forecast metrics for h=1, 6, 12, 24, PV-positive/exact-zero coverage, high-outcome diagnostics, PIT KS distances, and the 18-cell read-only physical audit.
- Added CQR, ACI, CRPS, Zenodo, data-paper, and OMIE references without claiming unsupported theoretical guarantees.
- Added `revision/گزارش_تخصصی_و_اصلاحات.md` in Persian.
- Added `paper/author_completion_checklist.md`.
- Updated `README.md` and `paper/submission_gates.md` to identify one current entry point and clearly separate historical V3 artifacts.

## Verified evidence used

- `revision/audit_provenance.md`
- `revision/audit_forecast.md`
- `revision/audit_physical.md`
- `results/revision/audit_reproducibility.md`
- `revision/audit_editorial.md`
- `revision/verified_new_references.md`

## Numerical and artifact policy

No historical numerical artifact, source data file, forecast export, optimization result, or original manuscript was overwritten. New calculations are confined to the already-created revision audit scripts and `results/revision/`. The manuscript reports delivered 18-cell results as a read-only audit and does not present them as a newly rerun current external-validation experiment.

## Remaining blockers

Official PV/load unit and interval semantics; full OMIE period/timezone/DST mapping; site tariff and settlement; at least three eligible external site-years; sourced aging validation; dependent-scenario stochastic MPC; extreme/OOD validation; author metadata, declarations, journal formatting, and final author approval.