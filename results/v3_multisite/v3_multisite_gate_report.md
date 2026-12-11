# V3 external data gate report

## PTProsumer (OSF 9xs3a)

The public OSF project was opened and its API was queried. The project declares CC-BY Attribution 4.0. The project description states that it contains 24 Madeira prosumers with separate PV production and net-load signals, UTC timestamps, 1-second CSV measurements, and periods from three months to five years. The OSF storage listing currently exposes `metadata.csv` (1.6 kB) and `data/` and `code/` folders, but the folder listing returned no downloadable data file in this attempt. The small metadata file was downloaded and retained under `results/v3_multisite/raw_attempts/`; no multi-gigabyte data were fabricated or substituted.

Because raw CSV access for a full year and at least one prosumer was not obtained in this run, the gates for raw access, 8,000 valid hourly rows, independent aggregation audit, and paired official same-market price matching are **not passed**. No PTProsumer site-year was added to the benchmark.

## OPSD Household Data

The official package page and datapackage were opened. It declares CC-BY 4.0, 11 households in southern Germany, measured load and PV, and 15-/60-minute files. The package documentation also states that gaps may be interpolated or filled with prior days. This is a usable load/PV source, but it is not Portuguese OMIE market data. A same-market official German bidding-zone day-ahead price series with a reproducible no-credential access path was not established in this run. The task therefore does not substitute OMIE or another region's prices. The OPSD site-year gate is **not passed**.

## Result

Additional site-years passing all requested gates: **0**. No 18-cell ablation was run on either external source, and no pooled inference was produced.

Sources consulted:

- https://osf.io/9xs3a/overview
- https://api.osf.io/v2/nodes/9xs3a/
- https://data.open-power-system-data.org/household_data/
- https://data.open-power-system-data.org/household_data/2020-04-15/datapackage.json
- https://www.nature.com/articles/s41597-025-06118-x
