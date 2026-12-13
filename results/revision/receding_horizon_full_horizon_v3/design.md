# Full-horizon receding-horizon experiment v3

This versioned extension preserves the historical anchor-interpolated result and the lexicographic v2 output. It uses hash-verified frozen STEP 2b arrays, does not refit models or download data, and makes no change to the manuscript or historical numerical artifacts.

## Design

- Forecasts are selected from target-aligned arrays on the single-origin diagonal: for origin `o`, horizon `h=1,…,24` uses target `o+h`, row `target−168`, and column `h−1`. All cells for a variable are asserted to share the same issuance origin and model version. No interpolation is used.
- Execution panel: indices 168–8735 (8,568 hours; 357 complete days), 2023-01-08 00:00:00 through 2023-12-30 23:00:00. Relative to the earlier 8,569-hour panel, the one trailing 00:00 boundary hour is omitted so the panel is 357 complete days for paired block resampling. Historical results remain unchanged.
- Each 24-hour plan is re-solved hourly; only its first action is executed, and realized SOC is carried forward. The unchanged v2 solver applies the primary modeled-cost objective, minimum first-action throughput within its declared numerical tolerance, then minimum first-step charge.
- Arms: no-battery; target-hour persistence; origin persistence; seven-day same-hour mean; hour-by-season empirical q50; boosted-quantile q50; adaptive-CQR q50; adaptive-CQR 20-scenario policy; and clairvoyant deterministic comparator. The empirical baseline uses source observations no later than target−24. The other observed-value baselines use only history available at the plan origin. Clairvoyant uses realized future values and is a finite-horizon comparator, not a bound.
- Planned PV, load, and price are clipped below at zero before optimization, consistent with the inherited controller. The adaptive-scenario policy uses the existing stratified marginal-quantile construction: quantile ranks are held across the 24 hours within each variable and independently permuted across variables. This does not validate a joint predictive distribution.
- Inherited modeled contract: 2.4 kWh capacity, 2.4 kW power, efficiency 0.95, SOC [0.24, 2.16] kWh, initial SOC 1.2 kWh, planned terminal SOC at least 0.24 kWh, and throughput coefficient 0.01 EUR/kWh; realized discharge is clipped to prevent export.
- Modeled cost is wholesale market-price proxy × grid import plus the throughput proxy, not a retail bill. No-battery SOC is a ledger placeholder. Comparisons with no-battery are not terminal-inventory-neutral.

## Realized modeled costs

| Policy | Total (€) | Throughput (kWh) | Grid import (kWh) | Curtailment (kWh) | End SOC (kWh) |
|---|---:|---:|---:|---:|---:|
| no_battery | 1477.03 | 0.00 | 16295.72 | 1012.15 | 1.200 |
| target_hour_persistence_det | 1446.45 | 1842.41 | 16177.82 | 800.78 | 0.240 |
| origin_persistence_det | 1477.02 | 0.14 | 16295.58 | 1012.15 | 1.055 |
| seven_day_mean_det | 1441.49 | 1750.07 | 16152.43 | 780.13 | 0.240 |
| hour_season_empirical_q50_det | 1443.98 | 1739.51 | 16155.40 | 783.64 | 0.240 |
| boosted_q50_det | 1448.75 | 1314.53 | 16161.73 | 811.76 | 0.240 |
| adaptive_q50_det | 1448.93 | 1297.62 | 16158.26 | 809.15 | 0.240 |
| adaptive_scenario | 1448.45 | 1082.27 | 16103.67 | 765.60 | 0.240 |
| clairvoyant_det | 1428.05 | 1847.80 | 16089.88 | 712.57 | 0.240 |

### Paired prespecified contrasts

Negative differences favor policy A. Intervals use paired non-circular moving blocks of complete daily cost differences. Max-|t| intervals adjust across the 11 listed contrasts within each block length; the two block lengths are dependence sensitivities, not independent confirmations. No adjustment is made across the two block-length analyses.

