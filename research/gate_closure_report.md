# Historical gate-closure report — superseded by V3

> This report preserves V1/V2 experiment history. Its earlier 10-mismatch, open-forecast/reference/tie-break statuses are historical. The Porto-specific audit uses Portugal's second OMIE price column (62/70 direct zero matches, 8 mismatches); selected-cell tie-break and the 26-reference bibliographic check are complete; forecast diagnostics exist but are miscalibrated. See `v3_one_page_summary.md` and `paper/submission_gates.md`. The current locked-environment test suite passed 23 tests on 2026-10-26.

## Scope and reproducibility

The experiments were rerun from `src/final_gate_experiments.py` using the cleaned 2023 hourly file, versioned official OMIE daily files where available, SciPy/HiGHS linear optimization, and fixed experiment settings. Outputs are under `results/final_gates/`. The results below are generated values, not manuscript assumptions.

## Gate 1 — official zero-price reconciliation

The dataset contains 70 records with price equal to zero. The official OMIE daily Portugal price files were downloaded from the OMIE file-access endpoint. All 70 zero-record timestamps matched an OMIE daily file and hourly period. Sixty matched an official OMIE price of exactly zero. Ten matched a nonzero official OMIE price. Therefore the dataset's zero-price field is not fully consistent with the official OMIE files used in this audit.

The first 13 records, from 00:00 through 12:00 on 1 January 2023, match official OMIE zeros. The audit file contains the timestamp, source price, OMIE filename, period match, OMIE price, and zero/nonzero classification. Three daily OMIE files requested by the endpoint returned 404 (21 January, 23 February, and 28 May), but none of the 70 dataset-zero timestamps fell on those dates. The gate is therefore **partially closed**: the 70 records are officially checked, but ten discrepancies require source/timezone/field-definition clarification before headline economic claims.

Evidence: `results/final_gates/zero_price_omie_audit.csv`, `results/final_gates/gate_summary.json`, and `data/omie_official/`.

## Gate 2 — raw-scale versus raw/1000 sensitivity

The converted working scale reproduces the intended base model: PV and load are the cleaned `pv_kw` and `load_kw` values derived from raw values divided by 1,000. The raw-scale run multiplies both by 1,000 while keeping the same 2.4 kWh battery and 2.4 kW power limit. This is a diagnostic physical-scale sensitivity, not a plausible final building model.

| Scale | Method | Energy cost (EUR) | Total cost (EUR) | Grid import (kWh) | Throughput (kWh) |
|---|---|---:|---:|---:|---:|
| raw/1000 | deterministic LP | 1,432.55 | 1,448.87 | 16,196.10 | 1,631.94 |
| raw/1000 | rule-based | 1,425.63 | 1,434.73 | 15,734.36 | 910.76 |
| raw/1000 | no battery | 1,478.44 | 1,478.44 | 16,338.02 | 0.00 |
| raw | deterministic LP | 1,478,391.32 | 1,478,407.99 | 16,337,818.06 | 1,666.83 |
| raw | rule-based | 1,478,384.00 | 1,478,395.19 | 16,337,315.76 | 1,118.58 |
| raw | no battery | 1,478,441.30 | 1,478,441.30 | 16,338,018.00 | 0.00 |

The scale choice materially changes the economic magnitude and the battery's relative effect. The converted scale is strongly supported by the independent 7.5 kW PV evidence, but the source-label inconsistency remains a limitation. Gate status: **experiment closed; metadata ambiguity remains open**.

Evidence: `results/final_gates/scale_sensitivity.csv`.

## Gate 3 — true hourly receding horizon

A full 8,592-hour, 358-day experiment was run. At each hour, the controller formed a 24-hour forecast from the preceding seven observed days, solved a fresh LP, and executed only the first charge/discharge action. The SOC was updated from realized PV and load before the next solve. The terminal rule was SOC lower bound only; this is intentionally different from the flawed terminal-SOC-equals-initial-SOC daily implementation.

| Metric | Receding-horizon result |
|---|---:|
| Evaluation hours | 8,592 |
| Evaluation days | 358 |
| Energy cost (EUR) | 1,429.31 |
| Degradation proxy cost (EUR) | 17.54 |
| Total cost (EUR) | 1,446.85 |
| Grid import (kWh) | 16,222.41 |
| Curtailment (kWh) | 807.58 |
| Throughput (kWh) | 1,754.48 |
| Minimum/maximum SOC (kWh) | 0.24 / 2.16 |
| Mean / p95 solve time (s) | 0.00171 / 0.00210 |

The gate is **closed as an implementation experiment**, but the terminal rule and degradation proxy must be reported as assumptions. This run does not prove superiority over the rule-based policy because the comparisons require aligned paired statistics and the price discrepancies remain.

Evidence: `results/final_gates/receding_horizon_hourly.csv` and `results/final_gates/receding_horizon_summary.json`.

## Gate 4 — degradation sensitivity

The deterministic daily-reset LP and rule-based policy were evaluated at throughput coefficients of 0, 0.005, 0.01, 0.02, and 0.05 EUR/kWh. At zero degradation cost, the LP throughput was 3,117.10 kWh and its total cost was 1,428.39 EUR. At 0.01 EUR/kWh, LP throughput was 1,631.94 kWh and total cost was 1,448.87 EUR. At 0.05 EUR/kWh, LP throughput fell to 423.59 kWh while total cost rose to 1,480.71 EUR. The rule-based policy's total cost was 1,425.63 EUR at zero degradation cost, 1,434.73 EUR at 0.01 EUR/kWh, and 1,471.16 EUR at 0.05 EUR/kWh.

