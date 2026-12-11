# Data card — Porto 2023 pilot

## Identity and access

The supplied project contains the derived file `data/cleaned_2023_hourly.csv`, with SHA-256 `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`. The underlying dataset is Zenodo version 1.1, DOI `10.5281/zenodo.15394961`, and the source paper identifies Building N at GECAD/ISEP, Porto. The review archive intentionally omits source workbooks and daily OMIE files; exact raw-to-clean reproduction requires their separately documented download.

## Signals and time semantics

The derived pilot has 8,760 continuous hourly rows, with non-negative PV and load fields in a project “working kW” scale and a EUR/kWh price field. It is useful for software prototyping. It does **not** meet the v5 confirmatory input contract: timestamps are timezone-naive, the source metadata conflict on power versus interval-energy semantics, and a complete OMIE 2023 delivery-period/DST ledger is absent. It is also the original study site rather than an external site-year.

## Eligibility verdict

| Criterion | Status | Evidence / reason |
|---|---|---|
| Public raw access | pass | Zenodo record cited by the supplied provenance audit. |
| Reuse licence | pass | CC BY 4.0 is recorded in the supplied audit. |
| Paired gross PV and load | pass for supplied derived series | Both fields exist, but raw mapping is not in this archive. |
| ≥8,000 valid hours | pass | 8,760 rows; 8,759 one-hour differences recorded in the source audit. |
| Units/signs documented | fail | Official metadata conflict between kWh and kW; author confirmation is absent. |
| Time/DST/aggregation documented | fail | Naive timestamps cannot establish zone, DST or interval label. |
| Same-market official day-ahead price | fail for confirmatory use | The project has only a market-price proxy and unresolved OMIE mapping. |

**Final v5 status:** ineligible as an external confirmatory site-year. It may be used only for labelled exploratory pipeline and software checks.

## Sources

[1]: https://doi.org/10.5281/zenodo.15394961 "Dataset for Daily Energy Management"
[2]: https://pmc.ncbi.nlm.nih.gov/articles/PMC12175720/ "Daily data for energy management"
