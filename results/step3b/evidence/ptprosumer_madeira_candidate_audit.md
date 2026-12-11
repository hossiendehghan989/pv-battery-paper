# PTProsumer Madeira candidate audit

**Candidate:** `ptprosumer_madeira`  
**Scope:** Source verification only; no modeling or raw-data download.

## Gate assessment

| Gate | Status | Evidence and rationale |
|---|---|---|
| `raw_access` | **pass** | OSF lists the project as public and the paper says per-prosumer CSV files are available from OSF. The OSF storage API returned HTTP 200 and lists public `data/`, `code/`, and `metadata.csv` (1,593 bytes); the data folder was not enumerated or bulk-downloaded in this audit. [1] [2] |
| `license_reuse` | **pass** | OSF metadata explicitly states “CC-By Attribution 4.0 International.” [1] |
| `paired_pv_load` | **pass** | Dataset description reports PV production and electricity consumption as separate signals; files are organized separately as `Production/pr<ID>_prod_<year>.csv` and `Net-Load/pr<ID>_nl_<year>.csv`. The “load” signal is grid import/net-load, not total household consumption. [1] [2] |
| `coverage_8000_valid_hourly` | **pass** | The paper documents 1-second sampling and lists sites monitored over multiple years with >85% completeness for both channels; e.g., PR_03 has 25 May 2018–20 May 2022 and 96.75% net-load / 97.46% PV completeness; PR_20 spans 22 Nov 2019–21 Dec 2023 and 98.70% / 99.47%. These stated spans and completeness comfortably exceed 8,000 valid hourly-equivalent observations per paired site even after aggregation. This is source-reported completeness evidence, not an independently recounted hourly series. [2] [3] |
| `units_semantics` | **pass** | Table 4 identifies `active_power_P1` through `_P3` in Watts; load and production are separate files. Consumption is explicitly measured downstream of the utility meter as grid energy drawn (net-load), while PV is measured upstream of the inverter before self-consumption/export. This distinction should be preserved in any later study. [2] [4] |
| `timestamp_aggregation` | **pass** | Table 4 specifies `timestamp` as `YYYY-MM-DD HH:MM:SS`, recorded in UTC. One-second observations make hourly aggregation feasible; the audit did not aggregate or inspect raw files. [1] [4] |
| `same_market_official_day_ahead_price` | **fail** | Madeira is documented by the European Commission’s Clean Energy for EU Islands/EEM material as an isolated electric system, with Madeira–Porto Santo and Madeira–mainland links marked “no interconnection.” OMIE describes its MIBEL day-ahead market as Spain/Portugal and explains price coupling via interconnection capacity; it does not establish a Madeira price zone or local day-ahead auction. Therefore mainland Portugal/OMIE pricing cannot be asserted as a same-market official Madeira price. [5] [6] |

**Decision:** Reject for a study requiring an official same-market day-ahead price. The PV/net-load source itself is public, openly licensed, paired, documented, and offers multiple sufficiently long sites, but the official market-price gate fails structurally for Madeira on the available authoritative evidence. No absence of any conceivable local tariff or settlement record is claimed; the specific required market-coupled day-ahead price path is unsupported and structurally mismatched.

## Price-path notes: Germany comparator

For Germany, the Bundesnetzagentur’s SMARD market-data visualization provides **Market – Day-ahead prices**: “Weighted wholesale electricity price (day-ahead price on the exchange) for each hour [€/MWh]” and identifies the source as ENTSO-E. Its bidding-zone labels say DE/LU from 1 Oct 2018 and DE/AT/LU before that date. In the official visualization URL, the Germany/Luxembourg series is module `6004362`; `8004169` appears alongside it for the DE/LU-neighbours series. The chart supports hour resolution. This gives an authoritative hourly German day-ahead path and series/module identifiers; the rendered download page does not expose a detailed CSV column header/package-field schema, and no price file was downloaded. SMARD's data-use page permits download, storage, sharing, redistribution, and adaptation under CC BY 4.0 with attribution “Bundesnetzagentur | SMARD.de.” [7] [8] [9]

## Attempted URLs and access outcomes

