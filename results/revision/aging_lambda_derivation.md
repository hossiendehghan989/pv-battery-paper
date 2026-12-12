# Illustrative pack-only combinations for the throughput coefficient λ

Status: derivation and sensitivity evidence for the aging gate. This document
does **not** claim a validated aging model for the Porto 2.4 kWh units: the
source dataset does not identify the battery chemistry, manufacturer, or
temperature exposure. It places the λ = 0.01 €/kWh throughput proxy beside
illustrative source combinations and tests modeled sensitivity; it does not
establish a unit-specific or measured degradation cost.

## Definition (matching the manuscript objective)

The LP charges λ per kWh of charge-plus-discharge throughput, λ(c+d).
A replacement-cost amortization gives

λ = C_rep / T_cd,

where C_rep is the battery replacement cost per kWh of rated capacity and
T_cd is lifetime charge-plus-discharge throughput per kWh of rated capacity
to the end-of-life (EOL) criterion. With discharge throughput T_d and the
manuscript efficiencies ηc = ηd = 0.95, restoring SOC after delivering
1 kWh of discharge requires 1/(ηcηd) ≈ 1.108 kWh of charge, so
T_cd = T_d × (1 + 1/(ηcηd)) ≈ 2.108 × T_d. Literature values quoted per
discharged kWh are therefore about 2.11× the λ used here; the two
conventions must not be mixed.

T_d for cycling at depth of discharge DoD to 80% state of health (SOH),
assuming linear capacity fade (average capacity 90% of rated), is

T_d = N_cycles × DoD × 0.90   [kWh discharged per kWh rated].

## Sourced inputs

### Cycle life at 80% DoD to 80% SOH

| Chemistry / basis | Cycles @ 80% DoD | Source |
|---|---:|---|
| LFP, laboratory data (Saft) used for point estimate | 2,400 | Viswanathan et al. (2022), PNNL-33283, Table 4.3 |
| LFP, developer-reported range, low-LCOS assignment | 2,475–6,250 (4,550 assigned) | Viswanathan et al. (2022), §4.1.4.2 |
| LFP, manufacturer-datasheet average, small systems | 6,050 (reported; excluded) | Viswanathan et al. (2022b), PNNL-33634, Tables 1–3; no common stated EOL threshold |
| NMC, laboratory data (Saft) used for point estimate | 1,520 | Viswanathan et al. (2022), PNNL-33283, Table 4.3 |
| NMC, developer-reported, low-LCOS assignment | 4,805 | Viswanathan et al. (2022), §4.1.4.2 |

PNNL-33283 also reports the DoD dependence used for context: LFP cycles to
EOL (60% rated energy) of 4,800 / 6,000 / 8,000 / 32,000 at reported DoD
100 / 80 / 60 / 30% (Table 4.2, Saft laboratory data), and calendar lives of
16 years (LFP) and 13 years (NMC) (§4.1.4.1). Semi-empirical cell studies
confirm the mechanisms behind the spread: calendar fade grows with
temperature and SOC with √t kinetics (Naumann et al. 2018), and cycle fade
depends on temperature, SOC window, DoD, and C-rate (Schimpe et al. 2018;
Naumann et al. 2020). None of these parameter sets is identified with the
Porto units, so they describe relevant mechanisms but do not identify the
installation's λ.

### Replacement cost per kWh of rated capacity

Only the battery itself wears with throughput; inverter, installation,
sales, and permitting do not, so the amortization basis is pack/battery
replacement, not full installed system cost.

| Basis | Cost | Source |
|---|---:|---|
| Global average Li-ion pack price, 2024 | $115/kWh | BloombergNEF (2024) battery price survey |
| Residential battery pack cost assumption, 2021 | $252/kWh (2020 USD) | NREL Annual Technology Baseline 2022, residential battery storage (Ramasamy et al. 2021; BNEF 2019) |
| Small-system LFP input, 2022 | $534/kWh “Storage Block & BOS” (excluded; not pack-only) | Viswanathan et al. (2022b), PNNL-33634 |

USD values are converted at the ECB 2023 annual-average reference rate,
1.0813 USD/EUR (the dataset year). Cost vintage differences are part of the
illustrative combinations, not adjusted away.

## Illustrative λ combinations (€/kWh of c+d throughput)

| LFP life basis | T_d and EFC (kWh/kWh rated) | $115 pack | $252 pack |
|---|---:|---:|---:|
| Laboratory, 2,400 cycles | 1,728 | 0.0292 | 0.0640 |
| Developer-assigned, 4,550 cycles | 3,276 | 0.0154 | 0.0337 |

For the manuscript's LFP illustration, the two laboratory-life combinations
give λ = 0.0292–0.0640 €/kWh, while the developer-assigned life gives
0.0154–0.0337 €/kWh. Together, the selected pack-only inputs imply about
**0.0154–0.0640 €/kWh** under the stated assumptions; this is an illustrative
combination of differently dated public inputs, not a measured battery cost
or a validated range for the Porto installation. The λ = 0.01 proxy is below
these combinations. The $534/kWh PNNL-33634 value is labeled “Storage Block
& BOS,” not pack-only, and its 6,050-cycle average does not state a common
EOL threshold; neither input is used in the calculation. NMC cycle-life
inputs are not used for this LFP illustration because the Porto chemistry is
unknown. The sensitivity grid λ ∈ {0.01, 0.02, 0.03, 0.05, 0.08, 0.11,
0.14} €/kWh includes the proxy and points within the illustrative combinations;
values ≥0.08 are higher model stress tests, not source-derived LFP costs.

