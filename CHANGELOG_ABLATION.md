# Ablation update changelog — 2026-10-25

## Files added or modified

### Added

- `Makefile`
- `src/audit_reference_gap.py`
- `src/run_final_ablation.py`
- `src/update_ablation_docs.py`
- `tests/test_final_ablation.py`
- `research/ablation_report.md`
- `research/reference_baseline_change.md`
- `research/گزارش_به‌روزرسانی_فارسی.md`
- `results/information_value_ablation_final/A1B0C1.csv.gz`
- `results/information_value_ablation_final/A1B0C2.csv.gz`
- `results/information_value_ablation_final/A1B0C3.csv.gz`
- `results/information_value_ablation_final/A1B1C1.csv.gz`
- `results/information_value_ablation_final/A1B1C1_omie10.csv.gz`
- `results/information_value_ablation_final/A1B1C2.csv.gz`
- `results/information_value_ablation_final/A1B1C3.csv.gz`
- `results/information_value_ablation_final/A2B0C1.csv.gz`
- `results/information_value_ablation_final/A2B0C1_omie10.csv.gz`
- `results/information_value_ablation_final/A2B0C2.csv.gz`
- `results/information_value_ablation_final/A2B0C3.csv.gz`
- `results/information_value_ablation_final/A2B1C1.csv.gz`
- `results/information_value_ablation_final/A2B1C1_omie10.csv.gz`
- `results/information_value_ablation_final/A2B1C2.csv.gz`
- `results/information_value_ablation_final/A2B1C3.csv.gz`
- `results/information_value_ablation_final/A3B0C1.csv.gz`
- `results/information_value_ablation_final/A3B0C2.csv.gz`
- `results/information_value_ablation_final/A3B0C3.csv.gz`
- `results/information_value_ablation_final/A3B1C1.csv.gz`
- `results/information_value_ablation_final/A3B1C2.csv.gz`
- `results/information_value_ablation_final/A3B1C3.csv.gz`
- `results/information_value_ablation_final/A3B1C3_omie10.csv.gz`
- `results/information_value_ablation_final/audit/first_10_divergent_hours.json`
- `results/information_value_ablation_final/audit/hourly_trajectory_comparison.csv`
- `results/information_value_ablation_final/audit/reference_gap_audit.json`
- `results/information_value_ablation_final/degradation_ranking.json`
- `results/information_value_ablation_final/degradation_sensitivity.csv`
- `results/information_value_ablation_final/determinism_check.json`
- `results/information_value_ablation_final/headroom.csv`
- `results/information_value_ablation_final/manifest.json`
- `results/information_value_ablation_final/marginal_axis_effects.csv`
- `results/information_value_ablation_final/no_battery.csv.gz`
- `results/information_value_ablation_final/omie_10_replacements.json`
- `results/information_value_ablation_final/omie_10_robustness.csv`
- `results/information_value_ablation_final/paired_moving_block_bootstrap.csv`
- `results/information_value_ablation_final/price_threshold_calibration_grid.csv`
- `results/information_value_ablation_final/price_threshold_rule.json`
- `results/information_value_ablation_final/price_threshold_rule_report.md`
- `results/information_value_ablation_final/price_threshold_rule_test.csv`
- `results/information_value_ablation_final/reference_gate_assertions.json`
- `results/information_value_ablation_final/seasonal_comparison.csv`
- `results/information_value_ablation_final/sensitivity_A1B1C1_deg_0.005.csv.gz`
- `results/information_value_ablation_final/sensitivity_A1B1C1_deg_0.01.csv.gz`
- `results/information_value_ablation_final/sensitivity_A1B1C1_deg_0.02.csv.gz`
- `results/information_value_ablation_final/sensitivity_A1B1C1_deg_0.05.csv.gz`
- `results/information_value_ablation_final/sensitivity_A1B1C1_deg_0.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B0C1_deg_0.005.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B0C1_deg_0.01.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B0C1_deg_0.02.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B0C1_deg_0.05.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B0C1_deg_0.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B1C1_deg_0.005.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B1C1_deg_0.01.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B1C1_deg_0.02.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B1C1_deg_0.05.csv.gz`
- `results/information_value_ablation_final/sensitivity_A2B1C1_deg_0.csv.gz`
- `results/information_value_ablation_final/sensitivity_A3B1C3_deg_0.005.csv.gz`
- `results/information_value_ablation_final/sensitivity_A3B1C3_deg_0.01.csv.gz`
- `results/information_value_ablation_final/sensitivity_A3B1C3_deg_0.02.csv.gz`
- `results/information_value_ablation_final/sensitivity_A3B1C3_deg_0.05.csv.gz`
- `results/information_value_ablation_final/sensitivity_A3B1C3_deg_0.csv.gz`
- `results/information_value_ablation_final/shapley_attribution.csv`
- `results/information_value_ablation_final/stateful_rule.csv.gz`
- `results/information_value_ablation_final/summary_18_cells_and_baselines.csv`

