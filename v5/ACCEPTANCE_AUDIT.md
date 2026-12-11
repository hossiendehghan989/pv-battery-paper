# Acceptance-criteria audit

This audit distinguishes executed evidence from planned code and documents. “In progress” is not evidence for a manuscript claim.

| Master-prompt criterion | Current v5 status | Evidence / consequence |
|---|---|---|
| Pre-registered confirmatory headline on held-out data | **Not activated** | `PREREGISTRATION.md` is frozen, but zero external site-years passed the complete seven-gate screen. The local SHA-256 lock is not an independent public registration. |
| At least 3 eligible external site-years | **Not satisfied** | The completed matrix retains 49 assessments for seven candidates; all have `eligible_candidate=false` and `eligible=false`. |
| Physically meaningful PV covariates and daylight/zero separation | **Framework only** | `pvlib` 0.16.1 is pinned and the data contract accepts solar geometry. The supplied Porto series has unresolved clock semantics, so no new causal weather result is claimed. |
| Receding-horizon deterministic/stochastic/robust/rule/perfect comparison | **Software core tested; no empirical result** | `code/dispatch_mpc.py` enforces binary charge/discharge modes, a common first action, interval-aware execution and action validation. 5 unit tests pass; no empirical comparator study exists. |
| Forecast-quality to decision-value relation | **Not executed** | Requires eligible site-years and held-out forecast/control outputs. |
| Journal-style manuscript, ≥60 verified references and figures | **Not satisfied** | The final manuscript is intentionally deferred until evidence is available; a paper with an arbitrary reference count would not cure the evidence gap. |
| Clean reproducible repo, fresh environment and green tests | **Partially satisfied** | Historical baseline: 474/474 pass; v5 MPC: 3/3 before Reviewer 2 and 5/5 after technical remediation. v5 is a dependent branch, not an end-to-end standalone research repository. |
| Independent Reviewer-2 report and response | **Completed / no submission** | `REVIEWER2_REPORT.md` recommends no submission; `RESPONSE_PLAN.md` maps its findings to completed or blocked actions. |
| Complete number/reference trace | **Partially satisfied** | Baseline number trace is reproduced; v5 cannot trace numbers that have not yet been generated. |

## Present decision boundary

The package has made a defensible research advance: baseline artifacts are independently reproduced, contribution and preregistration are fixed, the seven-candidate eligibility screen is complete and negative, and a complementarity-enforcing stochastic-MPC core is tested. It has **not** transformed the supplied package into a submit-ready top-tier article. Any final report must retain that distinction unless a new external-data cohort and confirmatory experiment close the stated gates.