| Policy A − policy B | Block days | Difference (€) | Pointwise 95% interval (€) | Simultaneous 95% interval (€) |
|---|---:|---:|---:|---:|
| adaptive_scenario − adaptive_q50_det | 7 | -0.48 | [-3.57, 2.28] | [-4.57, 3.60] |
| adaptive_q50_det − boosted_q50_det | 7 | 0.18 | [-1.17, 1.70] | [-1.83, 2.19] |
| adaptive_q50_det − hour_season_empirical_q50_det | 7 | 4.95 | [2.56, 7.90] | [1.24, 8.66] |
| adaptive_scenario − target_hour_persistence_det | 7 | 2.00 | [-0.96, 5.29] | [-2.43, 6.43] |
| adaptive_scenario − origin_persistence_det | 7 | -28.58 | [-34.14, -23.18] | [-36.27, -20.88] |
| adaptive_scenario − seven_day_mean_det | 7 | 6.96 | [4.14, 10.01] | [2.90, 11.01] |
| adaptive_scenario − hour_season_empirical_q50_det | 7 | 4.47 | [1.36, 7.45] | [0.19, 8.74] |
| boosted_q50_det − target_hour_persistence_det | 7 | 2.30 | [-0.48, 5.68] | [-2.02, 6.62] |
| origin_persistence_det − target_hour_persistence_det | 7 | 30.57 | [26.14, 35.15] | [24.33, 36.82] |
| seven_day_mean_det − target_hour_persistence_det | 7 | -4.96 | [-6.68, -3.03] | [-7.49, -2.42] |
| clairvoyant_det − adaptive_scenario | 7 | -20.39 | [-23.95, -17.16] | [-25.14, -15.64] |
| adaptive_scenario − adaptive_q50_det | 14 | -0.48 | [-3.77, 1.89] | [-4.47, 3.50] |
| adaptive_q50_det − boosted_q50_det | 14 | 0.18 | [-0.93, 1.72] | [-1.70, 2.06] |
| adaptive_q50_det − hour_season_empirical_q50_det | 14 | 4.95 | [2.77, 7.86] | [1.31, 8.59] |
| adaptive_scenario − target_hour_persistence_det | 14 | 2.00 | [-1.27, 5.46] | [-2.79, 6.79] |
| adaptive_scenario − origin_persistence_det | 14 | -28.58 | [-36.05, -22.30] | [-38.54, -18.61] |
| adaptive_scenario − seven_day_mean_det | 14 | 6.96 | [4.03, 9.93] | [2.69, 11.22] |
| adaptive_scenario − hour_season_empirical_q50_det | 14 | 4.47 | [1.23, 7.50] | [0.05, 8.89] |
| boosted_q50_det − target_hour_persistence_det | 14 | 2.30 | [-0.61, 6.14] | [-2.61, 7.22] |
| origin_persistence_det − target_hour_persistence_det | 14 | 30.57 | [25.87, 36.57] | [22.99, 38.16] |
| seven_day_mean_det − target_hour_persistence_det | 14 | -4.96 | [-6.72, -3.04] | [-7.58, -2.34] |
| clairvoyant_det − adaptive_scenario | 14 | -20.39 | [-24.23, -16.85] | [-25.73, -15.06] |

## Validation and interpretation

- 8,568 realized hourly rows passed finite-value, timestamp-continuity, energy-balance, SOC-transition, SOC/power, no-export, non-simultaneous-action, and hourly/aggregate cost checks (tolerance 1e−7 in the corresponding units).
- Solver diagnostic: 68,544 plans; maximum primary-objective gap 1.34e-09 EUR per plan; maximum scenario first-action non-anticipativity gap 4.44e-16 kW.
- These are conditional realized modeled-proxy comparisons for one site-year and frozen forecast paths. They do not estimate a retail bill, validate actual battery specifications or degradation costs, establish a globally optimal closed-loop controller, or support transfer to another year/site. Intervals do not include forecast training, model-selection, or forecast-generation uncertainty.
- Forecast model versions encountered by variable: pv=[-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49]; load=[-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49]; price=[-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49].

## Provenance

Input SHA-256 values are recorded in `manifest.json`. Output hashes:
- `receding_horizon_hourly.csv`: `08c78e87f69704b7eecdda7df8a28705849728a54c7cc04289e8d2d5b269bca5` (3754865 bytes)
- `receding_horizon_summary.csv`: `e7d77df8adee7b6569bf4982600e4b4ffaee66c04c05b3fe0ce5890416ef23a9` (2570 bytes)
- `receding_horizon_bootstrap.csv`: `6e5d30bebcb2081f1a01aa4b55fd02ad9cefa9d1ebf8a6a9f53fce25f281e860` (8066 bytes)

