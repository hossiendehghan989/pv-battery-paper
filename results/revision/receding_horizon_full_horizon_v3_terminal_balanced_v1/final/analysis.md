# Terminal-balanced planning-boundary sensitivity for frozen v3

## Finding

This is a versioned diagnostic of the 24-hour planning boundary, not a real-world inventory valuation or bill-saving estimate. Every optimized 24-hour LP fixes planned terminal SOC to the current origin SOC, separately in every scenario. The v3 objective, tie-break, forecasts, constraints, first-action execution, and hourly re-solving remain unchanged. Realized SOC is still carried forward; the equality does not require whole-panel or year-end SOC to equal its initial value.

## Modeled proxy and realized SOC

`Modeled-cost change` is terminal-balanced minus frozen v3 for the same policy. Negative values mean a lower modeled proxy under this boundary condition; they are not savings. No-battery SOC remains a nonphysical ledger placeholder.

| Policy | v3 proxy (€) | Balanced proxy (€) | Change (€) | v3 end SOC (kWh) | Balanced end SOC (kWh) | Balanced year-end change from 1.2 kWh (kWh) |
|---|---:|---:|---:|---:|---:|---:|
| no_battery | 1477.033705 | 1477.033705 | -0.000000 | 1.200000 | 1.200000 | +0.000000 |
| target_hour_persistence_det | 1446.450071 | 1446.563967 | +0.113896 | 0.240000 | 0.240000 | -0.960000 |
| origin_persistence_det | 1477.022937 | 1477.033701 | +0.010764 | 1.054695 | 1.199947 | -0.000053 |
| seven_day_mean_det | 1441.491041 | 1441.491041 | -0.000000 | 0.240000 | 0.240000 | -0.960000 |
| hour_season_empirical_q50_det | 1443.978897 | 1443.978897 | +0.000000 | 0.240000 | 0.240000 | -0.960000 |
| boosted_q50_det | 1448.751960 | 1448.898734 | +0.146774 | 0.240000 | 0.240000 | -0.960000 |
| adaptive_q50_det | 1448.930084 | 1448.960616 | +0.030532 | 0.240000 | 0.240000 | -0.960000 |
| adaptive_scenario | 1448.446768 | 1450.447834 | +2.001066 | 0.240000 | 0.240000 | -0.960000 |
| clairvoyant_det | 1428.053794 | 1428.044707 | -0.009087 | 0.240000 | 0.240000 | -0.960000 |

## Paired temporal-block uncertainty

The CSV gives paired 7- and 14-day non-circular moving-block intervals for the nine same-policy cost changes and 11 changes in v3 policy contrasts (difference-in-differences), using 5,000 replicates. Max-|t| intervals are simultaneous within each estimand family and block length; they are not adjusted across families or the two block lengths. These quantify temporal-block variability conditional on this one site-year and these frozen forecast paths, not inference to other years/sites, nor model-training/selection uncertainty.

| Policy cost change | Block days | Point (€) | Pointwise 95% (€) | Max-|t| simultaneous 95% (€) |
|---|---:|---:|---:|---:|
| no_battery | 7 | +0.00 | [+0.00, +0.00] | [+0.00, +0.00] |
| target_hour_persistence_det | 7 | +0.11 | [-0.21, +0.54] | [-0.40, +0.63] |
| origin_persistence_det | 7 | +0.01 | [+0.00, +0.02] | [-0.00, +0.02] |
| seven_day_mean_det | 7 | +0.00 | [-0.00, +0.00] | [-0.00, +0.00] |
| hour_season_empirical_q50_det | 7 | +0.00 | [-0.00, +0.00] | [-0.00, +0.00] |
| boosted_q50_det | 7 | +0.15 | [-0.63, +1.03] | [-1.02, +1.32] |
| adaptive_q50_det | 7 | +0.03 | [-0.63, +0.69] | [-0.93, +0.99] |
| adaptive_scenario | 7 | +2.00 | [+0.70, +3.57] | [-0.07, +4.07] |
| clairvoyant_det | 7 | -0.01 | [-0.40, +0.37] | [-0.47, +0.45] |
| no_battery | 14 | +0.00 | [+0.00, +0.00] | [+0.00, +0.00] |
| target_hour_persistence_det | 14 | +0.11 | [-0.20, +0.45] | [-0.35, +0.58] |
| origin_persistence_det | 14 | +0.01 | [+0.00, +0.02] | [-0.01, +0.03] |
| seven_day_mean_det | 14 | +0.00 | [-0.00, +0.00] | [-0.00, +0.00] |
| hour_season_empirical_q50_det | 14 | +0.00 | [-0.00, +0.00] | [-0.00, +0.00] |
| boosted_q50_det | 14 | +0.15 | [-0.45, +0.83] | [-0.84, +1.14] |
| adaptive_q50_det | 14 | +0.03 | [-0.47, +0.54] | [-0.75, +0.81] |
| adaptive_scenario | 14 | +2.00 | [+0.85, +3.63] | [-0.20, +4.20] |
| clairvoyant_det | 14 | -0.01 | [-0.23, +0.22] | [-0.37, +0.35] |

## Validation and limits

- 8,568 hourly rows, 9 policies, and 68,544 LP plans were validated. Planned terminal SOC was checked in 231,336 plan-scenarios; the maximum absolute equality residual was 0 kWh (tolerance 1e-07 kWh).
- Solver diagnostics: maximum primary-objective gap 1.38e-09 EUR per plan; maximum first-action nonanticipativity gap 2.79e-16 kW.
- This condition asks how the same rolling controller behaves when each *plan* may not consume net modeled inventory over its 24-hour horizon. It does not establish that the current LP is the correct economic boundary rule, that the receding-horizon realized path is terminal-neutral, or that initial stored energy has zero value.
- The no-battery policy is not inventory-matched physically. PV/load unit and interval semantics, battery installation/aging validation, retail tariff/settlement, and any real bill remain unresolved. Do not call these modeled-cost differences savings.
- Reproduce with `python3 src/revision_receding_horizon_full_horizon_v3_terminal_balanced.py --preflight-only`, then `--smoke`, then `--run-full`; resume only an interrupted run using `--resume`.
