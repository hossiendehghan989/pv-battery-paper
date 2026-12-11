# V4 staged continuation changelog

This file tracks the staged continuation. Earlier result folders remain intact in the working tree; deliverable ZIPs omit raw external source data, runtime checkpoints, and other nonessential duplication as documented in each step manifest.

## Step 1 — package, documentation and baseline-comparison cleanup (2026-10-26)

- Updated `README.md`, `paper/manuscript_full_draft.md`, `paper/cover_letter_draft.md`, `paper/submission_gates.md`, `PROJECT_CHECKLIST.md`, `CHANGELOG_V3.md`, `CHANGELOG_ABLATION.md`, and the current/historical research summaries to agree on status and command paths.
- Corrected the hindsight daily price-ranking comparison: it is compared with information-matched A2/A3 cells only (€7.79 above A2B0C1 and €11.01 above A2B1C1). The history-only rolling-percentile and two-threshold rules remain the deployable baselines (43.3% and 48.0% of modeled headroom); all values remain conditional.
- Recorded the V3 scope accurately: 140 tie-break jobs (7 selected cells × 20 variants), 24 price-series/cell sensitivity runs, 26 references checked (19 verified, 6 corrected, 1 misattributed), forecast diagnostics present but under-covered, zero additional passing site-years, no sourced aging model, and no scenario-based stochastic MPC.
- Current test count is 23 passing; the former V2 18-test and original V3 22-test entries are preserved as historical run records rather than current status.
- Added `data/external/` review assets: source/data manifest with SHA-256 and license fields, a column dictionary, a 20-line cleaned-CSV sample, and an itemized manifest of omitted raw Zenodo/OMIE source files. Raw workbooks and raw daily OMIE files are intentionally not included in the Step 1 ZIP.
- Added a 140-row SHA-256 manifest for V3 per-job checkpoints; the review ZIP consolidates their analytical outputs in `results/v3_tiebreak/variant_costs.csv` and omits the JSON checkpoint directory and stale runner PID files. Forecast table over 1 MB is packaged as `.csv.gz`; the generating code now writes gzip CSV.
- QA commands were run in a disposable project copy to protect included results. Exact status, output, and the test/smoke run are recorded in `results/v4/step1_command_verification.log`; the short report is `results/v4/STEP1_REPORT.md`.

### Remaining open gates

The source-confirmed PV/load scale, OMIE timestamp/period/timezone/DST contract, calibrated probabilistic forecasts and dependent-scenario stochastic MPC, at least three fully passing external site-years, sourced aging, extreme-condition analysis, full tariff specification, final clean `make all`, journal formatting and author approval remain open. No manuscript submission, email or publication has occurred.

## Step 1b — verified external-source recovery and ZIP hygiene (accepted; 2026-10-26)

- Added `src/v4_fetch_external.py` and `make fetch-external` to restore the two Zenodo workbook paths and 362 OMIE daily files from their public download endpoints. Every file is checked against both manifest byte count and SHA-256 before atomic placement; malformed paths/manifests, hash mismatches, and corrupt existing files fail loudly.
- Added offline parser/URL tests and ZIP-policy tests. The project ZIP builder `src/v4_package_zip.py` (invoked with `make step2-zip`) excludes `__pycache__`, Python bytecode, test/lint caches, virtual environments, partial downloads, nested ZIPs, and omitted raw data. `.gitignore` covers local runtime artifacts as well.
- README documents the fetch prerequisite for `src/v3_price_sensitivity.py`, `src/final_gate_experiments.py`, and `src/v2_time_unit_audit.py`.
- Detailed historical execution and verification status: `results/v4/STEP1B_REPORT.md`. The user accepted this as STEP1b, not STEP2.

## Step 2b — target-aligned probabilistic forecasts (2026-10-26)

