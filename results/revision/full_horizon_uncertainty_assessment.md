# Full-horizon uncertainty for frozen STEP 2b forecasts

## Reproduction and validation

The per-target arrays were regenerated from the committed cleaned 2023 input with the unchanged STEP 2b runner, core code, configuration, and exact recorded runner signature. Explicit `float_precision=round_trip` parsing restores the model-input hash recorded by the original run. In the current environment the pandas default parser changes some price floats at machine precision; this parser correction does not modify the source CSV or the historical STEP 2b code, results, or logs. All three forecast NPZ SHA-256 values match the committed completion records exactly.

Cleaned input SHA-256: `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`. Selected STEP 2c archive SHA-256: `c3e930e01f15730b86ac4c9e72f1c5e908a6e693434fe17b8ba2731d5d524af7`. The h=1, 6, 12, and 24 adaptive quantiles, actuals, and target/origin alignment match the committed selected-horizon export. For every variable and all 24 horizons, adaptive-CQR coverage and both models' CRPS point estimates match the committed STEP 2b aggregate tables.

| Variable | Forecast NPZ SHA-256 | Bytes |
|---|---|---:|
| pv | `55b6cdb3016a0482d081051646c60a7f7a47bbff732d352f4c3669ce6b381364` | 4971441 |
| load | `cb527359cb90ffdf7e61ce759d30b976c5d5f8d45cf83fd7effa96299dcf3bda` | 12182410 |
| price | `d3d3a50ec967cab6661e4e68f8ce28185db0e5f9d462b1345b458c4441458707` | 17048688 |

The exact environment versions and parser-difference counts are in `results/revision/full_horizon_forecast_manifest.json`. No package installation or external data download was used.

## Coverage deviation from nominal

The coverage family contains 216 endpoints (three variables × 24 horizons × three nominal levels). Inclusive hourly coverage indicators were averaged within each of 358 complete target days. For each block length, 5,000 non-circular moving-block resamples were generated once and shared across all coverage endpoints and CRPS contrasts. The CSV contains pointwise 95% percentile intervals and 95% max-t simultaneous intervals across the complete 216-endpoint coverage family.

The ±3 percentage-point rule is a descriptive tolerance on point estimates, not a hypothesis test. The table reports how many point estimates meet it and how many simultaneous intervals lie wholly within it, wholly outside it, or overlap a tolerance boundary. These counts are summaries of dependent endpoints, not independent passes.

| block_days | nominal | point_estimates_within_3pp | simultaneous_intervals_entirely_within_3pp | simultaneous_intervals_entirely_outside_3pp | simultaneous_intervals_overlapping_tolerance_boundary | simultaneous_intervals_excluding_zero | endpoints |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7 | 50% | 72 | 0 | 0 | 72 | 0 | 72 |
| 7 | 80% | 72 | 24 | 0 | 48 | 0 | 72 |
| 7 | 90% | 72 | 41 | 0 | 31 | 0 | 72 |
| 14 | 50% | 72 | 0 | 0 | 72 | 0 | 72 |
| 14 | 80% | 72 | 50 | 0 | 22 | 0 | 72 |
| 14 | 90% | 72 | 52 | 0 | 20 | 0 | 72 |

## Paired adaptive-CQR versus boosted-quantile CRPS

The contrast is CRPS(adaptive CQR) − CRPS(boosted quantile) at each target, using the project's bounded piecewise-linear inverse-CDF CRPS. Paired hourly differences were averaged by target day and resampled using the same daily indices as all other endpoints. Negative differences favor adaptive CQR; positive differences favor boosted quantile. The CSV reports pointwise percentile and 95% max-t simultaneous intervals across the 72 variable × horizon CRPS endpoints.

| block_days | interval | entirely_below_zero | includes_zero | entirely_above_zero | endpoints |
| --- | --- | --- | --- | --- | --- |
| 7 | pointwise | 33 | 23 | 16 | 72 |
| 7 | max_t_simultaneous | 6 | 54 | 12 | 72 |
| 14 | pointwise | 31 | 27 | 14 | 72 |
| 14 | max_t_simultaneous | 0 | 72 | 0 | 72 |

## Scope and limitations

These are within-2023 temporal-block intervals conditional on the hash-verified frozen forecasts and realized adaptive-CQR path. They do not include training, model-selection, or forecast-generation uncertainty, and do not support inference to another year or site. Complete-day resampling preserves within-day dependence; 7- and 14-day blocks are a dependence-sensitivity check, not proof of the correct block length. Seasonal nonstationarity and dependence across horizons, variables, and nested coverage levels remain relevant. Max-t adjustment is applied separately to the prespecified 216-endpoint coverage family and 72-endpoint CRPS family; it does not remove those limitations. PV/load remain on the repository's working scale pending source-unit and interval-meaning confirmation.

Reproduce forecasts with `python3 src/revision_full_horizon_uncertainty.py --reproduce --output <fresh-output-dir> --runtime <fresh-runtime-dir> --reproduce-only`, using separate scratch paths outside and disjoint from the repository. This mode captures arrays in `results/revision/full_horizon_forecasts/` and writes `results/revision/full_horizon_forecast_manifest.json`. Then run `python3 src/revision_full_horizon_uncertainty.py` to reproduce both interval CSVs, this report, and the analysis manifest. The wrapper refuses scratch paths that could overlap repository artifacts; it does not overwrite historical STEP 2b/2c outputs.

Outputs: `results/revision/full_horizon_coverage_block_bootstrap.csv`, `results/revision/adaptive_vs_boosted_crps_block_bootstrap.csv`, and `results/revision/full_horizon_uncertainty_manifest.json`.
