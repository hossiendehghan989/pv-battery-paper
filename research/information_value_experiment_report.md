# Information-Value and Corrected Stateful Experiment Report — historical pre-V3 snapshot

> This report documents an earlier experiment state. V3 later added selected-cell tie-break, price-series sensitivity, forecast diagnostics and 26-reference bibliographic verification. Forecast diagnostics remain miscalibrated and no stochastic MPC is claimed. Use `v3_one_page_summary.md` for current status; 23 tests passed on 2026-10-26.

## Scope

This report documents a new, reproducible experiment family on the same cleaned 2023 dataset, converted raw/1000 scale, 2.4 kWh battery, 0.01 EUR/kWh throughput proxy, 8,592 evaluation hours, and SOC-lower-bound-only terminal rule. It does not replace the earlier final-gate outputs.

The experiment separates policy performance from information access:

- **Oracle:** realized future PV, load, and price are available to the 24-hour LP. This is a benchmark upper bound, not an implementable controller.
- **Nowcast-aligned LP/MPC:** current-hour realized PV/load are available for the first action, while future PV/load use the seven-day historical mean and price remains history-only. This aligns the controller's current-hour information with the rule-based policy without giving it future realized information.
- **Persistence:** previous-day same-hour PV/load forecast, with history-only price.
- **Seven-day mean:** preceding seven observed days by hour, with history-only price.
- **Corrected stateful day-ahead:** realized SOC is carried across days and the daily LP uses a lower-bound-only terminal rule rather than terminal SOC equal to initial SOC.

## Results

| Method | Energy cost (EUR) | Degradation proxy (EUR) | Total cost (EUR) | Grid import (kWh) | Throughput (kWh) |
|---|---:|---:|---:|---:|---:|
| Oracle | 1410.80 | 18.52 | 1429.32 | 16129.35 | 1851.65 |
| Nowcast-aligned LP/MPC | 1422.36 | 17.55 | 1439.90 | 16153.26 | 1754.84 |
| Persistence | 1426.81 | 17.55 | 1444.36 | 16212.44 | 1755.01 |
| Seven-day mean | 1427.01 | 17.58 | 1444.58 | 16212.54 | 1757.52 |
| Corrected stateful day-ahead | 1427.20 | 17.58 | 1444.78 | 16214.62 | 1758.05 |

All five runs cover 8,592 hours and 358 days. The oracle used realized future values and is therefore only an upper-bound benchmark. The nowcast-aligned run is not an oracle: only the current-hour PV/load are realized; future values remain forecast-based.

## Interpretation

The result changes the interpretation of the earlier rule-versus-LP comparison. The rule-based policy has a current-hour realized PV/load nowcast, while the original day-ahead LP does not. Therefore, the rule-based policy's lower cost cannot be attributed to optimizer simplicity alone. The nowcast-aligned controller reduces total cost relative to the seven-day-mean controller in this experiment, but this is a conditional diagnostic result and not a final economic claim.

Persistence is slightly better than the seven-day mean in total cost in this run, but the difference is small and no dependence-aware uncertainty interval has been computed yet. The oracle-to-nowcast gap quantifies the value of future information under the present model, but it should not be treated as a deployable saving.

The corrected stateful day-ahead run is no longer numerically identical to the earlier daily-reset/stateful diagnostic formulation. It carries realized SOC and uses the lower-bound-only terminal rule. It remains a single-site, single-year diagnostic experiment and does not establish general superiority.

## Open gates

The next scientific gates remain: dependence-aware block bootstrap, a stronger forecast family beyond persistence, calibrated probabilistic forecasts with CRPS, pinball loss, coverage, sharpness, and dependent scenarios, a sourced battery-aging model, extreme-condition analysis, and multi-site validation. The ten OMIE discrepancies remain unresolved and all cost figures remain diagnostic.

## Reproduction

Run:

```bash
python3 src/information_value_experiments.py
```

Outputs are written to `results/information_value/`, including one hourly CSV per method and `summary.json`.
