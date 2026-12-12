# Sourced degradation-cost range for the throughput coefficient λ

Status: derivation and sensitivity evidence for the aging gate. This document
does **not** claim a validated aging model for the Porto 2.4 kWh units: the
source dataset does not identify the battery chemistry, manufacturer, or
temperature exposure. It replaces the bare unsourced proxy λ = 0.01 €/kWh
with a sourced range and tests whether conclusions survive inside it.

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
| LFP, manufacturer-datasheet average, small systems | 6,050 | Viswanathan et al. (2022b), PNNL-33634, Tables 1–3 |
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
Porto units, so they bound λ rather than pin it.

### Replacement cost per kWh of rated capacity

Only the battery itself wears with throughput; inverter, installation,
sales, and permitting do not, so the amortization basis is pack/battery
replacement, not full installed system cost.

| Basis | Cost | Source |
|---|---:|---|
| Global average Li-ion pack price, 2024 | $115/kWh | BloombergNEF (2024) battery price survey |
| Residential battery pack cost assumption, 2021 | $252/kWh (2020 USD) | NREL Annual Technology Baseline 2022, residential battery storage (Ramasamy et al. 2021; BNEF 2019) |
| Small-system LFP battery cost input, 2022 | $534/kWh | Viswanathan et al. (2022b), PNNL-33634 |

USD values are converted at the ECB 2023 annual-average reference rate,
1.0813 USD/EUR (the dataset year). Cost vintage differences are part of the
range, not adjusted away.

## Implied λ range (€/kWh of c+d throughput)

| Life basis | T_d (kWh/kWh) | $115 pack | $252 pack | $534 battery |
|---|---:|---:|---:|---:|
| LFP lab 2,400 | 1,728 | 0.029 | 0.064 | 0.136 |
| LFP developer 4,550 | 3,276 | 0.015 | 0.034 | 0.072 |
| LFP datasheet 6,050 | 4,356 | 0.012 | 0.025 | 0.054 |
| NMC lab 1,520 | 1,094 | 0.046 | 0.101 | 0.214 |
| NMC developer 4,805 | 3,460 | 0.015 | 0.032 | 0.068 |

Reading: for LFP — the dominant stationary chemistry and the plausible
reading for a 2023 research-building unit, though unconfirmed — sourced λ
spans roughly **0.012–0.14 €/kWh**, with central combinations
(developer/datasheet life × pack-to-small-system cost) at **0.015–0.07**.
The manuscript proxy λ = 0.01 sits **below the entire sourced LFP range**,
including its most optimistic corner (2024 pack price × datasheet life).
NMC extends the upper tail to ≈0.21 under laboratory life × small-system
cost. The sensitivity grid therefore covers λ ∈ {0.01, 0.02, 0.03, 0.05,
0.08, 0.11, 0.14} €/kWh, i.e. the proxy, the LFP central range, and the
conservative LFP corner.

## Calendar-versus-cycle check at observed throughput

At λ = 0.01 the receding-horizon policies discharge 501–877 kWh/yr from
the 2.4 kWh unit, i.e. 209–365 equivalent full cycles (EFC) per year.
Against the LFP laboratory life (2,400 cycles at 80% DoD ≈ 1,920 EFC to
80% SOH) that is 5.3–9.2 years to 80% SOH; against developer life
(≈3,640 EFC) 10.0–17.4 years. PNNL calendar lives (16 yr LFP, 13 yr NMC)
are therefore not the binding limit for the high-throughput policies, and
are comparable for the scenario policy — a throughput-only λ understates
aging whenever calendar fade is material, which is one reason the gate
stays bounded rather than closed (see manuscript Sec. 5.3).

## Remaining limitations

- Chemistry, manufacturer, cell format, and temperature exposure of the
  Porto units are unknown; LFP and NMC bounds are both reported.
- Linear fade to 80% SOH and a single DoD point (80%) compress the
  DoD/SOC/C-rate/temperature dependence documented by Naumann et al.
  (2018, 2020) and Schimpe et al. (2018); shallow micro-cycling in the
  schedules ages less per kWh than the 80%-DoD rating implies, so the
  range is conservative in that direction.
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

- λ=0.02 (inside the LFP central range): ranking preserved, gaps shrink
  (scenario−q50 −€3.23, CI −4.93…−1.53; scenario−persistence +€4.59,
  CI 2.09…7.19).
- λ=0.03: both headline contrasts are indistinguishable from zero
  (scenario−q50 −€0.12, CI −1.67…1.38; scenario−persistence +€2.05,
  CI −0.39…4.36).
- λ=0.05: ranking inverts — scenario beats persistence by €5.63
  (CI 3.79…7.71) because it nearly stops cycling (6 kWh/yr throughput vs
  1,056 at the proxy), while persistence is €5.52 worse than no battery.
- λ≥0.08: every policy within €1.62 of the no-battery total; throughput
  ≤39 kWh/yr. At upper-half sourced degradation costs, modeled market-price
  spreads rarely repay cycling this 2.4 kWh unit.

The NMC extreme corner (≈0.21 EUR/kWh) was not swept: by λ=0.11 cycling has
already collapsed to ~1 kWh/yr, so larger λ can only deepen that saturation.
The 18-cell delivered ordering was not re-optimized beyond λ=0.05; its
insensitivity claim remains bounded to the delivered λ grid.
