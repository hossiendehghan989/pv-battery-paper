# Cleaned Porto 2023 hourly file — column dictionary

File: `data/cleaned_2023_hourly.csv`. The file has 8,760 rows, nominally one record per hour from 2023-01-01 00:00 through 2023-12-31 23:00. Timestamps are timezone-naive; official market period/DST semantics remain unresolved. See `data/SOURCE.md` and `research/data_validation_report.md`.

| Column | Meaning | Unit / transformation | Caveat |
|---|---|---|---|
| `date` | Source hourly timestamp | Naive ISO-like timestamp | Local/UTC basis and DST contract not confirmed. |
| `pv_kw` | PV generation used by model | kW working scale; source PV column divided by 1,000 | Strongly supported engineering interpretation, not author-confirmed source metadata. |
| `load_kw` | Building consumption used by model | kW working scale; source consumption column divided by 1,000 | Strongly supported engineering interpretation, not author-confirmed source metadata. |
| `price_eur_per_kwh` | Dataset day-ahead/energy price used by model | EUR/kWh as mapped from workbook field `Energy price (EUR/kWh)` | Official OMIE alignment, timezone and period labels are unresolved; do not treat as a verified retail tariff. |
| `PV generation (kW)` | Source PV column retained for audit | Original workbook values | Workbook labels conflict with plausible physical scale. |
| `Consumption (kW)` | Source consumption column retained for audit | Original workbook values | Workbook labels conflict with plausible physical scale. |
| `Consumption (pu)` | Source normalized consumption | Per-unit value | Normalization convention is described in the dataset source. |
| `Energy price (EUR/MWh)` | Source price column retained for audit | EUR/MWh as labeled in source | Distinct source field; model-price mapping uses `Energy price (EUR/kWh)`. |

The first 20 CSV lines are in `data/external/porto_2023_head20.csv`; file size and SHA-256 are in `data/external/porto_2023_manifest.csv`.