### Modified

- `CHANGELOG_ABLATION.md`
- `PROJECT_CHECKLIST.md`
- `README.md`
- `src/information_value_ablation.py`
- `paper/manuscript_full_draft.md`
- `paper/cover_letter_draft.md`
- `paper/submission_gates.md`
- `research/gate_closure_report.md`
- `┌»╪▓╪º╪▒╪┤_┘à╪▒╪¡┘ä┘ç_╪º┘ê┘ä.md`

Existing result folders were not overwritten; generated results use a new folder.

## Reproduction

```bash
python3 -m pip install -r requirements.txt
make ablation
```

`make ablation` runs the audit first, final 18-cell experiment, manuscript/report update and tests. It refuses to overwrite an existing final result folder; use a fresh project copy.

## Final 18-cell totals and paired moving-block intervals

For all 18 cells, the table below reports total EUR, difference versus the stateful rule, and paired 95% moving-block CIs for 7- and 14-day blocks (5,000 resamples). The intervals are in EUR/day; totals and Δ are full-period EUR.

| Cell | Price | Nowcast | Future PV/load | Total EUR | Δ vs stateful rule EUR | 95% CI EUR/day, 7-d block | 95% CI EUR/day, 14-d block |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1B0C1 | A1 | B0 | C1 | 1,442.63 | -18.42 | -0.062–-0.040 | -0.064–-0.038 |
| A1B0C2 | A1 | B0 | C2 | 1,443.72 | -17.34 | -0.059–-0.036 | -0.061–-0.035 |
| A1B0C3 | A1 | B0 | C3 | 1,441.09 | -19.97 | -0.065–-0.046 | -0.067–-0.044 |
| A1B1C1 | A1 | B1 | C1 | 1,439.81 | -21.25 | -0.070–-0.049 | -0.072–-0.046 |
| A1B1C2 | A1 | B1 | C2 | 1,440.77 | -20.28 | -0.067–-0.046 | -0.070–-0.044 |
| A1B1C3 | A1 | B1 | C3 | 1,437.49 | -23.56 | -0.075–-0.056 | -0.078–-0.054 |
| A2B0C1 | A2 | B0 | C1 | 1,435.63 | -25.42 | -0.084–-0.057 | -0.087–-0.054 |
| A2B0C2 | A2 | B0 | C2 | 1,436.34 | -24.71 | -0.082–-0.054 | -0.086–-0.051 |
| A2B0C3 | A2 | B0 | C3 | 1,434.21 | -26.85 | -0.087–-0.062 | -0.090–-0.058 |
| A2B1C1 | A2 | B1 | C1 | 1,432.41 | -28.64 | -0.093–-0.066 | -0.096–-0.063 |
| A2B1C2 | A2 | B1 | C2 | 1,432.77 | -28.28 | -0.091–-0.066 | -0.095–-0.062 |
| A2B1C3 | A2 | B1 | C3 | 1,429.33 | -31.72 | -0.100–-0.077 | -0.103–-0.074 |
| A3B0C1 | A3 | B0 | C1 | 1,435.62 | -25.44 | -0.084–-0.057 | -0.087–-0.053 |
| A3B0C2 | A3 | B0 | C2 | 1,436.33 | -24.73 | -0.083–-0.055 | -0.085–-0.050 |
| A3B0C3 | A3 | B0 | C3 | 1,434.19 | -26.86 | -0.087–-0.062 | -0.090–-0.058 |
| A3B1C1 | A3 | B1 | C1 | 1,432.40 | -28.66 | -0.093–-0.067 | -0.096–-0.063 |
| A3B1C2 | A3 | B1 | C2 | 1,432.76 | -28.30 | -0.092–-0.066 | -0.095–-0.062 |
| A3B1C3 | A3 | B1 | C3 | 1,429.32 | -31.74 | -0.100–-0.076 | -0.104–-0.074 |

