# WORKLOG

## Phase 0 — baseline intake

- 2026-10-26: Archive integrity test passed; project extracted without changing files inside the supplied ZIP.
- 2026-10-26: Required entry documents, the current manuscript, audits, methods, external-site protocol, literature review, source/test architecture, and result schemas were inspected.
- 2026-10-26: Historical input SHA-256 manifest written to `provenance/historical_inputs_sha256.txt` before v5 development.
- 2026-10-26: A fresh v5 virtual environment and non-historical test output were started; the final status is recorded in `baseline/` when the run completes.
- Key baseline finding: the source supports a one-site, one-year audit only; current claims explicitly exclude external validation, verified bills, validated aging and completed dependent-scenario stochastic MPC.

## Phase 1 — contribution design

- Target selected provisionally: *Applied Energy*, conditional on a completed multi-site, held-out decision-value study.
- Headline selected: the relation between probabilistic forecast quality and realized PV–battery dispatch value; the zero-aware method is secondary and may yield a negative result.
- Official target-journal requirements were recorded in `research_notes/target_journal_sources.md`.
- The user-supplied master prompt was independently assessed in `PROMPT_REVIEW.md`; its integrity rules are retained and its feasibility/statistical gaps are made explicit.
- `PREREGISTRATION.md` was written before any new confirmatory v5 experiment; a SHA-256 lock follows immediately after this entry.

## Next

- Complete baseline reproduction record; finish the evidence-led external site screening.
- If at least three candidates have evidence sufficient for data acquisition, download and audit them; otherwise downscope before any manuscript headline is claimed.

## Preregistration lock

- SHA-256 of `PREREGISTRATION.md` is recorded in `PREREGISTRATION_SHA256.txt` before any new confirmatory experiment.

## Phase 0 close-out

- Fresh baseline environment: 474 passed, 0 failed/error/skipped; 60 non-fatal deprecated pandas-accessor warnings.
- Independent v5 check: 36/36 frozen pooled coverage checks pass the supplied ±3 pp rule; maximum deviation 2.385940 pp.
- Independent v5 check: all 18 serialized LP cells have 8,592 rows, `optimal` solver status, and maximum balance/SOC residuals of 1.776e-15/2.220e-16 kWh.

## V5 software foundation

- A generic site-year input contract and a Porto pilot data card were created; Porto is ineligible for v5 confirmatory external evidence.
- pvlib 0.16.1 was installed and pinned to support later solar-geometry features under a documented timestamp contract.
- The v5 MILP core enforces binary charge/discharge complementarity and a stochastic common first action; 3/3 unit tests pass after a discovered variable-block indexing defect was corrected.
- The acceptance audit records all remaining evidence gaps; no new manuscript claim has been unlocked.

## External-data screen and stop rule

- Seven sources × seven mandatory gates were reviewed (49 assessments). The original matrix has been preserved.
- Every candidate failed at least one mandatory gate, so the multi-site confirmatory study was not activated: eligible_candidate=0 and eligible=0.
- Reviewer-2 QC made three conservative semantic downgrades to `not_attempted` (two ETag-not-SHA-256 gate-1 entries and the Ausgrid licence entry); it did not alter the cohort-zero decision.

## Reviewer-2 remediation

- Independent Reviewer 2 recommended no submission. The verdict is accepted.
- `execute_first_action` is now interval-aware, validates finite/range inputs, and rejects simultaneous caller-supplied charge/discharge. Two regression tests were added; v5 MPC tests now pass 5/5.
- The implemented robust wrapper was renamed `solve_conservative_path_mpc`; the frozen preregistration is not retroactively altered.
- The baseline checker now asserts physical residual/mode invariants, exposes separately named tolerances, and accepts an explicit temporary output path. The Makefile audit writes only to a temporary directory.
- Entry-point documentation, number trace, final gate matrix and release manifest were synchronized. The empirical cohort, forecasting and multi-controller comparison remain blocked, not “fixed.”
