# Physical and execution audit of delivered PV–battery trajectories

**Author:** Manus AI  
**Audit date:** 2026-10-26  
**Scope:** deterministic, read-only recalculation over the delivered final 18-cell hourly trajectories and the delivered `stateful_rule` and `no_battery` paths. No LP/MPC re-optimization, source-data replacement, aging validation, tariff expansion, stochastic MPC, or modification of historical numerical artifacts was performed.

The audit reads 20 matched paths for 8,592 hourly evaluation timestamps from 2023-01-08 00:00 through 2023-12-31 23:00. All 20 serialized paths have timestamps and PV, load, and P0 price fields identical to the common delivered evaluation input (`source_inputs_match=True`); all 18 LP cells also serialize `optimal` at every hour (`solver_status_all_optimal=True`). The exact input and code hashes used for this read-only audit are recorded in `results/revision/physical_input_manifest.csv`.

![Delivered information-value cost plot](../figures/revision/information_value_costs.png)

## Independent physical residual and constraint checks

The checks use the stated executed-hour accounting equation, `grid + PV - curtailment + discharge = load + charge`, and the carried-state equation, `SOC_t = SOC_(t-1) + 0.95 charge_t - discharge_t / 0.95`, with the first predecessor set to the stated 1.2 kWh initial SOC. The values below come directly from the serialized trajectories, not from their pre-existing summary CSV.

Across all 20 paths, the largest absolute energy-balance residual is 1.776e-15 kWh and the largest SOC-transition residual is 2.220e-16 kWh. The maximum `charge + discharge - 2.4 kW` is 0.000e+00 kW. The maximum SOC excursion below 0.24 kWh is 2.220e-16 kWh and above 2.16 kWh is 4.441e-16 kWh. The maximum curtailment excess over realized PV is 0.000e+00 kW. The execution guard also holds on the delivered data: maximum `discharge - max(0, load + charge - PV)` is 0.000e+00 kW. These numerical results are below the fixed 1e-08 audit tolerance, so the delivered trajectories pass the listed deterministic checks.

| method | max_abs_energy_balance_residual_kwh | max_abs_soc_transition_residual_kwh | max_charge_plus_discharge_excess_kw | max_soc_below_min_kwh | max_soc_above_max_kwh | max_curtail_above_pv_kw | max_discharge_above_realized_deficit_kw |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1B0C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 1.110e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A1B0C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 1.110e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A1B0C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A1B1C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 1.110e-16 | 4.441e-16 | 0.000e+00 | 0.000e+00 |
| A1B1C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A1B1C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B0C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B0C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B0C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B1C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B1C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A2B1C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B0C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B0C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B0C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B1C1 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B1C2 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| A3B1C3 | 1.776e-15 | 2.220e-16 | 0.000e+00 | 2.220e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| stateful_rule | 1.776e-15 | 2.220e-16 | 0.000e+00 | 1.110e-16 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| no_battery | 1.776e-15 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |

The output table `results/revision/physical_constraint_audit.csv` contains the complete set of row-count, input-alignment, non-negativity, SOC, power-cap, curtailment, no-export safeguard, accounting-overlap, energy, and cost checks.

## Charge/discharge and grid overlaps

No delivered path has a positive charge and positive discharge in the same hour above 1e-08 kW: the largest count is 0 hours, and the largest minimum-overlap energy is zero. This is an observed result for the serialized execution paths; it should not be misread as a mathematical complementarity proof. The LP imposes the aggregate relaxation `charge + discharge <= P_max`, which limits simultaneous power but, without a binary variable or complementarity condition, does not logically prohibit both nonnegative variables from being positive. Here the positive throughput penalty, deterministic secondary tie-break, and realized dispatch happened to yield no positive overlap. A different objective face, solver path, tariff model, or zero/negative price regime could require an explicit complementarity/MILP formulation if simultaneous flow must be ruled out as a model property.

Grid import can coexist with a battery action without implying that physical electrons were assigned to or from the grid: the model has one nodal energy balance and does not tag the origin of charge. `grid_import_and_charge_*` therefore reports an accounting overlap, not a grid-charging measurement. Among the 18 LP cells, import and charge are simultaneously positive in 336–566 hours, with a minimum-overlap total of 615.550–762.940 kWh. Import and discharge are simultaneously positive in 447–628 LP-cell hours, with 205.715–236.941 kWh minimum-overlap totals; the stateful rule has 199 such hours and 71.576 kWh. Grid import and discharge may occur when residual load exceeds available discharge power or energy. Triple overlap (`grid > 0`, `charge > 0`, and `discharge > 0`) is explicitly reported in the constraint CSV; its count is zero because positive charge/discharge overlap is zero. The separate execution check above confirms that discharge is never greater than the realized deficit after executed charging, so the model does not relabel battery dumping as PV curtailment and does not represent export.

