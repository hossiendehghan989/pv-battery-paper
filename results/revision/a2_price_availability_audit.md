# A2 day-ahead price availability: 2023 schedule and evidence gap

## Finding

Authoritative public sources support the **normal scheduled** availability of the provisional day-ahead matching result to market agents before the A2 cutoff. The applicable CNMC rules set a before-13:00 CET schedule both before and after the 2023 rule change; the study’s cutoff is 13:00 on a fixed UTC+1 timestamp-label clock, which is 13:00 CET in winter and 14:00 CEST in summer. This supports the normal schedule by the implemented cutoff.

The sources do not provide actual publication timestamps, provisional/final price snapshots, or a day-by-day record of rescheduling for every 2023 session. The A2 timing gate therefore remains open, and A2 results remain conditional on the scheduled-availability assumption.

## Governing schedule

For the period before 4 March 2023, Rule 57.1 of CNMC Resolution 6 May 2021 states that its listed times correspond to **Hora Central Europea (CET)**. It says that before 13:00 the Market Operator makes the provisional matching result available to system operators and market agents; it also sets a before-13:00 deadline for results to become firm once confirmed by all market operators. The resolution was published in BOE issue 120 on 20 May 2021 and took effect the following day. [Official BOE record and Rule 57.1](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2021-8362).

For 4 March onward, CNMC Resolution 23 February 2023 was published in BOE issue 53 on 3 March and took effect the following day. Its Rule 58.1 repeats the before-13:00 availability of provisional results to system operators and agents, and says confirmed results are final before 13:00. [Official BOE record and Rule 58.1](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2023-5582); [official PDF copy hosted by OMIE](https://www.omie.es/sites/default/files/2023-03/BOE-A-2023-5582.pdf).

OMIE’s *Integrated Report 2023*, in “Mercado diario,” says the day-ahead auction runs at 12:00 CET, bids are accepted through noon the preceding day, and the provisional result is scheduled for publication at 12:45. The 12:45 line does not repeat a timezone and is a schedule, not a timestamped record for each session. [Official Spanish report PDF](https://www.omie.es/sites/default/files/2024-05/OMI_reporting_integrado_2023_ES.pdf).

## Mapping to the study clock

The committed ledger audit establishes that the dataset’s naive labels are period starts on a **fixed UTC+1 clock**, not Europe/Lisbon local time or the CET/CEST market clock. In `src/information_value_ablation.py`, A2 starts using next-day prices when `ts.hour >= 13`. Thus its cutoff is 13:00 fixed UTC+1: that is 13:00 CET in winter and 14:00 CEST in summer. CACM Article 2(15) defines market time as CET or CEST, whichever is in effect; its Article 47(2) noon deadline is bid gate closure, not a result-publication deadline. [Regulation (EU) 2015/1222, official EUR-Lex text](https://eur-lex.europa.eu/eli/reg/2015/1222/oj).

Consequently, the binding before-13:00 market-time schedule is no later than the implemented fixed-label cutoff under this mapping. The A2 cutoff should not be described as “13:00 Europe/Lisbon.”

### Public archive and session-level record search

OMIE’s [public day-ahead Spanish price archive](https://www.omie.es/en/file-access-list?parents=/Day-ahead%20Market/1.%20Prices&dir=%20Day-ahead%20market%20hourly%20prices%20in%20Spain&realdir=marginalpdbc) lists daily `marginalpdbc_YYYYMMDD.v` files and a `Changed` date-time; OMIE says the public file repository covers the latest six mobile years. The archive does not define `Changed` as the time a result first became available. The [public file model v1.34](https://www.omie.es/sites/default/files/2021-07/formato_ficheros_inf_pub_134_3.pdf), effective 7 July 2021 and in force before the June 2024 v1.35 revision, defines the daily `MARGINALPDBC` file by session date, version, hour, and price fields, but no issue-time field or provisional/final event status. The archive is therefore a timestamped file listing, not a documented first-publication event log; its `Changed` values are not treated here as actual availability times.

OMIE’s [Download Center manual](https://www.omie.es/sites/default/files/2024-02/MU_CentroDescargas.pdf) describes an agent-side automatic client that checks for new files every two minutes and keeps log messages for only “the last days”; its first-run market-results catch-up is limited to the latest 28 hours, and manual daily-market downloads allow up to seven days back. This is a way to collect prospective observed-download records, not a public retrospective log for 2023.

The [CACM Annual Report 2023](https://www.nemo-committee.eu/assets/files/cacm-annual-report-2023.pdf) gives one session-specific actual event: final results for the SDAC parties that remained coupled were published at 14:05 on 28 October 2023 during the partial-decoupling incident. It does not provide a timestamp for each other 2023 session. The report points to a detailed Operations Report, but the public materials inspected describe operational incidents and changes rather than a year-wide table of preliminary/final publication events.

ENTSO-E’s [Energy Prices schema](https://transparencyplatform.zendesk.com/hc/en-us/articles/47308268140689-EnergyPrices-12-1-D-r3-1) includes `UpdateTime(UTC)`. Its [value-history documentation](https://transparencyplatform.zendesk.com/hc/en-us/articles/33729752039441-Value-details-and-value-history) describes the visible value as the latest published value and says historical submissions are available only through registered-user Value History, while the source data are inaccessible to those users. These materials do not establish a public, auditable record of both provisional and final release events for every 2023 session.

## What remains unverified

The rules prescribe the ordinary schedule but include procedures for altering it when incidents or repeated processes affect the sequence (2023 Rule 58.3). Neither the rules nor OMIE’s annual schedule establishes the actual release time or revision history for every 2023 date. A timestamped historical publication log or equivalent session-level archive is still needed to validate A2 for every evaluated session rather than as a normal-schedule assumption.

No price data, model outputs, historical test records, or manifests were changed for this audit.
