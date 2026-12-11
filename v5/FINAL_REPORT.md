# Final report — PV–battery research upgrade v5

## Executive conclusion

This work **does not produce a submit-ready Applied Energy manuscript**. It instead converts a promising but evidence-limited package into an auditable research foundation, and it applies the master prompt’s stop rule rather than fabricating a multi-site study. The independent Reviewer 2 verdict is “recommend no submission,” which is accepted.

## What was independently reproduced

A fresh environment reproduced the supplied historical suite with **474** passed tests and zero failed, error or skipped tests; **60** non-fatal deprecation warnings remain in historical code. A v5 read-only checker recomputed **36** frozen selected-horizon coverage checks. All satisfy the project’s declared ±3 percentage-point screen; the largest absolute deviation is **2.385940** percentage points. It also audited all **18** serialized LP trajectories, each with **8,592** rows and `optimal` serialized status. The largest energy-balance and SOC-transition residuals are **1.776e-15 kWh** and **2.220e-16 kWh**. These are historical-artifact checks, not refitted forecast or new controller evidence.

## External evidence gate

The seven-candidate external screen is complete. The final Reviewer-2-QC matrix retains **49** candidate–gate assessments and reports **0** eligible candidates and **0** eligible site-years. After conservative QC, its status counts are 12 pass, 24 not-attempted and 13 fail. The dominant structural obstacle is the required official, historical, openly reusable day-ahead price aligned to the site market/zone/year. Six candidates fail that price gate; the remaining candidate lacks an auditable public raw site-year file. No external raw data entered the analytic cohort, no external model was fitted, and no pooled inference was run.

![Final seven-gate screening matrix](figures/site_eligibility_matrix.png)

This is a negative **screening** outcome only. It does not show that forecasting lacks value, batteries lack value, stochastic MPC is ineffective, or any market design is deficient.

## Technical advance and reviewed remediation

The v5 branch adds a data contract, data-card template, Porto pilot exclusion card, frozen study plan, candidate evidence dossier, reproducibility record, claims table and a MILP decision core. The MILP enforces binary charge/discharge modes and a common continuous first action for stochastic scenarios. Reviewer 2 identified an interval-unit defect and a public-interface complementarity gap. Both were fixed: execution now receives `interval_hours`, applies a power-to-energy cap, validates inputs and rejects simultaneous requested actions. The current synthetic test suite passes **5/5** tests. This validates software invariants only; it is not an empirical comparison of deterministic, stochastic, robust, rule-based and perfect-foresight controllers.

## Claims now permitted and prohibited

Permitted statements are limited to the reproducibility of the supplied historical artifacts, the documented screening of seven candidate sources, the zero-cohort stop decision, and the tested software functionality. External validation, causal forecasting improvement, decision-value improvement, retail-bill savings, ageing validation, multi-site effects, statistical significance and submission readiness remain prohibited claims. The Porto pilot is likewise excluded from v5 confirmatory evidence because its source unit/interval and timezone/market-period contracts remain unresolved.

## Required next phase

A new price-first search must identify at least three physically independent sites with paired gross PV/load, a potential full calendar-year record and an official open/reusable same-market historical day-ahead price. The raw files must then pass every audit gate. Before inspecting or fitting that cohort, researchers must independently archive a fully operational successor preregistration—including the robust uncertainty set, weather issue-time rules, zero/daylight definitions, forecast/scenario details, controller comparators and dependency-aware inference. Only then should a new manuscript, DOI ledger, journal formatting and cover letter be created.

All figures and numbers in this report trace to `number_trace.csv`; the claims table and Reviewer-2 response are controlling documents for interpretation.