## Terminal energy and battery-to-load scale

The horizon terminal constraint is only `SOC_24 >= 0.24 kWh`; it does not require planned terminal SOC to equal initial SOC. At execution, only the first action is taken and the realized SOC is carried to the next origin. Consequently, final serialized SOC differs across policies and must be shown next to any full-period cost comparison; it is not an unpriced reset or free-energy injection. `no_battery` stores 1.2 kWh in its SOC column as a ledger placeholder while its charge and discharge are both zero, so it is not a physical storage state to compare as an operating endpoint.

| method | end_soc_kwh | end_minus_initial_soc_kwh | charge_kwh | discharge_kwh | throughput_kwh | grid_import_kwh | curtailment_kwh | modeled_total_cost_eur |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no_battery | 1.200000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 16,338.018000 | 1,012.146000 | 1,478.441302 |
| stateful_rule | 0.240000 | -0.960000 | 307.104809 | 278.074090 | 585.178899 | 16,059.943910 | 705.041191 | 1,461.055280 |
| A1B1C1 | 0.240000 | -0.960000 | 921.908504 | 832.934425 | 1,754.842928 | 16,152.943030 | 738.096951 | 1,439.805892 |
| A2B1C1 | 0.240000 | -0.960000 | 971.716994 | 877.886587 | 1,849.603581 | 16,173.294950 | 753.592543 | 1,432.411371 |
| A3B1C3 | 0.240000 | -0.960000 | 972.790360 | 878.855300 | 1,851.645660 | 16,126.215304 | 706.408244 | 1,429.315067 |

The nominal battery is 2.4 kWh, while its usable SOC window is 1.92 kWh under the stated 10–90% bounds. The capacity/load ratios below frame its operational scale rather than a sizing conclusion. In particular, nominal capacity covers 0.957 mean-load hours and 0.765 usable-window mean-load hours; it is 3.986% of one mean day’s delivered load. Its 2.4 kW aggregate power limit is 20.226% of the observed peak hourly load. These are arithmetic ratios from the 8,592 supplied evaluation hours, not a battery-sizing optimization.

| metric | value | unit | definition |
| --- | --- | --- | --- |
| battery_capacity | 2.400000 | kWh | declared nominal energy capacity |
| usable_soc_window | 1.920000 | kWh | SOC_max minus SOC_min under the stated 10–90% bounds |
| battery_power_limit | 2.400000 | kW | aggregate charge-plus-discharge limit |
| evaluation_total_load | 21,555.454000 | kWh | 8,592 delivered evaluation hours |
| evaluation_mean_hourly_load | 2.508782 | kWh/h | mean of delivered hourly load |
| evaluation_mean_daily_load | 60.210765 | kWh/day | total load divided by 358 calendar days |
| evaluation_p95_hourly_load | 5.388350 | kWh/h | 95th percentile of delivered hourly load |
| evaluation_peak_hourly_load | 11.866000 | kWh/h | maximum delivered hourly load |
| evaluation_mean_hourly_pv | 0.725044 | kWh/h | mean of delivered hourly PV |
| capacity_over_mean_hourly_load | 0.956640 | hours | nominal battery energy divided by mean hourly load |
| usable_window_over_mean_hourly_load | 0.765312 | hours | usable SOC energy divided by mean hourly load |
| capacity_over_mean_daily_load | 3.985998 | % | nominal battery energy as a share of mean daily load |
| capacity_over_p95_hourly_load | 0.445405 | hours | nominal battery energy divided by p95 hourly load |
| capacity_over_peak_hourly_load | 0.202259 | hours | nominal battery energy divided by peak hourly load |
| power_limit_over_peak_load | 20.225855 | % | power limit divided by peak hourly load |
| capacity_over_evaluation_load | 0.011134 | % | nominal battery energy as a share of all evaluation load |

Full endpoint detail is in `results/revision/physical_endpoint_soc.csv`; the reusable scale calculations are in `results/revision/physical_capacity_load_ratios.csv`.

## Information sets, execution safeguards, and period-end behavior

