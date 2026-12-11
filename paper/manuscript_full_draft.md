# A Protocol-Aware PV–Battery Scheduling Benchmark: Data Audit and a Three-Axis Information-Value Study at One Portuguese Research Building

**Author:** [Author name and affiliation to be completed]

## Abstract

Forecast-aware photovoltaic (PV) and battery scheduling studies can be difficult to compare when their information sets, physical constraints, data transformations, and state-of-charge (SOC) protocols differ. This single-site, single-year study audits an hourly 2023 dataset from a Portuguese research building and reports a transparent three-axis information-value ablation on a 2.4 kWh battery. The working raw-to-kW conversion remains an assumption because workbook labels conflict with plausible magnitudes; a Porto-specific audit finds 8 of 70 dataset-zero prices do not match the same period in the Portuguese official-price column, with period/time interpretation still unresolved. The corrected receding-horizon formulation uses a lower-bound-only terminal SOC, no grid export, a 0.01 EUR/kWh throughput-aging proxy, and an assumed 13:00 day-ahead-price publication contract. Across the final 18 cells, the marginal value of price, current PV/load nowcast, and future PV/load forecast information is reported with paired moving-block intervals. The completed tie-break experiment found within-cell cost ranges of €0.58–€0.80 for the non-oracle cells; the C2-versus-C1 contrast was larger than this range in the tested protocol. Re-optimization under official-price alternatives changed absolute costs and sometimes the size of contrasts, but not the key information ordering in the completed cells. Deployable rolling-percentile and two-parameter rules are separated from the hindsight daily-rank comparator. Results are conditional diagnostics—not verified bill savings, a new optimizer, or evidence of general controller superiority. Multi-site and sourced-aging gates remain open, and the probabilistic forecast scores are reported without claiming a completed stochastic MPC.

## 1. Introduction

Behind-the-meter PV and battery energy management systems operate under uncertainty in renewable generation, demand, and electricity prices. A common workflow combines a forecast with a mathematical program, often stochastic or robust, to determine charge and discharge actions. Comparisons across studies remain difficult because data sources, battery capacities, degradation costs, forecast horizons, scenario-generation procedures, and evaluation metrics differ.

Reproducibility creates a second challenge. Public datasets may contain unit-label inconsistencies, missing or zero-coded values, seasonal time conventions, and representative scenarios generated before a downstream experiment. If these issues are not audited, a mathematically correct optimizer can produce physically or economically misleading conclusions.

This paper develops an open benchmark and data-audit protocol rather than claiming a novel optimization algorithm. It is a reproducible benchmark/data-audit study whose objectives are to audit the source data and transformations, compare baseline scheduling families under a common history-only protocol, and report positive and negative results without overstating preliminary economic evidence.

The central research question is:

> Under a common history-only evaluation protocol, do deterministic, stochastic, or robust PV–battery scheduling policies improve realized cost, grid import, curtailment, and battery throughput relative to a transparent rule-based baseline when data provenance and battery assumptions are explicitly audited?

The contribution at this stage is methodological and reproducibility-oriented. It does not establish a universally superior controller, a validated battery-aging cost, or a new optimizer. The V3 increment adds explicit tie-break uncertainty, price-series provenance sensitivity, corrected deployable-versus-hindsight baseline framing, leakage-free probabilistic forecast diagnostics, and reference verification.

## 2. Related Work

Forecast-aware battery scheduling is an established research area. Prior work has combined stochastic model predictive control, scenario generation, stochastic programming, robust and distributionally robust optimization, learning-based forecasting, and decision-focused learning. These studies demonstrate that uncertainty-aware scheduling is technically feasible, but they also show why method names alone are insufficient for comparison: forecast information, scenario dependence, recourse, terminal conditions, degradation assumptions, and realized-data evaluation can differ substantially.

A known optimizer applied to a new dataset is not, by itself, sufficient novelty. The scientific value of a new benchmark must come from a clearly specified evaluation question, controlled information sets, traceable data transformations, fair baselines, and reproducible outputs. A neural network, scenario generator, robust uncertainty set, or mixed-integer formulation is therefore treated here as a method component, not as an automatic contribution. The benchmark also separates forecast quality from decision quality: lower MAE or RMSE does not necessarily imply lower realized operating cost.

Open energy-system modeling and community intercomparison work provide precedents for making input data, assumptions, code, solver settings, and evaluation splits explicit. In PV–battery scheduling, the same principle requires a common battery equation, forecast split, price treatment, execution protocol, and realized-data evaluation. It also requires reporting negative results when a complex method does not outperform a transparent baseline.

The uncertainty vocabulary is deliberately narrow. The seven historical profiles used here are empirical operational scenarios, not a calibrated probability law. The robust model is robust only with respect to its finite historical set, not to every possible future condition. Proper probabilistic scores, calibrated dependent scenarios, and a perfect-forecast upper bound are still required before stronger claims can be made.

## 3. Data and Provenance

### 3.1 Dataset

The study uses version 1.1 of the Zenodo dataset *Dataset for daily energy management: Renewable generation, consumption, and storage* (DOI: 10.5281/zenodo.15394961), distributed under CC BY 4.0. It contains a 2023 hourly sheet, seasonal sheets, representative daily scenarios with 3, 9, 12, 27, and 50 clusters, and three 24-hour battery SOC profiles measured at 15-minute resolution. The associated Data in Brief article reports that PV and demand data were collected at building N of the GECAD research center at ISEP in Porto, Portugal, and describes three BESS units with 2.4 kWh capacity each.

### 3.2 Unit audit and scale sensitivity

The raw 2023 sheet contains 8,760 valid hourly observations after five trailing non-data rows are removed. The maximum raw PV and consumption values are 5,429 and 11,866, while the workbook labels both columns as kW. An independent GECAD building page reports a 7.5 kW PV peak. Interpreting the raw values as W therefore gives a physically plausible 5.429 kW PV maximum and 11.866 kW consumption maximum; interpreting them literally as kW is not plausible for the described building.

The working model divides raw PV and consumption by 1,000. This is a strongly supported engineering interpretation, not author-confirmed metadata. The raw-scale sensitivity produces million-euro costs and is not a plausible building model, whereas raw/1000 is physically supported by the independent PV evidence. The source-label ambiguity remains a limitation.

### 3.3 Price audit

The workbook contains price in EUR/MWh and EUR/kWh, consistent under division by 1,000. Seventy hourly records have price equal to zero. The legacy audit selected the first official OMIE price column (Spain) and found ten nonzero matches. A Porto-specific re-audit uses the second (Portugal) column: 62/70 values match official zero in the same period and 8 match a nonzero value in the same period. All eight also have a zero in the next official period, including one record on the 25-period clock-change day. On 8,326 paired within-date records, the next-period comparison improves Portugal-price alignment (MAE 4.72 vs 6.02 EUR/MWh; 4,829 vs 3,531 records within 0.01 EUR/MWh), consistent with a systematic timestamp-label offset. However, 62/70 zero-price observations match the same official period, so the evidence is conflicting and does not justify a blanket shift. The continuous dataset is timezone-naive with 8,760 rows; day-end and 23/25-period/DST semantics remain unresolved. The price field, timestamp label, timezone/DST and period contract remain unresolved; both audits are retained and the values are not silently changed.

## 4. Mathematical Model

For each hourly 24-step receding horizon, let charge power be $c_t$, discharge power $d_t$, grid import $g_t$, PV curtailment $q_t$, and battery energy $s_t$. The working battery has capacity and power limit 2.4 kWh and 2.4 kW; efficiencies are 0.95 and SOC is bounded by 10–90% of capacity.

$$g_t + \hat p_t - q_t + d_t = \hat l_t + c_t, \quad 0\le q_t\le \hat p_t,$$
$$s_{t+1}=s_t+\eta_c c_t-d_t/\eta_d, \quad c_t+d_t\le P_{max}.$$

