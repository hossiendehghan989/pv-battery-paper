# V5 preregistration

**Status:** frozen before new v5 forecast, calibration, scenario-generation, or decision experiments.  
**Scope:** a confirmatory analysis activates only for site-years that pass every criterion in the supplied seven-gate protocol. Porto 2023 may be used for pipeline development and exploratory diagnostics; it is not external evidence.

## Questions and hypotheses

**H1 — daylight PV reliability.** On each eligible site-year’s untouched final temporal block, the zero-aware stratified conformal interval will have lower absolute 90% coverage error on daylight/positive-irradiance targets than the unstratified conformal baseline, without a higher mean 90% interval score. The primary test is the site-level daily paired difference; the pooled estimate is a random-effects meta-analysis only if three or more sites are eligible.

**H2 — forecast quality.** For PV and load, the selected probabilistic methods will be compared by daily CRPS and interval score across horizons 1, 6, 12 and 24 h. The primary model-comparison null is zero mean loss differential. A two-sided Diebold–Mariano statistic uses a Newey–West HAC variance with lag `h-1`; a moving-block bootstrap is reported as a sensitivity analysis. Holm correction applies within each outcome × horizon family.

**H3 — decision value.** In the same held-out period and under common physical/tariff assumptions, stochastic MPC will be compared with deterministic MPC, robust MPC and a rule-based controller. The primary outcomes are realized scenario cost and regret relative to the perfect-foresight finite-horizon comparator. Uncertainty is a 95% moving-block bootstrap confidence interval of paired daily differences, with block length 7 days; 14-day blocks are a sensitivity analysis.

**H4 — quality–value association.** Across method × site × declared scenario cells, the relationship of daily/period-level forecast CRPS with realized regret will be summarized using Spearman correlation and a regression with site fixed effects. It is descriptive, not causal. Confidence intervals use site-respecting moving blocks. This hypothesis may support a negative or null relation.

## Data eligibility and exclusion

A site-year is included only after an evidence file records: public raw-file URL/version/hash; explicit reuse licence; contemporaneous gross PV and gross load for the same site; at least 8,000 valid hourly observations after documented aggregation; explicit physical units/sign/conversions; timezone/DST/timestamp-label and aggregation semantics; and a public official day-ahead price for the identical market/bidding zone/year. No missing values are imputed in the confirmatory test. Excluded site-years remain in the gate matrix with a reason.

## Chronology, splits and information set

Data are sorted by a documented timestamp contract. The last 20% of valid chronological days is the untouched final test block. The preceding 20% is validation; all earlier observations are training/calibration. Forecast origins observe only target-variable history through the origin. Calendar and solar-geometry features are known at the origin. Meteorological variables must either be lagged measurements or an archived forecast with issue time no later than the origin. All hyperparameters and model choice are finalized using training/validation only.

## Prespecified model and controller set

Forecasts: seasonal smart persistence for PV; persistence/seasonal baseline for load and price; LightGBM quantile regression; quantile random forest; and a small quantile neural model only if its environment is reproducibly available. Conformal variants: split CQR and the zero-aware, regime-stratified adaptive CQR. Regimes are defined ex ante from hour/solar elevation and a training-derived clear-sky-index category, never from realized target values.

Controllers: no battery, rule-based self-consumption, deterministic median-forecast MPC, scenario stochastic MPC with a common first action, budgeted robust MPC, and a finite-horizon perfect-foresight comparator. Scenario paths come from jointly resampled historical residual blocks conditioned on horizon and are reduced deterministically to 20 paths. Battery scenarios use 2.4, 5, 10 and 13.5 kWh; C-rates 0.25, 0.5 and 1.0; charge/discharge efficiency pairs 0.90/0.90 and 0.95/0.95; terminal SOC equal-to-initial and lower-bound cases; zero-export and two explicitly declared export-remuneration cases. Any retail price is a scenario unless an official site contract is evidenced.

## Constraints, accounting and audit tolerances

The dispatch model uses explicit binary charge/discharge mode variables or an exactly equivalent enforceable complementarity constraint. Negative and zero prices remain in the series and are reported. All controllers use identical capacity, SOC limits, power limit, efficiency, initial state, horizon, objective components and realized-state carry-over. The tolerance for energy-balance and SOC-transition residuals is `1e-7 kWh`; any violation is reported and the affected result is not used for a superiority claim.

## Multiplicity, seeds and reporting

Primary random seed: `20261026`; bootstrap seed: `20261027`; scenario seed: `20261028`. The model-comparison family is corrected with Holm across methods per variable × horizon. Controller contrasts are corrected with Holm per tariff × capacity × site group. All effect estimates, confidence intervals, sample sizes, runtimes, violations, curtailment, throughput/cycles and failed solves are reported. No result is deleted for lack of significance. Deviations require a dated amendment with a new hash and must be labelled post-registration.