The final cells share capacity, aggregate power limit, efficiencies, 10–90% SOC bounds, 0.01 EUR/kWh throughput proxy, no-export execution safeguard, lower-bound-only 24-hour terminal rule, and the same realized input rows. They differ only in the declared information axes and resulting first actions. In the delivered implementation, A1 uses the trailing seven complete observed days grouped by hour for price; A2 reveals actual P0 price for the remainder of the current day and, from 13:00 on the dataset's fixed-UTC+1 label clock, the next day; and A3 uses actual P0 price at each planned horizon step. B1 reveals current realized PV/load, while B0 withholds it. C1 uses the trailing 168-hour hourly mean, C2 uses prior-day values with the coded historical fallback, and C3 reveals actual future PV/load for `k >= 1` (B0 continues to withhold the `k = 0` PV/load nowcast). Official CNMC rules support the normal schedule: provisional matching results are made available to agents before 13:00 CET. The fixed-label cutoff is 13:00 CET in winter and 14:00 CEST in summer. The schedule does not verify the actual release time or revisions for every 2023 session, so A2 remains conditional; see `results/revision/a2_price_availability_audit.md`.

At each origin the simulator resolves a 24-step plan, executes only step zero, updates SOC from realized PV/load and the clipped action, and resolves again. The implemented discharge clip uses the realized net-load deficit after charge, `max(0, load + charge - PV)`. It protects the no-export accounting contract even if the forecast plan predicted a different deficit. The model has no export variable and no tariff components beyond the delivered energy-price term and throughput proxy.

The code applies `j = min(idx + k, len(d) - 1)` for source-indexed oracle branches. Therefore terminal source values are repeated inside *planned* horizons near the last dataset timestamp. This affects only the tail plans and not the existence of realized observations at those origins. The exact count from the code’s timestamp conditions is:

| information_branch | origins_with_terminal_source_padding | padded_plan_slots | first_origin_with_padding | last_origin_with_padding | minimum_padded_horizon_step | maximum_padded_horizon_step |
| --- | --- | --- | --- | --- | --- | --- |
| A3_price | 23 | 276 | 2023-12-31 01:00:00 | 2023-12-31 23:00:00 | 1 | 23 |
| C3_future_pv_load | 23 | 276 | 2023-12-31 01:00:00 | 2023-12-31 23:00:00 | 1 | 23 |
| A2_known_price | 11 | 198 | 2023-12-31 13:00:00 | 2023-12-31 23:00:00 | 1 | 23 |
| A1_C1_history_only | 0 | 0 |  |  | NA | NA |
| C2_previous_day | 0 | 0 |  |  | NA | NA |

For A3, the terminal P0 price is repeated in 276 planned slots across the final 23 origins. C3 has the same 276-slot count for future PV/load. A2’s next-day-known price branch has 198 padded plan slots across the final 11 origins because its 13:00 publication condition controls whether it accesses the source-indexed price branch. A1/C1 and C2 do not use this min-index source padding. This tail rule should be retained in any description of the comparison; it is especially relevant to calling A3/C3 an “oracle.” Complete details are in `results/revision/physical_horizon_boundary_audit.csv`.

A3/C3 are finite-horizon, dataset-clairvoyant comparators inside the stated 24-hour LP/execution protocol. They are not mathematically global lower bounds on every feasible controller or billing arrangement: they use a restricted finite horizon, the lower-bound terminal rule, a simplified no-export energy-cost objective, a particular throughput proxy, the realized execution clip, and terminal-source padding at the period boundary. They can quantify conditional information headroom relative to this experiment, but cannot establish oracle superiority, deployment feasibility, verified bill savings, or a bound for a different terminal treatment, tariff, data alignment, or longer control problem.

## Descriptive high-price, high-load, and low-PV operating outcomes

The following slices are defined solely on the common supplied realized input, before examining dispatch: high price is P0 price at or above evaluation P90, high load is load at or above evaluation P90, and low PV is PV at or below evaluation P10. The thresholds and sample sizes are:

