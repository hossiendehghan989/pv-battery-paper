# Forecast-driven receding-horizon experiment — design and results

Revision-round experiment closing the forecast-to-control evidence gap under
the declared market-price proxy contract. Code:
`src/revision_receding_horizon.py` (run from repo root:
`python3 src/revision_receding_horizon.py`). Inputs are existing artifacts
only: `data/cleaned_2023_hourly.csv` and the frozen adaptive-CQR quantile
export `results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz`.
No refitting, no external data. Runtime ≈ 3.5 min on the project VM.

## Design (fixed before running)

- Execution panel: hours t = 168..8736 (8,569 hours). The common forecast
  panel ends at target 8759; the last 23 hours are dropped because a 24-step
  plan issued at origin t−1 needs the h=24 anchor target t+23. All policies
  share the panel, initial SOC 1.2 kWh, and the Section 4 physical contract
  (2.4 kWh, 2.4 kW, η = 0.95, SOC ∈ [0.24, 2.16] kWh, terminal planned
  SOC ≥ 0.24 kWh, λ = 0.01 €/kWh, no-export discharge clipping).
- Trajectory completion: the frozen export has horizons 1/6/12/24 only
  (plan steps k = 0/5/11/23). Intermediate steps are linear interpolation of
  each quantile level across k, clipped at zero, re-sorted. Declared
  construction; a limitation (interpolation smooths intra-day structure).
- Policies: no_battery; persistence_det (previous-day same-hour actuals);
  adaptive_q50_det (deterministic LP on interpolated q50); adaptive_scenario
  (two-stage stochastic LP, 20 stratified quantile-trajectory scenarios,
  comonotonic within each variable, independent pairing across variables,
  common executed first action, scenario recourse thereafter);
  clairvoyant_det (realized future values; finite-horizon comparator, not a
  bound). Seed 20261212.
- Realized modeled cost: Σ π_t g_t + λ Σ (c_t + d_t). Market-price proxy,
  never a bill saving. Uncertainty: paired circular block bootstrap of
  hourly cost differences, 7-day blocks, 2,000 replicates.

## Results (modeled proxy totals, 8,569 h)

| Policy | Total (€) | Throughput (kWh) | Grid import (kWh) | Curtailment (kWh) |
|---|---:|---:|---:|---:|
| no_battery | 1,477.07 | 0.0 | 16,297.78 | 1,012.15 |
| persistence_det | 1,446.19 | 1,842.4 | 16,181.64 | 802.54 |
| adaptive_q50_det | 1,461.34 | 1,231.1 | 16,222.07 | 874.30 |
| adaptive_scenario | 1,454.50 | 1,055.7 | 16,131.17 | 792.40 |
| clairvoyant_det | 1,428.09 | 1,847.8 | 16,085.78 | 706.41 |

Paired differences (total €, 95% block-bootstrap CI):
scenario − q50 = −6.84 [−9.28, −4.35]; q50 − persistence = +15.15
[12.00, 18.46]; scenario − persistence = +8.31 [5.32, 11.44];
scenario − no_battery = −22.57 [−27.90, −17.62];
persistence − no_battery = −30.88 [−35.25, −26.26];
clairvoyant − scenario = −26.41 [−30.01, −23.20].

Feasibility: max |energy-balance residual| = 1.8×10⁻¹⁵ kWh for every policy;
max min(c,d) = 0; SOC stays inside [0.24, 2.16] kWh; all battery policies
end at SOC 0.24 kWh, so end-inventory differences do not drive the ranking.

## Interpretation (bounded)

The probabilistic layer has real decision value over its own median
(−€6.84, CI excludes zero) at lower throughput. But neither adaptive
variant beats persistence scheduling on this panel: the previous-day
trajectory preserves price/PV/load shape and cycles the battery roughly
1.7× more than the scenario policy. Forecast-score improvements therefore
do not transfer automatically into realized proxy-cost improvements — the
paper's central procedural point, now with direct forecast-to-control
evidence. Caveats: interpolated trajectory completion may handicap the
adaptive variants; scenarios are comonotonic within variables and
independent across variables; one site-year; proxy prices; unsourced λ.
This closes forecast-to-control evidence only for the stated proxy
contract. It is not a bill-saving result and not general controller
superiority evidence.
