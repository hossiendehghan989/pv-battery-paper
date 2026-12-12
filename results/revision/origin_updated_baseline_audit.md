# Origin-updated baseline comparison

This no-refit analysis compares the three original target-hour references with two forecasts that explicitly update through the forecast origin. The evaluation retains the common 8,592 target hours at every horizon h=1,…,24.

## Forecast definitions

- **Target-hour persistence:** the previous-day observation, y[t−24].
- **Target-hour seven-day mean:** the mean of y[t−24], …, y[t−168].
- **Hour-by-season empirical:** the frozen STEP 2b empirical quantiles, using up to 90 days of same-hour, same-season values and the declared same-hour fallback.
- **Origin persistence:** the latest observation available at issuance, y[o]=y[t−h]. It equals target-hour persistence at h=24, and differs for shorter horizons.
- **Origin 90-day empirical:** empirical q=.05,…,.95 quantiles of all hourly observations in [max(0,o−2159), o], inclusive. This is an unconditional rolling empirical reference, not an hour- or season-conditioned model; its window expands during startup.
- **Boosted quantile** and **adaptive CQR:** the committed frozen per-target STEP 2b arrays; no model was retrained.

The first three target-hour references are causal for every h≤24 because their data end no later than t−24≤o. Their forecasts are horizon-invariant on a common target because they use the same target-hour history. The two new references instead use information through the issuance origin. All point forecasts are scored as Dirac distributions (CRPS=MAE, zero width); interval coverage for them is only an exact-hit diagnostic, not a calibration claim.

## Provenance and checks

- Cleaned input SHA-256: `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`.
- Frozen full-horizon forecast hashes: PV `55b6cdb3016a0482d081051646c60a7f7a47bbff732d352f4c3669ce6b381364`, load `cb527359cb90ffdf7e61ce759d30b976c5d5f8d45cf83fd7effa96299dcf3bda`, price `d3d3a50ec967cab6661e4e68f8ce28185db0e5f9d462b1345b458c4441458707`; all match `full_horizon_forecast_manifest.json`.
- Every row has n=8592; horizons 1–24 use targets 168–8759. Origin range is 144–8758; the rolling empirical window contains 145–2160 observed hours and always ends at the origin.
- Recalculation check: 300 published metrics for the five original families at h=1,6,12,24 agree within 2×10⁻⁶; maximum absolute difference 6.5e-07.
- At h=24, origin persistence is exactly the previous-day same-hour value; the implementation asserts equality. The three target-hour reference CRPS values are constant across h on the common target panel.

## Interpretation boundary

CRPS differences from origin persistence are also reported with paired non-circular moving-block intervals: 5,000 resamples of 358 complete target days at 7- and 14-day block lengths. The same resampled days are used for all endpoints. Pointwise 95% percentile intervals are accompanied by a 95% max-|t| simultaneous family across all 432 variable × contrast × horizon endpoints, separately for each block length. These are conditional on the realized 2023 panel and frozen forecasts; they exclude training/model-selection uncertainty, do not establish transfer to another site or year, and remain sensitive to the chosen block length and seasonal nonstationarity.

The complete 504-row table, including CRPS, q50 MAE, mean pinball, inclusive 90% coverage, interval width, and skill against both persistence references, is `forecast_family_comparison_origin_updated.csv`.

Selected h=1 CRPS differences (model − origin persistence; negative favors the named model):

| Variable | Model | Block days | Point difference | Simultaneous 95% CI |
|---|---|---:|---:|---:|
| load | adaptive_cqr | 7 | 0.162257 | [0.047187, 0.277328] |
| load | adaptive_cqr | 14 | 0.162257 | [0.025810, 0.298705] |
| load | boosted_quantile | 7 | 0.173195 | [0.049260, 0.297129] |
| load | boosted_quantile | 14 | 0.173195 | [0.024926, 0.321463] |
| price | adaptive_cqr | 7 | 0.005700 | [0.002631, 0.008769] |
| price | adaptive_cqr | 14 | 0.005700 | [0.002058, 0.009342] |
| price | boosted_quantile | 7 | 0.006535 | [0.002797, 0.010274] |
| price | boosted_quantile | 14 | 0.006535 | [0.002049, 0.011021] |
| pv | adaptive_cqr | 7 | -0.121075 | [-0.159773, -0.082377] |
| pv | adaptive_cqr | 14 | -0.121075 | [-0.170368, -0.071782] |
| pv | boosted_quantile | 7 | -0.121661 | [-0.160114, -0.083209] |
| pv | boosted_quantile | 14 | -0.121661 | [-0.170595, -0.072727] |

`origin_updated_baseline_crps_bootstrap.csv` contains all six non-origin families, three variables, 24 horizons, and both block lengths. Max-|t| correction spans the full 432-endpoint family for each block length; it does not adjust across every analysis in the paper.