Machine-readable table: `results/information_value_ablation_final/summary_18_cells_and_baselines.csv` plus `paired_moving_block_bootstrap.csv`. IID intervals are not used for the final ablation. See Section 6.7 of the manuscript and `research/ablation_report.md` for marginal effects, Shapley, seasonal, OMIE and sensitivity analyses.

## Audit conclusion

The audit finds 226/8,592 charge/discharge action divergences, all at hours 11–16; 212 occur with PV>load and 209 have curtailment positive in at least one of the two trajectories. In the first ten controlled re-solves, both tested first actions remain optimal under the legacy objective. The degeneracy/solver-path hypothesis is supported, not claimed proven for every hour. Legacy actions had no violations of either added constraint in the executed trajectory.

Constraint activity in the first-ten controlled audit: `curtail<=PV` binds in 107 slots across 10/10 re-solved 24-hour plans; `charge+discharge<=P_MAX` binds in 0 slots across 0/10 plans. No legacy executed-action violations were found.

## Three headline findings

- Mean marginal effects, Shapley attribution and headroom are reported with the actual final outputs in `research/ablation_report.md`; the preliminary pattern was tested, not assumed.
- The stateful rule is the main simple comparator; the daily-reset rule stays a biased within-day diagnostic.
- The calibrated price-threshold heuristic uses first-60-day training and remaining-305-day holdout; if worse than no-battery, it is explicitly labeled failed and excluded from headline comparisons.

**Unexpected/contradictory results:** see the generated headline and preliminary-pattern comparison in `research/ablation_report.md`. The price, nowcast, forecast and A2/A3 contrasts are taken from the final run, not copied from preliminary values. Economic inference remains conditional on unit, OMIE, tariff and aging-proxy limitations.


## V2 specialist follow-up — 2026-10-25

### Added files
- `src/v2_experiments.py` — fair stateful price-aware baseline and tie-break sensitivity runners.
- `src/v2_time_unit_audit.py` — timestamp continuity, Portugal/Spain official-column, zero-price, 23/24/25-period and ±hour audit.
- `src/v2_fixed_action_portugal_reprice.py` — fixed-action replay for the eight Porto-specific nonzero same-period prices (explicitly does not reoptimize).
- `src/smoke_ablation.py`, `tests/test_v2_components.py`, `tests/test_v2_time_unit_audit.py`, `.github/workflows/ci.yml` — smoke, unit/contract tests, CI.
- `research/v2_external_dataset_audit.md`, `research/v2_aging_model_screen.md`, `research/reference_verification.md`, `research/v2_one_page_summary.md` — sourced access/license/price screen, explicit aging/reference gates, and executive report.
- `results/v2_tiebreak_price_baselines/{price_aware_baseline_summary.csv,price_aware_baseline_block_bootstrap.csv,price_aware_baselines.json,rolling_percentile_rule.csv.gz,perfect_hindsight_daily_price_rank.csv.gz,two_parameter_threshold.csv.gz}` — three fair baselines and block-bootstrap summaries.
- `results/v2_data_price_audit/{zero_price_period_offsets.csv,full_series_price_alignment.csv,paired_hour_shift_comparison.csv,time_price_audit_summary.json,fixed_action_portugal_price_replay.csv}` — geographic-price/paired-offset audit plus fixed-action cost replay.
- `results/v2_clean_run_log.txt`, `results/v2_clean_run_environment.txt` — locked fresh-environment test/smoke run and versions/timings.

