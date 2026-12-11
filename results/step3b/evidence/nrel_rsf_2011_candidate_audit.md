# Candidate audit: `nrel_rsf_2011`

**Decision: do not advance as a PV–battery arbitrage candidate requiring a location-matched official day-ahead price.** NREL’s RSF dataset is public, CC BY 4.0, hourly, and contains both building load and PV output. Its location is the RSF in Golden, Colorado, where the relevant wholesale structure does not provide an official organized market-wide day-ahead clearing-price series matching the building. Full-year validity and time-zone/interval conventions were not verified because the CSV was not fully retrieved or analyzed.

| Gate | Status | Evidence and qualification |
|---|---|---|
| `raw_access` | pass | The official Data.gov catalog marks access level `public` and links the CSV; the OEDI file URL responded HTTP 200 to HEAD and HTTP 206 to a 1,024-byte range request (total size 470,556 bytes). [1] [2] |
| `license_reuse` | pass | Data.gov metadata and OEDI identify CC BY 4.0. Reuse remains subject to attribution under that license. [1] [2] |
| `paired_pv_load` | pass | The catalog describes both `Total Building (kW)` and `PV (kW)` among measured hourly series; the CSV header independently confirms those columns. [1] [2] |
| `coverage_8000_valid_hourly` | not_attempted | Catalog metadata says 2011 hourly data, but the full CSV was not downloaded or audited for valid/nonmissing aligned rows. The 1 KB range sample establishes the header and a few initial records only; it cannot establish ≥8,000 valid hours. [1] [2] |
| `units_semantics` | pass | Source documentation and CSV headers explicitly label reported building-system and PV values in kW (power, not energy in kWh). The sample contains negative PV values and equalities such as `Building Net` values; the catalog does not define the sign convention or precisely state whether each kW figure is interval-average or instantaneous. Interpret those details cautiously. [1] [2] |
| `timestamp_aggregation` | not_attempted | The source calls the data hourly and the sampled timestamp column is `Date and Time` with one-hour clock labels. No source wording found specifies timezone/DST handling, whether labels mark interval start/end, or aggregation method; those conventions were not independently tested. [1] [2] |
| `same_market_official_day_ahead_price` | fail | The RSF is NREL’s Research Support Facility in Golden, Colorado. FERC describes much of the western traditional wholesale market as utility-managed, with physical trade typically bilateral, and identifies organized day-ahead markets only for specific RTO/ISO footprints. Golden is not in a documented organized day-ahead market footprint. An official market-wide day-ahead clearing-price path matched to this site is therefore structurally unavailable; do not substitute a distant ISO, bilateral price, or unrelated regional index. [3] [4] |

## Findings and attempted sources

The current National Laboratory of the Rockies catalog record (formerly NREL) provides the direct resource, describes the 2011 measured CSV as hourly, and lists the columns `Total Cooling (kW)`, `Total Heating (kW)`, `Total Mechanical (kW)`, `Total Lighting (kW)`, `Total Plug Loads (kW)`, `Total Data Center (kW)`, `Total Building (kW)`, `PV (kW)`, and `Building Net (kW)`. Its resource listing reports a 460 KB file; Data.gov independently reports a CSV resource and a downloadable 470,556-byte OEDI endpoint. [1] [2] The small sample begins with `Day of Week,Date and Time,...`; values include `1/1/2011 0:00`, and sampled PV values include negative numbers. This supports the stated units/fields, not a definitive sign convention or full-year completeness.

The attempted direct file check succeeded: HEAD returned HTTP 200, `Content-Length: 470556`, `Accept-Ranges: bytes`; the range GET returned HTTP 206 and exactly bytes 0–1023. No complete raw file was downloaded. The official catalog record and dataset landing page were readable. The NREL report URL linked by Data.gov, `https://www.nrel.gov/docs/fy13osti/57785.pdf`, was also attempted through page extraction but failed with `could not resolve hostname to public IPs`; this did not block review of the catalog metadata. [1] [2] [5]

For same-market pricing, FERC’s market-structure explanation says wholesale physical trade in traditional western markets typically occurs through bilateral transactions. Its page describes SPP day-ahead market operations beginning in 2014, but the documented footprint does not include Golden, Colorado. FERC’s material is enough to reject an official organized clearing price for this site; no third-party price proxy has been treated as equivalent. [4]

**Regional structure checks (not additional candidate gates).** Madeira must not be assigned a mainland Portugal/OMIE price by assumption. OMIE describes its bids as those of agents in Spain or Portugal and its market zones/interconnection-based coupling, but an ERSE-hosted EEM submission states that Madeira has an isolated electricity system with no interconnection capacity to other production and consumption centers. That is affirmative structural evidence against treating mainland MIBEL/OMIE as a same-market Madeira price; the source does not prove that no separate administrative price exists, only that the mainland coupled day-ahead price is not structurally transferable as Madeira’s market-clearing price. [6] [7]

For Germany, an authoritative price route is Bundesnetzagentur’s SMARD market-data portal: **Wholesale electricity price and commercial exchanges → Electricity price - commercial exchanges**, region Germany. SMARD confirms wholesale price data are available through market-data visuals and downloads, and its notice says the day-ahead price became 15-minute from 1 October 2025 (before that, hourly products). [8] [9] The SMARD API schema exposes the German/Luxembourg market-price series as filter `4169` (“Marktpreis: Deutschland/Luxemburg”), region `DE`, with resolution `hour` and chart-data time-series endpoints. It describes series points as timestamp/value pairs, with timestamps represented as Unix milliseconds in examples; endpoint response records do not identify a local timezone or explicit value unit in the schema itself. The documented paths are `https://www.smard.de/app/chart_data/4169/DE/index_hour.json` for available block timestamps and `https://www.smard.de/app/chart_data/4169/DE/4169_DE_hour_{timestamp}.json` for the selected block. Treat these as official SMARD endpoints documented by an independently hosted OpenAPI reference; the authoritative SMARD portal itself supports the data product and download path. [8] [9] SMARD says downloaded data may be used under CC BY 4.0. [10]

## References

[1]: https://catalog.data.gov/dataset/nrel-rsf-measured-data-2011 "Data.gov NREL RSF Measured Data 2011 record"
[2]: https://data.openei.org/submissions/358 "OEDI NREL RSF Measured Data 2011 record"
[3]: https://data.nlr.gov/submissions/40 "NLR Data Catalog RSF measured dataset and resources"
[4]: https://www.ferc.gov/electric-power-markets "FERC Electric Power Markets"
[5]: https://www.nrel.gov/docs/fy13osti/57785.pdf "NREL RSF metering practices report"
[6]: https://www.omie.es/en/mercado-de-electricidad "OMIE Electricity Market"
[7]: https://www.erse.pt/media/n3xkgssp/eem.pdf "EEM comments to ERSE on Madeira isolated electricity system"
[8]: https://www.smard.de/en "SMARD market data portal"
[9]: https://www.smard.de/en/15-minute-wholesale-prices-available-218078 "SMARD notice on day-ahead price interval change"
[10]: https://www.smard.de/en/downloadcenter/download-market-data "SMARD Download Market Data and data-use license"
[11]: https://smard.api.bund.dev/openapi.yaml "SMARD Strommarktdaten API schema"