The last inequality is a shared aggregate power cap; by itself it is not a mathematical complementarity constraint and does not guarantee that charge and discharge cannot both be positive. The implemented tie-break favors lower throughput on the primary-cost optimal face. During realized execution, discharge is additionally clipped to the actual net-load deficit, consistent with the no-export assumption; curtailment is computed from realized PV/load and the executed action. Grid export is not represented.

A throughput proxy of 0.01 EUR per kWh of charge plus discharge is used for diagnostics, not as a validated aging model. The deterministic LP minimizes forecast energy cost plus this proxy. In the three-axis study, A1 uses history-only prices; A2 adds the assumed current-day/next-day price information contract; A3 uses oracle prices. B0/B1 distinguish whether current realized PV/load are withheld or available as a nowcast. C1/C2/C3 use a trailing 168-hour hourly mean, previous-day persistence, or oracle future PV/load. Only the first action is executed and the realized SOC is carried forward; the horizon terminal condition is the SOC lower bound only.

## 5. Forecast and Evaluation Protocol

The first seven days provide warm-up; each evaluation decision then uses a 24-hour horizon, executes only the first action, updates SOC with the realized operation, and solves again on the next hour. C1 uses the preceding 168 observed hours grouped by hour; C2 uses the previous-day same-hour observation; C3 is an oracle for future PV/load. B1 reveals current-hour PV/load only; it does not itself reveal current price. A1 is history-only price, A2 assumes remaining same-day prices and, from 13:00 local time onward, all next-day prices are known, and A3 is oracle price. The 13:00 publication time is an explicit protocol assumption, not independently verified market metadata. The timestamp series is timezone-naive.

All final ablation cells use the same capacity, solver formulation, 0.01 EUR/kWh proxy, no-export constraint, execution safeguard, initial SOC, and lower-bound-only terminal rule. A deterministic, fixed-seed, single-thread HiGHS configuration and a bounded tiny secondary throughput/time-order objective are used; unperturbed realized cost is reported. The stateful rule is the main simple comparator. The older daily-reset rule is retained only as a biased within-day diagnostic because resetting SOC injects free energy. The price-threshold heuristic is calibrated on the first 60 days, frozen, evaluated only on the remaining 305 days, and excluded from headline comparisons.

## 6. Results

The evaluation covers 358 days and 8,592 hours after warm-up. The battery capacity is 2.4 kWh.

### 6.1 Daily-reset benchmark

| Method | Energy | Deg. proxy | Total | Grid import | Throughput |
|---|---:|---:|---:|---:|---:|
| Rule-based (daily reset; non-comparable for continuous ranking) | 1425.63 | 9.11 | 1434.73 | 15734.36 | 910.76 |
| Deterministic LP | 1432.45 | 16.32 | 1448.77 | 16195.02 | 1631.94 |
| Stochastic | 1429.89 | 16.45 | 1446.35 | 16160.70 | 1645.19 |
| Robust | 1436.12 | 18.94 | 1455.07 | 16242.30 | 1894.25 |
| No-battery | 1478.44 | 0.00 | 1478.44 | 16338.02 | 0.00 |

This historical daily-reset table is a biased within-day diagnostic from the earlier model/solver pathway, not the corrected final ablation or a headline continuous ranking. Its rule-based total of 1434.73 EUR benefits from the SOC restart described above and is therefore not a fair peer of stateful or receding-horizon controllers. Relative to the no-battery baseline, it indicates a roughly 3% diagnostic difference, but this is not a final economic saving claim because eight Porto-specific same-period mismatches remain in the Portugal-column audit (the ten-item count belongs to the legacy Spain-column audit), the proxy is provisional, and the model omits several tariff components.

### 6.2 True hourly receding horizon

| Metric | Value |
|---|---:|
| Evaluation hours | 8592 |
| Evaluation days | 358 |
| Energy cost | 1429.31 |
| Deg. proxy | 17.54 |
| Total cost | 1446.85 |
| Grid import | 16222.41 |
| Curtailment | 807.58 |
| Throughput | 1754.48 |
| Minimum/maximum SOC | 0.24 / 2.16 |
| Mean solve time | 0.0017 s |

This first-action run uses the SOC-lower-bound-only terminal rule, explicitly unlike the flawed terminal-SOC-equals-initial-SOC convention in the earlier stateful day-ahead runs. It is an implemented experiment, not evidence of superiority.

### 6.3 Historical daily-reset degradation diagnostic

The earlier five-coefficient sweep is retained as a historical daily-reset diagnostic only. Its rule trajectory resets SOC at daily boundaries and is not comparable with continuous-operation policies; the LP artifacts also predate the final corrected ablation contract. No headline ranking is inferred from that table. The corrected sensitivity—four key ablation cells and the stateful-rule trajectory at the same five throughput coefficients—is reported in Section 6.7 and `results/information_value_ablation_final/degradation_sensitivity.csv`. The proxy remains unsourced and does not represent validated battery aging.

### 6.4 Historical daily-reset paired statistics

The earlier 3,000-resample IID intervals are reproduced only to preserve the historical within-day diagnostic. They compare daily-reset trajectories and must not be interpreted as inference against the main stateful-rule comparator. They are superseded for the information-value cells by the paired moving-block bootstrap (7- and 14-day blocks, 5,000 resamples) in Section 6.7. Extreme-condition analysis remains open.

### 6.5 Earlier information-value results

The earlier five-method table is retained as a legacy baseline record. Its A1B1C1-equivalent nowcast-aligned result is 1439.9041 EUR. A subsequent controlled audit found that the physically constrained formulation selects a different but legacy-optimal first action on the tested divergent windows; the final reference is therefore formally changed. The legacy results are not overwritten and should not be mixed with the corrected 18-cell table in Section 6.7. The oracle remains a non-deployable upper-bound comparator, and its cost is not a bill-saving claim.

### 6.6 Stateful day-ahead diagnostic

The earlier stateful LP with terminal SOC equal to initial SOC is retained only as a diagnostic note. That constraint makes its outputs numerically identical to the daily-reset LP rather than demonstrating state carry-over. It must be labelled diagnostically limited/non-stateful under the present terminal constraint and must not be used as evidence of continuous operation. The corrected lower-bound-terminal stateful run above is a separate experiment and does not retroactively validate the earlier formulation.

### 6.7 Three-axis information-value ablation

The formal reference change and action-level audit are documented in `research/reference_baseline_change.md`. The audit counted 226/8,592 charge/discharge-action divergences between legacy and constrained A1B1C1; all were at hours 11–16. Among those hours, 212 had PV above load and 209 had curtailment positive in at least one trajectory. Neither added constraint was violated in the legacy executed trajectory. In the ten full, common-SOC constrained diagnostic plans, curtail<=PV was binding in 107 horizon slots across 10/10 plans; the shared power cap was binding in 0 slots across 0/10 plans. These are re-solved plan counts, not executed-hour counts. At the first 10 divergences, controlled side-by-side LP re-solves and fixed-first-action tests placed both actions on the legacy optimal face, supporting a degeneracy/solver-path explanation. The evidence supports but does not prove the cause of every divergence.

The final formulation uses a bounded deterministic secondary objective, fixed seed and one HiGHS thread. A3B1C3 is required to reproduce the legacy oracle within 0.05 EUR; A1B1C1 is required to remain within 0.60 EUR of the unchanged legacy value and to pass the audit diagnosis. All 18 cells solve optimally at all 8,592 hours. Output tables are reproduced below; pairwise confidence intervals are paired moving-block intervals of daily cost difference versus the stateful rule.

