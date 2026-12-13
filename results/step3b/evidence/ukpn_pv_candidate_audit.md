# UKPN PV monitoring candidate audit (`ukpn_pv`)

**Decision: not eligible for external paired PV–battery validation on the evidence reviewed.** The source documentation supports the *potential* to derive customer power consumption at some monitored premises, but does not establish the required same-site, same-time PV/gross-load pairs in the downloadable archive. The candidate period (London, 2013–14) is geographically and temporally distinct from the paper's Porto 2023 case, but the data have not been shown to support a method-compatible hourly evaluation, and an official 2013–14 GB day-ahead price series has not been verified. No modeling assessment was made.

| Gate | Status | Evidence |
|---|---|---|
| `raw_access` | pass | The London Datastore provides a direct PV ZIP link. A header-only request returned HTTP 200, `application/zip`, `Content-Length: 821564466` (821.6 MB); contents were not downloaded. [1] |
| `license_reuse` | pass | Dataset record explicitly states “Creative Commons Attribution” and links to CC BY 4.0. [1] |
| `paired_pv_load` | not_attempted | The Ofgem report says net import/export was measured at 10 of 10 monitored customer-premises sites and generation at 6 of 10, and defines customer power consumption as net import/export plus generation. This supports source-level potential gross-load derivation, but the public archive's exact site identifiers, timestamps, and paired rows were not audited. [10] |
| `coverage_8000_valid_hourly` | not_attempted | The stated dates (27 July 2013–19 November 2014; “over 480 days”) could contain enough hourly slots in principle, but no archive was downloaded and no source establishes at least 8,000 valid hourly site observations. [1] |
| `units_semantics` | not_attempted | The accessible metadata names “voltage, current, power, energy, and weather” but supplies no archive column-level unit/definition dictionary; no archive was opened because it is 821.6 MB. Thus measurement units, sign conventions, and exact variable meanings could not be verified. [1] [10] |
| `timestamp_aggregation` | not_attempted | The record says 10-minute intervals, 1-minute intervals in summer 2014, and “10-minute measurements prior to 10 June 2014, aggregated to hourly minima and maxima.” It does not state the archive's timezone/DST convention or enough detail to confirm interval labels and an aggregation appropriate for the paper's hourly inputs. [1] |
| `same_market_official_day_ahead_price` | not_attempted | Ofgem and EPEX document a GB day-ahead market pathway, but Ofgem's cited indicator is monthly average, not the required hourly 2013–14 series. NESO's official portal describes its day-ahead index-price data as five-year rolling; this does not provide the 2013–14 candidate period as of this review. No separate official, reproducible hourly series for that period was verified. [2] [3] [11] |

## Access and metadata notes

The London Datastore record identifies author UK Power Networks, dataset description, two files, and a PV ZIP resource marked 783.50 MB (the HTTP header reports 821,564,466 bytes). Its description says 20 substations and 10 domestic premises; 25,775 days-worth of data and over 171 million measurements; dates and sampling/aggregation wording are as quoted above. The public resource returned HTTP 200 on a HEAD-only check; no HTTP/download error occurred. The adjacent weather file is also listed, but is not paired demand. [1]

UKPN's own current portal says users may browse the catalogue without registering, but access to its data tables requires registration; its FAQ page also displays “PLEASE LOGIN TO VIEW DATASETS.” This is an access barrier for those current portal tables, not for the separate public London Datastore resource verified above. UKPN describes registration as free. [4] [5]

## Source-level pairing evidence and evaluation fit

Ofgem's project report provides a material qualification to the London Datastore summary. Its measured-data table states that net import/export was measured at 10 of 10 monitored customer-premises sites, generation (feed-in) at 6 of 10, and “Customer power consumption = net import/export + generation.” This makes gross-consumption reconstruction plausible for some sites if the underlying streams are aligned as specified. The report does not provide a machine-auditable join between the downloadable archive's PV and customer signals, so it does not prove the site/time pairing required by the protocol. The correct registry status is therefore `not_attempted`, not a categorical `fail` and not `pass`. [10]

The London 2013–14 measurements do not overlap the Porto 2023 study in place or time, so they are a potentially independent external domain at the source level. That does not establish statistical independence of any eventual evaluation sample, nor method fit. The paper's evaluation requires hourly PV, gross consumption, and same-market day-ahead price inputs. Here, the public metadata describes 10-minute and summer 1-minute sampling, including hourly minima/maxima aggregation for part of the record; the archive-level units, clock conventions, site/time joins, and a reproducible conversion to method-compatible hourly signals remain unverified. The historical price input is also missing. No external evaluation or model transfer should be claimed from the current evidence.

## Market-source scope notes

The UK same-market pathway is specifically GB: Ofgem defines its indicators as Great Britain, excluding Northern Ireland, and presents day-ahead baseload contract trends. EPEX says GB day-ahead auctions continue, but since GB left the EU single day-ahead coupling, exchanges calculate their own day-ahead auction results independently. These sources establish that a relevant market product exists, not that a public hourly 2013–14 price file has been obtained. [2] [3]

NESO's official data portal offers N2EX GB day-ahead prices and describes the portal's index prices as available on a five-year rolling basis. That current rolling window cannot establish price coverage for UKPN's 2013–14 measurements; an official historical archive covering those dates would still need to be identified and audited. [11]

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
[10]: https://www.ofgem.gov.uk/ofgem-publications/93938/pvtoolcdrfinal-pdf "Ofgem UKPN PV monitoring project final report, Table 4"
[11]: https://www.neso.energy/data-portal/day-ahead-power-exchange-prices-nordpool "NESO Day-Ahead Power Exchange prices (Nord Pool)"
