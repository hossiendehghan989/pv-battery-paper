# UKPN PV monitoring candidate audit (`ukpn_pv`)

**Decision: fail for a paired PV–battery study.** UKPN's documented collection is PV/electrical monitoring without paired household load; that independent paired-signal failure is decisive. The stated date span is about 480 days, which could in principle contain more than 8,000 hourly slots if coverage were continuous, but valid hourly coverage has not been verified. This is a source audit, not a modeling assessment. [1]

| Gate | Status | Evidence |
|---|---|---|
| `raw_access` | pass | The London Datastore provides a direct PV ZIP link. A header-only request returned HTTP 200, `application/zip`, `Content-Length: 821564466` (821.6 MB); contents were not downloaded. [1] |
| `license_reuse` | pass | Dataset record explicitly states “Creative Commons Attribution” and links to CC BY 4.0. [1] |
| `paired_pv_load` | fail | The documented collection is PV generation and electrical measurements at substations/domestic premises, not paired household consumption/load. [1] |
| `coverage_8000_valid_hourly` | not_attempted | The stated dates (27 July 2013–19 November 2014; “over 480 days”) could contain enough hourly slots in principle, but no archive was downloaded and no source establishes at least 8,000 valid hourly site observations. [1] |
| `units_semantics` | not_attempted | The accessible metadata names “voltage, current, power, energy, and weather” but supplies no column-level unit/definition dictionary; no archive was opened because it is 821.6 MB. Thus measurement units, sign conventions, and meanings could not be verified. [1] |
| `timestamp_aggregation` | not_attempted | The record says 10-minute intervals, 1-minute intervals in summer 2014, and “10-minute measurements prior to 10 June 2014, aggregated to hourly minima and maxima.” It does not state timestamp timezone/DST convention or enough detail to confirm interval labeling and aggregation semantics. [1] |
| `same_market_official_day_ahead_price` | pass | The UKPN geography is UK; Ofgem explicitly reports Great Britain day-ahead baseload contracts, and EPEX describes continuing GB day-ahead auctions and their reference-price process. This establishes a same-market GB day-ahead price pathway, though Ofgem's displayed indicator is monthly average, not hourly. [2] [3] |

## Access and metadata notes

The London Datastore record identifies author UK Power Networks, dataset description, two files, and a PV ZIP resource marked 783.50 MB (the HTTP header reports 821,564,466 bytes). Its description says 20 substations and 10 domestic premises; 25,775 days-worth of data and over 171 million measurements; dates and sampling/aggregation wording are as quoted above. The public resource returned HTTP 200 on a HEAD-only check; no HTTP/download error occurred. The adjacent weather file is also listed, but is not paired demand. [1]

UKPN's own current portal says users may browse the catalogue without registering, but access to its data tables requires registration; its FAQ page also displays “PLEASE LOGIN TO VIEW DATASETS.” This is an access barrier for those current portal tables, not for the separate public London Datastore resource verified above. UKPN describes registration as free. [4] [5]

## Market-source scope notes

The UK same-market pass above is specifically GB: Ofgem defines its indicators as Great Britain, excluding Northern Ireland; it presents day-ahead baseload contract trends. EPEX says GB day-ahead auctions continue, but since GB left the EU single day-ahead coupling, exchanges calculate their own day-ahead auction results independently. Do not treat a generic mainland-European price as the GB reference. [2] [3]

For Madeira, mainland Portugal/OMIE must not be assumed to prove local price availability. Portugal's official regulator describes MIBEL as integrating the Portuguese and Spanish electricity systems and describes organised daily/day-ahead markets; the official DGEG description says MIBEL coordinates the two Iberian systems and assigns OMIE management of the daily and intraday market. Neither source establishes that Madeira, an island electrical system outside that two-peninsula-system description, has a locally cleared official day-ahead price. Therefore the structural availability of a Madeira same-market day-ahead price is **not established by these authoritative sources**, rather than inferred from mainland OMIE. [6] [7]

For Germany, the authoritative Bundesnetzagentur SMARD source says it publishes the day-ahead exchange price for the Germany–Luxembourg market area and points users to SMARD market-data visuals/data download. It states day-ahead products changed from hourly to 15-minute on 1 October 2025 and that downloadable 15-minute prices are available there from that date. Historical data are hourly before that transition. The SMARD web interface is a known authoritative retrieval path; during this audit, no complete, accessible downloadable package schema/column dictionary was verified, so exact data-package field names are not asserted. [8] [9]

## References

[1]: https://data.london.gov.uk/dataset/photovoltaic-pv-solar-panel-energy-generation-data-2nlqm "London Datastore UKPN PV dataset record"
[2]: https://www.ofgem.gov.uk/news-and-insight/data/data-portal/wholesale-market-indicators "Ofgem wholesale market indicators"
[3]: https://www.epexspot.com/en/focus-gb "EPEX SPOT Focus GB"
[4]: https://www.ukpowernetworks.co.uk/our-company/open-data-portal "UK Power Networks Open Data Portal overview"
[5]: https://ukpowernetworks.opendatasoft.com/pages/faq/ "UK Power Networks Open Data Portal FAQ"
[6]: https://www.erse.pt/en/electricity/functioning/market/ "ERSE electricity market and MIBEL"
[7]: https://www.dgeg.gov.pt/en/transversal-areas/markets-and-capacity-mechanisms/mibel/ "DGEG MIBEL overview"
[8]: https://www.smard.de/page/en/wiki-article/5884/5976/wholesale-prices "SMARD wholesale prices"
[9]: https://www.smard.de/en/15-minute-wholesale-prices-available-218078 "SMARD 15-minute wholesale prices notice"