**Historical biased within-day diagnostic only:** these daily-reset rule-vs-LP totals benefit from daily SOC resets that inject free energy and are not a fair continuous-operation comparison. They must not be used as headline results. In this historical daily-reset protocol, the rule-based policy is lower at every tested coefficient: 1,425.63, 1,430.18, 1,434.73, 1,443.84, and 1,471.16 EUR versus LP totals of 1,428.39, 1,440.26, 1,448.87, 1,462.71, and 1,480.71 EUR. The ranking does not reverse. The sweep closes the sensitivity experiment, but it does not validate the 0.01 EUR/kWh proxy; a sourced aging model remains open. Gate status: **sensitivity closed; validated aging model remains open**.

Evidence: `results/final_gates/degradation_sensitivity.csv`.

## Gate 5 — paired statistics and seasonal analysis

Daily paired differences were computed for 358 evaluation days from the existing daily-reset trajectories. An IID bootstrap with 3,000 resamples was used for preliminary 95% intervals. The deterministic, stochastic, and robust methods had mean daily total-cost differences versus the rule of 0.0392, 0.0324, and 0.0568 EUR, respectively. The corresponding bootstrap intervals were [0.0319, 0.0468], [0.0255, 0.0396], and [0.0482, 0.0649] EUR/day. These are descriptive intervals and should not be treated as final dependence-aware inference; a block bootstrap or paired time-series method remains preferable.

Seasonal means show the largest rule-relative differences in summer and the smallest in spring. Mean differences for deterministic, stochastic, and robust methods were respectively 0.0766, 0.0665, and 0.0928 EUR/day in summer; 0.0139, 0.0038, and 0.0354 in spring; 0.0358, 0.0317, and 0.0565 in winter; and 0.0301, 0.0277, and 0.0423 in autumn. Gate status: **preliminary analysis closed; dependence-aware inference and extreme-condition analysis remain open**.

Evidence: `results/final_gates/paired_daily_bootstrap.csv` and `results/final_gates/seasonal_costs.csv`.

## Additional required baseline

A no-battery/grid-only baseline was added to the scale sensitivity. Under the converted scale it has energy and total cost of 1,478.44 EUR and grid import of 16,338.02 kWh. This is a diagnostic baseline and should be included in the final results after price treatment is resolved.

## Final scientific status

The project has now executed all five requested experiment families. The strongest remaining blockers are not missing code: they are interpretation and validation. The ten OMIE discrepancies must be explained or excluded from headline economics; the unit contract must be defended with the sensitivity; the stateful LP must be replaced or relabeled as diagnostically limited; the degradation proxy must remain explicitly provisional; and the statistical analysis should be upgraded to block-aware intervals before submission.


## Update — corrected three-axis ablation (25 October 2026)

The earlier daily-reset comparisons above remain historical, biased within-day diagnostics and are not the main simple-baseline comparison. The stateful rule (1461.06 EUR in the legacy stateful artifact) is the main simple comparator for the new 18-cell ablation. The final experiment and its paired 7/14-day block bootstrap, degradation sweep, OMIE-10 branch, seasonal outputs and headroom table are stored under `results/information_value_ablation_final/`; see `research/ablation_report.md` for the conditional results. The corrected formulation is the formal baseline; the legacy A1B1C1 number is preserved for audit, and its ±0.05 EUR gate is replaced by the preregistered dual checks (A3B1C3 ±0.05; A1B1C1 within ±0.60 of unchanged legacy plus supported degeneracy audit). Ten official-price mismatches, raw unit metadata, calibrated probabilistic forecasting, sourced aging, extreme conditions, multi-site validation and external reference/author checks remain open.




## v2 Addendum — price-aware baseline and repository gates (2026-10-25)

The daily-reset rule-vs-LP table at historical line 57 above is a **biased within-day diagnostic only**: SOC resets inject free energy, so it cannot be used as a fair continuous-operation ranking or headline comparator. The final manuscript's corrected 18-cell stateful results remain in the immutable `results/information_value_ablation_final/` directory.

A new price-aware baseline run on the same 8,592-hour/358-day stateful window is in `results/v2_tiebreak_price_baselines/`. The simple daily price-rank rule uses k=1 calibrated using only the first 60 days, then held fixed. Its total is €1,443.42, versus €1,461.06 for the price-blind stateful rule and €1,439.81/€1,432.41/€1,429.32 for A1B1C1/A2B1C1/A3B1C3. It reaches 71.3% of modeled oracle-vs-no-battery savings, but uses same-day realized price ranking and must be identified as an A2/A3-only information comparator. Its 7-/14-day paired block-bootstrap intervals are reported in the V2 summary. This finding is conditional on the current uncertain price series.

The Porto-specific OMIE audit uses Portugal's second price column and identifies 8 direct zero/nonzero mismatches among 70 dataset-zero rows (62 direct matches), instead of the 10 in the legacy audit that read Spain's first price column. The 8 differences all find a zero in the following official period; this does not prove a globally shifted series. The v2 audit preserves the legacy artifacts and documents unresolved timezone/period semantics. Clean environment/test output is `results/v2_clean_run_log.txt`; external candidates and open license/price gates are in `research/v2_external_dataset_audit.md`.
