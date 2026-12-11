# Submission gates — current review status

**Current entry point:** `paper/manuscript_final.md`  
**Review date:** 2026-10-26  
**Status:** Internal review package; **not submission-ready**

## Scientific status

The current manuscript is a protocol-aware probabilistic forecast benchmark and data audit for one Portuguese site-year. It is not a new optimizer, a global optimum proof, a verified retail-bill study, a multi-site validation, or a completed dependent-scenario stochastic MPC study. Historical V3 scheduling and tie-break artifacts remain available for traceability but are excluded from current STEP 2b/2c/3b claims.

## Gate table

| Gate | Current status | Evidence or remaining action |
|---|---|---|
| Source provenance | Partially closed | Zenodo v1.1, DOI, Data in Brief, license, cleaned input, and hashes are recorded. Raw workbooks and daily OMIE files are omitted from the review archive; manifest permits re-download. |
| PV/load unit and interval meaning | Open | Source metadata conflict between kWh and kW. Raw/1000 is a working physical interpretation, not author confirmation. Obtain unit, scale, averaging/energy, and interval confirmation. |
| OMIE price conversion | Closed as arithmetic | EUR/MWh to EUR/kWh division by 1,000 is correct under the declared model convention. |
| OMIE period/timezone/DST mapping | Open | 62/70 zero rows match the same Portugal period and 8 match the next period; no blanket shift is justified. Build the full 2023 machine-readable ledger and rerun price-sensitive analyses only after resolution. |
| Retail tariff and bill settlement | Open | OMIE is a day-ahead market proxy. Retail tariff, network charges, taxes, export remuneration, and settlement are unavailable. No bill-saving claim is allowed. |
| Forecast causal alignment | Closed for audited export | 8,592 common targets, origin = target − h, finite/nondecreasing quantiles, and frozen h=1/6/12/24 export were audited. |
| Pooled empirical coverage | Closed within declared scope | All 36 selected-horizon 50/80/90% checks pass ±3 pp; maximum absolute deviation 2.385940 pp. This is marginal pooled coverage, not conditional calibration or a future guarantee. |
| PV atom and high-outcome diagnostics | Closed descriptively | Positive/zero PV, high PV/load/price, seasonal/hourly diagnostics, CRPS, pinball, MAE and PIT KS are reported. Multiple-comparison and dependence limitations remain. |
| Forecast-to-control evidence | Open | No dependent-scenario stochastic MPC or forecast-driven realized-cost experiment is complete. |
| Physical execution audit | Closed for delivered paths | 20 matched paths over 8,592 hours; all 18 LP cells optimal; residuals and bounds pass the stated tolerance. This is a read-only audit, not a new rerun or global optimality result. |
| Charge/discharge complementarity | Open as a model property | No observed positive overlap above 1e-8 kW, but aggregate cap alone is not a mathematical complementarity constraint. Add binary/complementarity formulation only if the claim is required, then rerun. |
| Aging model | Open | 0.01 EUR/kWh is a throughput proxy. No sourced cycle/temperature/calendar aging validation exists. |
| External site-year gate | Closed negative | Zero eligible site-years. OPSD fails same-market price because 8,760 price values are missing; other candidates are failed or not_attempted under documented gates. |
| Multi-site validation/inference | Blocked | No external controller, bootstrap, pooled inference, or generalization claim is permitted until at least three site-years pass all gates. |
| Reproducibility test suite | Closed for current audit | 474 passed, 0 failed/error/skip, 60 pandas deprecation warnings; compileall and JUnit validation succeeded. |
| Author metadata and declarations | Open | Names, affiliations, corresponding author, funding, COI, ethics/data availability, and final author approval are pending. |
| Journal formatting and submission approval | Open | Select journal, format references/figures, generate final PDF, obtain author sign-off, and only then change status. |

## Required wording boundary

The following claims are permitted: “single-site, single-year benchmark”; “working W-to-kW interpretation”; “market-price proxy”; “empirical pooled coverage”; “descriptive PV-positive/exact-zero diagnostics”; “read-only physical audit”; and “zero eligible external site-years.” The following claims are not permitted: “externally validated,” “conditionally calibrated,” “globally optimal,” “verified bill saving,” “validated battery aging,” “completed stochastic MPC,” or “general controller superiority.”

## Historical artifacts

The older manuscript, V2/V3 reports, 18-cell economics, price-aware baselines, tie-break runs, and daily-reset diagnostics are preserved in their original locations. They are historical protocol artifacts and must be cited with their own run path and limitations. They do not close the current external, tariff, unit, aging, or stochastic-MPC gates.

## Reproducibility commands

```bash
cd /home/ubuntu/article_review/solar_battery_project_final
make review-audit PYTHON=/home/ubuntu/article_review/venv/bin/python
/home/ubuntu/article_review/venv/bin/python src/revision_forecast_diagnostics.py
/home/ubuntu/article_review/venv/bin/python src/revision_physical_audit.py
```

These commands write only to `results/revision/` and do not fetch external raw data, refit the forecast, re-optimize historical schedules, or overwrite historical outputs.