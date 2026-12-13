# Submission gates — current review status

**Current entry point:** `paper/manuscript_final.md`  
**Review date:** 2026-12-12 (submission-package pass)  
**Status:** Internal review package; **not submission-ready**

## Scientific status

The current manuscript is a protocol-aware probabilistic forecast benchmark and data audit for one Portuguese site-year. It is not a new optimizer, a global optimum proof, a verified retail-bill study, or a multi-site validation. A bounded forecast-driven receding-horizon experiment (Sec. 5.4) now provides forecast-to-control evidence under the proxy contract. Historical V3 scheduling and tie-break artifacts remain available for traceability but are excluded from current STEP 2b/2c/3b claims.

## Gate table

| Gate | Current status | Evidence or remaining action |
|---|---|---|
| Source provenance | Partially closed | Zenodo v1.1, DOI, Data in Brief, license, cleaned input, and hashes are recorded. Raw workbooks and daily OMIE files are omitted from the review archive; manifest permits re-download. |
| PV/load unit and interval meaning | Open (evidence package complete 2026-12-12) | Source metadata conflict between kWh and kW; exact quotes/URLs in `revision/unit_contract_evidence.md`. Literal-kW reading excluded arithmetically (PV max 723.9× the documented 7.5 kW peak); raw/1000 is the only physically coherent scale, with specific yield 835 kWh/kWp flagged as below typical Porto PVGIS yields. Average-power vs interval-energy and PV/load label clock remain unproven. Confirmation email drafted (`paper/unit_confirmation_email_draft.md`), **not sent** — sending is Hossein's decision. Obtain unit, scale, averaging/energy, and interval confirmation. |
| OMIE price conversion | Closed as arithmetic | EUR/MWh to EUR/kWh division by 1,000 is correct under the declared model convention. |
| OMIE period/timezone/DST mapping | Closed for the price column (2026-12-12) | All 362 manifest files re-downloaded from OMIE, SHA-256/size verified 362/362; three missing delivery dates exist only as higher versions (20230121.3, 20230223.2, 20230528.2). Cleaned price column = exact OMIE Portugal period sequence, 8,760/8,760; naive labels are period starts on a fixed UTC+1 clock. Ledger: `data/external/omie_2023_price_ledger.csv`; audit: `results/revision/omie_ledger_audit.md`. Residual open items: PV/load label clock (needs source confirmation); the official rules and OMIE report support the normal A2 schedule, but actual release times and any schedule alterations for each 2023 session are not evidenced, so the A2 timing gate remains open (`results/revision/a2_price_availability_audit.md`). Price values unchanged; no numeric rerun required. |
| Retail tariff and bill settlement | Open | OMIE is a day-ahead market proxy. Retail tariff, network charges, taxes, export remuneration, and settlement are unavailable. No bill-saving claim is allowed. |
| Forecast causal alignment | Closed for hash-verified frozen arrays | 8,592 common targets at each h=1–24; origin = target − h, finite/nondecreasing quantiles, and the selected h=1/6/12/24 export were audited. The added comparator analysis uses the committed full-horizon arrays without refitting. |
| Pooled empirical coverage | Closed within declared scope | All 36 selected-horizon 50/80/90% checks pass ±3 pp; maximum absolute deviation 2.385940 pp. This is marginal pooled coverage, not conditional calibration or a future guarantee. |
| Coverage and score uncertainty | Frozen-path temporal uncertainty quantified; broader forecast uncertainty open | Current pandas-default parsing changes 1,731 price values by at most 1×10−16; explicit round-trip parsing restores the recorded model-input hash and runner signature, and all three regenerated forecast NPZ hashes match their frozen completion records. Full h=1–24 analysis uses 5,000 non-circular moving-block resamples of 358 complete target days at 7/14-day lengths, common across endpoints; pointwise 95% percentile and separate-family 95% max-|t| intervals cover 216 adaptive-CQR coverage deviations and 72 paired adaptive-CQR-minus-boosted-quantile CRPS contrasts. All 216 coverage point estimates meet ±3 pp and all simultaneous coverage intervals include zero. For CRPS, 18/72 7-day simultaneous intervals exclude zero (6 favor adaptive CQR, 12 favor boosted quantile), but all 72 14-day intervals include zero; the direction is block-length-sensitive. A separate 432-endpoint max-|t| family compares six non-origin forecast families with origin persistence across all variables and horizons, using the same 5,000 paired resamples at each block length (`results/revision/origin_updated_baseline_crps_bootstrap.csv`). These are conditional on the frozen 2023 forecasts and realized adaptive path; training/model-selection/forecast-generation uncertainty and cross-year/site inference remain open. Code, hashes, results, and limits: `src/revision_full_horizon_uncertainty.py`, `src/revision_origin_updated_baselines.py`, both analysis manifests, and the corresponding audit reports and bootstrap CSVs. |
| Origin-updated forecast references | Closed for the tested no-fit comparator set; richer conditioned climatology not tested | A reproducible 504-row comparison evaluates origin persistence and an unconditional rolling 90-day empirical distribution alongside the three target-hour references and two frozen quantile models, on the common 8,592 targets at h=1–24. The 864-row paired CRPS bootstrap uses 5,000 non-circular resamples of 358 complete target days at 7/14-day lengths; max-|t| adjustment spans 432 variable × comparator × horizon endpoints per block length. At h=1, adaptive CQR improves over origin persistence for PV but not load or price, with simultaneous intervals excluding zero at both block lengths. At h=24, origin persistence equals target-hour persistence exactly. The all-hour empirical reference is deliberately not conditioned on hour or season and is weak by CRPS in this panel; it is not presented as a strong comparator. Table 2 and Fig. 1 distinguish the information sets. Evidence: `src/revision_origin_updated_baselines.py`, `results/revision/origin_updated_baseline_manifest.json`, `results/revision/origin_updated_baseline_audit.md`, and both origin-updated result CSVs. |
| PV atom and high-outcome diagnostics | Closed descriptively | Positive/zero PV, high PV/load/price, seasonal/hourly diagnostics, CRPS, pinball, MAE and PIT KS are reported. Multiple-comparison and dependence limitations remain. |
| Forecast-to-control evidence | Closed within declared proxy contract | Receding-horizon experiment completed 2026-12-12 (`src/revision_receding_horizon.py`, `results/revision/receding_horizon_design.md`): 8,569 h panel, five policies, realized proxy totals with paired 7-day block-bootstrap CIs. Scenario policy beats adaptive q50 by €6.84 [4.35, 9.28] but trails persistence by €8.31 [5.32, 11.44]. Battery policies end at 0.24 kWh; no-battery retains an unvalued 1.2 kWh ledger placeholder, so those cross-baseline totals are not terminal-inventory-neutral. Bounded by interpolated trajectory completion from h=1/6/12/24 anchors and comonotonic-within-variable, independent-across-variable scenarios; market-price proxy only, no bill-saving claim. |
| Physical execution audit | Closed for delivered paths | 20 matched paths over 8,592 hours; all 18 LP cells optimal; residuals and bounds pass the stated tolerance. This is a read-only audit, not a new rerun or global optimality result. |
| Charge/discharge complementarity | Closed conditionally for the stated continuous LP (2026-12-12) | Appendix C proves every optimum of the deterministic and implemented 20-scenario LP satisfies c·d=0 when λ>0, θ=ηcηd<1, planned PV/load are nonnegative, curtailment is free within 0≤q≤p, SOC states are bounded with a lower-only terminal condition, first-stage actions are shared and later recourse is scenario-specific, and every price is strictly above −λ(1+θ)/(1−θ). For configured values the cutoff is −0.195128 €/kWh. The input audit verifies the cleaned price minimum is 0 with 70 exact zeros; raw forecast anchors reach −0.123718895 but are above the cutoff and are clipped before solving; all 8,569 origins have nonnegative LP price/PV/load inputs. A −1 €/kWh counterexample is outside this condition. Delivered-path max min(c,d)=0 remains empirical; the theorem does not establish global optimality of the closed-loop controller or validate battery parameters. |
| Aging model | Bounded sensitivity, not validated (2026-12-12) | λ=0.01 EUR/kWh is a throughput-penalty proxy, not a Porto cost. Illustrative LFP calculations combine PNNL-33283 cycle inputs (2,400 laboratory or 4,550 developer-assigned cycles at 80% DoD/80% SOH) with pack-only prices of $115/kWh (BNEF) and $252/kWh (NREL), giving about 0.0154–0.0640 EUR/kWh under a 0.90 mean-capacity factor and η=0.95 (`results/revision/aging_lambda_derivation.md`). PNNL-33634's $534/kWh is “Storage Block & BOS,” not pack-only, and its 6,050-cycle average lacks a common stated EOL threshold; neither sets this interval. Sweep values ≥0.08 are stress tests above the illustrative combinations; the receding-horizon contrasts span zero at λ=0.03 and scenario–persistence reverses at 0.05 (`results/revision/aging_lambda_sweep.csv`). Actual chemistry, temperature, replacement cost, and calendar fade remain unknown; no validated aging claim is permitted. |
| Battery-parameter sensitivity | Completed conditionally for the modeled protocol; installed specification remains open (2026-12-13) | Ten reference/OAT/stress cases evaluate the 18-cell dispatch design and the separately versioned v2 five-policy receding horizon; the nine non-reference settings are re-optimized, and both reference baselines pass trajectory-replay checks. The outputs contain 250 summary rows, 1,020 paired 18-cell bootstrap rows (358 days; 7/14-day blocks), and 80 receding-horizon rows (8,569 hours; 168-hour blocks). Physical checks, artifact hashes, and case counts pass. For the scenario-minus-q50 receding contrast, the 7-day interval crosses zero in the 7.2 kWh / 2.4 kW case; intervals are not multiplicity-adjusted. The 18-cell manifest hash matches the documented eight-column initial-package input, while the repository retains only the four-column derivative; the initial bytes and evidence tying them to the historical run are unavailable, so source provenance remains open although all 20 trajectories replay from the current CSV. A2's normal schedule is supported by public rules, but per-session availability remains unverified; unit count and aggregate power are also unverified. Evidence: `src/revision_battery_parameter_sensitivity.py`, `results/revision/battery_parameter_sensitivity_v2_audit.md`, `results/revision/a2_price_availability_audit.md`, manifest, summary, and bootstrap CSVs. |
| External site-year gate | Zero eligible of seven registered candidates (2026-12-12) | The gate matrix and STEP 3b report show zero eligible site-years. For Estonia 2023, source-level access, CC BY 4.0, paired kW measurements, and an official Elering API path are documented; the 2.6 GB archive was not downloaded, so valid-hour and timestamp/aggregation gates remain `not_attempted`. No Estonia benchmark is reported. Evidence: `data/external_sites/candidate_registry.csv`, `results/step3b/external_site_year_gate_matrix.csv`, `results/step3b/STEP3B_GATE_REPORT.md`, and `results/step3b/evidence/estonia_residential_2023_candidate_audit.md`. |
| Multi-site validation/inference | Blocked | No external controller, bootstrap, pooled inference, or generalization claim is permitted until at least three site-years pass all gates. |
| Reproducibility test suite | Open: pinned full suite not yet rerun | The archived `results/revision/full_tests.xml` and `audit_reproducibility.md` dated 2026-10-26 record 474 passed. All 474 archived cases remain in the current collection; three regression tests added in commit `8572c89` explain the later 477-test count, and subsequent additions bring collection-only total to 504. The later clean-checkout claim of 477 passed has no raw JUnit artifact, so it remains historical. A recent unpinned 477-test run failed one leakage assertion because numeric values were carried in an object-dtype Series; commit `a697959` converts those selected values to float arrays, and all three tests in that file pass in the current unpinned environment. The full pinned suite has not been rerun; the pinned install stopped with less than 500 MB free. The current all-suite result is unknown; preserve historical logs and rerun the complete suite in a clean pinned environment before closing this gate. |
| Author metadata and declarations | Open (package prepared 2026-12-12) | Declarations file prepared (`paper/declarations.md`): data availability written, CRediT structure, competing-interest/funding placeholders, ethics justification, Elsevier AI-use disclosure statement. Still author-only: names/order, affiliations, corresponding author, ORCID, CRediT assignment, funding/COI confirmation, complete AI-tool list, final author approval. |
| Journal formatting and submission approval | Open (standalone figure format resolved 2026-12-13; export validation passed 2026-12-13) | Target journal Applied Energy. Abstract is below 250 words under a conservative token count; 7 keywords; 5 separate highlights ≤85 chars in `paper/highlights.md`, matched exactly to the manuscript; numbered references follow first citation order; equations are numbered and table captions standalone. The manuscript retains its four original 300 ppi PNGs (width 2,135–2,149 px). Separate vector PDFs for Figures 1–4 are generated from the frozen revision tables by `python3 src/revision_journal_figures.py --formats pdf` under `figures/revision/fig1_family_comparison.pdf`, `fig2_conditional_coverage.pdf`, `fig3_information_cells.pdf`, and `fig4_receding_horizon.pdf`. The [live Applied Energy guide](https://www.sciencedirect.com/journal/applied-energy/publish/guide-for-authors) accepts PDF vector drawings with embedded fonts; all four PDFs are single page, contain embedded subsetted CID TrueType fonts (`pdffonts`) and no raster images (`pdfimages -list`), and their rendered plots were checked against the original PNGs. PNG hashes are unchanged; PDF renderer tight-crop bounds differ slightly (≤33 px at 300 dpi) without clipped or changed chart content. The vector-artwork format subgate is met for these four figures. Editable DOCX and PDF were rebuilt from the canonical Markdown; `make paper-export-check` and `make paper-export` passed (147 source formulas, 146 Office Math objects plus editable >0 text, 4 images, 5 tables, 36 US Letter pages; PDF title/metadata, visible text, and all rendered pages validated). Final author proofreading/sign-off remains open. A graphical abstract is encouraged, not required; if supplied, follow the live dimensions and Elsevier GenAI policy. |

## Required wording boundary

The following claims are permitted: “single-site, single-year benchmark”; “working W-to-kW interpretation”; “market-price proxy”; “empirical pooled coverage”; “descriptive PV-positive/exact-zero diagnostics”; “read-only physical audit”; and “zero eligible site-years among seven registered external candidates, with Estonia coverage and timestamp/aggregation gates not_attempted.” The following claims are not permitted: “externally validated,” “external benchmark,” “external replication,” “conditionally calibrated,” “globally optimal,” “verified bill saving,” “measured or validated Porto battery-aging cost,” “completed stochastic MPC,” or “general controller superiority.”

## Historical artifacts

The older manuscript, V2/V3 reports, 18-cell economics, price-aware baselines, tie-break runs, and daily-reset diagnostics are preserved in their original locations. They are historical protocol artifacts and must be cited with their own run path and limitations. They do not close the current external, tariff, unit, aging, or stochastic-MPC gates.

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
.venv/bin/python src/revision_receding_horizon.py
.venv/bin/python src/revision_origin_updated_baselines.py
```

The audit/diagnostic commands write only to `results/revision/` (plus
`revision/audit_physical.md`) and do not refit forecasts or overwrite
historical outputs. `build_omie_ledger.py` is the exception: it re-downloads
the manifest-listed raw OMIE files (hash-verified, cached outside the repo)
and rebuilds `data/external/omie_2023_price_ledger.csv`. A clean-checkout report
dated 2026-12-12 records 477 tests passed with the lockfile, smoke OK, regenerated
audit/diagnostic outputs byte-identical to committed artifacts (except the
`retrieved_utc` timestamp in `omie_ledger_stats.json`), and a receding-horizon
rerun reproducing adaptive/scenario/clairvoyant totals exactly while shifting
persistence by €0.004 (alternate LP optima at zero-price hours), with no
conclusion changed. This is the prior recorded result, not an independent pinned
replay in the current workspace. The current run returned 476 passed and one
`np.allclose` failure on an object-dtype Series under versions outside the lockfile;
installing the pinned set stopped because workspace disk space was exhausted.
The checked-in test XML and audit note remain unchanged and report 474 tests.
The failure cause and the 474/477 discrepancy remain unresolved; this test gate
requires a fresh complete run in a clean, pinned environment.

## Deep-fix plan (reviewer-critique response, 2026-12-12)

Ordered by value for Applied Energy. Each item states data needs, method, and the
acceptance criterion that closes it. Nothing below is closed until its criterion is met
and evidenced in the repo. Verification of the critique:
`revision/reviewer_critique_verification.md`.

### Closed or bounded in the 2026-12-12 revision round
- Complementarity — closed conditionally for the stated continuous LP (2026-12-12): Appendix C proves every optimum complementary, including the saturated-curtailment/zero-import corner, future SOC-ceiling contact, and shared-first-action scenario case. The input-domain audit records the cleaned-series minimum (0 EUR/kWh; 70 zeros), negative raw forecast anchors (minimum −0.123718895 EUR/kWh, all above the strict cutoff and clipped before optimization), and nonnegative inputs to all four LP policies over 8,569 origins. A −1 EUR/kWh counterexample falls below the theorem's cutoff. Delivered-path max min(c,d)=0 remains a separate empirical audit; out-of-domain prices and model variants remain outside the proof.
- Sensitivity bounds from existing artifacts (`results/revision/sensitivity_analyses.csv`):
  unit-scaling invariance vs fixed-battery exposure; OMIE period-shift repricing
  (−0.85% to +1.66%, ranking stable, gaps not); λ ∈ [0, 0.05] throughput/ranking;
  terminal-SOC inventory bound ≤ €0.21. These bound exposure; they do not close the
  unit, OMIE-mapping, or aging gates.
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

### 2. Forecast-driven receding-horizon experiment (forecast-to-control evidence) — DONE 2026-12-12 within proxy contract
- Completed as scoped, with two declared deviations from the ideal: trajectory
  completion by quantile interpolation across the frozen h=1/6/12/24 anchors
  (full h=1..24 panel was never exported), and scenarios comonotonic within
  variables / independent across variables. Panel 8,569 h (last 23 h dropped
  for anchor availability). Results: scenario €1,454.50 vs q50 €1,461.34
  (−€6.84, CI excludes 0), persistence €1,446.19 (best deployable),
  clairvoyant €1,428.09, no-battery €1,477.07. Manuscript Sec. 5.4.
  Remaining upgrade path: dependent-scenario generation from residuals and a
  full-horizon forecast export; not required to close the gate as scoped.
- Data: frozen quantile export (adaptive + boosted, h=1..24 panel already in
  `results/step2b/`); cleaned series; same battery/execution contract as Sec. 4.
- Method: scenario generation preserving temporal dependence (e.g., quantile-trajectory
  sampling with rank correlation from residuals, or conformal scenario bands); stochastic
  LP/MPC with first-action execution and realized feedback over the 8,592-hour panel;
  deterministic q50 MPC and rule/no-battery baselines under identical information sets;
  report realized modeled cost, regret vs clairvoyant bound, constraint violations,
  throughput, runtime. Pre-register scenario count, seed, and solver settings.
- Acceptance: realized-cost comparison with paired block-bootstrap intervals; no
  bill-saving language (market-price proxy only); artifacts + tests in repo. This closes
  "forecast-to-control evidence" only for the stated proxy contract, not retail bills.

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

### 5. Throughput-penalty sensitivity — bounded, not validated (2026-12-12)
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
  (`src/revision_aging_lambda_sweep.py`). Contrast intervals span zero by λ=0.03;
  scenario–persistence reverses at 0.05. Values ≥0.08 are model stress tests above
  the illustrative pack-only combinations, not source-derived Porto costs. The
  18-cell λ sweep remains bounded to its committed grid through 0.05.
- Still open: actual unit chemistry, temperature, replacement cost, and calendar/cycle
  split are unidentified; no validated aging model or unit-specific cost claim is allowed.

### 6. Retail tariff and settlement (only if bill claims are ever wanted)
- Data: building's actual tariff contract: energy price structure, network charges,
  taxes, demand charges, export remuneration, settlement interval.
- Acceptance: bill computation reproduced from contract terms; otherwise euro totals
  remain labeled market-price proxies permanently.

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
- **Battery parameter sensitivity — completed conditionally as a model stress test (2026-12-13); installed specification remains open.** The ten-case grid reports per-parameter 18-cell and receding-horizon results; the scenario-minus-q50 point estimate is negative throughout, but its 7-day interval spans zero at 7.2 kWh / 2.4 kW. The 18-cell A2B1C1–A1B1C1 contrast remains negative with 7-/14-day pointwise intervals excluding zero, conditional on the unverified A2 timing assumption. Neither result establishes the installed battery configuration, multiplicity-adjusted superiority, validated aging cost, or transfer beyond the single site-year. The source-manifest hash discrepancy remains open; aging is a separate workstream.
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
  `tests/test_revision_complementarity_proof.py`); the full pinned suite remains
  separately open under the reproducibility gate above.
- **Receding-horizon missing arms.** Add boosted-q50, seven-day-mean, and
  hour-by-season policies, ideally on a full h=1..24 export without quantile
  interpolation. Acceptance: persistence contrast decomposed into forecast
  quality vs trajectory-completion handicap; clairvoyant never called a bound.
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
