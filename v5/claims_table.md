# Claims table

| Claim | Evidence | Status for use | Required wording / boundary |
|---|---|---|---|
| The supplied baseline test suite reproduces in a fresh environment. | `baseline/full_tests.xml`, `baseline/baseline_run.log` | Supported | 474 passed; 0 failed/error/skipped; 60 non-fatal deprecation warnings. |
| The frozen selected-horizon coverage artifacts reproduce. | `baseline/baseline_metrics.json`, `code/verify_baseline.py` | Supported within historical scope | All 36 selected pooled checks meet the supplied ±3 pp rule; this is not conditional calibration. |
| The 18 historical LP trajectories satisfy serialized accounting checks. | `baseline/baseline_metrics.json` | Supported as read-only audit | Every cell has 8,592 rows and serialized `optimal` status; this is not a new optimization or global optimum result. |
| A complementarity-enforcing common-first-action MPC engine exists in v5. | `code/dispatch_mpc.py`, `results_mpc_tests.xml` | Supported as software functionality | 5 synthetic unit tests pass after interval-aware execution remediation. It is not a completed empirical controller study. |
| Seven external candidates were screened under the frozen criteria. | `external_research/site_gate_research_matrix.csv`, candidate reports | Supported | 49 candidate–gate assessments were retained. |
| At least one external site-year is eligible. | `external_research/site_gate_research_matrix.csv` | Refuted for this screen | Zero `eligible_candidate`; zero `eligible`. |
| Multi-site or external validation is complete. | No eligible cohort; `STOP_RULE_DECISION.md` | Forbidden | Do not claim it. |
| Forecast quality has been shown to improve realized dispatch cost. | No confirmatory forecast-to-control results | Forbidden | Do not claim it. |
| Stochastic MPC was empirically completed on eligible data. | Only generic synthetic software tests | Forbidden | Do not claim it. |
| Euro outcomes are verified retail bill savings. | Retail settlement/price-data gates unresolved | Forbidden | Do not claim it. |
| Battery ageing is validated. | No cited/validated ageing model executed | Forbidden | Do not claim it. |
| This ZIP is an Applied Energy-ready manuscript submission. | `STOP_RULE_DECISION.md`, `ACCEPTANCE_AUDIT.md` | Refuted | The target path is paused pending a new eligible cohort and confirmatory study. |

This table supersedes any tempting interpretation of code presence, historical output or a successfully passing software test as fresh empirical evidence.
