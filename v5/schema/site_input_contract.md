# V5 site-year input contract

Each `data/clean/<site_year>.csv` must have one row per modeled interval and these required fields:

| Field | Type | Meaning |
|---|---|---|
| `timestamp` | ISO 8601 with UTC offset | Start of interval; no timezone-naive timestamps permitted. |
| `pv_kwh` | float ≥ 0 | Gross PV energy during the interval, in kWh. |
| `load_kwh` | float ≥ 0 | Gross electrical-load energy during the same interval, in kWh. |
| `price_eur_per_kwh` | float | Official day-ahead import-energy component for the matching market/zone and delivery interval. |
| `interval_hours` | float > 0 | Duration of the modeled interval. |
| `site_id`, `market_zone`, `data_version` | string | Provenance keys. |

Each site-year also requires a versioned companion metadata record containing the site identifier, latitude/longitude (or an approved privacy-preserving spatial representation sufficient for solar geometry), elevation if available, IANA timezone, source of coordinates, meter boundary, timestamp label, and DST resolution policy. Solar-elevation/clear-sky features may not be calculated until this companion record is complete.

A data card must state the raw filename/URL/version/hash, licence, raw fields, transformations, sign convention, timezone/DST convention, aggregation rule, missing-data treatment and official price evidence. Net load, meter export, or a price from a different market cannot substitute for the required fields.

`pv_kw` and `load_kw` are optional derived average-power fields, defined as energy divided by `interval_hours`. They must not replace the energy fields in the canonical contract.