| Cell | Price | Nowcast | Future PV/load | Total EUR | Δ vs stateful rule EUR | 95% CI EUR/day, 7-d block | 95% CI EUR/day, 14-d block |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1B0C1 | A1 | B0 | C1 | 1,442.63 | -18.42 | -0.062–-0.040 | -0.064–-0.038 |
| A1B0C2 | A1 | B0 | C2 | 1,443.72 | -17.34 | -0.059–-0.036 | -0.061–-0.035 |
| A1B0C3 | A1 | B0 | C3 | 1,441.09 | -19.97 | -0.065–-0.046 | -0.067–-0.044 |
| A1B1C1 | A1 | B1 | C1 | 1,439.81 | -21.25 | -0.070–-0.049 | -0.072–-0.046 |
| A1B1C2 | A1 | B1 | C2 | 1,440.77 | -20.28 | -0.067–-0.046 | -0.070–-0.044 |
| A1B1C3 | A1 | B1 | C3 | 1,437.49 | -23.56 | -0.075–-0.056 | -0.078–-0.054 |
| A2B0C1 | A2 | B0 | C1 | 1,435.63 | -25.42 | -0.084–-0.057 | -0.087–-0.054 |
| A2B0C2 | A2 | B0 | C2 | 1,436.34 | -24.71 | -0.082–-0.054 | -0.086–-0.051 |
| A2B0C3 | A2 | B0 | C3 | 1,434.21 | -26.85 | -0.087–-0.062 | -0.090–-0.058 |
| A2B1C1 | A2 | B1 | C1 | 1,432.41 | -28.64 | -0.093–-0.066 | -0.096–-0.063 |
| A2B1C2 | A2 | B1 | C2 | 1,432.77 | -28.28 | -0.091–-0.066 | -0.095–-0.062 |
| A2B1C3 | A2 | B1 | C3 | 1,429.33 | -31.72 | -0.100–-0.077 | -0.103–-0.074 |
| A3B0C1 | A3 | B0 | C1 | 1,435.62 | -25.44 | -0.084–-0.057 | -0.087–-0.053 |
| A3B0C2 | A3 | B0 | C2 | 1,436.33 | -24.73 | -0.083–-0.055 | -0.085–-0.050 |
| A3B0C3 | A3 | B0 | C3 | 1,434.19 | -26.86 | -0.087–-0.062 | -0.090–-0.058 |
| A3B1C1 | A3 | B1 | C1 | 1,432.40 | -28.66 | -0.093–-0.067 | -0.096–-0.063 |
| A3B1C2 | A3 | B1 | C2 | 1,432.76 | -28.30 | -0.092–-0.066 | -0.095–-0.062 |
| A3B1C3 | A3 | B1 | C3 | 1,429.32 | -31.74 | -0.100–-0.076 | -0.104–-0.074 |

**Marginal effects.** The full factorial averages and endpoint Shapley-style attribution are:

| Axis / level | Mean total cost EUR | Saving vs reference level EUR |
| --- | --- | --- |
| price_axis | A1 | 1,440.92 | 0.00 |
| price_axis | A2 | 1,433.45 | 7.47 |
| price_axis | A3 | 1,433.43 | 7.48 |
| nowcast_axis | B0 | 1,437.75 | 0.00 |
| nowcast_axis | B1 | 1,434.12 | 3.63 |
| future_axis | C1 | 1,436.42 | 0.00 |
| future_axis | C2 | 1,437.12 | -0.70 |
| future_axis | C3 | 1,434.27 | 2.15 |

Shapley contributions decompose the total-cost gap between A1B0C1 and A3B1C3; shares use the oracle-versus-no-battery saving (49.13 EUR), not the weak-to-oracle gap:

| Information component | Cost reduction EUR | % oracle saving |
| --- | --- | --- |
| price information A1 to A3 | 7.45 | 15.2% |
| current PV/load nowcast B0 to B1 | 3.70 | 7.5% |
| future PV/load forecast C1 to C3 | 2.17 | 4.4% |

**Paired contrasts.** The complete CSV covers every cell versus stateful rule, A2 versus A1, B1 versus B0, C2/C3 versus C1, and A2 versus A3, all for 7- and 14-day blocks. Selected contrasts are:

| Contrast (left minus right) | Block days | Mean EUR/day | 95% CI EUR/day |
| --- | --- | --- | --- |
| A2B1C1 - A1B1C1 | 7 | -0.021 | -0.026–-0.015 |
| A2B1C1 - A1B1C1 | 14 | -0.021 | -0.027–-0.013 |
| A1B1C1 - A1B0C1 | 7 | -0.008 | -0.013–-0.004 |
| A1B1C1 - A1B0C1 | 14 | -0.008 | -0.013–-0.004 |
| A2B1C3 - A2B1C1 | 7 | -0.009 | -0.012–-0.006 |
| A2B1C3 - A2B1C1 | 14 | -0.009 | -0.013–-0.005 |
| A2B1C1 - A3B1C1 | 7 | 0.000 | -0.000–0.000 |
| A2B1C1 - A3B1C1 | 14 | 0.000 | -0.000–0.000 |

No IID interval is used for this final ablation.

**Degradation sensitivity.** Decisions are reoptimized for four key LP cells; the stateful-rule trajectory is held fixed and rescored:

| Method | 0 | 0.005 | 0.01 | 0.02 | 0.05 EUR/kWh |
| --- | --- | --- | --- | --- | --- |
| A1B1C1 | 1,416.96 | 1,430.35 | 1,439.81 | 1,454.71 | 1,473.85 |
| A2B0C1 | 1,413.85 | 1,425.69 | 1,435.63 | 1,451.13 | 1,477.31 |
| A2B1C1 | 1,410.45 | 1,422.65 | 1,432.41 | 1,447.06 | 1,470.80 |
| A3B1C3 | 1,407.39 | 1,419.25 | 1,429.32 | 1,444.15 | 1,469.69 |
| stateful_rule | 1,455.20 | 1,458.13 | 1,461.06 | 1,466.91 | 1,484.46 |

The ranking over these five methods changes across the tested coefficients. A throughput proxy is not a sourced aging model.

**Legacy OMIE-10 robustness (Spain-column audit).** The ten locally audited mismatching zero-price timestamps were replaced by their listed official values and the key cells rerun:

| Method | Original EUR | OMIE-adjusted EUR | Change EUR |
| --- | --- | --- | --- |
| A1B1C1 | 1,439.81 | 1,439.83 | 0.025 |
| A2B0C1 | 1,435.63 | 1,435.65 | 0.015 |
| A2B1C1 | 1,432.41 | 1,432.43 | 0.015 |
| A3B1C3 | 1,429.32 | 1,429.33 | 0.015 |

This legacy branch used the first (Spain) price column, not the second (Portugal) price column appropriate to the Porto site. It does not resolve the source, timezone, or field-definition discrepancy and must not be represented as the corrected Porto-specific robustness result. V2's Portugal-column period audit is in `results/v2_data_price_audit/`. A fixed-action replay (not reoptimized) replacing the eight same-period Portugal nonzero values gives cost changes of +€0.0193 (A1B1C1), +€0.0177 (A2B0C1/A2B1C1/A3B1C3), +€0.0150 (stateful rule), and +€0.0150 (no battery). The small replay change does not correct forecast inputs or decision actions; rerunning the full ablation under a verified corrected full-year price series remains open.

**Seasonal pattern.** Seasonal totals and means for the key cells, stateful rule, and no-battery comparator are in `results/information_value_ablation_final/seasonal_comparison.csv`:

| Method | Season | Hours | Total EUR | Mean EUR/day |
| --- | --- | --- | --- | --- |
| A1B1C1 | autumn | 2184 | 422.99 | 4.65 |
| A1B1C1 | spring | 2208 | 296.60 | 3.22 |
| A1B1C1 | summer | 2208 | 274.11 | 2.98 |
| A1B1C1 | winter | 1992 | 446.10 | 5.37 |
| A2B0C1 | autumn | 2184 | 420.66 | 4.62 |
| A2B0C1 | spring | 2208 | 295.65 | 3.21 |
| A2B0C1 | summer | 2208 | 274.59 | 2.98 |
| A2B0C1 | winter | 1992 | 444.73 | 5.36 |
| A2B1C1 | autumn | 2184 | 420.25 | 4.62 |
| A2B1C1 | spring | 2208 | 294.26 | 3.20 |
| A2B1C1 | summer | 2208 | 274.03 | 2.98 |
| A2B1C1 | winter | 1992 | 443.87 | 5.35 |
| A3B1C3 | autumn | 2184 | 419.74 | 4.61 |
| A3B1C3 | spring | 2208 | 293.66 | 3.19 |
| A3B1C3 | summer | 2208 | 272.06 | 2.96 |
| A3B1C3 | winter | 1992 | 443.84 | 5.35 |
| stateful_rule | autumn | 2184 | 428.05 | 4.70 |
| stateful_rule | spring | 2208 | 305.08 | 3.32 |
| stateful_rule | summer | 2208 | 276.83 | 3.01 |
| stateful_rule | winter | 1992 | 451.10 | 5.43 |
| no_battery | autumn | 2184 | 430.18 | 4.73 |
| no_battery | spring | 2208 | 308.87 | 3.36 |
| no_battery | summer | 2208 | 287.36 | 3.12 |
| no_battery | winter | 1992 | 452.03 | 5.45 |

**Headroom.** The implementable set excludes oracle price A3 and oracle future PV/load C3; it permits A1/A2, B0/B1 and C1/C2:

| Step | Method | Total EUR | Saving vs no-battery EUR | Share oracle saving |
| --- | --- | --- | --- | --- |
| no_battery | no_battery | 1,478.44 | 0.00 | 0.0% |
| stateful_rule | stateful_rule | 1,461.06 | 17.39 | 35.4% |
| best_implementable_cell | A2B1C1 | 1,432.41 | 46.03 | 93.7% |
| oracle | A3B1C3 | 1,429.32 | 49.13 | 100.0% |

Notable contrast: with oracle future PV/load (C3), A2B1C3 is only 0.01547 EUR above A3B1C3 in this run; this conditional near-equivalence does not mean the price information axis is generally irrelevant.

**Supplemental price-aware simple baselines.** Three policies were calibrated only on the first 60 evaluation days and run continuously over the same 358-day/8,592-hour window, with SOC carried between hours. The rolling-percentile rule uses a 30-day trailing price window and PV-surplus priority; the daily price-ranking comparator selects one cheapest and one most expensive hour per day (k=1, selected from a fixed grid on the first 60 days); the two-threshold policy uses quantiles (0.1, 0.8) selected by grid search on the same training window. All thresholds/k were frozen after calibration. The full costs and 7-/14-day paired block-bootstrap intervals are in `results/v2_tiebreak_price_baselines/`.

| Method | Total cost (EUR) | Saving vs no-battery (EUR) | Share oracle saving |
|---|---:|---:|---:|
| No battery | 1,478.44 | 0.00 | 0.0% |
| Stateful PV/load rule | 1,461.06 | 17.39 | 35.4% |
| Rolling-percentile price rule | 1,457.18 | 21.26 | 43.3% |
| Two-threshold policy | 1,454.88 | 23.56 | 48.0% |
| Daily price-ranking comparator (k=1; A2/A3 information) | 1,443.42 | 35.02 | 71.3% |
| A1B1C1 | 1,439.81 | 38.64 | 78.6% |
| A2B1C1 | 1,432.41 | 46.03 | 93.7% |
| Oracle A3B1C3 | 1,429.32 | 49.13 | 100.0% |

The daily-ranking comparator uses realized same-day price ranks, so its information-matched comparisons are with the A2/A3-information cells, not A1B1C1. It is €7.79 above A2B0C1 (€1,435.63) and €11.01 above A2B1C1 (€1,432.41). It closes 71.3% of modeled oracle/no-battery headroom and substantially narrows the gap implied by the price-blind stateful rule. It remains a hindsight/day-ahead-price-information comparator, not a deployable history-only policy. The result is conditional on the current unresolved price-series alignment and throughput proxy. Its earlier €3.62 comparison with A1B1C1 was not information-matched and is not used here.

All numbers are conditional diagnostics for one site, one year, a 2.4 kWh battery, no export, a provisional aging proxy and a simplified price-cost model without full tariff components. The 13:00 day-ahead price publication time is assumed. No novel optimizer or general superiority claim is made.


### 6.8 V3 uncertainty, price provenance, and forecast diagnostics

The resumable tie-break run evaluated 7 cells across 20 variants (10 deterministic and 10 seeded randomized variants). The resulting within-cell total-cost ranges were €0.576 for A1B0C1, €0.602 for A1B1C1, €0.802 for A1B1C2, €0.742 for A2B0C1, and €0.662 for A2B1C1. The oracle cells A2B1C3 and A3B1C3 were invariant in this implementation. The A2-versus-A1 price contrast, B1-versus-B0 nowcast contrast, and C3-versus-C1 forecast contrast were larger than their corresponding tie-break spreads. The C2-versus-C1 contrast was also larger than the observed spread in this run (mean difference about €1.13 versus a €0.27 contrast spread), so it is distinguishable under this protocol, although the conclusion remains conditional on the tested solver variants and price series. These outputs are in `results/v3_tiebreak/`.

Price provenance remains the highest scientific risk. P0 retains the dataset series; P1 uses same-period official Portugal values; P2 uses official Portugal values shifted by one within-date period; P3 uses same-period official Spain values; unmatched records retain P0 and are flagged. Re-optimization changed A1B1C1 from €1,439.81 under P0 to €1,430.42, €1,446.86, and €1,434.21 under P1, P2, and P3, respectively. The corresponding A2B1C1 costs were €1,432.41, €1,422.56, €1,438.70, and €1,426.89. The ordering of the tested information cells remained A3/A2-with-forecast below A2-without-nowcast and A1 in these alternatives, but the absolute contrasts are not provenance-invariant. The ±1-hour sensitivity is labelled a robustness test, not a correction. The full table and alignment diagnostic are in `results/v3_price_sensitivity/`.

The price-aware baseline framing is therefore split into deployable rules and a hindsight comparator. Rolling-percentile and two-parameter rules use history-only prices and remain operationally deployable under the stated contract; the daily price-ranking rule uses realized same-day ranking and is an A2/A3-information comparator. Under the retained P0 results, the deployable rules capture approximately 43% and 48% of the modeled oracle saving, while the hindsight comparator captures 71.3%; these percentages are not evidence that a simple deployable rule dominates the LP. The earlier bootstrap result that the rolling-percentile contrast against the stateful rule includes zero is retained rather than converted into a positive claim.

Rolling-origin empirical quantiles for PV, load, and price were evaluated with pinball loss, approximate CRPS, and interval coverage. The 90% empirical intervals achieved coverage 0.797 for PV, 0.655 for load, and 0.626 for price; approximate CRPS values were 0.103, 0.326, and 0.014 in the corresponding project units. These diagnostics are causal and leakage-free under the documented history pool. A scenario-based stochastic MPC was not completed in this increment, so no claim is made that probabilistic forecasts improve control cost. The two external-data site-year gates both failed and the sourced aging gate remains open; therefore no pooled multi-site inference or sourced aging ranking is reported.

## 7. Discussion

The corrected three-axis ablation makes information assumptions explicit rather than attributing all cost differences to optimizer choice. The supplemental price-aware baseline reveals that part of the apparent gap to LP/MPC can be recovered by a simple policy: daily price ranking captures 71.3% of modeled oracle/no-battery headroom, versus 35.4% for the stateful price-blind rule. It remains a conditional hindsight/day-ahead comparator, and it is only a baseline—not a new controller contribution. The daily-reset rule totals remain a biased within-day diagnostic. The endpoint oracle is non-deployable and indicates only model-based headroom.

