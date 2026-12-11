# PV–battery v5 research upgrade

This directory is a new v5-only research branch inside the supplied internal review package. It is **not** self-contained: its baseline verifier intentionally depends on the parent project’s immutable historical inputs. `provenance/historical_inputs_sha256.txt` records their hashes before v5 development.

## What is established

A fresh environment built from the supplied lockfile ran the historical suite with 474 passed tests, zero failed/error/skipped, and 60 non-fatal Pandas deprecation warnings. `code/verify_baseline.py` independently reproduces the frozen 36 interval-coverage checks and reads all 18 delivered LP trajectories without writing to historical results. The v5 MPC core uses MILP binary charge/discharge modes and a shared first action in its stochastic formulation; its five synthetic unit tests pass after Reviewer-2 remediation.

## What is not established

The completed external screen has **zero** protocol-eligible site-years, so v5 has not run a confirmatory held-out multi-site forecast/control experiment, validated a retail bill or ageing model, or created a submit-ready article. The original Porto data are explicitly ineligible for v5 external-confirmatory evidence because their source unit and timezone/market-period semantics remain unresolved. These boundaries are binding.

## Contents

- `CONTRIBUTION.md`, `DECISIONS.md`, `PREREGISTRATION.md`: scientific design and frozen decisions.
- `PROMPT_REVIEW.md`: independent expert critique of the user-supplied master prompt.
- `baseline/`: fresh test output and read-only numerical verification.
- `external_research/`: candidate data-source evidence and gate matrix.
- `schema/` and `data_cards/`: input contract, template and site evidence.
- `code/`: v5-only verification and MPC code.
- `ACCEPTANCE_AUDIT.md`: claim-by-claim status against the master prompt.
- `FINAL_REPORT.md`, `REVIEWER2_REPORT.md`, and `RESPONSE_PLAN.md`: final decision, independent review and remediation record.

## Reproduce the currently completed checks

```bash
cd v5
python -m pytest -q code/test_dispatch_mpc.py
python code/verify_baseline.py
```

These commands require the parent project’s historical input folders. `requirements-v5.lock.txt` records the fresh runtime and includes pvlib 0.16.1.
