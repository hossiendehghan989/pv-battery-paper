# STEP2B probabilistic forecast design audit

**Scope.** Methodological design and project-input review only, completed 2026-10-26. The reviewed implementation is `src/step2b_core.py` and `src/step2b_run.py`, alongside the cleaned input and existing V3 artifacts. No source, main experiment, or result was edited or executed by this audit. STEP3 and controller work are out of scope.

## Overall verdict

**The target-aligned design is now substantially correct and runnable in principle, subject to the reporting and reproducibility controls below.** The core and runner implement the requested 1–24 h forecast panel, weekly chronological quantile boosting, causal empirical references, split/online CQR, exact quantile-function CRPS, randomized PIT, strict coverage reporting, and 7/14-day paired moving-block bootstrap. A new 195-case core test suite exercises the central causal and scoring invariants. No result is yet accepted from the still-running clean restart, and the final design must retain its empirical—not guaranteed—calibration framing.

## Verified target/origin contract

The project input has 8,760 unique consecutive hourly rows, from 2023-01-01 00:00 through 2023-12-31 23:00. The runner hard-checks this length and evaluates targets

\[
T=\{168,\ldots,8759\},\quad |T|=8{,}592,
\]

for every horizon \(h=1,\ldots,24\), with last observed origin \(o=t-h\). Thus each horizon is scored on the identical 8,592 targets (358 complete days × 24 targets). The earliest case is `(t=168,h=24,o=144)`. Its observed feature sources are within indices 0–144; the seven target-hour observations are exactly `0,24,...,144`. Therefore persistence `y[t-24]` and the causal seven-day same-hour mean \(\frac1{7}\sum_{k=1}^7 y_{t-24k}\) are available for every target/horizon. The runner emits issuance audits for this contract.

The supervised feature construction is causal: target-day lags are no later than the origin, rolling windows end at the origin, and target calendar variables are known at issue. The weekly fit/calibration split is chronological: fit labels end at `o-168`; calibration labels are later than fit labels and no later than the retrain origin. The calibration mask now also requires each calibration forecast's own historical origin to be at least `fit_end`; thus every label used to fit the fixed model was already observable at every split-calibration forecast issue. The first viable model fit is at origin 480; earlier forecasts use the logged empirical cold-start fallback rather than extra data.

## Methodological elements that are correctly implemented

- **Forecasts and baselines.** All 19 quantiles `.05:.05:.95` are fitted by horizon-pooled LightGBM models with legal `horizon` and target-calendar features. Persistence, seven-day mean, and a 90-day trailing target-same-hour empirical hour/season reference use observations at `t-24` or earlier and are therefore horizon-independent for a fixed target.
- **CQR timing.** At a successful weekly refit, CQR score buffers are reset from chronological split-calibration predictions that are disjoint from the model-fit labels. Thereafter only matured forecasts issued by the current model version add base-forecast scores; delayed forecasts from an earlier version are not scored into the new buffer. ACI feedback from matured final intervals persists across versions. This is a defensible hybrid split-CQR/online-ACI design, provided artifacts distinguish retrospective split-calibration records from sequentially issued forecasts.
- **Finite rank and nesting.** The 672-score window, `ceil((n+1)(1-alpha))` rank, explicit bounded rank clipping, alpha clipping, rank-clip counts, and post-CQR quantile monotonicity are implemented. The manifest appropriately says that dependence, adaptive alpha, rank clipping, and nesting prevent a universal finite-sample coverage guarantee.
- **Metrics.** Coverage is inclusive. 50/80/90 intervals are tested against ±3 percentage points for each variable × horizon. Pinball loss is calculated for all 19 quantiles. CRPS is analytic for the declared piecewise-linear inverse quantile function with constant `.05`/`.95` tails; a deterministic Dirac fixture gave `CRPS=|y-x|`. Generalized PIT correctly randomizes forecast atoms and is kept separate from inclusive coverage.
- **Dependence-aware comparisons.** Daily score arrays first average the 24 target times within each of 358 days, then use paired non-circular moving blocks of 7 and 14 days, exactly 1,000 seeded repetitions, and 95% percentile intervals. This uses paired forecast rows, not resampled overlapping hours.

**Run status.** The initial run was deliberately stopped to apply the split-calibration-origin correction and will be clean-restarted. No output from the stopped run is accepted as a STEP2B result.

## Material issues and limited practical fixes