## Calendar-versus-cycle check at observed throughput

At λ = 0.01 the battery-using receding-horizon policies discharge
501.26–877.03 kWh
over the 8,569-hour panel from the modeled 2.4 kWh unit. This is 208.86–365.43
EFC over that panel, or 213.51–373.58 EFC/year when annualized to 8,760 hours.
Using the same 0.90 mean-capacity factor as above, the 2,400-cycle LFP
laboratory input corresponds to 1,728 EFC to 80% SOH, or about 4.6–8.1
cycle-only years at those annualized discharge rates. The 4,550-cycle
developer-assigned input corresponds to 3,276 EFC, or about 8.8–15.3 years.
These are arithmetic under the modeled single-unit, 80%-DoD, linear-fade
assumptions, not service-life predictions. These cycle-only values are below
but approach the cited 16-year LFP calendar-life input; actual chemistry and
operating conditions are unknown, so the effective limiting mechanism cannot
be inferred. A throughput-only λ omits calendar fade, which is one reason the
gate stays bounded rather than closed (see manuscript Sec. 5.3).

## Remaining limitations

- Chemistry, manufacturer, cell format, and temperature exposure of the
  Porto units are unknown. LFP and NMC cycle-life source inputs are listed,
  but the illustrative λ calculation is LFP-only and is not unit-specific.
- Linear fade to 80% SOH and a single DoD point (80%) compress the
  DoD/SOC/C-rate/temperature dependence documented by Naumann et al.
  (2018, 2020) and Schimpe et al. (2018). The 80%-DoD basis may overstate
  fade per kWh for shallow micro-cycling relative to this illustration, but
  the magnitude is not quantified here.
- Replacement cost excludes labor, disposal/recycling, downtime, and any
  residual value at 80% SOH; including them raises λ.
- No discounting: λ is an undiscounted amortization, matching the LP's
  undiscounted objective.

## References for this derivation

- BloombergNEF (2024). Lithium-ion battery pack prices see largest drop
  since 2017, falling to $115 per kilowatt-hour. Press release, 10 Dec 2024.
- Naumann, M., Schimpe, M., Keil, P., Hesse, H. C., & Jossen, A. (2018).
  Analysis and modeling of calendar aging of a commercial LiFePO4/graphite
  cell. Journal of Energy Storage, 17, 153–169.
  https://doi.org/10.1016/j.est.2018.01.019
- Naumann, M., Spingler, F. B., & Jossen, A. (2020). Analysis and modeling
  of cycle aging of a commercial LiFePO4/graphite cell. Journal of Power
  Sources, 451, 227666. https://doi.org/10.1016/j.jpowsour.2019.227666
- NREL (2022). Annual Technology Baseline: Residential Battery Storage.
  https://atb.nrel.gov/electricity/2022/residential_battery_storage
- Schimpe, M., von Kuepach, M. E., Naumann, M., Hesse, H. C., Smith, K., &
  Jossen, A. (2018). Comprehensive modeling of temperature-dependent
  degradation mechanisms in lithium iron phosphate batteries. Journal of
  The Electrochemical Society, 165(2), A181–A193.
- Viswanathan, V., Mongird, K., Franks, R., Li, X., Sprenkle, V., & Baxter,
  R. (2022). 2022 Grid Energy Storage Technology Cost and Performance
  Assessment. PNNL-33283, Pacific Northwest National Laboratory.
- Viswanathan, V., Mongird, K., & Kerby, J. (2022). Native Renewables, Inc.
  Analysis of Small-Scale Storage Options. PNNL-33634, Pacific Northwest
  National Laboratory.
- European Central Bank. Euro foreign exchange reference rates, annual
  average 2023: 1.0813 USD/EUR.

## Sweep outcome (2026-12-12)

`src/revision_aging_lambda_sweep.py` re-ran the Section 5.4 receding-horizon
experiment unchanged (same panel, policies, interpolation, scenario
construction, bootstrap seed) at λ ∈ {0.01, 0.02, 0.03, 0.05, 0.08, 0.11,
0.14} EUR/kWh. The λ=0.01 row reproduces the published totals exactly.
Outputs: `aging_lambda_sweep.csv`, `aging_lambda_bootstrap.csv`.

- λ=0.02 (inside the illustrative pack-only combinations): ranking is
  preserved, with smaller gaps (scenario−q50 −€3.23, CI −4.93…−1.53;
  scenario−persistence +€4.59, CI 2.09…7.19).
- λ=0.03: both headline contrast intervals span zero (scenario−q50 −€0.12,
  CI −1.67…1.38; scenario−persistence +€2.05, CI −0.39…4.36).
- λ=0.05: scenario beats persistence by €5.63 (CI 3.79…7.71) because it
  nearly stops cycling (6 kWh throughput over the 8,569-hour panel vs
  1,056 kWh at the proxy), while
  persistence is €5.52 worse than no battery.
- λ≥0.08, above the illustrative pack-only combinations: every policy is
  within €1.62 of the modeled no-battery total; throughput is ≤39 kWh over
  the 8,569-hour panel.
  These are higher-penalty model stress tests, not sourced cost estimates.
  The no-battery path retains its unvalued 1.2 kWh ledger placeholder while
  battery policies end at 0.24 kWh, so these totals are not terminal-inventory-
  neutral; no terminal value or re-optimization is included.

No NMC cost corner is included in the manuscript's LFP illustration because
the installed chemistry is unknown. The 18-cell delivered ordering was not
re-optimized beyond λ=0.05; its sensitivity claim remains bounded to that
delivered grid and does not establish robustness at higher penalties.