| scenario | hours | days | price_p90_eur_per_kwh | load_p90_kwh_per_hour | pv_p10_kwh_per_hour | mean_price_eur_per_kwh | mean_load_kwh_per_hour | mean_pv_kwh_per_hour |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all_evaluation_hours | 8592 | 358 | 0.135484 | 4.283800 | 0.000000 | 0.088306 | 2.508782 | 0.725044 |
| high_price_p90_or_higher | 860 | 144 | 0.135484 | 4.283800 | 0.000000 | 0.149637 | 2.426597 | 0.199433 |
| high_load_p90_or_higher | 860 | 136 | 0.135484 | 4.283800 | 0.000000 | 0.077840 | 5.759114 | 1.255685 |
| low_pv_p10_or_lower | 3947 | 358 | 0.135484 | 4.283800 | 0.000000 | 0.092930 | 2.045087 | 0.000000 |
| high_price_and_high_load_and_low_pv | 11 | 8 | 0.135484 | 4.283800 | 0.000000 | 0.155493 | 5.260909 | 0.000000 |

For the joint high-price/high-load/low-PV slice, A2B1C1 records 5.472 kWh of discharge, 52.398 kWh of grid import, and a modeled total of EUR 8.061 over the selected hours. The corresponding A1B1C1 figures are 7.296 kWh, 50.574 kWh, and EUR 7.828. The no-battery accounting baseline imports 57.870 kWh and has modeled cost EUR 8.933 in the same data-defined slice. These are descriptions of delivered actions and the stated modeled objective, not a claim that any information cell is an oracle-superior, deployable, or bill-saving controller.

| method | hours | charge_kwh | discharge_kwh | grid_import_kwh | curtailment_kwh | modeled_total_cost_eur | difference_vs_no_battery_eur |
| --- | --- | --- | --- | --- | --- | --- | --- |
| no_battery | 11 | 0.000000 | 0.000000 | 57.870000 | 0.000000 | 8.933222 | 0.000000 |
| stateful_rule | 11 | 0.000000 | 0.000000 | 57.870000 | 0.000000 | 8.933222 | 0.000000 |
| A1B1C1 | 11 | 0.000000 | 7.296000 | 50.574000 | 0.000000 | 7.827677 | -1.105545 |
| A2B1C1 | 11 | 0.000000 | 5.472000 | 52.398000 | 0.000000 | 8.061058 | -0.872164 |
| A3B1C3 | 11 | 0.000000 | 5.472000 | 52.398000 | 0.000000 | 8.061058 | -0.872164 |

`results/revision/physical_operating_outcomes.csv` contains all 20 methods across the all-hours, high-price, high-load, low-PV, and joint slices. It is intentionally descriptive: it does not run a conditional optimization or attach statistical significance to the selected outcomes.

## Economic interpretation and fairness limits

The common numerical treatment makes the physical *simulation contract* fair across the 18 cells: same 8,592 timestamps and realized P0 inputs, initial SOC, bounds, efficiencies, capacity/power constraints, terminal lower bound, no-export execution rule, and throughput coefficient. The axes intentionally create different information availability; therefore a lower cost is conditional to that information contract rather than evidence that the LP algorithm alone is better. The stateful rule is a useful simple operational comparator but uses realized current PV/load by construction, while the no-battery path is an accounting baseline with zero actions. Neither turns A1/A2/A3/C1/C2/C3 information differences into equal deployment information.

The reported `modeled_total_cost_eur` is `sum(price × grid import) + 0.01 × throughput`; for example, the delivered no-battery total is EUR 1,478.441. It excludes full tariff components, export revenue, demand charges, taxes, losses beyond the stated efficiencies, financing, and a sourced/validated aging model. The 0.01 EUR/kWh term is therefore a throughput proxy, not an aging validation. The project also records unresolved P0 price/time alignment and timezone/DST issues. None of the tables in this audit should be stated as a verified electricity-bill outcome or as external battery-aging evidence.

## Output inventory

The audit creates only the following new review files and leaves existing numerical artifacts unchanged:

- `src/revision_physical_audit.py`
- `results/revision/physical_constraint_audit.csv`
- `results/revision/physical_endpoint_soc.csv`
- `results/revision/physical_capacity_load_ratios.csv`
- `results/revision/physical_operating_outcomes.csv`
- `results/revision/physical_horizon_boundary_audit.csv`
- `results/revision/physical_input_manifest.csv`
- `figures/revision/information_value_costs.png`
- `revision/audit_physical.md`

**Source artifacts inspected:**
- `src/information_value_ablation.py` lines 25–32, 75–105, 109–153
- `src/run_final_ablation.py` lines 32–78 and 259–364
- `results/information_value_ablation_final/*.csv.gz` (serialized hourly trajectories)
- `data/cleaned_2023_hourly.csv` (common realized evaluation input)