### Modified files
- `Makefile` — `make all` now creates a fresh `.venv-clean`, installs the lock file, records environment/setup/test timing and versions, runs tests and the 18-cell smoke.
- `README.md` — V2 results, gates and correct commands/paths.
- `PROJECT_CHECKLIST.md`, `paper/submission_gates.md`, `گزارش_مرحله_اول.md`, `research/gate_closure_report.md` — current scientific status and open gates; daily-reset table explicitly marked as biased.
- `paper/manuscript_full_draft.md` — abstract, price audit, fixed-action replay, price-aware baselines, discussion, limitations, conclusion, reproduction Appendix A and author checklist updated.
- `paper/cover_letter_draft.md` — rewritten to avoid asserting publication, author approval, or released-code status and to disclose the updated result/open gates.

### Reproduction and test timing
- Clean reproduction: `make all` — Python 3.12.3, pip 26.2.2; fresh locked environment setup 44 s; 18 tests passed in 2.02 s; 18-cell smoke passed; tests+smoke target 3 s. Full log: `results/v2_clean_run_log.txt`.
- Price-aware baselines: `.venv-clean/bin/python src/v2_experiments.py baselines` (completed and output retained).
- Official source audit: `.venv-clean/bin/python src/v2_time_unit_audit.py`.
- Fixed-action Portugal-price replay: `.venv-clean/bin/python src/v2_fixed_action_portugal_reprice.py`.
- Full tie-break sensitivity command: `.venv-clean/bin/python src/v2_experiments.py tie-break --workers 8`. A 126-run full-year job was started, but after >8 minutes no run had completed; it was stopped before any summary was written. Therefore this requirement is **not complete**, no sensitivity spread is claimed, and `tie_break_variant_costs.csv`, spread, contrasts, and run manifest do not exist. Run later with a longer compute budget; if complete, outputs belong under `results/v2_tiebreak_price_baselines/`.

### Surprising / contradictory result
The price-blind stateful heuristic captured 35.4% of modeled oracle/no-battery savings, while the same-day-price-ranking comparator captures 71.3%. Its information-matched totals are €7.79 above A2B0C1 and €11.01 above A2B1C1; the earlier €3.62 comparison with A1B1C1 is not information-matched and must not be used as a headline contrast. This remains a conditional, hindsight/day-ahead-information comparator, not deployable superiority. The Porto-specific re-audit uses Portugal's second price column and finds eight same-period mismatches; the ten-item count is from the legacy Spain-column audit.

### Remaining gates
No additional site-year passed all documented gates (paired PV/load, public access/license, units and matching official market prices), so no multi-site results are claimed. Probabilistic forecast calibration/dependent-scenario MPC, two sourced aging-model reruns, extreme-condition analysis, full tie-break sensitivity, item-by-item reference verification, journal formatting and final author metadata remain open. See `research/v2_one_page_summary.md` and `research/reference_verification.md` for the open gate details.


## V4 Step 1 status correction — 2026-10-26

The V2 specialist follow-up above is a historical status snapshot and is superseded by the completed V3 evidence. The V3 tie-break experiment completed 140 jobs (7 selected cells × 20 variants); the 24 price-series/cell optimizations completed; the 26-reference bibliographic check completed; and the probabilistic forecast diagnostics completed but were not calibrated. The current project test suite passes 23 tests in the locked environment. The open scientific gates remain source-confirmed PV/load scale, OMIE period/timezone/DST provenance, calibrated forecasts and scenario-based stochastic MPC, at least three passing external site-years, sourced aging, extreme-condition analysis, complete tariff specification and author/journal approval. Do not treat the old V2 “tie-break incomplete” statement as current. See `research/v3_one_page_summary.md`, `paper/submission_gates.md`, and `research/REVIEW_PACKAGE_step1.md`.