- Five models evaluated on exactly the same 8,592 target hours at each horizon 1..24 for PV/load/price. All 19 quantiles q=.05:.05:.95 are scored, with inclusive 50/80/90 coverage, width/sharpness, exact declared-IQF CRPS, pinball, reliability and generalized randomized PIT.
- Weekly LightGBM quantile fits use lagged features and strictly chronological fit/split-calibration separation. Each historical calibration origin is after or equal to the fixed-model fit-label cutoff. Adaptive CQR receives only matured feedback; current-model score buffers exclude old-model delayed predictions. Cold-start fallback is explicit and no evaluation target is lost.
- All 72 primary adaptive-CQR variable/horizon verdicts pass ALL three coverage checks within +/-3 pp. This is an empirical central-coverage gate, NOT a conditional/distributional/future guarantee; PV PIT and point-prediction tradeoffs remain explicit.
- Paired non-circular moving-block 7/14-day, 1,000-replicate percentile intervals compare every other model with persistence and the seven-day mean on the same 358 target days.
- Actual pytest evidence: 460 passed, zero failure/error/skip; 29 prior, 195 core and 236 output/engine cases. There are 60 pinned-pandas deprecation warnings. Every real retrain (156 events) and each feature have leakage tests, plus real rolling-engine future-poison checks.
- Background run produced weekly atomic restart checkpoints and hash/time manifests. Bulky forecasts/fitted restart files stay outside ZIP; processed four-column input is unchanged in model values. Raw duplicate columns, source workbooks, raw OMIE files and raw head20 sample are omitted. ZIP builder enforces 25,000,000 bytes.
- Exact review entry point: `research/REVIEW_PACKAGE_step2b.md`; report: `results/step2b/REPORT.md`; methods: `research/STEP2B_METHODS.md`. STEP3 and controller/economic reruns were NOT started. Earlier gate snapshots are historical; only the empirical forecast gate is superseded.

## Step 2c — post-processing addendum and STEP 3 gate preflight

- By explicit user authorization, replay the frozen STEP 2b code/config/seed/lock/input in a separate checkpointed directory solely to restore three forecast arrays omitted from the ZIP. Compare each generated NPZ SHA-256 with the original completion manifest and record exact match/mismatch; never overwrite the original aggregate STEP 2b tables. NPZs remain outside the ZIP.
- Post-process the original adaptive-CQR arrays only: PV-positive versus exact-zero inclusive coverage for selected nominal levels/horizons; independent 19-quantile CSV.GZ for horizons 1/6/12/24 and all 8,592 targets; all 72 PIT KS distances; and corrected PV verdict language. No new parameter/model is introduced.
- Added STEP 3 external-site-year protocol, 7-candidate gate registry and deterministic no-model preflight. Current eligible external site-years: 0 of target 3; no external prediction/optimization/economic run is made.
- Extended `.gitignore` and package policy to exclude future `data/external_sites/raw/`; tests guard the exclusion. Full test count and final archive bytes are recorded in the STEP 3 delivery report.

## Step 3b — actual external-data and price-gate audit (2026-10-26)

- Downloaded the real OPSD 60-minute household file (15,654,559 bytes; SHA-256 `15956440b27465686eae2abf5895cbc3dab80f934a891bcb2f4f944428e97d60`) and official OPSD time-series file (130,339,665 bytes; published SHA-256 `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8`) only under `data/external_sites/raw/`; both are excluded from Git and ZIPs.
- Performed a streaming raw-file audit. `DE_KN_residential6` in UTC 2017 has 8,760 nonmissing, nonnegative, non-interpolated import/export/PV records, no UTC duplicate/gap, and CET/CEST timestamps resolving to the same UTC instants. Gross load is explicitly `import + PV - export`; grid import was not called household load.
- Tested the price path rather than presuming it. In the checksum-verified time-series file `DE_LU_price_day_ahead` is blank in all 8,760 2017 hours. The confirmed public SMARD 4169 hourly index begins in October 2018, and direct ENTSO-E A44 access without a token returned HTTP 401 `Authentication failed.` Every attempt URL/status/hash/error is in `results/step3b/evidence/price_source_attempts.jsonl`.
- Replaced every registry `unverified` status with evidence-backed `pass`/`fail` or an explicit `not_attempted` reason. No candidate passes all seven gates: OPSD fails same-year price; PTProsumer fails gross-load and isolated-market price; NREL and Ausgrid fail structural market-price gates; UKPN lacks paired load; Pecan Street fails coverage/license; Estonia has two deliberately not-attempted raw-data gates.
- Because eligible external site-years are 0 of the target 3, no 18-cell external ablation, stateful/rolling/two-parameter baseline, per-site block bootstrap, pooled clustered inference or tie-break solve was run. `results/step4/STEP4_BLOCKED.md` records that STEP 4 was not invented or started.
- Review entry point: `results/step3b/REVIEW_PACKAGE_step3b.md`; compact manifest: `results/step3b/manifest.json`; package command: `make step3b-zip`.
