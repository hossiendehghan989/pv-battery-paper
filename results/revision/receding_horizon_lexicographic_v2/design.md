# Receding-horizon baseline v2: deterministic lexicographic first actions

This versioned replay leaves the original `receding_horizon_*` files and solver unchanged. It uses the same 2023 input series, frozen forecasts, policies, 24-hour horizon, scenario construction, execution rule, market-price proxy, and throughput coefficient as the historical design.

The original objective is capped at τ=max(1e-09 EUR, 1e-12×|f*|) above its optimum per plan. The final reported primary gap is checked against τ plus HiGHS' configured 1e-09 EUR primal-feasibility tolerance. The solver then minimizes executed first-step c+d and minimizes first-step c while keeping c+d within ±1e-08 kW of its stage-two minimum. The selected action is executed and the model is re-solved at the next hour. This is numerical lexicography with explicit objective/action tolerances, not exact symbolic lexicography. HiGHS is constrained to one thread with a fixed seed; the SciPy linear-programming implementation is version-pinned separately in the manifest.

## Results

| Policy | Total modeled proxy cost (€) | Terminal SOC (kWh) | Max energy residual (kWh) | Max SOC residual (kWh) |
|---|---:|---:|---:|---:|
| no_battery | 1477.0713268300 | 1.2000000000 | 1.78e-15 | 0 |
| persistence_det | 1446.4876927679 | 0.2400000318 | 1.78e-15 | 4.44e-16 |
| adaptive_q50_det | 1461.7147200869 | 0.2400001284 | 1.78e-15 | 4.44e-16 |
| adaptive_scenario | 1454.5004548121 | 0.2400001493 | 1.78e-15 | 4.44e-16 |
| clairvoyant_det | 1428.0914155346 | 0.2400000264 | 1.78e-15 | 4.44e-16 |

Solver calls: 34276; maximum observed primary-objective gap after tie-breaking: 1.12e-09 EUR per plan; maximum first-action non-anticipativity gap: 5.55e-16 kW.

The scenario intervals are paired circular 7-day hourly moving-block intervals with 2,000 replicates and seed 20261212; they are not multiplicity-adjusted. Battery parameters and price/throughput objective retain the original conditional interpretation; no hardware specification or bill-saving claim is inferred.

## Provenance

Historical files were byte-identical before and after generation: `True`.

Input hashes and output hashes are recorded in `manifest.json`.
