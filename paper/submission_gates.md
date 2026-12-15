# Submission gates — current review status

**Current entry point:** `paper/manuscript_final.md`  
**Review date:** 2026-12-14 (terminal-inventory sensitivity pass)
**Status:** Internal review package; **not submission-ready**

## Scientific status

The current manuscript is a protocol-aware probabilistic forecast benchmark and data audit for one Portuguese site-year. It is not a new optimizer, a global optimum proof, a verified retail-bill study, or a multi-site validation. A full-horizon forecast-driven receding-horizon experiment (Sec. 5.4) provides conditional forecast-to-control evidence under the proxy contract. The earlier anchor-interpolated run and its tie-break/sensitivity artifacts remain available as historical protocol evidence; they are not the current Section 5.4 result and are excluded from STEP 2b/2c/3b claims.

## Gate table

| Gate | Current status | Evidence or remaining action |
|---|---|---|
| Source provenance | Partially closed | Zenodo v1.1, DOI, Data in Brief, license, cleaned input, and hashes are recorded. Raw workbooks and daily OMIE files are omitted from the review archive; manifest permits re-download. |
| PV/load unit and interval meaning | Open (evidence package complete 2026-12-12) | Source metadata conflict between kWh and kW; exact quotes/URLs in `revision/unit_contract_evidence.md`. Literal-kW reading excluded arithmetically (PV max 723.9× the documented 7.5 kW peak); raw/1000 is the only physically coherent scale, with specific yield 835 kWh/kWp flagged as below typical Porto PVGIS yields. Average-power vs interval-energy and PV/load label clock remain unproven. Confirmation email drafted (`paper/unit_confirmation_email_draft.md`), **not sent** — sending is Hossein's decision. Obtain unit, scale, averaging/energy, and interval confirmation. |
| OMIE price conversion | Closed as arithmetic | The hash-verified Zenodo v1.1 workbook's EUR/MWh field divided by 1,000 equals its EUR/kWh field for all 8,760 rows; the current derivative selects the latter unchanged. This confirms internal field arithmetic, not publication timing; see `data/zenodo_v1_1_derivative_audit.md`. |
| OMIE period/timezone/DST mapping | Closed for the price column (2026-12-12) | All 362 manifest files re-downloaded from OMIE, SHA-256/size verified 362/362; three missing delivery dates exist only as higher versions (20230121.3, 20230223.2, 20230528.2). Cleaned price column = exact OMIE Portugal period sequence, 8,760/8,760; naive labels are period starts on a fixed UTC+1 clock. Ledger: `data/external/omie_2023_price_ledger.csv`; audit: `results/revision/omie_ledger_audit.md`. Residual open items: PV/load label clock (needs source confirmation); the official rules and OMIE report support the normal A2 schedule, but actual release times and any schedule alterations for each 2023 session are not evidenced, so the A2 timing gate remains open (`results/revision/a2_price_availability_audit.md`). Price values unchanged; no numeric rerun required. |
| Retail tariff and bill settlement | Open: actual bill not reconstructible; counterfactual sensitivity completed (2026-12-14) | The frozen v3 imports were repriced post hoc under the published mainland BTN simple CUR reference schedule across ten 1.15–20.7 kVA tiers; no dispatch was re-optimized, no export credit or taxes/fees were added, and the throughput proxy is separate. The 8,568-hour panel covers 83/91/183 days across the three tariff periods; no annualization. Across policy × tier combinations, pre-tax scenario arithmetic is €2,502.99–€2,912.25, conditional on treating modeled imports as kWh. This is not an actual bill, savings, or installed-system validation. Actual contract/invoice, customer class, contracted power, tariff option, taxes, meter settlement, and export terms remain absent; PV/load units and interval meaning remain open. See `revision/retail_tariff_settlement_audit_2026-12-14.md` and `results/revision/retail_tariff_sensitivity_v1/`. |
| Forecast causal alignment | Closed for hash-verified frozen arrays | 8,592 common targets at each h=1–24; origin = target − h, finite/nondecreasing quantiles, and the selected h=1/6/12/24 export were audited. The added comparator analysis uses the committed full-horizon arrays without refitting. |
| Pooled empirical coverage | Closed within declared scope | All 36 selected-horizon 50/80/90% checks pass ±3 pp; maximum absolute deviation 2.385940 pp. This is marginal pooled coverage, not conditional calibration or a future guarantee. |
| Coverage and score uncertainty | Frozen-path temporal uncertainty quantified; broader forecast uncertainty open | Current pandas-default parsing changes 1,731 price values by at most 1×10−16; explicit round-trip parsing restores the recorded model-input hash and runner signature, and all three regenerated forecast NPZ hashes match their frozen completion records. Full h=1–24 analysis uses 5,000 non-circular moving-block resamples of 358 complete target days at 7/14-day lengths, common across endpoints; pointwise 95% percentile and separate-family 95% max-|t| intervals cover 216 adaptive-CQR coverage deviations and 72 paired adaptive-CQR-minus-boosted-quantile CRPS contrasts. All 216 coverage point estimates meet ±3 pp and all simultaneous coverage intervals include zero. For CRPS, 18/72 7-day simultaneous intervals exclude zero (6 favor adaptive CQR, 12 favor boosted quantile), but all 72 14-day intervals include zero; the direction is block-length-sensitive. A separate 432-endpoint max-|t| family compares six non-origin forecast families with origin persistence across all variables and horizons, using the same 5,000 paired resamples at each block length (`results/revision/origin_updated_baseline_crps_bootstrap.csv`). These are conditional on the frozen 2023 forecasts and realized adaptive path; training/model-selection/forecast-generation uncertainty and cross-year/site inference remain open. Code, hashes, results, and limits: `src/revision_full_horizon_uncertainty.py`, `src/revision_origin_updated_baselines.py`, both analysis manifests, and the corresponding audit reports and bootstrap CSVs. |
| Origin-updated forecast references | Closed for the tested no-fit comparator set; richer conditioned climatology not tested | A reproducible 504-row comparison evaluates origin persistence and an unconditional rolling 90-day empirical distribution alongside the three target-hour references and two frozen quantile models, on the common 8,592 targets at h=1–24. The 864-row paired CRPS bootstrap uses 5,000 non-circular resamples of 358 complete target days at 7/14-day lengths; max-|t| adjustment spans 432 variable × comparator × horizon endpoints per block length. At h=1, adaptive CQR improves over origin persistence for PV but not load or price, with simultaneous intervals excluding zero at both block lengths. At h=24, origin persistence equals target-hour persistence exactly. The all-hour empirical reference is deliberately not conditioned on hour or season and is weak by CRPS in this panel; it is not presented as a strong comparator. Table 2 and Fig. 1 distinguish the information sets. Evidence: `src/revision_origin_updated_baselines.py`, `results/revision/origin_updated_baseline_manifest.json`, `results/revision/origin_updated_baseline_audit.md`, and both origin-updated result CSVs. |
| PV atom and high-outcome diagnostics | Closed descriptively | Positive/zero PV, high PV/load/price, seasonal/hourly diagnostics, CRPS, pinball, MAE and PIT KS are reported. Multiple-comparison and dependence limitations remain. |
| Forecast-to-control evidence | Closed within declared conditional proxy scope (2026-12-13) | Versioned v3 replay (`src/revision_receding_horizon_full_horizon_v3.py`; `results/revision/receding_horizon_full_horizon_v3/`): 8,568 h / 357 complete days, nine policies, target-aligned h=1–24 without interpolation or refitting, 68,544 LP plans; physical/cost checks and manifest hashes pass. Scenario−adaptive q50 = −€0.48 and scenario−target-hour persistence = +€2.00; both simultaneous 95% intervals include zero at 7- and 14-day blocks. Scenario costs €6.96 more than the seven-day mean and €4.47 more than hour-season empirical q50; simultaneous intervals exclude zero at both lengths. Paired non-circular bootstrap uses 5,000 daily-cost resamples and max-|t| adjustment across 11 contrasts separately per block length; no adjustment across block lengths. Conditional on one site-year and frozen forecasts; no training/model-selection/forecast-generation uncertainty, joint scenario-dependence validation, inference to other sites/years, or terminal-inventory-neutral no-battery comparison. The €6.84/€8.31 results belong to the preserved earlier interpolated protocol and are not current findings. |
| Terminal-inventory neutrality | Open; per-plan cyclic-boundary diagnostic completed (2026-12-14) | Separate sensitivity sets planned terminal SOC equal to origin SOC in each 24-h LP/scenario: 68,544 LP plans and 231,336 scenario checks, with 0 kWh maximum planned-terminal residual. The realized path still ends at 0.24 kWh for seven of eight battery policies; no-battery SOC remains a nonphysical ledger placeholder. All nine same-policy cost-change simultaneous intervals include zero; policy-contrast-change intervals exclude zero for 4/11 comparisons at 7-day and 3/11 at 14-day blocks. The adaptive-scenario minus adaptive-q50 point contrast changes from −€0.483316 in frozen v3 to +€1.487218 under this boundary, but direct simultaneous intervals include zero at both block lengths. Conditional on one site-year and frozen forecasts; this does not identify a correct real-world terminal-value rule or close physical no-battery neutrality or actual-bill gates. Evidence: `results/revision/terminal_inventory_audit_v2/audit.md` and `results/revision/receding_horizon_full_horizon_v3_terminal_balanced_v1/final/`. |
| Physical execution audit | Closed for delivered paths | 20 matched paths over 8,592 hours; all 18 LP cells optimal; residuals and bounds pass the stated tolerance. This is a read-only audit, not a new rerun or global optimality result. |
| Charge/discharge complementarity | Closed conditionally for the stated continuous LP (2026-12-12) | Appendix C proves every optimum of the deterministic and implemented 20-scenario LP satisfies c·d=0 when λ>0, θ=ηcηd<1, planned PV/load are nonnegative, curtailment is free within 0≤q≤p, SOC states are bounded with a lower-only terminal condition, first-stage actions are shared and later recourse is scenario-specific, and every price is strictly above −λ(1+θ)/(1−θ). For configured values the cutoff is −0.195128 €/kWh. The input audit verifies the cleaned price minimum is 0 with 70 exact zeros; raw forecast anchors reach −0.123718895 but are above the cutoff and are clipped before solving; all 8,569 origins have nonnegative LP price/PV/load inputs. A −1 €/kWh counterexample is outside this condition. Delivered-path max min(c,d)=0 remains empirical; the theorem does not establish global optimality of the closed-loop controller or validate battery parameters. |
| Aging model | Bounded sensitivity, not validated; v3 λ sensitivity open (2026-12-12) | λ=0.01 EUR/kWh is a throughput-penalty proxy, not a Porto cost. Illustrative LFP calculations combine PNNL-33283 cycle inputs (2,400 laboratory or 4,550 developer-assigned cycles at 80% DoD/80% SOH) with pack-only prices of $115/kWh (BNEF) and $252/kWh (NREL), giving about 0.0154–0.0640 EUR/kWh under a 0.90 mean-capacity factor and η=0.95 (`results/revision/aging_lambda_derivation.md`). PNNL-33634's $534/kWh is “Storage Block & BOS,” not pack-only, and its 6,050-cycle average lacks a common stated EOL threshold; neither sets this interval. Sweep values ≥0.08 are stress tests above the illustrative combinations. The reported λ=0.03 interval crossing and λ=0.05 scenario–persistence reversal come from the earlier 8,569-hour five-policy interpolation-based v2 receding-horizon experiment only; they are not sensitivity results for current full-horizon v3. Actual chemistry, temperature, replacement cost, and calendar fade remain unknown; no validated aging claim is permitted. |
| Battery-parameter sensitivity | Completed conditionally for the tested v3 grid; installed specification remains open (2026-12-13) | Nine alternate full-horizon v3 cases were re-optimized on the hash-verified frozen 8,568-hour / 357-day path (68,544 LP plans per case). The run provides 90 policy-cost rows and 360 paired-bootstrap rows; max-|t| families cover 81 policy-cost changes or 99 case-by-policy-contrast changes separately at each 7/14-day block length. Input and case-artifact hashes and physical/cost checks pass. This is a conditional model sensitivity, not installed-device evidence; capacity cases co-vary initial stored energy and absolute SOC bounds. The 2.4 kWh / 2.4 kW reference remains unverified, v3 λ/aging sensitivity remains open, and legacy 18-cell provenance remains unresolved. Evidence: `results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v3/`; legacy evidence remains in `results/revision/battery_parameter_sensitivity_v2_audit.md` and `results/revision/a2_price_availability_audit.md`. |
| External site-year gate | Historical screen: zero eligible of seven registered candidates under the prior protocol (2026-12-12); versioned re-screen: zero eligible of eight under the 2026-12-14 local-calendar-year definition | The historical gate matrix and `STEP3B_GATE_REPORT.md` remain unchanged. The versioned re-screen covers the seven earlier candidates plus FfE Customer 1; no candidate passes all seven gates. `not_attempted` remains an open evidence state, not a pass. NREL `units_semantics` remains `fail` because its source labels kW but does not define sign convention or interval-average versus instantaneous meaning. FfE’s previously reported measurement-derived hashes, coverage, energy, and low-magnitude PV-anomaly counts are quarantined: the current audit record conflicts with the preceding documentation-only access record, and the response bodies/independent acquisition logs are absent. FfE’s documented 2021 and 2022 annual-file paths returned 404; its published API guidance does not show a Customer/year/field query with a dependable response-byte bound, and `HEAD`/`Content-Range` cannot establish the serialized body size before retrieval. No measurement or price observations were fetched. FfE raw access, pairing, coverage, and site-specific unit semantics are therefore `not_attempted`; the missing site timezone keeps timestamp aggregation `fail`, and no market price is assigned. No external benchmark or multi-site result is reported. Evidence: `results/step3b/SITE_YEAR_RESCREEN_2026-12.md`, `results/step3b/external_site_year_gate_matrix_2026-12-14.csv`, `results/step3b/evidence/ffe_customer1_focused_audit.md`, and `research/STEP3_EXTERNAL_SITE_YEARS_PROTOCOL.md`. |
| Multi-site validation/inference | Blocked | No external controller, bootstrap, pooled inference, or generalization claim is permitted until at least three site-years pass all gates. |
| Reproducibility test suite | Closed for the current code/test tree by exact-lock full-suite and smoke (2026-12-14) | [Run 49208271756](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49208271756) on code/test commit `dd2fbfdb7fbd9e518592ede7d9ca2beb83a9c4ab` installed `requirements.lock.txt` and reported 565 passed, 63 warnings in 25.89 s, followed by `SMOKE_OK cells=18 origin=2023-01-08 00:00:00`. This run includes the local-calendar-year helper and its regression tests. Earlier exact-lock runs and the 474-case JUnit / 477-pass historical summaries remain unchanged and are not substitutes for this verified run. See Reproducibility commands. |
| Author metadata and declarations | Open (package prepared 2026-12-12) | Declarations file prepared (`paper/declarations.md`): data availability written, CRediT structure, competing-interest/funding placeholders, ethics justification, Elsevier AI-use disclosure statement. Still author-only: names/order, affiliations, corresponding author, ORCID, CRediT assignment, funding/COI confirmation, complete AI-tool list, final author approval. |
| Journal formatting and submission approval | Open (standalone figure format resolved 2026-12-13; current export validation passed 2026-12-14) | Target journal Applied Energy. Abstract is below 250 words under a conservative token count; 7 keywords; 5 separate highlights ≤85 chars in `paper/highlights.md`, matched exactly to the manuscript; numbered references follow first citation order; equations are numbered and table captions standalone. The manuscript embeds four approximately 300 ppi PNGs: Figures 1–3 plus the current full-horizon v3 Figure 4. Separate vector PDFs for Figures 1–3 are generated by `python3 src/revision_journal_figures.py --formats pdf` (`fig1_family_comparison.pdf`, `fig2_conditional_coverage.pdf`, `fig3_information_cells.pdf`); current Figure 4 is generated by `python3 src/revision_full_horizon_v3_figure.py` as `fig4_receding_horizon_v3.pdf`. The [live Applied Energy guide](https://www.sciencedirect.com/journal/applied-energy/publish/guide-for-authors) accepts PDF vector drawings with embedded fonts. All four separate PDFs are single page, have embedded subsetted CID TrueType fonts (`pdffonts`), contain no raster images (`pdfimages -list`), and their rendered plots were visually checked against the corresponding PNGs. Historical Figure 4 files remain unchanged. The vector-artwork format subgate is met. Editable DOCX and PDF were rebuilt from the canonical Markdown; `make paper-export-check` and `make paper-export` passed (146 Pandoc math nodes, 145 Office Math objects plus editable `>0` text, 4 images, 5 tables, 38 US Letter pages; title metadata, source-matched DOCX text, PDF captions/visible title, page geometry, and all rendered pages validated). The current export has not yet received final author proofreading/sign-off, which remains open. A graphical abstract is encouraged, not required; if supplied, follow the live dimensions and Elsevier GenAI policy. |


## Required wording boundary

The following claims are permitted: “single-site, single-year benchmark”; “working W-to-kW interpretation”; “market-price proxy”; “empirical pooled coverage”; “descriptive PV-positive/exact-zero diagnostics”; “read-only physical audit”; “historical zero eligible site-years among seven candidates under the prior protocol”; and “versioned re-screen: zero eligible of eight candidates under the 2026-12-14 local-calendar-year definition,” with explicit `not_attempted` gaps and the FfE provenance hold stated. The following claims are not permitted: “externally validated,” “external benchmark,” “external replication,” “conditionally calibrated,” “globally optimal,” “verified bill saving,” “measured or validated Porto battery-aging cost,” “completed stochastic MPC,” or “general controller superiority.”

## Historical artifacts

The older manuscript, anchor-interpolated receding-horizon reports, 18-cell economics, price-aware baselines, tie-break runs, and daily-reset diagnostics are preserved in their original locations. They are historical protocol artifacts and must be cited with their own run path and limitations. They do not replace the current full-horizon v3 result or close the external, tariff, unit, aging, or stochastic-MPC gates.

## Reproducibility commands

```bash
# From the repository root, Python 3.12, relative paths only:
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
make test smoke PYTHON=.venv/bin/python
make review-audit PYTHON=.venv/bin/python
.venv/bin/python src/revision_forecast_diagnostics.py
.venv/bin/python src/revision_physical_audit.py
.venv/bin/python src/revision_unit_plausibility.py
.venv/bin/python src/build_omie_ledger.py --raw-dir ../omie_raw
.venv/bin/python src/revision_receding_horizon_full_horizon_v3.py --limit-hours 48
.venv/bin/python src/revision_full_horizon_v3_figure.py
.venv/bin/python src/revision_origin_updated_baselines.py
```

The audit/diagnostic commands write only to `results/revision/` (plus
`revision/audit_physical.md`) and do not refit forecasts or overwrite
historical outputs. The 48-hour v3 command is a no-write smoke run; the full
run is `src/revision_receding_horizon_full_horizon_v3.py` and writes the
versioned results only if its destination does not exist. A full replay from
this checkout therefore requires a disposable workspace with that directory
preserved elsewhere or a wrapper that calls `write_outputs(result,
output_dir=<unused sibling under results/revision>)`; the collision guard must
not be bypassed. The v3 figure generator verifies the manifest hashes and
refuses to overwrite the versioned Figure 4. The older
`src/revision_receding_horizon.py` is the interpolation-based historical run,
not Section 5.4. `build_omie_ledger.py` is the exception: it re-downloads the
manifest-listed raw OMIE files (hash-verified, cached outside the repo)
and rebuilds `data/external/omie_2023_price_ledger.csv`. A clean-checkout report
dated 2026-12-12 records 477 tests passed with the lockfile, smoke OK, regenerated
audit/diagnostic outputs byte-identical to committed artifacts (except the
`retrieved_utc` timestamp in `omie_ledger_stats.json`), and a receding-horizon
rerun reproducing adaptive/scenario/clairvoyant totals exactly while shifting
persistence by €0.004 (alternate LP optima at zero-price hours), with no
conclusion changed. This is the prior recorded result, not an independent pinned
replay in the current workspace. The previous unpinned 477-test run failed one `np.allclose` assertion on an object-dtype Series; commit `a697959` converts the selected values to float arrays. The later clean-checkout 477-pass report lacks raw JUnit output; the checked-in historical `full_tests.xml` and audit note remain unchanged at 474 cases. Three tests added in commit `8572c89` explain the 474/477 count, and subsequent additions increased collection size further.

The exact-lock GitHub Actions run [49057322736](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49057322736) on commit `d0eb565` installed Python 3.12.16 and `requirements.lock.txt` (NumPy 2.5.4, pandas 3.1.0, SciPy 1.18.1, highspy 1.15.1), then reported 503 passed and 9 failed out of 512. Two coverage failures involved the `datetime64[us]` resolution used by pandas 3.1 and a read-only NumPy test fixture. Commit `d43450b` changes the hourly check to resolution-independent timedeltas and makes the gap-fixture array writable; the six focused tests pass locally with microsecond resolution forced, and the pinned rerun confirmed both failures cleared.

The exact-lock rerun [49065781387](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49065781387) on `d43450b` reported 505 passed, 7 failed. The two coverage-portability failures were cleared; the remaining seven were HiGHS “Status 0: Not Set” errors in the 48-hour v2 replay, five lexicographic LP tests, and the 18-cell smoke-ablation test. Its `make test` step stopped before the separate smoke command. Local native-log diagnostics reproduced a process-global scheduler conflict: a default solve initialized SciPy's bundled HiGHS 1.12.0 scheduler at four threads, then a repository call specifying `threads=1` returned the same status. A one-thread bootstrap first allowed all 14 focused tests; test-only `tests/conftest.py` and failure-only `src/ci_solver_diagnostic.py` plus the CI step were added without changing production solver settings or outputs.

The exact-lock CI run [49066750573](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49066750573) on `ca97139` installed `requirements.lock.txt` and reported 512 passed, 63 warnings in 21.46 seconds, followed by `SMOKE_OK cells=18`. That run validated `ca97139` only; later commits added battery-sensitivity code and tests that it did not cover. The focused current v3 baseline and sensitivity tests passed locally (12 passed) under Python 3.12.3, NumPy 2.4.6, and pandas 2.3.3, rather than the lockfile's NumPy 2.5.4 and pandas 3.1.0.

The current exact-lock CI run [49146216217](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49146216217) on commit `dceedcdd` installed `requirements.lock.txt`, reported 534 passed and 63 warnings in 41.65 seconds, and returned `SMOKE_OK cells=18 origin=2023-01-08 00:00:00`. The current test tree, including the v3 battery-sensitivity tests, therefore passes the exact-lock full-suite and smoke criteria on that commit.

Historical records remain unchanged: the archived XML still reports 474 cases, while the later 477-pass clean-checkout summary has no raw JUnit artifact; the three regression tests in `8572c89` explain the 474-to-477 increase. No historical logs, test XML, numerical outputs, or data were rewritten.

## Deep-fix plan (reviewer-critique response, updated 2026-12-13)

Ordered by value for Applied Energy. Each item states data needs, method, and the
acceptance criterion that closes it. Nothing below is closed until its criterion is met
and evidenced in the repo. Verification of the critique:
`revision/reviewer_critique_verification.md`.

### Closed or bounded in the 2026-12-12 revision round
- Complementarity — closed conditionally for the stated continuous LP (2026-12-12): Appendix C proves every optimum complementary, including the saturated-curtailment/zero-import corner, future SOC-ceiling contact, and shared-first-action scenario case. The input-domain audit records the cleaned-series minimum (0 EUR/kWh; 70 zeros), negative raw forecast anchors (minimum −0.123718895 EUR/kWh, all above the strict cutoff and clipped before optimization), and nonnegative inputs to all four LP policies over 8,569 origins. A −1 EUR/kWh counterexample falls below the theorem's cutoff. Delivered-path max min(c,d)=0 remains a separate empirical audit; out-of-domain prices and model variants remain outside the proof.
- Sensitivity bounds from existing artifacts (`results/revision/sensitivity_analyses.csv`):
  unit-scaling invariance vs fixed-battery exposure; OMIE period-shift repricing
  (−0.85% to +1.66%, ranking stable, gaps not); λ ∈ [0, 0.05] throughput/ranking;
  the historical terminal-SOC table reports €0.2112 for a separate 0.96 kWh
  depletion entry at its listed €0.22/kWh max-price reference. This is historical
  proxy arithmetic, not a v3 terminal-inventory valuation or a validated euro
  correction. The frozen-v3 accounting audit is in
  `results/revision/terminal_inventory_audit_v1/`; the neutrality gate remains open.
  These sensitivity results do not close the unit, OMIE-mapping, or aging gates.
- Seven-family decision-relevant comparison at h=1–24, including target-hour and
  origin-updated references (`results/revision/forecast_family_comparison_origin_updated.csv`,
  `results/revision/origin_updated_baseline_audit.md`).

### 1. OMIE 2023 ledger — DONE 2026-12-12 (price column); residual items remain
- Executed as scoped: 362 manifest files re-downloaded from OMIE and
  hash-verified (362/362); three missing delivery dates fetched as higher
  versions (20230121.3, 20230223.2, 20230528.2). Ledger
  `data/external/omie_2023_price_ledger.csv` covers 8,760/8,760 timestamps,
  zero unmapped; cleaned price column is the exact OMIE Portugal period
  sequence on fixed-UTC+1 labels. Sec. 2.3 rewritten from ledger evidence.
  Price values unchanged, so no numeric rerun was required; the period-shift
  sensitivity now bounds hypothetical misalignment.
- Residual, still open: PV/load label-clock semantics (source confirmation,
  item 4) and verified 2023 price-publication times for the A2 availability
  rule. Original acceptance text retained below for the record.
- Data: 362 raw daily OMIE files listed in `data/external/omitted_raw_source_manifest.csv`
  (URLs/hashes recorded; files not redistributed). Re-download from OMIE; verify hashes.
- Method: parse Portugal column per file; build machine-readable ledger with URL, hash,
  retrieval time, region, field, delivery date, period index, period start/end in
  Europe/Lisbon and CET, 23/24/25-period day handling; map every cleaned timestamp to a
  delivery period under explicit start/end-of-interval convention; re-audit the 70
  zero-price rows and full-series MAE under same/next/previous mappings.
- Acceptance: ledger covers 8,760/8,760 timestamps with zero unmapped rows; mapping
  convention stated and versioned; price-sensitive analyses rerun on the versioned
  series; Sec. 2.3 rewritten from ledger evidence. If raw files are no longer obtainable
  or hashes mismatch, record that and keep the gate open with the shift-sensitivity
  bounds as the stated exposure.

### 2. Forecast-driven receding-horizon experiment (forecast-to-control evidence) — DONE 2026-12-13 within conditional proxy scope
- The current evidence is the versioned v3 experiment, not the historical run below. It uses hash-verified frozen STEP 2b arrays, target-aligned diagonal cells for h=1..24, no interpolation or model refit, and 8,568 hours / 357 complete days. Nine policies, 68,544 LP plans, physical/cost diagnostics, outputs, manifest hashes, and 5,000 paired non-circular daily-cost bootstrap replicates at 7/14 days are recorded in `results/revision/receding_horizon_full_horizon_v3/`; focused v3 and lexicographic tests passed (13 tests). Section 5.4 and Figure 4 use this result.
- Prespecified contrasts show no interval-supported scenario advantage over adaptive q50 (−€0.48 point difference) or target-hour persistence (+€2.00); simultaneous 7- and 14-day intervals include zero for both. The scenario policy costs more than the seven-day mean (+€6.96) and hour-season empirical q50 (+€4.47), with simultaneous intervals above zero at both lengths. These are within-panel conditional modeled-proxy comparisons, with max-|t| adjustment over 11 contrasts separately for each length and no adjustment between lengths.
- Limits remain: one site-year, frozen forecasts, assumed battery parameters/throughput penalty, non-validated joint scenario dependence, no forecast-training/model-selection/generation uncertainty, and no inference to other years/sites. No-battery comparisons are not terminal-inventory-neutral. This gate does not claim retail bill savings, globally optimal closed-loop control, or general controller superiority.
- Historical record retained, not current evidence: the prior 8,569-hour five-policy run interpolated between h=1/6/12/24 anchors and reported €6.84/€8.31 contrasts. Its separate lambda and battery-parameter sweeps apply to that older protocol and do not establish v3 sensitivity.
- The former acceptance criterion is met for bounded forecast-to-control evidence: complete artifacts, tests, and paired block intervals exist. The v3 battery-parameter grid is also complete conditionally. Dependent-scenario generation, a v3 λ/throughput sweep, broader forecast/parameter uncertainty, and external transfer remain open.

### 3. External site-years (generalizability)
- Data: ≥3 site-years with paired PV + gross load, ≥8,000 valid hourly observations,
  explicit unit/timestamp/aggregation semantics, license permitting use, and official
  same-market day-ahead prices (the existing gate, unchanged).
- Method: run the frozen protocol unchanged per site; report per-site coverage/score
  tables before any pooling; site-level bootstrap only after ≥3 pass.
- Acceptance: gate table per candidate with evidence links; zero-eligible remains the
  reported result until then. Estonia's unattempted valid-hour and timestamp/aggregation
  checks are a concrete next audit step; its 2.6 GB archive was not downloaded. OPSD's
  documented price gap and Madeira's net-load rejection stand.

### 4. Unit confirmation from source authors
- Evidence package completed 2026-12-12 (`revision/unit_contract_evidence.md`,
  `src/revision_unit_plausibility.py`, `results/revision/unit_plausibility.csv`):
  exact source quotes with URLs, literal reading excluded, raw/1000 bounded,
  five precise unknowns isolated. Confirmation email drafted
  (`paper/unit_confirmation_email_draft.md`) to zav@isep.ipp.pt / tdl@isep.ipp.pt;
  **not sent**.
- Data: written confirmation from dataset authors (de Lima et al.) of unit, scale,
  average-power vs interval-energy, and interval convention. Author contact is Hossein's
  decision; no outreach has been made.
- Acceptance: confirmation archived in repo (or documented non-response after a stated
  attempt); Sec. 2.2 rewritten; if semantics differ from raw/1000 working scale, all
  scale-dependent quantities recomputed and versioned.

### 5. Throughput-penalty sensitivity — bounded, not validated; legacy v2 receding sweep only (2026-12-12)
- Corrected illustrative LFP calculations in `results/revision/aging_lambda_derivation.md`:
  PNNL-33283 cycle inputs (2,400 laboratory and 4,550 developer-assigned cycles at
  80% DoD/80% SOH) combined with pack-only inputs of $115/kWh (BNEF) and $252/kWh
  (NREL) imply λ≈0.0154–0.0640 €/kWh using a 0.90 mean-capacity factor and η=0.95.
  PNNL-33634's $534/kWh is Storage Block & BOS, not pack-only; its 6,050-cycle
  average lacks a common EOL threshold. Both are excluded from the calculation.
  The matching EFC lives are 1,728 and 3,276. Battery-using policies discharge
  501.26–877.03 kWh over 8,569 h, annualizing to 213.51–373.58 EFC/year; cycle-only
  lives are about 4.6–8.1 and 8.8–15.3 years.
- Receding-horizon sensitivity was run at λ∈{0.01,0.02,0.03,0.05,0.08,0.11,0.14}
  (`src/revision_aging_lambda_sweep.py`) on the earlier 8,569-hour five-policy
  interpolation-based v2 protocol. Contrast intervals span zero by λ=0.03;
  scenario–persistence reverses at 0.05. These results do not establish the
  throughput sensitivity of full-horizon v3, which used λ=0.01. Values ≥0.08
  are model stress tests above the illustrative pack-only combinations, not
  source-derived Porto costs. The separate 18-cell λ sweep remains bounded to
  its committed grid through 0.05.
- Still open: actual unit chemistry, temperature, replacement cost, and calendar/cycle
  split are unidentified; no validated aging model or unit-specific cost claim is allowed.

### 6. Retail tariff and settlement — actual-bill gate (updated 2026-12-14)
- ERSE's published mainland BTN simple CUR final-customer rates used here are
  €0.1578/€0.1624 per kWh for the ≤2.3/>2.3–20.7 kVA bands from January through
  March, then €0.1521/€0.1567 from April through December ([Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf),
  [Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf),
  [Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf)). The published EUR/day power terms are swept across ten tiers from 1.15 to 20.7 kVA.
- Completed sensitivity: these rates and daily terms reprice the nine frozen v3 import paths without re-optimizing; no export credit, taxes, or fees are included, no network term is added twice, and the €0.01/kWh throughput proxy is reported separately. The sensitivity is counterfactual, not an actual customer tariff or bill.
- Frozen panel: 8,568 hourly rows / 357 complete days from 8 January through 30 December, with 83/91/183 covered days in the three effective periods; omitted days are not imputed and no annualization is performed. The pre-tax sweep envelope across the nine policies and ten tiers is €2,502.99–€2,912.25, conditional on treating modeled imports as kWh solely for this arithmetic. The separate throughput proxy spans €0.00–€18.48. These are not bill or bill-savings results and do not validate an installed system.
- The repository still has no actual supply contract/invoices, customer/tariff class, contracted power, tariff cycle, taxes/eligibility, metered imports/exports, or surplus-sale terms. The manuscript's modeled wholesale-price proxy remains distinct from this reference sensitivity. PV/load physical scale and interval semantics remain open; any battery-versus-no-battery interpretation also retains the terminal-inventory-neutrality limitation.
- Reproducibility artifacts: `results/revision/retail_tariff_sensitivity_v1/design.md`, `summary.csv`, `period_totals.csv`, `tariff_rates.csv`, and `manifest.json`; source extraction: `revision/retail_tariff_sensitivity_v1_source_notes.md`. The audit is `revision/retail_tariff_settlement_audit_2026-12-14.md`.
- Actual-bill acceptance remains open: reproduce the 2023 invoice from the executed supply and surplus-sale contracts, applicable customer/tariff/power/time-of-use and tax/fee terms, billing intervals, and metered import/export. Until then, keep euro outputs labeled only as modeled proxies or this explicitly counterfactual tariff reference; make no actual-bill or bill-savings claim.

### 7. Submission package completion (author-only items)
- Authors, order, affiliations, corresponding author, ORCID; funding and COI
  declarations; data/code availability statement; Elsevier AI-use disclosure statement;
  highlights/abstract already at journal format (commit 65527b9); standalone figures
  with self-contained captions; final PDF proofread and author sign-off.
- Acceptance: every `paper/author_completion_checklist.md` item checked with evidence;
  status changed from "not submission-ready" only then, by author decision.

### 8. Round-2 reviewer concerns (2026-12-12)

Source: `revision/reviewer_round2.md` (adversarial review of head `c7009d6`).
Fixed in the same commit: "preregistered" → "pre-specified" with screened-set
denominator; exact numeric ranges in abstract/Sec. 5.1; refreshed highlights;
forecast methods made reproducible from the manuscript (LightGBM, features,
fit/calibration split, cold starts, buffer/alpha rules); target-anchored
baseline definition; price information-set caveat; sensitivity intro
contradiction; stateful-rule definition; PIT interpretation; reproducibility
command list; Appendix A artifact list; practitioner checklist in discussion;
Decision RQ added; duplicate contribution paragraph removed.

Remaining, with acceptance criteria:

- **Origin-updated baselines — completed for the basic no-fit comparator set (2026-12-12).** On the hash-verified frozen arrays, the common 8,592-target panel now includes origin persistence $y_{t-h}$ and an unconditional rolling 90-day empirical reference, alongside the three target-hour references and the two quantile models, for every h=1–24. The new comparison has 504 rows; paired 7/14-day CRPS intervals use 5,000 resamples of 358 complete target days and a 432-endpoint max-|t| family at each block length (864 output rows). At h=1, adaptive CQR's CRPS advantage over origin persistence is supported for PV, while origin persistence is favored for load and price; simultaneous intervals exclude zero for all three contrasts at both block lengths. At h=24 the two persistence forecasts are exactly equal. Table 2, Fig. 1, and horizon-trend wording are updated. The rolling empirical reference is unconditional on hour and season and is a weak comparator in this sample; an origin-updated hour/season-conditioned climatology was not tested. This closes the stated minimum comparator criterion, not broader forecast uncertainty or generalization.
- **Coverage/score uncertainty — completed for conditional frozen-path temporal uncertainty (2026-12-12).** The full h=1–24 analysis reports 7/14-day paired block-bootstrap intervals for 216 coverage deviations and 72 adaptive-CQR-minus-boosted-quantile CRPS contrasts, with dependence and multiplicity stated; all 216 coverage point estimates meet ±3 pp, but none of the simultaneous intervals establishes equivalence. The separate 432-endpoint origin-persistence contrast family is documented above. The results remain conditional on the frozen 2023 path; model-training/selection/forecast-generation uncertainty and inference to other sites or years remain open.
- **Battery-parameter sensitivity — completed conditionally for the 18-cell, legacy v2, and full-horizon v3 grids (2026-12-13); installed specification, v3 λ sensitivity, and aging validation remain open.** The ten-case legacy grid and earlier 8,569-hour v2 results below remain historical protocol evidence; the completed 8,568-hour v3 sensitivity is documented separately. The v2 scenario-minus-q50 point estimate is negative throughout, but its 7-day interval spans zero at 7.2 kWh / 2.4 kW. The 18-cell A2B1C1–A1B1C1 contrast remains negative with 7-/14-day pointwise intervals excluding zero, conditional on the unverified A2 timing assumption. These legacy results do not establish the installed battery configuration, validated aging cost, or transfer beyond the single site-year. The source-manifest hash discrepancy remains open for the historical 18-cell input; it is separate from the completed v3 run.
- **Full-horizon v3 battery-parameter sensitivity — completed conditionally (2026-12-13).** Nine alternate settings were re-optimized against the committed reference with frozen inputs; each case processed 68,544 LP plans, yielding 90 policy-cost rows and 360 paired 7/14-day bootstrap rows. The manifest binds input and case artifacts; physical/cost readback passed. Adaptive-scenario minus adaptive-q50 cost ranges from −€1.43 to +€6.33 across the alternatives; per-case 11-contrast intervals and 99-family change-versus-reference max-|t| intervals include zero for all cases at each block length. Scenario-minus-seven-day-mean point costs are positive in all alternatives (+€2.75 to +€21.12), but its 99-family change-versus-reference intervals exclude zero in five cases at each length: negative for capacity 1.2 kWh and SOC 20–80%, positive for capacity 7.2 kWh, SOC 5–95%, and the coupled 7.2 kWh / 7.2 kW stress case; four other case changes include zero. Max-|t| adjustment spans 81 policy-cost changes or 99 case-by-policy-contrast changes separately within each block length; there is no adjustment across block lengths or estimand families. These are conditional single-site-year results, not evidence of the installed configuration or a validated aging cost. The 2.4 kWh / 2.4 kW / 0.95 / 10–90% reference remains unverified and λ is held at 0.01. Outputs: `results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v3/` (manifest SHA-256 `955c99f46167320965b871ccf8d90b3a04f4c9e5484d8e65156c676a100e7177`).
- **Complementarity formal proof — completed (2026-12-12).** Appendix C gives
  a finite-horizon exchange proof for every optimum of the deterministic and
  implemented 20-scenario continuous LP, including the saturated-curtailment,
  zero-import corner, a later binding SOC ceiling, and non-anticipative first
  actions with scenario-specific recourse. Its strict price cutoff is
  −0.195128 €/kWh at λ=0.01 and ηc=ηd=0.95. The cleaned price minimum is 0
  (70 exact zeros); raw price forecast anchors reach −0.123718895 but remain
  above the cutoff and are clipped before LP use. The reproducible scan covers
  all 8,569 origins and all 20 scenarios (`src/revision_complementarity_input_audit.py`,
  `results/revision/complementarity_input_domain_audit.md/.json`). The −1
  €/kWh counterexample is outside the condition. The theorem is limited to the
  stated continuous LP assumptions; lower prices, λ=0, terminal-SOC equality,
  must-absorb PV, or additional cross-scenario coupling need separate analysis.
  Focused proof and full-origin input-domain tests passed (3 tests in
  `tests/test_revision_complementarity_proof.py`); the current exact-lock full-suite
  and smoke result is recorded under the reproducibility gate above.
- **Receding-horizon missing arms and full-horizon forecasts — completed in v3 (2026-12-13).** The experiment adds boosted-q50, seven-day-mean, and hour-by-season policies, plus target-hour/origin persistence, and selects the full h=1..24 forecast trajectory without interpolation. The current contrast set no longer conflates persistence with anchor interpolation. The clairvoyant comparator is labeled finite-horizon and is not called a bound. The v3 battery-parameter grid is complete conditionally; remaining work includes a v3 λ/throughput-penalty sensitivity, dependence-aware scenario construction, validated aging cost, actual battery-specification confirmation, and broader temporal/site-year validation. Older v2 sensitivity results remain historical and are not substituted for the completed v3 grid.
- **CRPS construction sensitivity — completed for ranking comparison (2026-12-12).**
  The committed 360-row `results/step2b/scores.csv` was hash-verified and
  compared using the primary exact fixed-tail inverse-CDF CRPS and the
  equal-weight finite-grid approximation `2 × pinball_mean`. The winner is
  unchanged for PV and price at all 24 horizons; load switches from adaptive
  CQR to boosted quantile at h=23–24, and secondary PV-family ordering also
  changes. Manuscript claims are now explicitly metric-specific; details and
  reproducible calculation are in
  `revision/crps_construction_sensitivity_2026-12-12.md`. This does not close
  uncertainty for the alternative-construction ranking itself; primary-score
  temporal intervals are reported under the completed 7/14-day gate above.
- **Proof-stage items.** Denominator labels for scale ratios (annual vs
  delivered-panel mean load); complete reference [29] author list; decide
  arXiv reference [28] final form; consider shortening the title and the
  "raw-to-model" claim for the PV/load chain; author metadata, declarations,
  graphical abstract, editable source, final PDF (item 7).
