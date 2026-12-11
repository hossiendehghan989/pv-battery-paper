# Baseline reproduction

A clean virtual environment was built under `v5/.venv` from the supplied `requirements.lock.txt`. The historical project files were not edited. Pytest wrote its JUnit XML only to `v5/baseline/full_tests.xml`.

## Environment and test outcome

Python was 3.12.3. The canonical cleaned-input SHA-256 reproduced exactly as `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`.

The complete supplied test suite completed with **474 passed, 0 failed, 0 errors, and 0 skipped** in 42.483 seconds. Compilation of `src/` and `tests/` completed successfully. The run emitted 60 Pandas 4 deprecation warnings: `DatetimeIndex.dayofweek` and `DatetimeIndex.dayofyear` in `src/step2b_core.py`. These warnings do not change the test result, but v5 code must use the replacement accessors.

## Audit boundary

This fresh run establishes that the supplied repository and its declared dependencies can execute its existing tests. It does not itself refit forecasts, re-optimize a controller, resolve source/timestamp semantics, or establish external validity. An independent numerical check of the frozen forecast export and serialized trajectories was completed by `v5/code/verify_baseline.py`; the results are in `baseline_metrics.json`.

## Artifacts

- `baseline_run.log`: command output, version listing, test run and compile step.
- `full_tests.xml`: JUnit result written outside historical `results/`.
- `pip_install.log`: dependency installation log.
- `baseline_metrics.json`: independent frozen-artifact check produced by `v5/code/verify_baseline.py` without changing historical inputs.

## Independent frozen-artifact check

The v5 checker independently recomputed all **36** selected-horizon inclusive coverage checks from the frozen quantile export. All satisfy the declared ±3 percentage-point criterion, and the largest absolute deviation is **2.385940 percentage points**. It also read the 18 serialized LP trajectories, verified 8,592 rows and common inputs per cell to an absolute tolerance of 1e-12, and found every serialized solver status `optimal`. The largest balance and SOC-transition residuals were **1.776×10⁻¹⁵ kWh** and **2.220×10⁻¹⁶ kWh**, respectively. This is a read-only confirmation of the supplied artifacts, not a new optimization.