The audit supports a degeneracy explanation for the legacy-to-constrained A1B1C1 difference: both re-solved actions were optimal for the legacy objective in the first ten tested divergent hours. This prompted a formal switch to the constrained baseline, not a silent relaxation of the old assertion. Results use deterministic solver settings; tiny secondary tie-break perturbations are excluded from reported costs. This diagnosis remains local evidence and should not be presented as proof for every divergence.

Economic interpretation remains restricted. The unit conversion is plausible but not confirmed by source metadata; 8 of 70 zero prices in the Porto-specific Portugal-column audit mismatch the same official period, with adjacent-period matches suggesting but not establishing a timestamp/period issue; the timestamp series is timezone-naive. A1B1C1/A2B1C1 and the simple baselines have not been rerun under a verified corrected full-year market-price series. No-export and tariff assumptions are simplified, and the throughput coefficient is not a sourced degradation model. Therefore even paired block intervals quantify variability within this modeled protocol, not uncertainty in all system, data, or market assumptions.

## 8. Limitations and Required Final Experiments

This is one site and one year with a 2.4 kWh battery, no export, a lower-bound-only horizon terminal SOC, a simplified energy-price cost without full tariff components, and a 0.01 EUR/kWh throughput aging proxy. Raw unit labels remain ambiguous; 8 Porto-specific zero-price/period mismatches, the wider price/time alignment, and DST semantics remain unresolved; the assumed 13:00 day-ahead publication contract is not independently verified. The simple price-ranking policy narrows the modeled gap but relies on within-day prices and does not establish deployable superiority. The oracle cells are information upper bounds, not deployable policies. The stateful-rule comparison is an operational heuristic, not an optimal benchmark.

The final ablation and price-aware baseline comparisons include paired moving-block intervals (7/14 days), but this does not replace all statistical or extreme-condition validation across the wider benchmark. V3 forecast diagnostics report CRPS, pinball loss, coverage and sharpness, but the empirical intervals are miscalibrated; reliability/PIT work and dependent-scenario forecasts remain open. Scenario-based stochastic MPC, sourced battery-aging models, multi-site validation, extreme-condition/out-of-distribution analysis, full tariff models, and author/journal preparation remain open. The reference list (26 entries) and the selected 7-cell × 20-variant tie-break study are complete within their stated scope; neither result covers every possible source or solver configuration. No new optimizer or general superiority is claimed.

## 9. Reproducibility and Data Availability

From a clean copy, `make all` recreates `.venv-clean`, installs the pinned `requirements.lock.txt`, runs the current tests and smoke targets, and records versions and setup/test timings in `results/v2_clean_run_log.txt`. The most recent direct locked-environment test run (2026-10-26) passed 23 tests; the earlier V2 environment log records 18 tests and is a historical run. The full reference audit and 18-cell final run remain reproducible separately using `make ablation` in a fresh copy; that command refuses to overwrite an existing `results/information_value_ablation_final/` folder. V2 price-aware baselines and source audits are in `results/v2_tiebreak_price_baselines/` and `results/v2_data_price_audit/`. The V3 tie-break study is complete for seven selected cells and 20 variants per cell; its runner is `src/v3_tiebreak.py`, not the historical V2 runner. Existing results under legacy folders are preserved.

The full working project retains the cleaned hourly input, provenance notes, scripts and result tables. The review package omits the original source workbooks and raw daily OMIE files under its no-raw-external-data policy; their source details and file checksums are listed in `research/omitted_files_manifest.md`. The dataset is documented as CC BY 4.0; source attribution and unit/price caveats remain relevant to any public release.

## 10. Conclusion

This study supplies a traceable, protocol-aware information-value ablation for one Portuguese building-year, not a new optimizer or universal controller ranking. A controlled degeneracy audit justified a formal switch from the legacy relaxed reference to a constrained, deterministic baseline while retaining the original value for side-by-side reporting. The final 18-cell run quantifies the conditional contributions of price information, a current PV/load nowcast, and future PV/load forecasts using paired moving-block intervals. The additional price-aware baseline materially narrows the modeled headroom: the same-day daily-ranking comparator captures 71.3% of modeled oracle/no-battery headroom, but it is €7.79 above the information-matched A2B0C1 cell and €11.01 above A2B1C1. The deployable history-only rules capture approximately 43.3% and 48.0%. These remain conditional model outputs, not verified bill savings. Unit scale, 8 Porto-specific same-period price mismatches, broader price alignment, publication-time assumption, no-export simplification and proxy aging remain limitations. Forecast diagnostics are complete but under-covered; stochastic MPC, sourced aging, multi-site/extreme-condition validation, journal preparation and author approval remain open. The selected V3 tie-break study and the 26-reference bibliographic check are complete within their documented scope.

## References

1. de Lima, T. D., Ribeiro, B., Faria, P., Gomes, L., & Vale, Z. (2025). Daily data for energy management: Renewable generation, consumption and storage. *Data in Brief*, 61, 111717. https://doi.org/10.1016/j.dib.2025.111717
2. *Dataset for Daily Energy Management: Renewable Generation, Consumption, and Storage*, version 1.1. Zenodo. https://doi.org/10.5281/zenodo.15394961
3. van der Meer, D., et al. (2021). An alternative optimal strategy for stochastic model predictive control of a residential battery energy management system with solar photovoltaic. *Applied Energy*. https://doi.org/10.1016/j.apenergy.2020.116289
4. Rezaeimozafar, M., et al. (2024). Residential PV-battery scheduling with stochastic optimization and neural network-driven scenario generation. *Energy Reports*. https://doi.org/10.1016/j.egyr.2024.06.017
5. Hafiz, F., et al. (2020). Real-Time Stochastic Optimization of Energy Storage Management Using Deep Learning-Based Forecasts for Residential PV Applications. *IEEE Transactions on Industry Applications*. https://doi.org/10.1109/TIA.2020.2968534
6. Parisio, A., Rikos, E., & Glielmo, L. (2014). A model predictive control approach to microgrid operation optimization. *IEEE Transactions on Control Systems Technology*, 22(5), 1813–1827. https://doi.org/10.1109/TCST.2013.2295737
7. Zhang, Y., Gatsis, N., & Giannakis, G. B. (2013). Robust energy management for microgrids with high-penetration renewables. *IEEE Transactions on Sustainable Energy*, 4(4), 944–953. https://doi.org/10.1109/TSTE.2013.2255135
8. Rauf, S., et al. (2022). Data-Driven Optimal Battery Storage Sizing for Grid-Connected Hybrid Distributed Generations Considering Solar and Wind Uncertainty. *Sustainability*, 14(17), 11002. https://doi.org/10.3390/su141711002
9. Nammouchi, I., et al. (2023). Robust opportunistic optimal energy management of a mixed microgrid under asymmetrical uncertainties. *Sustainable Energy Grids and Networks*. https://doi.org/10.1016/j.segan.2023.101184
10. Deng, X., Deng, Z., Song, Z., Lin, X., & Hu, X. (2022). Economic Control for a Residential Photovoltaic-Battery System by Combining Stochastic Model Predictive Control and Improved Correction Strategy. *Journal of Energy Resources Technology*, 144(5), 054501. https://doi.org/10.1115/1.4051735
11. Visser, L., et al. (2024). Probabilistic solar power forecasting: An economic and technical evaluation of an optimal market bidding strategy. *Applied Energy*. https://doi.org/10.1016/j.apenergy.2024.123573
12. Henry, C. L., et al. (2021). Promoting reproducibility and increased collaboration in electric sector capacity expansion models with community benchmarking and intercomparison efforts. *Applied Energy*, 304, 117745. https://doi.org/10.1016/j.apenergy.2021.117745
13. Süsser, D., Pickering, B., Hülk, L., & Pfenninger, S. (2022). Open energy system modelling to support the European Green Deal. *F1000Research*, 11, 531. https://doi.org/10.12688/f1000research.121619.1
14. Hülk, L., et al. (2018). Transparency, reproducibility, and quality of energy system analyses—A process to improve scientific work. *Energy Strategy Reviews*, 22, 264–269. https://doi.org/10.1016/j.esr.2018.08.014
15. Bazilian, M., et al. (2012). Open source software and crowdsourcing for energy analysis. *Energy Policy*, 49, 149–153. https://doi.org/10.1016/j.enpol.2012.06.032
16. Cao, K.-K., et al. (2016). Raising awareness in model-based energy scenario studies—a transparency checklist. *Energy, Sustainability and Society*, 6, article 28. https://doi.org/10.1186/s13705-016-0090-z
17. Wang, S., et al. (2019). Stochastic optimization for energy management in power systems with multiple microgrids. *IEEE Transactions on Smart Grid*, 10(1), 1068–1079. https://doi.org/10.1109/TSG.2017.2759159
18. Shen, F., et al. (2022). Data-driven stochastic robust optimization for industrial energy system considering renewable energy penetration. *ACS Sustainable Chemistry & Engineering*, 10(11), 3690–3703. https://doi.org/10.1021/acssuschemeng.2c00211
19. Abdelghany, M. B., et al. (2023). Integrating scenario-based stochastic-model predictive control and load forecasting for energy management of grid-connected hybrid energy storage systems. *International Journal of Hydrogen Energy*, 48(91), 35624–35638. https://doi.org/10.1016/j.ijhydene.2023.05.249
20. Razmi, D., et al. (2022). Review of model predictive control of distributed energy resources in microgrids. *Symmetry*, 14(8), 1735. https://doi.org/10.3390/sym14081735
21. Gneiting, T., & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477), 359–378. https://doi.org/10.1198/016214506000001437
22. Pinson, P. (2013). Wind energy: Forecasting challenges for its operational management. *Statistical Science*, 28(4), 564–585. https://doi.org/10.1214/13-STS445
23. Bacher, P., Madsen, H., & Nielsen, H. A. (2009). Online short-term solar power forecasting. *Solar Energy*, 83(10), 1772–1783. https://doi.org/10.1016/j.solener.2009.05.016
24. Morais, H., Kádár, P., Faria, P., Vale, Z. A., & Khodr, H. M. (2010). Optimal scheduling of a renewable micro-grid in an isolated load area using mixed-integer linear programming. *Renewable Energy*, 35(1), 151–156. https://doi.org/10.1016/j.renene.2009.02.031
25. OMIE. Day-ahead market price results. https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price
26. GECAD. Call for Competition on Building Energy Consumption Forecasting. https://www.gecad.isep.ipp.pt/ERM-competitions/2021-building-consumption/

