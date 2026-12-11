# Ausgrid Solar Home Electricity Data (`ausgrid_solar_home`): evidence audit

| Gate | Status | Evidence-based finding |
|---|---|---|
| `raw_access` | pass | A publicly downloadable 57,038,633-byte ZIP mirror returned HTTP 200 (HEAD only; no raw data downloaded). The dataset catalogue says the Ausgrid files are CSV and links to the provider, but the current Ausgrid landing page and documented archive URL return HTTP 404. Public access therefore exists through a mirror, despite the failed original links. [1] [2] [3] |
| `license_reuse` | pass | Data.gov.au identifies the dataset licence as Creative Commons Attribution 3.0 Australia. Reuse is supported subject to attribution and licence terms. [1] |
| `paired_pv_load` | pass | Ausgrid’s catalogue description reports gross solar generation and household electricity consumption; the NEAR/CSIRO description identifies gross generation, net controlled-load, and general consumption for 300 solar homes. [1] [4] |
| `coverage_8000_valid_hourly` | not_attempted | Metadata establishes half-hour data for 300 homes covering 1 July 2010–30 June 2013, but does not establish the count of valid hourly observations after conversion/quality filtering. The raw archive was not downloaded, consistent with the no-bulky-download instruction; therefore the 8,000-valid-hour threshold was not tested. [1] [2] [4] |
| `units_semantics` | not_attempted | Channel concepts are described (gross solar generation, general consumption, and, for some customers, controlled-load consumption), but the accessible metadata does not establish the underlying column units and exact interval-energy semantics. Exact field/unit wording was not independently verifiable without the data notes inside the archive. [1] [2] [4] |
| `timestamp_aggregation` | not_attempted | The source describes 30-minute/half-hourly observations, which establishes sampling cadence, but accessible metadata does not establish timestamp convention, timezone/DST treatment, or interval-boundary semantics needed to verify hourly aggregation. Those details were not independently verified without the archive’s notes. [1] [2] [4] |
| `same_market_official_day_ahead_price` | fail | The household data is in NSW, Australia, within the NEM. AEMO describes the NEM as a wholesale spot market; its next-day regional price series is explicitly “pre-dispatch (forecast)” to the end of the next market day, not a cleared/official day-ahead market price. Thus there is no official same-market day-ahead clearing price to pair with these observations. NEM dispatch/spot or pre-dispatch forecasts are not equivalent substitutes for this gate. [5] [6] |

## Access checks and scope notes

Material URLs attempted: the [data.gov.au dataset record](https://data.gov.au/data/dataset/nsw-solar-home-electricty-data) and its [resource record](https://data.gov.au/data/dataset/nsw-solar-home-electricty-data/resource/d2dc76f0-22e3-4efc-bed9-bb4e0e50f0db) both loaded successfully. The resource states “The data via Ausgrid website is in csv” and lists CC BY 3.0 Australia. The resource’s current outbound link, `https://www.ausgrid.com.au/Industry/Our-Research/Data-to-share/Solar-home-electricity-data`, returned HTTP 404 (Not Found). The older listed URL, `https://www.ausgrid.com.au/Industry/Innovation-and-research/Data-to-share/Solar-home-electricity-data`, also returned HTTP 404. The GitHub README’s documented 2012–13 archive, `https://www.ausgrid.com.au/-/media/Documents/Data-to-share/Solar-home-electricity-data/Solar-home-half-hour-data---1-July-2012-to-30-June-2013.zip`, returned HTTP 404 (Not Found). No raw archive was downloaded. The GitHub README’s public mirror `https://pierreh.eu/downloads/Ausgrid_solar_home_data.zip` returned HTTP 200, `Content-Type: application/zip`, `Content-Length: 57038633` (HEAD only). This verifies public raw access via a third-party mirror, not the current health of the original provider endpoint. [1] [2] [3]

The Australia/NSW location means Madeira-specific market availability and Germany-specific price-package fields are not applicable to this candidate; neither geography was used as a proxy. For Ausgrid’s actual market, AEMO provides day-ahead *forecasts* through pre-dispatch, but those are forecast prices rather than an official same-market day-ahead market price. [5] [6]

## References

[1]: https://data.gov.au/data/dataset/nsw-solar-home-electricty-data "Data.gov.au Solar Home Electricity Data record"
[2]: https://data.gov.au/data/dataset/nsw-solar-home-electricty-data/resource/d2dc76f0-22e3-4efc-bed9-bb4e0e50f0db "Data.gov.au dataset resource record"
[3]: https://github.com/pierre-haessig/ausgrid-solar-data "Ausgrid solar data README with archive links and channel descriptions"
[4]: https://near.csiro.au/assets/42966a8f-bc3c-4bde-91d6-91bc5826aa21 "CSIRO NEAR Ausgrid dataset description"
[5]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/about-the-national-electricity-market-nem "AEMO About the National Electricity Market"
[6]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/pre-dispatch "AEMO Pre-dispatch data"
