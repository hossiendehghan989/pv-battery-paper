# Terminal-inventory audit v2 — 24-hour planning-boundary sensitivity

## Finding

A separate sensitivity re-solved the frozen-v3 rolling-horizon plans with one changed assumption: in every 24-hour LP, each deterministic or scenario trajectory must end at that plan's origin SOC, \(S_H=S_0\). Forecasts, objective, battery parameters, constraints other than the terminal bound, lexicographic tie-break, first-action-only execution, and hourly re-solving were held fixed. The experiment tests sensitivity to a cyclic *planning boundary*. It does not establish that this is the correct real-world valuation rule.

The panel contains 8,568 hours over 357 complete days, from 2023-01-08 00:00 through 2023-12-30 23:00. The run validated 68,544 LP plans and 231,336 per-scenario terminal checks; the maximum planned-terminal equality residual was 0 kWh against a 1e-7 kWh tolerance. The 48-hour no-write smoke passed 384 plans and 1,296 scenario checks. The completed-run verifier confirmed the final bundle, current source/input hashes, and protected snapshots; the frozen-v3 manifest and pre-existing sensitivity outputs/checkpoints were unchanged.

## Realized inventory and modeled-cost changes

Only each plan's first action executes. The next hour starts from the realized SOC and solves a new plan. Consequently, imposing equality on every plan does not make the realized trajectory year-end-neutral.

| Policy | Frozen-v3 proxy (€) | Terminal-balanced proxy (€) | Change (€) | Terminal-balanced end SOC (kWh) | Change from 1.2 kWh (kWh) |
|---|---:|---:|---:|---:|---:|
| no_battery | 1477.033705 | 1477.033705 | +0.000000 | 1.200000 | +0.000000 |
| target_hour_persistence_det | 1446.450071 | 1446.563967 | +0.113896 | 0.240000 | -0.960000 |
| origin_persistence_det | 1477.022937 | 1477.033701 | +0.010764 | 1.199947 | -0.000053 |
| seven_day_mean_det | 1441.491041 | 1441.491041 | +0.000000 | 0.240000 | -0.960000 |
| hour_season_empirical_q50_det | 1443.978897 | 1443.978897 | +0.000000 | 0.240000 | -0.960000 |
| boosted_q50_det | 1448.751960 | 1448.898734 | +0.146774 | 0.240000 | -0.960000 |
| adaptive_q50_det | 1448.930084 | 1448.960616 | +0.030532 | 0.240000 | -0.960000 |
| adaptive_scenario | 1448.446768 | 1450.447834 | +2.001066 | 0.240000 | -0.960000 |
| clairvoyant_det | 1428.053794 | 1428.044707 | -0.009087 | 0.240000 | -0.960000 |

Seven of the eight modeled battery paths still end at the 0.24 kWh lower bound; origin persistence ends at 1.199947 kWh. The no-battery path remains exactly unchanged from v3, but its constant 1.2 kWh SOC is a nonphysical ledger placeholder—not a matched no-battery inventory endpoint. The modeled-cost differences are not savings.

## Paired uncertainty and interpretation

The existing paired, non-circular moving-block bootstrap used 5,000 replicates at 7- and 14-day block lengths. Its max-|t| intervals are simultaneous within each of the nine same-policy cost-change and 11 policy-contrast-change families, separately by block length; there is no adjustment across families or block lengths. All nine same-policy cost-change simultaneous intervals include zero at both lengths. Contrast changes are not uniformly negligible: 4/11 simultaneous intervals exclude zero at 7 days and 3/11 at 14 days. These are conditional temporal-block intervals for this one site-year and the frozen forecast paths—not cross-site/year inference or training, model-selection, or forecast-generation uncertainty.

One illustrative contrast shows why the boundary assumption matters. The point estimate for adaptive-scenario minus adaptive-q50 modeled cost changes from -€0.483316 under frozen v3 to +€1.487218 under this sensitivity. The direct terminal-balanced contrast's max-|t| interval still includes zero at both lengths: [-€2.339664, +€5.314101] (7 days) and [-€2.021716, +€4.996153] (14 days). The estimated *change in that contrast* is +€1.970534, with simultaneous intervals [+€0.029117, +€3.911952] and [+€0.070078, +€3.870991], respectively. These are distinct estimands: a nonzero change between planning-boundary assumptions does not make the direct terminal-balanced controller contrast nonzero.

The diagnostic does not price initial or terminal stored energy, prove a physical inventory match against no battery, or establish a retail bill. PV/load scale and interval semantics, the installed battery and aging cost, tariff/settlement terms, and the actual-bill gate remain unresolved. The published frozen-v3 result remains the v3 result; this versioned sensitivity does not replace or rewrite it.

## Provenance and reproduction

- Frozen-v3 manifest SHA-256: `15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3`.
- Terminal-balanced final manifest SHA-256: `d4c3fcab1b6133ab34a0270773c2ff1cd2d480496b5c016c654790424f3495ad`.
- Final analysis and machine-readable outputs: `results/revision/receding_horizon_full_horizon_v3_terminal_balanced_v1/final/`.
- Runner and focused tests: `src/revision_receding_horizon_full_horizon_v3_terminal_balanced.py` and `tests/test_revision_receding_horizon_full_horizon_v3_terminal_balanced.py`.
- From a clean checkout with the pinned baseline and an unused versioned output namespace, run `--preflight-only`, then `--smoke`, then `--run-full`. Resume only an interrupted run with `--resume`; on this completed run, `--resume` validated the bundle and protected snapshot without re-optimizing.
- The earlier read-only audit remains unchanged at `results/revision/terminal_inventory_audit_v1/audit.md`.

## Numerical solver tolerance and focused tests

The largest primary-objective gap was 1.383391179e-9 EUR per plan. The configured nominal absolute tolerance was 1e-9 EUR; the runner's declared acceptance cap adds a 1e-9 EUR primary-gap check margin and 1e-12 EUR numerical allowance, for 2.001e-9 EUR total. The recorded maximum passes that rule. The maximum first-action nonanticipativity gap was 2.792904796e-16 kW. The combined focused frozen-v3 baseline, existing battery-sensitivity, and terminal-balanced test set passed: 30 tests in 3.04 seconds with installed dependencies and caches disabled. The full repository lockfile suite was not rerun in this space-constrained environment.

A final expanded focused check covered all five `test_revision_receding_horizon_full_horizon_v3*.py` modules (the frozen-v3 baseline, battery-sensitivity v1/v2/v3, and terminal-balanced tests): 38 passed in 4.46 seconds with Python bytecode and pytest cache writes disabled. The full repository lockfile suite remains unrerun.