## Appendix A. Reproduction protocol

Run commands from the repository root. The fresh locked environment/test command removes and recreates `.venv-clean`, installs `requirements.lock.txt`, logs package versions and setup/test timings, runs the test suite and smoke targets. The historical 2026-10-25 V2 run used Python 3.12.3 and pip 26.2.2 and passed 18 tests; the current 2026-10-26 direct locked-environment run passed 23 tests. The step-one command verification and smoke results are recorded in `results/v4_step1_command_verification.log`.

```bash
make all
```

The full final ablation is a separate write-once computation and should be run in a fresh project copy using the locked environment:

```bash
make ablation PYTHON=.venv-clean/bin/python
```

It writes to `results/information_value_ablation_final/` and refuses to overwrite existing final results. Historical V2 stateful baselines, source audits, and fixed-action price replay are already preserved in `results/v2_*`; their scripts remain for audit history and are not run as part of the current package smoke.

The V3 tie-break sensitivity is complete for 7 selected cells × 20 variants (140 jobs). Its reproducible command is separate from `make all` and should be run only in a fresh copy with a new output location:

```bash
.venv-clean/bin/python src/v3_tiebreak.py --workers 2
```

The existing consolidated `variant_costs.csv`, spread and contrast tables are in `results/v3_tiebreak/`; all 140 completed job rows are represented there. To reproduce in a disposable project copy, first move the included `results/v3_tiebreak/` directory outside that copy, then run the command above; do not run it over the delivered results. The price sensitivity is reproduced by `make v3-price-sensitivity` only after the raw official daily files have been obtained from OMIE and placed under `data/omie_official/`, with `results/v3_price_sensitivity/` moved aside in the disposable copy. Raw source files are excluded from this review ZIP and listed in `research/omitted_files_manifest.md`. The analysis uses the checksummed 8,760-row `data/cleaned_2023_hourly.csv`; provenance and the raw/1000 working-scale assumption are described in `data/SOURCE.md` and `research/data_validation_report.md`. Seven days are warm-up; 8,592 hours are evaluated; SOC is carried continuously with a lower-bound-only terminal condition. Timezone/price-period semantics, the working unit assumption, and the aging proxy remain unresolved limitations. Historical daily-reset totals are biased within-day diagnostics, not a fair continuous-operation ranking.

## Appendix B. Interpretation and threats to validity

The reported costs are outputs of a simplified operational model, not verified annual electricity bills. They exclude fixed charges, network charges, taxes, export compensation, demand charges, and tariff details not represented in the source. The term “energy cost” is therefore used deliberately. The throughput value is a proxy for battery use, not an exact equivalent-cycle or capacity-fade measure. A validated aging model would require cycle-depth, temperature, calendar-aging, end-of-life, and replacement-cost parameters that are not available in the present dataset.

The seven-day historical scenarios are not claimed to be a calibrated probabilistic forecast. They preserve some realistic daily shapes but may omit future weather, occupancy, and price regimes. The finite-scenario robust model is robust only with respect to the specified historical set; it is not a general distributionally robust model.

Construct validity is limited because the benchmark does not model voltage, comfort, emissions, resilience, or full market participation. Internal validity is improved by the history-only split, but price quality and the terminal SOC convention remain open issues. External validity is limited to one research building and one year in Porto. Statistical validity requires blocked or paired uncertainty analysis because daily observations are temporally dependent. Computational reproducibility requires a clean-environment run with pinned package versions before public release.

The final paper should replace the preliminary tables with a table containing method, forecast type, scenario count, retained-zero and imputed-zero cost, degradation cost under each tested proxy, total cost, grid import, export, curtailment, throughput, SOC bounds, constraint violations, mean solve time, 95th-percentile solve time, and paired uncertainty intervals versus the rule-based baseline.


## Appendix C. Detailed benchmark design and reporting rules

The benchmark was designed to separate three sources of performance difference: the policy class, the information available to the policy, and the physical/economic model. A policy is not allowed to use target-day PV or load values while constructing a forecast. The target-day values enter only after the schedule has been produced. This distinction is particularly important for the daily-reset LP, because an optimization model can otherwise be given perfect information inadvertently through a scenario sheet or a preprocessing operation.

The policies are evaluated against the same realized target-day outcomes, but they do not have the same information at decision time. The rule-based policy receives the current hour’s realized PV and load and therefore has a perfect nowcast for that action. The deterministic LP receives only the history-only point forecast, while the stochastic and robust policies receive historical trajectories from the preceding seven days. The LP-based methods do not see target-day realized PV or load when selecting the action; they receive realized information only through the SOC update after execution. This asymmetry must be treated as a confounder, not as a neutral baseline comparison. The final 18-cell ablation now includes a controlled B0/B1 nowcast axis; this resolves the earlier asymmetry for that ablation only. It does not retroactively repair the historical stochastic/robust benchmark artifacts.

The use of seven preceding days is a deliberately simple choice. It allows the stochastic and robust models to use complete trajectories with the same 24-hour length as the optimization horizon. It also makes the scenario source auditable: every scenario can be traced to a timestamped historical day. The choice should not be interpreted as an optimal scenario-window length. A final study should test windows such as 3, 7, 14, and 28 days, and should stratify scenarios by season or day type when this improves calibration without introducing leakage.

