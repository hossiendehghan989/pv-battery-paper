# V3 research increment changelog

## Current status reconciliation — 2026-10-26

This update supersedes the historical pending list below where the V3 work later completed. The tie-break gate is complete for 7 selected cells × 20 variants (140 jobs); the P0–P3 and ±1-hour price sensitivities are complete; all 26 numbered references were checked (19 verified, 6 corrected, 1 misattributed); forecast diagnostics are complete but empirically miscalibrated; and 23 current tests pass. No site-year passed the V3 external-data gates, no sourced aging model or scenario-based stochastic MPC is claimed, and the manuscript is not submission-ready. See `research/v3_one_page_summary.md` and `research/REVIEW_PACKAGE_step1.md` for the current evidence and review path.

## Scope

This increment preserves all existing result folders and writes new artifacts under `results/v3_*`. No submission, email or publication was performed.

## Added

- `src/v3_tiebreak.py`: resumable one-job-per-JSON tie-break sensitivity runner. Each completed `(cell, variant)` is checkpointed under `results/v3_tiebreak/jobs/`; existing job files are skipped.
- `src/v3_price_sensitivity.py`: diagnostic official-price alignment table, P0/P1/P2/P3 series construction with unmatched-record fallback flags, ±1-hour dataset-price sensitivities, and re-optimization of the key LP cells.
- `src/v3_probabilistic.py`: causal hour-of-day × season empirical quantiles, approximate CRPS, pinball loss, interval coverage/sharpness, persistence and seven-day-mean comparisons, plus a conformalized interval diagnostic.
- `tests/test_v3_components.py`: smoke checks for the new components.
- `results/v3_multisite/v3_multisite_gate_report.md`: documented attempts against PTProsumer and OPSD Household data.
- `results/v3_aging/aging_gate_report.md`: explicit no-invention report for the still-open sourced-aging gate.
- V3 make targets: `v3-smoke`, `v3-tiebreak`, `v3-price-sensitivity`, and `v3-multisite`; `make all` now includes `v3-smoke`.

## Commands run

- `src/v3_tiebreak.py --estimate-only`: one-cell timing and pending-job count recorded in `results/v3_tiebreak/estimate.json`.
- `nohup src/v3_tiebreak.py --workers 6`: checkpointed long run; progress is in `results/v3_tiebreak/progress.log`.
- `nohup src/v3_price_sensitivity.py`: diagnostic and re-optimization run; outputs are checkpointed in `results/v3_price_sensitivity/`.
- `src/v3_probabilistic.py`: completed; output is in `results/v3_probabilistic/`.
- `pytest -q tests`: the historical V3 run recorded 22 tests; the current locked-environment run on 2026-10-26 passed 23 tests.
- Public repository pages for PTProsumer, OPSD Household Data and OMIE were opened; raw external site-year gates were not silently substituted.
- Crossref/publisher verification was launched as a separate workflow; its final report is added only after completion.

## Historical pending list at the time of this file's creation — superseded by the current-status reconciliation above

- Full tie-break job completion and contrast-spread tables.
- Full P0–P3 and ±1-hour key-cell re-optimization completion.
- Reference verification workflow result and manuscript reference corrections.
- Final manuscript and one-page summary integration after completed results are available.
- A sourced battery-aging model remains open unless primary sources and a defensible parameter mapping are verified.
- A full scenario-based stochastic MPC was not claimed by the probabilistic forecast component; this limitation remains explicit until implemented and tested.
