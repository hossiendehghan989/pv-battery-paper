# Stop-rule decision: multi-site confirmatory analysis is not activated

**Decision date:** 2026-10-26  
**Rule:** The frozen protocol requires at least three external site-years that pass all seven eligibility criteria before external controller modelling or pooled inference.  
**Evidence:** `external_research/site_gate_research_matrix.csv` has 49 assessments for seven candidates. Every candidate has one or more mandatory `fail` statuses; all seven rows have `eligible_candidate=false` and `eligible=false`.

## Decision

The v5 multi-site confirmatory forecast, calibration and forecast-to-decision study is **not activated**. No candidate is downloaded into the analytic cohort, no external forecast is fitted, no multi-site statistical test is run, and no outcome is described as externally validated. This is a protocol-conforming negative **screening** outcome, not a finding about forecast value, battery value, stochastic MPC or any electricity market.

## Why no relaxation is made

The dominant failure is criterion 7: an official, historical, freely accessible day-ahead price for the exact market zone and study year is missing or is not redistributable for six candidates. Using AEMO real-time dispatch, AEMO pre-dispatch forecasts, LCL retail tariffs, a proxy price or a subscription-only EPEX/Nord Pool/PJM series would change the estimand after the candidate results are known. Such a change would be post-hoc and invalid under the v5 preregistration.

## Consequences

The provisional *Applied Energy* target is not pursued in this package. The existing Porto study may support an internal benchmark/audit manuscript only under its current claims lock. The v5 code, schemas, candidate evidence and preregistration form a ready next-phase package, but do not constitute a completed top-tier empirical paper. A protocol amendment would require independent approval, a new version/hash and a separate preregistration before any relaxed-price cohort is analysed.
