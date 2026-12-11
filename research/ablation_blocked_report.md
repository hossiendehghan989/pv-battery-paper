# Ablation quality-gate stop report

**Status:** blocked before scientific reporting

The requested three-axis ablation was implemented in `src/information_value_ablation.py` and its unit tests were added under `tests/`. The full run reached the reproduction assertion and was intentionally stopped because the required reference-cell reproduction did not pass.

## Failed reproduction gate

The required reference cell is `A1B1C1` (history-only price, current-hour PV/load nowcast, seven-day mean future PV/load). The prompt requires this cell to reproduce the existing information-value result of **1439.9041 EUR** within tolerance.

| Cell | Existing reference (EUR) | New constrained formulation (EUR) | Difference (EUR) |
|---|---:|---:|---:|
| A1B1C1 | 1439.9041 | 1439.3372676823 | -0.5668323177 |

The assertion tolerance is 0.05 EUR, so the gate failed by a material amount relative to the required criterion. The run was not allowed to continue to bootstrap intervals, degradation sensitivity, price robustness, seasonal analysis, or manuscript updates.

## Why the new formulation is not silently accepted

The new ablation formulation intentionally adds two physical constraints that are absent from the legacy `src/information_value_experiments.py` formulation:

1. `curtailment_t <= PV_t`;
2. `charge_t + discharge_t <= P_MAX` as a continuous no-simultaneous-operation constraint.

The new implementation also records energy-balance/SOC residuals and solver statuses. The partial run produced optimal solver status for every completed trajectory and numerical balance/SOC residuals near machine precision, but that does not resolve the reference mismatch.

The discrepancy therefore cannot be removed by changing the expected number or relaxing the assertion. The legacy result and the physically constrained ablation are not yet protocol-equivalent. Possible causes include the legacy relaxation, deterministic tie-breaking, or another subtle difference in forecast/action execution. This must be isolated with a controlled single-cell audit before any headline results are reported.

## Partial artifacts

The files in `results/information_value_ablation/` are **intermediate only**. They must not be cited as the completed 18-cell ablation because the quality gate stopped before all downstream analyses were generated.

## Required next action

Run a focused, hour-level differential audit between the legacy solver and the constrained solver for `A1B1C1`, identify the first divergent action and the active constraint causing it, then choose and document one of the following scientifically explicit paths:

- preserve the legacy formulation for exact reference reproduction and report its physical-relaxation limitation; or
- preserve the corrected formulation, update the reference protocol/results through a formally approved baseline change, and clearly state that exact legacy reproduction is impossible.

No manuscript tables, claims, or final ZIP should treat this ablation as complete until that decision is made and the full quality-gate suite passes.
