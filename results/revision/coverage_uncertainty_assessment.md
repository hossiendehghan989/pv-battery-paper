# Coverage and score uncertainty: what the frozen artifacts support

## Existing STEP 2b intervals

`results/step2b/bootstrap_comparisons.csv` contains 32,256 pointwise 95% percentile intervals. It covers all 24 horizons and three variables. For each point baseline (persistence and seven-day mean), the four other model entries are compared with it; self-comparisons are omitted. The 28 metrics are CRPS, q50 MAE, mean pinball, 19 quantile-specific pinball losses, 50/80/90% coverage differences, and 50/80/90% width differences. Each interval uses 1,000 paired non-circular moving-block resamples of 358 complete evaluation days, with 7- or 14-day blocks. “Paired” means model and baseline are evaluated on the same resampled days.

These are model-minus-point-baseline intervals, not intervals for coverage minus its nominal level and not direct adaptive-CQR-versus-boosted-quantile CRPS intervals. For adaptive CQR versus the two point baselines, the existing pointwise CRPS interval counts are:

| Baseline | Block days | Entirely below zero | Includes zero | Entirely above zero |
|---|---:|---:|---:|---:|
| persistence | 7 | 65/72 | 7/72 | 0/72 |
| persistence | 14 | 49/72 | 23/72 | 0/72 |
| seven day mean | 7 | 48/72 | 24/72 | 0/72 |
| seven day mean | 14 | 48/72 | 24/72 | 0/72 |

These counts summarize 72 separate variable-by-horizon intervals per row; they are not multiplicity-adjusted evidence or a joint test. Coverage differences against zero-width point forecasts describe relative empirical coverage only and do not assess nominal calibration.

## Added coverage-deviation intervals from frozen predictions

The added calculation uses the committed STEP 2c adaptive-CQR quantile archive (SHA-256 `c3e930e01f15730b86ac4c9e72f1c5e908a6e693434fe17b8ba2731d5d524af7`) and unchanged cleaned input (SHA-256 `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`). The archive has 8,592 target-level forecasts per variable for h=1, 6, 12, and 24 only. Target/origin alignment and actual values were checked against the cleaned input, quantile monotonicity was checked, and selected-horizon empirical coverage was matched to the committed calibration artifact. This verifies the frozen archive against the working-scale columns, not the underlying PV/load source-unit or measurement semantics, which remain unresolved. No forecast was refit or post-processed.

For each variable, selected horizon, and nominal central level (50%, 80%, 90%), inclusive hourly coverage indicators were averaged within each of the 358 complete target days. The project's existing non-circular moving-block-count routine was then applied to those daily rates (1,000 replicates; block lengths 7 and 14 days; seed 20261026 + block length). The reported intervals are pointwise 95% percentile ranges for coverage deviation from nominal, in percentage points. Full 50/80/90% results are in `results/revision/coverage_deviation_block_bootstrap.csv` (72 rows).

### 90% coverage deviation at selected horizons

| Variable | h | Observed deviation (pp) | 7-day pointwise 95% interval (pp) | 14-day pointwise 95% interval (pp) |
|---|---:|---:|---:|---:|
| load | 1 | -0.02 | [-1.56, +1.26] | [-1.19, +1.14] |
| load | 6 | -0.29 | [-2.00, +1.10] | [-1.48, +0.97] |
| load | 12 | -0.67 | [-2.63, +0.85] | [-1.99, +0.76] |
| load | 24 | -1.32 | [-3.56, +0.57] | [-3.05, +0.25] |
| price | 1 | -0.08 | [-1.56, +1.27] | [-1.24, +1.00] |
| price | 6 | -0.35 | [-1.85, +1.04] | [-1.43, +0.75] |
| price | 12 | -0.66 | [-2.44, +0.99] | [-1.91, +0.53] |
| price | 24 | -1.23 | [-3.30, +0.72] | [-2.73, +0.27] |
| pv | 1 | +0.63 | [-0.20, +1.49] | [-0.15, +1.48] |
| pv | 6 | +0.62 | [-0.28, +1.50] | [-0.21, +1.46] |
| pv | 12 | +0.63 | [-0.39, +1.66] | [-0.37, +1.62] |
| pv | 24 | +0.63 | [-0.42, +1.56] | [-0.24, +1.63] |

## Scope and remaining gate

These intervals describe within-panel temporal-block resampling variability conditional on the frozen 2023 forecasts and the realized adaptive-CQR path. They do not include training, model-selection, or forecast-generation uncertainty; do not support inference to another year or site; and are not simultaneous intervals. Horizons share targets, coverage levels are nested, and variables are correlated, so the pointwise intervals are dependent and no multiplicity adjustment was applied. Seven- versus fourteen-day blocks are a dependence-sensitivity check, not proof that one block length is correct; seasonal nonstationarity may also affect interpretation.

The full all-24-horizon coverage-deviation intervals cannot be reconstructed from the committed artifacts: STEP 2b retained aggregate summaries and bootstrap intervals but omitted its per-target forecast/score arrays; STEP 2c retained per-target quantiles only for h=1, 6, 12, and 24. Direct adaptive-CQR-versus-boosted-quantile CRPS intervals are likewise absent. Historical V3 forecasts are a different protocol and were not substituted. The coverage/score uncertainty gate therefore remains open until all-horizon frozen per-target forecasts (or an explicitly authorized rerun) are available.

Reproduce with `python3 src/revision_coverage_uncertainty.py`. The script reads committed artifacts and writes only the CSV named above and this report.