The benchmark records the method name, date range, forecast type, scenario count, capacity, power limit, efficiency, SOC bounds, price policy, degradation coefficient, solver, solver status, and output checksum. This metadata is important because two tables with the same method name can otherwise represent different experiments. The repository currently includes JSON summaries and CSV outputs. The final public release should additionally include a single configuration file that generates all reported tables from a clean environment.

The primary ranking metric is not defined as cost alone. The analysis reports a vector of outcomes because different stakeholders may prioritize different objectives. Energy cost measures the interaction between grid import and the price column. Grid import measures dependence on the grid. Curtailment measures renewable energy not served to load or battery. Throughput measures battery use under the chosen convention. SOC bounds and solver status measure feasibility. The final paper should avoid collapsing these dimensions into one score unless an explicit and justified multi-objective weighting is provided.

## Appendix D. Mathematical details for the scenario models

For scenario $\omega$ and period $t$, let $p_t^\omega$, $l_t^\omega$, and $\pi_t^\omega$ denote the scenario PV, load, and price. The first-stage variables are $c_t$ and $d_t$. Scenario recourse variables are $g_t^\omega$, $q_t^\omega$, and $s_t^\omega$. The non-anticipativity condition is represented directly by sharing $c_t$ and $d_t$ across all scenarios. This is stronger and clearer than solving independent deterministic problems and averaging their decisions.

The scenario balance is:

$$g_t^\omega+p_t^\omega-q_t^\omega+d_t=l_t^\omega+c_t \quad \forall \omega,t.$$

The scenario SOC equation is:

$$s_{t+1}^\omega=s_t^\omega+\eta_c c_t-d_t/\eta_d \quad \forall \omega,t.$$

The initial and terminal SOC constraints are imposed for every scenario. In the current benchmark, the common action is chosen before the historical trajectory is known, while the grid import and curtailment variables adapt to the scenario. This setup is intentionally conservative for the battery action and does not claim to represent every possible implementation of recourse.

The stochastic model minimizes the average scenario energy cost. Equal scenario weights are used because the seven days are treated as a transparent historical set rather than a fitted probability distribution. A future version may assign weights based on a calibrated nearest-neighbor or conditional-density model, but such weights would need to be estimated only from information available before the target day.

The robust model introduces an epigraph variable $z$ and imposes $z\ge C^\omega$ for every historical scenario. The objective minimizes $z$ plus throughput cost. This is a finite robust counterpart. It does not model ambiguity around the scenarios, confidence regions, Wasserstein balls, moment sets, or distributional uncertainty. The term “robust” is therefore restricted to the stated finite scenario set.

If grid export is later enabled, the balance should distinguish import and export variables or use a signed grid exchange with separate buy and sell prices. A single nonnegative grid-import variable is insufficient for a credible export analysis. Similarly, if simultaneous charging and discharging is prohibited, a binary operating-mode variable or a provably valid continuous relaxation should be used. These extensions are outside the current diagnostic implementation.

## Appendix E. Forecast evaluation plan

In the final information-value ablation, C1 is a seven-day same-hour mean, C2 is previous-day same-hour persistence, and C3 is an oracle future-PV/load comparator. These are point-information conditions, not probabilistic forecasts. V3 separately reports probabilistic pinball, approximate CRPS, coverage and sharpness diagnostics; empirical intervals remain miscalibrated, and dependent-scenario stochastic MPC remains open.

Point forecasts should be evaluated with MAE and RMSE, but these metrics should not be used alone to select a controller. Probabilistic forecasts should be evaluated with a proper scoring rule such as CRPS, interval coverage, interval width or sharpness, and a dependence diagnostic for the temporal structure of scenarios. For quantile forecasts, pinball loss should be reported at several probability levels. A forecast can have good average CRPS while producing poorly calibrated tails, so seasonal and extreme-condition diagnostics are needed.

The forecast split should be rolling-origin rather than a random split. At each origin, all training information must precede the target horizon. If hyperparameters are tuned, the tuning window must also precede the evaluation window. The final test days should not be reused for choosing scenario count, degradation coefficient, or controller structure. This is particularly important when the study compares several methods and several data treatments.

The decision layer should be evaluated under controlled forecast perturbations. One useful experiment is to take the same perfect-information target day and add calibrated errors with increasing variance. Another is to preserve marginal errors while destroying temporal correlation, which can test whether the optimizer benefits from realistic dependent scenarios. A third is to compare underforecasting and overforecasting asymmetry because battery feasibility and grid import respond differently to the two error directions.

## Appendix F. Degradation and tariff sensitivity plan

The current EUR 0.01/kWh throughput penalty is a diagnostic proxy. It is useful because it discourages gratuitous cycling and makes the throughput trade-off visible, but it should not be interpreted as a measured lifetime cost. The next experiment should sweep the coefficient over a transparent grid, for example zero, 0.005, 0.01, 0.02, and 0.05 EUR/kWh, while holding all other assumptions fixed. The purpose is to quantify total-cost and throughput sensitivity at plausible penalty levels without presupposing a ranking change.

A more detailed aging model could count equivalent full cycles, distinguish charge and discharge efficiencies, and include calendar aging. If the temperature data in the three measured SOC profiles are used, the paper must not extrapolate a one-day temperature observation into an annual electrochemical model without justification. A conservative alternative is to present a parametric degradation sensitivity and label it as such.

The tariff model also requires clarification. The current objective multiplies nonnegative grid import by the source price. It does not include export revenue, fixed charges, network charges, taxes, peak demand charges, or retail markups. The market price may be appropriate for a wholesale or day-ahead scheduling experiment, but it is not automatically the price paid by the building. The final paper should name the market product explicitly, state the timezone, and avoid calling the output a household electricity bill unless a retail tariff is provided.

## Appendix G. Statistical analysis plan

Because the evaluation observations are consecutive days, a simple independent-sample t-test is not sufficient for the final method comparison. For the final 18-cell ablation, paired daily differences versus the stateful rule and paired information-axis contrasts have 7- and 14-day moving-block intervals (5,000 resamples). This closes the interval requirement for that experiment only. The historical benchmark-wide IID statistics and extreme-condition analysis remain open. Seasonal stratification should be reported because the PV and building operating patterns differ across winter, spring, summer, and autumn.

The analysis should also report the distribution of daily outcomes rather than only the annual sum. A method can win on a small number of high-price days while losing on most ordinary days. Useful figures include paired daily cost differences, throughput distributions, seasonal boxplots, and a scatter plot of forecast error against policy regret. If the price-zero policy changes the ranking, that should appear as a separate panel or table rather than as a hidden preprocessing choice.

A final claim should be phrased in terms of the tested protocol and confidence interval. For example, “the stochastic policy reduced mean energy cost but increased throughput under the retained-zero-price condition” is more defensible than “stochastic optimization improves economic performance.” If the interval includes zero, the paper should say that the evidence is inconclusive rather than selecting the sign of the point estimate.

## Appendix H. Practical significance and deployment interpretation

A controller that reduces cost by a small amount while increasing throughput may not be attractive if the battery replacement cost is material. A controller that slightly increases cost but reduces grid dependence or curtailment may still be valuable for a different operational objective. The benchmark therefore treats economic, energy, and physical metrics as separate dimensions.

The measured 2.4 kWh capacity is small relative to the raw-to-kW building load scale. This matters for interpretation: the battery may have limited ability to shift the building's full demand profile, so self-consumption and grid-import outcomes can be dominated by load magnitude rather than scheduling sophistication. A final paper should report the battery-to-peak-load ratio and battery-to-daily-energy ratio after the unit contract is fixed.

The benchmark is also not a resilience study. The dataset article warns that clustering can omit extreme conditions, and the current models do not represent outages, islanding, voltage constraints, or reserve requirements. Robust optimization against seven historical days should not be described as resilience protection. A resilience extension would require explicit outage scenarios and a different objective.

The open benchmark can nevertheless support future work. A second public dataset could test climate and load-transferability. A probabilistic forecasting module could test whether calibration improves decisions. A decision-focused learning module could test whether training on operational regret helps. A richer tariff could test whether arbitrage changes the ranking. Each extension should preserve the same baseline and data-audit discipline so that added complexity remains interpretable.