1. **Signed CQR is the selected policy; document it precisely (material).** `coherent_cqr` accepts negative score radii. A simple ordered raw grid `0,...,18` with radius `-0.25` changes the raw 90% interval `[0,18]` to `[0.25,17.75]`; a radius `-10` collapses it to `[9,9]`. This is permissible under the selected **signed CQR adjustment** policy: negative radii may shrink raw intervals, while the nesting operation is outward only relative to the signed-adjusted intervals. The methodology and docstrings must say exactly that; they must not imply raw-interval-only widening. With rolling/serial scores, adaptive alpha, bounded rank clipping, signed adjustment, and nesting/post-processing, this remains an empirical coverage design with no universal finite-sample guarantee.

2. **Keep the requested all-three verdict, but label Dirac/tie behavior (material).** Persistence and seven-day mean are intentionally Dirac distributions (all quantiles equal). Their CRPS and pinball scores are valid, but their interval coverage is point-mass/tie behavior, not nominal interval calibration. The present all-three criterion is safe: a Dirac baseline has identical 50/80/90 coverage and therefore cannot satisfy the three disjoint ±3 pp bands simultaneously; the core test explicitly verifies this for a PV zero atom. Retain the requested `calibrated/not-calibrated` all-three criterion, clearly label the two models **Dirac point baselines**, and report tie/zero mass alongside every PV conclusion. PV has 4,046/8,760 exact zeros (load 4; price 70), so inclusive coverage may overcover at atoms and must not alone be represented as distributional calibration.

3. **Reproducibility is blocked by undeclared runtime dependencies.** The new files import `lightgbm` and `threadpoolctl`, while neither is in `requirements.txt` or `requirements.lock.txt`; the sandbox’s globally installed LightGBM 4.7.0 is not project provenance. Pin both dependencies (and the chosen LightGBM version), then preserve the already specified single-thread/deterministic settings before claiming a clean-environment run.

4. **Core test coverage is now strong; run it in the final clean suite before interpreting results.** `tests/test_step2b_core.py` contains 195 parametrized/actual tests. It covers every feature against future-label poisoning, every h=1..24 at earliest/latest target pairs, all scheduled retraining masks, causal baseline construction, Dirac CRPS, monotonic/non-negative quantiles, exact CRPS, randomized atom-PIT, bounded rank, ACI sign/bounds, nested final intervals, ±3 pp boundaries, non-circular paired blocks, and a small real-input fit/prediction poisoning check. The repaired calibration-origin condition is specifically asserted as `max(fit target) <= min(calibration origin)`. The inspected `29 passed` log predates this new suite; do not infer a fresh all-tests pass from that historical log. Run the full final clean suite and retain its output with the final results.

5. **Expose small but important CQR audit fields.** The runner records rank clips and empty-pair repairs, which is good. Also record the number of old-version matured scores skipped at each refit, the count of split-calibration versus online scores in each buffer, alpha-bound hits, and a clear definition of the median residual adjustment. This makes the statement “only matured prior forecasts after deployment” checkable rather than implicit.

## Evaluation and reporting rules to retain

The strict main-model gate is inclusive coverage in [47%,53%], [77%,83%], and [87%,93%] for nominal 50%, 80%, and 90%, respectively, **for every variable and every horizon** (216 point checks). Any failure is a failure. It is an empirical gate, not a simultaneous inferential or conformal guarantee.

Keep score tables separately for base boosted and final CQR quantiles; metrics must use the final coherent/physical forecast where the reported coverage is measured. Report fallback/no-score counts, mean and median width, rank clip/repair counts, and PIT histograms by variable/horizon. PIT uniformity statistics are descriptive under serial dependence; randomized PIT must never replace inclusive coverage.

The project’s price timestamps are timezone-naive and OMIE period/timezone/DST semantics remain unresolved. The history-only forecast experiment may proceed, but hour/calendar effects and any day-ahead publication interpretation inherit this limitation; STEP2B does not close the price-provenance gate.

## Relationship to existing V3 artifacts

The prior `src/v3_probabilistic.py` is not STEP2B: it has one target-time row rather than target × horizon issuance records, only q10/q50/q90, a three-quantile trapezoidal CRPS approximation, a fixed residual interval assembled after the full table, and a test that only checks the existence of a 90% coverage field. It should remain a weak-diagnostic historical artifact and not be relabelled as a calibrated forecast result.

**Reviewed evidence:** `data/cleaned_2023_hourly.csv`, `src/step2b_core.py`, `src/step2b_run.py`, `src/v3_probabilistic.py`, `tests/test_v3_components.py`, `requirements.txt`, `requirements.lock.txt`, `README.md`, `data/external/column_dictionary.md`, and `paper/submission_gates.md`.
