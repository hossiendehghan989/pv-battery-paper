# Computational reproducibility review

## Scope

This note audits computational reproducibility only. It does not refit the forecasting models, rerun the economic 18-cell ablation, fetch external raw data, or validate aging, stochastic MPC, authorship, or external-site claims. Existing numerical artifacts are treated as read-only.

## Environment and inputs

The review used the pre-existing environment at `/home/ubuntu/article_review/venv/bin/python` and did not install or upgrade packages. The run was performed from the working copy root:

`/home/ubuntu/article_review/solar_battery_project_final`

Declared scientific dependencies are pinned in `requirements.txt`; the complete lock context is in `requirements.lock.txt`. The selected installed versions are recorded in `results/revision/environment_versions.txt`: Python 3.12.3, NumPy 2.5.4, pandas 3.1.0, SciPy 1.18.1, matplotlib 3.11.2, Pyomo 6.10.1, HiGHS Python bindings 1.15.1, pytest 9.1.1, LightGBM 4.7.0, scikit-learn 1.9.1, and threadpoolctl 3.7.0.

The canonical cleaned input was not modified. Its SHA-256 at review was:

`data/cleaned_2023_hourly.csv` — `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`

The existing physical-input manifest provides the corresponding artifact paths and hashes for the reviewed numerical outputs.

## Executed checks

The required complete suite was run with:

```bash
/home/ubuntu/article_review/venv/bin/python -m pytest -q tests \
  --junitxml=results/revision/full_tests.xml
```

The fresh outputs are:

- `results/revision/full_tests.log`
- `results/revision/full_tests.xml`

Result: **474 passed; 0 failed; 0 errors; 0 skipped; 60 warnings; 42.09 seconds** in the final `make review-audit` run. The warnings are pandas API deprecation warnings from `src/step2b_core.py` (`dayofweek` and `dayofyear` accessors); they did not change the result and are not test failures.

A non-destructive syntax check also passed:

```bash
/home/ubuntu/article_review/venv/bin/python -m compileall -q src tests
```

## Review-only entry points

The Makefile now contains two review-scoped targets:

```bash
make review-test PYTHON=/home/ubuntu/article_review/venv/bin/python
make review-audit PYTHON=/home/ubuntu/article_review/venv/bin/python
```

`review-test` writes only `results/revision/full_tests.log` and `results/revision/full_tests.xml`. `review-audit` runs that test target, then checks Python compilation and that the JUnit aggregate reports zero failures, errors, and skips. Neither target invokes forecasting, optimization, external fetching, packaging, or the historical `all`, `ablation`, `step2b`, or `step3b` pipelines.

## Path and packaging observations

Tests derive the project root from `Path(__file__).resolve().parents[1]`; they do not require the working directory to be named `solar_battery_project_v2`. Source modules similarly derive their root from their own file location. The historical basename is documented in the README for compatibility, but no basename workaround was needed and no failure was hidden.

The ZIP implementation in `src/v4_package_zip.py` uses the resolved project root, stores files under the actual root directory name, and excludes caches, virtual environments, raw external inputs, nested ZIPs, and other explicitly omitted payloads. Its existing packaging tests passed as part of the 474-test run. This review did not build a new submission ZIP.

## Reproducibility conclusion

The repository is computationally reproducible at the level exercised by its committed tests and existing artifacts: the full suite passed in the pinned shared environment, source/test compilation passed, and no genuine code defect required correction. Reproduction of the complete historical forecast or economic runs remains a separate, potentially long computation and is intentionally outside this audit. External raw data and blocked evidence gates remain governed by the project’s existing manifests and reports.