## Appendix I. Quality-control checks

The implementation should perform the following checks before generating any reported table. The timestamp parser must reject non-date rows and report the rejected count. The cleaned time index must be monotonic and must contain the expected number of hourly observations. A separate check must confirm that the EUR/MWh and EUR/kWh columns agree within numerical precision for every valid row. A data-quality report must list all zero prices, all missing values, and all observations outside the physical bounds used by the model.

For every optimization output, the energy-balance residual should be calculated independently from the solver expression and its maximum absolute value reported. The SOC residual should be checked for every period and scenario. The minimum and maximum SOC should be compared with the declared bounds. The solver termination condition should be recorded, and any non-optimal or infeasible result should stop the pipeline rather than silently produce a partial table. These checks are simple but important because a summary table can look plausible even when one constraint is indexed incorrectly.

The policy simulator should also be tested separately from the optimizer. A one-period hand calculation can verify the sign convention for charge and discharge. A synthetic day with zero load and positive PV can verify that curtailment is nonnegative. A synthetic deficit day can verify that discharge is limited by available SOC and that grid import covers the remaining load. A constant-price day can verify that the degradation proxy discourages unnecessary cycling. These unit tests do not prove physical validity, but they reduce the risk that a coding error is interpreted as a scientific finding.

The final public workflow should create a new output directory for each experiment. Each directory should contain the configuration, input checksums, code version, solver version, summary JSON, detailed CSV, and generated figures. Tables in the manuscript should be generated from these outputs rather than manually copied. This rule prevents small rounding or filtering differences from entering the paper during revision.
## Appendix J. What would constitute a defensible final contribution

The contribution should be finalized only after the remaining experiments are complete. There are several scientifically acceptable outcomes. If probabilistic forecasts are calibrated and produce lower decision regret than point forecasts across seasons, the paper can contribute a calibrated forecast-to-control benchmark. If robust optimization reduces constraint violations or tail regret at a measurable cost, the contribution can focus on the risk–cost frontier. If no advanced method improves the transparent baseline, the paper can present a reproducibility and negative-results study showing the conditions under which complexity is not justified. If performance differences are statistically indistinguishable, the contribution can be the open protocol and the evidence that the methods cannot be ranked reliably without better data and uncertainty characterization.

What would not constitute a defensible contribution is selecting a method because it has the most sophisticated name, changing the price-zero treatment after looking at results, using a future target day to construct scenarios, reporting only energy cost while omitting throughput, or describing the provisional degradation coefficient as a measured battery lifetime cost. The benchmark is designed specifically to make these practices visible.

The paper should also distinguish scientific contribution from engineering usefulness. A simple rule-based controller may be attractive because it is easy to implement and reacts to current measurements. A stochastic controller may be useful when the operating environment has high forecast uncertainty and a reliable scenario model. A robust controller may be useful when tail risk or constraint violation has greater value than average cost. The benchmark does not need one universal winner. It needs to identify which information and objective conditions favor each policy.

## Appendix K. Submission preparation

Before conversion to the target journal format, the author list, affiliations, corresponding-author email, ORCID identifiers, funding statement, conflict-of-interest statement, and author-contribution statement must be completed. The manuscript should be checked against the journal's current article type, reference limit, figure requirements, data-availability policy, and peer-review format. A PDF should be generated from the same source used for the final text, and every table should be checked against the machine-generated CSV output.

The code and data statement should distinguish the public Zenodo source from the project-derived cleaned file. If the repository is made public, it should include a license for the code, an attribution notice for the dataset, a README that reproduces the experiment, and a version tag corresponding to the submitted manuscript. If the repository remains private at submission, the manuscript must not claim that the code is publicly accessible; it should instead describe the code as available from the authors or provide an appropriate repository link at the time of submission.

The cover letter should not claim novelty as a new optimizer. It should emphasize the open benchmark, the explicit data audit, the fair baseline comparison, and the honest reporting of negative and modest results. The authors should disclose that the economic results are diagnostic until zero-price matching and the final tariff interpretation are complete. Most importantly, the final PDF should not be uploaded until the author has reviewed the exact tables and approved the metadata. External submission is a scientific and administrative action, not an automatic consequence of generating a draft.


## Appendix L. Practical interpretation of the reported rankings

The ranking in the tables should be read as a conditional statement. It describes the interaction between one public dataset, one working unit conversion, one no-export balance, one provisional throughput coefficient, and a specific information contract. The daily-reset rule-based result is affected by SOC-reset free energy, while the protocol-aligned results use carried SOC and a lower-bound terminal rule. Changing the information contract, including whether day-ahead price is known, can change the ranking without implying that the original computation was incorrect.

The rule-based policy uses current observations and therefore has a current-hour PV/load nowcast, but its historical daily-reset implementation also receives a SOC-reset advantage and is not a fair continuous-operation comparator. The corrected information-value experiment includes A1 history-only, A2 known day-ahead price (under the stated 13:00 assumption), and A3 oracle price. In this one-site run, A2 and A3 are nearly equal for some cells, but this conditional result does not make price information generally irrelevant. The separate price-aware baseline study further shows that daily price ranking can recover much of the modeled oracle/no-battery headroom; it is a hindsight/day-ahead comparator, not evidence that a simple deployable policy dominates optimization. Deterministic, stochastic, and robust daily-reset outputs remain within-day diagnostics and must not be ranked as continuous-operation policies.

For an energy-systems reader, the appropriate conclusion is therefore not “optimization fails.” It is that the value of optimization is conditional on information quality, objective specification, and battery economics. For an AI reader, the conclusion is similar: better predictive accuracy is not enough unless the uncertainty representation improves the downstream decision. For a reproducibility reader, the strongest result is that the unit and zero-price audit materially changes how confidently one can interpret any cost table. These three perspectives motivate the final experiments and define the scope of the benchmark contribution.

## Author Checklist before submission

- [ ] Resolve the 8 Porto-specific same-period price mismatches (legacy Spain-column audit found 10); verify source field, timestamp/period label, timezone, and DST; rerun decisions against any verified corrected full-year series.
- [ ] Confirm the raw-unit interpretation with the data authors or preserve the scale ambiguity with complete sensitivity results.
- [x] Execute oracle, nowcast-aligned LP/MPC, persistence, seven-day mean, and corrected stateful lower-bound-terminal experiments.
- [x] Add causal probabilistic forecast diagnostics with pinball loss, approximate CRPS, coverage, and sharpness; empirical intervals remain miscalibrated and dependent-scenario stochastic MPC remains open.
- [x] Run the three-axis A1/A2/A3 price-information ablation under the stated assumed publication-time contract; price-source/time verification remains open.
- [x] Add simple price-aware stateful baselines and 7-/14-day block-bootstrap comparisons; daily price ranking is explicitly non-deployable without same-day price information.
- [ ] Replace the 0.01 EUR/kWh proxy with a sourced aging model and document cycle-depth, temperature, calendar-aging, and replacement assumptions.
- [x] Add paired moving-block intervals to the final 18-cell ablation and price-aware baseline comparisons; broader benchmark-wide inference and extreme-condition analysis remain open.
- [ ] Add ≥3 additional site-years or retain the explicit single-site/year external-validity limitation; current screening passed zero additional site-years.
- [x] Run clean locked-environment tests/smoke with `make all`; broader automated energy-balance/SOC property testing remains open.
- [x] Complete tie-break sensitivity for 7 selected cells × 20 deterministic/random/solver variants and compare their spread to the reported contrasts; inference remains limited to these tested variants.
- [x] Verify all 26 numbered references and DOI metadata; journal style, author metadata, declarations, and data/code release remain open before submission.
- [ ] Decide the final contribution only after the scientific gates above are closed; do not claim a new optimizer or general “simplicity beats complexity” result.
