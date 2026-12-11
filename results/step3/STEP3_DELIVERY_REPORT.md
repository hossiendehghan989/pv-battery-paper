# V4 STEP 2c + STEP 3 delivery report

## STEP 2c — verified no-modeling addendum

The frozen STEP 2b specification was rerun only to restore the three runtime arrays, using the exact existing code, locked environment, input series, seed, and parameters. The original published STEP 2b aggregate tables were not replaced. All three forecast artifacts match their original SHA-256 and completion-manifest values exactly:

| Variable | SHA-256 | Match |
|---|---|---|
| PV | `55b6cdb3016a0482d081051646c60a7f7a47bbff732d352f4c3669ce6b381364` | yes |
| Load | `cb527359cb90ffdf7e61ce759d30b976c5d5f8d45cf83fd7effa96299dcf3bda` | yes |
| Price | `d3d3a50ec967cab6661e4e68f8ce28185db0e5f9d462b1345b458c4441458707` | yes |

Recomputed selected-horizon inclusive coverage and CRPS differ from STEP 2b by 0; the maximum absolute pinball-mean difference is approximately `5.6e-17` (floating-point rounding). The compressed, wide quantile export contains 103,104 rows: 8,592 common timestamps for each of four horizons (1, 6, 12, 24) and three variables, with all 19 quantiles. No NPZ arrays are included in the ZIP.

PV is partitioned by target outcome into 4,645 PV-positive and 3,947 exact-zero hours (per horizon). Coverage is reported across all 24 horizons × 3 nominal levels × 2 strata. At an exact zero, equality at a zero lower bound counts as covered under the inclusive rule; the maximum number of exact-zero targets with a zero lower endpoint in any reported interval/horizon is recorded in the CSV. PV-positive is a daylight proxy only, not astronomical daylight or a formal conditional-calibration group. None of the 24 horizons has all three PV-positive coverages within ±3 percentage points. The verdict label is therefore “passes the inclusive-coverage criterion; not conditionally calibrated” for each PV horizon, while the pooled pass remains separately identified.

The REPORT addendum includes all 72 primary adaptive-CQR PIT KS distances (all variables × 24 horizons), descriptive only and without an IID p-value.

## STEP 3 — external site-year gates

The preflight assessed seven documented candidates against seven mandatory gates: raw access, reuse license, paired PV/load, at least 8,000 valid hourly rows, unit/signal semantics, timestamp/aggregation contract, and reproducible official day-ahead price for the same market. Result: **0 eligible external site-years** against the project target of at least three. Thus the multi-site gate remains open. No external data were substituted or fabricated, and no external forecasting, controller, optimization, economic comparison, or pooled inference was run. Candidate raw measurements are excluded from both Git and deliverable ZIPs.

## Verification and package policy

- Full repository suite: **474 passed; 0 failures, 0 errors, 0 skipped**. The evidence is `full_tests.xml` plus `test_summary.json`; 60 pandas API warnings are non-failing.
- Quantile export: 103,104 rows; PV stratum table: 144 rows; PIT KS table: 72 rows.
- ZIP omits all NPZ forecast arrays, raw external candidate data, restart/runtime checkpoints, and the bulky deterministic replay aggregate and superseded intermediate ablation directories. The strict package limit is 25,000,000 bytes; the final archive contains 271 project files.
- The final archive size and SHA-256 are provided with the downloadable ZIP in the delivery response.
