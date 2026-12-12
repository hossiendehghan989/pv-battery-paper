# Unit-contract evidence package — PV/load unit, scale, and timestamp semantics

**Date:** 2026-12-12 (all web sources accessed 2026-12-12)
**Scope:** every verifiable public statement about the unit, scale,
average-power vs interval-energy meaning, interval convention, and timezone
of the PV and consumption columns in the source dataset, plus physical-scale
plausibility bounds computed from the delivered series. This package does
**not** close the unit gate: only the dataset authors can confirm the
contract. A draft confirmation email is prepared separately
(`paper/unit_confirmation_email_draft.md`) and has **not** been sent.

## 1. What the public sources state (exact quotes)

### 1.1 Zenodo record — internal contradiction in one record

Dataset: *Dataset for daily energy management: Renewable generation,
consumption, and storage*, v1.1, DOI 10.5281/zenodo.15394961,
https://zenodo.org/records/15394961 (v1.0 record:
https://zenodo.org/records/14918474). The project archive records that the
v1.1 `Dataset.xlsx` has the same MD5 as the v1.0 file
(`5bca1590f3146a3c9e82835da376d1c7`; `data/SOURCE.md`).

- High-level description: "This dataset provides annual hourly data on
  renewable generation (kWh), consumption (kWh), and energy prices
  (EUR/kWh)."
- Sheet description in the same record: "'2023 data' sheet: Contains hourly
  data for the entire year of 2023, including timestamp (column A), PV
  generation (kW) (column B), Consumption (kW) (column C), Consumption
  (p.u.) (column D), Energy price (EUR/MWh) (column E), Energy price
  (EUR/kWh) (column F)."
- The workbook README copy in this repo (`data/Zenodo_README.md`) repeats
  the sheet labels: "PV generation (kW)", "Consumption (kW)",
  "Consumption (pu): Normalized by the annual peak load". It says nothing
  about averaging, interval convention, or timezone; the timestamp column
  is described only as "Timestamp".

So the record simultaneously labels the same columns kWh (description) and
kW (sheet description), and never states the numeric scale. The delivered
raw maxima are 5,429 (PV) and 11,866 (consumption), which are consistent
with neither label taken literally at face value for a single research
building (Section 3).

### 1.2 Data in Brief article (de Lima et al. 2025)

*Daily data for energy management: Renewable generation, consumption and
storage*, Data in Brief 61, 111717, DOI 10.1016/j.dib.2025.111717;
open-access text: https://pmc.ncbi.nlm.nih.gov/articles/PMC12175720/

- "The authors acquired PV generation and demand data at the GECAD research
  center from building N (GECAD) located at ISEP in Porto/Portugal."
  (Sec. 3.1)
- "This dataset spans from January 1, 2023, to December 31, 2023, comprising
  8,760 data (365 days x 24 hours), with one value recorded for each hour
  of the year." (Sec. 3.1) — "one value recorded for each hour" does not
  say whether the value is an hourly mean power, an interval energy, or an
  instantaneous sample.
- Table description repeats the workbook labels: "PV generation (kW)
  (column B)", "Consumption (kW) (column C)" (Sec. 3.3), including for the
  representative-scenario sheets.
- Battery: "Real battery charging and discharging data were collected from
  the BMS of three battery energy storage systems (BESS) with 2.4 kWh of
  capacity each." (Sec. 3.2) Battery profiles are 15-minute SOC/temperature
  from 2024-08-08 to 2024-08-09, i.e. a different period from the 2023
  PV/load series.
- Acquisition: "The authors also collected hourly demand data and solar
  power output from GECAD Research Group." (Specifications Table). No
  meter model, sampling/aggregation rule, timezone, or interval convention
  is stated for the PV/load columns anywhere in the article. (The
  every-second measurement averaged over 15 minutes described in Sec. 4.2
  concerns the battery profiles only.)
- Corresponding author: Zita Vale, zav@isep.ipp.pt; first author Tayenne
  Dias de Lima, tdl@isep.ipp.pt (Contributor Information).

### 1.3 GECAD building descriptions (independent of the dataset)

- GECAD competition page (manuscript ref. [26]),
  https://www.gecad.isep.ipp.pt/ERM-competitions/2021-building-consumption/ :
  "The building has photovoltaic panels with a generation peak of 7.5 kW".
  For that competition's (different, 5-minute) dataset: "The provided
  values of power, included in data sets, represent the mean of instant
  power during 5 minutes." This shows the group's convention of
  interval-mean power in at least one related release, but it is not a
  statement about the 2023 hourly workbook.
- Khorram et al., *Energy Informatics* 2018, 1:9,
  https://link.springer.com/article/10.1186/s42162-018-0008-4 : the GECAD
  office building "consists of a corridor and 9 offices named N101,
  N102… N109"; "there is a PV system with maximum 7.5 KW capacity"; six
  energy meters measure consumption and generation.
- Vale et al., *J. Smart Environ. Green Comput.* 2022, 2:34–45,
  DOI 10.20517/jsegc.2022.06: SCADA integrates Saia Burgess energy
  analyzers (ALE3D5FD10C3A00) "that provide a reading every 10 seconds";
  "the photovoltaic generation panels installed in the roof, which has a
  total peak of 7.5 kW"; data stored in 10-second periods. Again: this
  documents the metering infrastructure, not the hourly aggregation rule
  used for the 2023 workbook.

### 1.4 What no public source states

Searched 2026-12-12: the Zenodo record, the Data in Brief article, the
GECAD competition page, and the GECAD building/SCADA descriptions above.
None states, for the 2023 hourly PV/consumption columns:

1. the numeric scale (whether 5,429 means 5,429 W, 5.429 kW, 5,429 Wh, …);
2. average power over the hour vs interval energy vs instantaneous sample;
3. start-of-interval vs end-of-interval timestamp convention;
4. the timestamp clock (UTC, fixed UTC+1, or Europe/Lisbon with DST);
5. how sub-hourly meter readings were aggregated to hourly values, or how
   missing/zero readings were treated in that aggregation.

## 2. Evidence table

| Question | Stated by source | Implied by physical scale (Sec. 3) | Still unknown |
|---|---|---|---|
| Unit label | kWh (Zenodo description) **and** kW (sheet description, Data in Brief) — contradictory | Neither literal reading fits a 7.5 kW-peak building | Which label, if either, the authors intended |
| Numeric scale | Not stated | Raw/1000 is the only scale consistent with 7.5 kW PV peak and 9-office load | Author confirmation of raw = W (or Wh) |
| Avg power vs interval energy | "one value recorded for each hour"; related GECAD release used interval-mean power | Numerically identical at Δt = 1 h after /1000; differs for power-constrained interpretation | Which quantity was recorded |
| Interval convention | Not stated | PV label-hour centroid (winter 13.18, summer 13.79) is consistent with start-of-interval on fixed UTC+1, and equally with end-of-interval Europe/Lisbon; not decisive | Start vs end convention |
| Timestamp clock | Not stated for PV/load; price column proven fixed-UTC+1 labels (OMIE ledger) | Summer cannot distinguish fixed UTC+1 from WEST (identical); winter peak label 13 mildly favours the price column's clock, confounded by panel orientation/weather | Whether PV/load share the price clock |
| Aggregation from meters | SCADA meters read every 10 s (2022 description); hourly rule unstated | — | Aggregation and missing-data rule |

## 3. Physical plausibility bounds (computed, not confirmation)

All quantities recomputed from `data/cleaned_2023_hourly.csv` by
`src/revision_unit_plausibility.py`; table in
`results/revision/unit_plausibility.csv`. Cleaned values are raw/1000.

**Literal-kW (or literal-kWh) reading — excluded.** PV maximum would be
5,429 kW, i.e. 723.9× the documented 7.5 kW building PV peak, with an
implied capacity factor of 95.3 against that peak. No rescaling of the
building description accommodates this; the literal labels cannot both be
unit and scale.

**Raw/1000 reading — physically coherent, with one soft spot.**

- PV: annual 6,263.31 kWh, mean 0.715 kW, max 5.429 kW = 72.4% of the
  7.5 kW peak (a plausible hourly-mean maximum below nameplate),
  peak/mean ratio 7.59, 4,714 positive hours, 4,046 exact-zero hours.
- Specific yield vs 7.5 kWp: 835 kWh/kWp, capacity factor 9.53%. This is
  **below** typical Porto PVGIS yields (roughly 1,280 kWh/kWp laid flat to
  about 1,450–1,510 kWh/kWp at optimal tilt, PVGIS 5.3/SARAH3 as reported
  by secondary calculators accessed 2026-12-12). The shortfall does not
  refute raw/1000 — orientation, shading, downtime, curtailment, partial
  metering, or a nameplate that overstates the 2023 installed capacity
  could each explain part of it — but it means the yield check is
  supportive only at order-of-magnitude level, not a tight confirmation.
  It also flags a question for the authors (installed capacity in 2023,
  outages, metering boundary).
- Load: annual 22,024.94 kWh, mean 2.514 kW, max 11.866 kW, peak/mean
  4.72, mean daily energy 60.34 kWh. Against the documented 9 offices:
  mean 0.279 kW/office and peak 1.318 kW/office — ordinary office-building
  magnitudes. PV/load annual ratio 0.284; PV exceeds load in 770 hours.
- Battery relation: one 2.4 kWh unit equals 0.955 h of mean load and
  3.98% of mean daily load energy — small but decision-relevant, matching
  the manuscript's scale discussion. Under the literal reading the same
  battery would be ~3.4 seconds of mean load, which is absurd for the
  described experiments.

**Average-power vs interval-energy — numerically indistinguishable here.**
If raw values are watts of hourly-average power, interval energy is
raw/1000 kWh; if raw values are watt-hours per interval, interval energy
is also raw/1000 kWh. Every energy and cost quantity in the paper is
therefore identical under both readings; only power-constrained
interpretations (e.g. comparing an hourly value with an inverter or
charge-power limit) depend on the distinction. The manuscript already
states this; the evidence package adds that no public source resolves it.

**Timestamp clock — suggestive, not decisive.** PV label-hour centroid is
13.18 in winter (peak label 13) and 13.79 in summer (peak label 14).
Porto solar noon is roughly 12:20–12:35 UTC in winter and 12:20–12:35 UTC
in summer (13:20–13:35 WEST). The observed pattern is consistent with
start-of-interval labels on the price column's fixed-UTC+1 clock, and also
with end-of-interval Europe/Lisbon labels; a west-of-south array or
systematic afternoon weather asymmetry could produce a similar shift under
other conventions. Summer labels cannot distinguish fixed UTC+1 from WEST
at all. This is a consistency check, not proof that PV/load share the
price clock.

## 4. Gate status after this package

The unit gate **remains open**. What changed: the contradiction is now
documented with exact quotes and URLs, the literal reading is excluded by
arithmetic against the documented 7.5 kW peak, raw/1000 is bounded as the
only physically coherent scale (with the low specific yield flagged
honestly), and the remaining unknowns are reduced to five precise
questions for the authors (draft email prepared, not sent). Acceptance
criterion unchanged: written author confirmation archived in the repo, or
documented non-response after a stated attempt.