All successful reads below returned page content (the OSF files API returned HTTP 200). No HTTP/download errors or login/paywall barriers were encountered. The dataset’s bulk raw files were deliberately not downloaded. Nature's main paper was initially returned as partial/truncated content; a targeted direct read of the relevant Data Records section and separate direct reads of Tables 2 and 4 succeeded.

| URL | Result / evidence obtained |
|---|---|
| [OSF project landing page](https://osf.io/9xs3a/overview) | Successful; public project, data organization, signal descriptions, timestamp and units; CC BY 4.0 metadata. |
| [OSF files API](https://api.osf.io/v2/nodes/9xs3a/files/osfstorage/) | Successful HTTP 200; lists folders and public 1,593-byte metadata CSV; no raw bulk download. |
| [Nature Scientific Data paper](https://www.nature.com/articles/s41597-025-06118-x) | Initial partial read; subsequent targeted direct read succeeded for Data Records, processing, timestamps/coverage discussion, and availability. |
| [Nature Table 2](https://www.nature.com/articles/s41597-025-06118-x/tables/2) | Successful; per-site dates and paired-channel completeness. |
| [Nature Table 4](https://www.nature.com/articles/s41597-025-06118-x/tables/4) | Successful; net-load / production CSV schema, UTC timestamp wording, active power in Watt. |
| [EU Clean Energy for EU Islands EEM Madeira PDF](https://clean-energy-islands.ec.europa.eu/system/files/2023-12/CE4EUI_100%25%20RES_EEM-Madeira-final.pdf) | Successful text extraction; “no interconnection” and “isolated electric systems.” |
| [OMIE electricity market](https://www.omie.es/en/mercado-de-electricidad) | Successful; day-ahead market explanation and MIBEL (Spain and Portugal) scope; coupling depends on interconnection. |
| [SMARD market-data visualization](https://www.smard.de/page/en/marktdaten/78/?marketDataAttributes=%7B%22resolution%22:%22hour%22,%22from%22:1745132400000,%22to%22:1746169199999,%22subcategoryIds%22:%5B6,8%5D,%22moduleIds%22:%5B6004362,8004169%5D,%22activeChart%22:true,%22style%22:%22color%22,%22categoriesModuleOrder%22:%7B%7D,%22region%22:%22DE%22,%22selectedCategory%22:6%7D) | Successful; hourly resolution, German day-ahead price definition/unit and series names; UI field/header names not shown. |
| [SMARD Download market data](https://www.smard.de/en/downloadcenter/download-market-data) | Successful; download portal and CC BY 4.0 summary; no detailed package schema exposed in extracted page. |
| [SMARD Data use](https://www.smard.de/en/datennutzung) | Successful; public free use, CC BY 4.0 sharing/adaptation and attribution wording. |
| [SMARD landing page](https://www.smard.de/en) | Successful; official market visuals and Germany market-data path. |

## References

[1]: https://osf.io/9xs3a/overview "OSF PTProsumer project overview and metadata"  
[2]: https://www.nature.com/articles/s41597-025-06118-x "PTProsumer Scientific Data article"  
[3]: https://www.nature.com/articles/s41597-025-06118-x/tables/2 "PTProsumer monitored-site period and completeness table"  
[4]: https://www.nature.com/articles/s41597-025-06118-x/tables/4 "PTProsumer net-load and production columns and units"  
[5]: https://clean-energy-islands.ec.europa.eu/system/files/2023-12/CE4EUI_100%25%20RES_EEM-Madeira-final.pdf "Clean Energy for EU Islands EEM Madeira system briefing"  
[6]: https://www.omie.es/en/mercado-de-electricidad "OMIE electricity market description"  
[7]: https://www.smard.de/page/en/marktdaten/78/?marketDataAttributes=%7B%22resolution%22:%22hour%22,%22from%22:1745132400000,%22to%22:1746169199999,%22subcategoryIds%22:%5B6,8%5D,%22moduleIds%22:%5B6004362,8004169%5D,%22activeChart%22:true,%22style%22:%22color%22,%22categoriesModuleOrder%22:%7B%7D,%22region%22:%22DE%22,%22selectedCategory%22:6%7D "SMARD German hourly day-ahead price visualization"  
[8]: https://www.smard.de/en/datennutzung "SMARD data-use terms"  
[9]: https://www.smard.de/en/downloadcenter/download-market-data "SMARD download market data" 
