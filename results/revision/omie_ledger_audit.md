# OMIE 2023 price ledger audit (2026-12-12)

## What was done

The 362 raw daily OMIE files listed in
`data/external/omitted_raw_source_manifest.csv` were re-downloaded from the
official OMIE file service
(`https://www.omie.es/en/file-download?parents=marginalpdbcpt&filename=...`)
on 2026-12-12. Every file's SHA-256 and byte size match the manifest
(362/362, zero failures). Three delivery dates absent from the manifest exist
on OMIE only as higher file versions and were fetched as well:
`marginalpdbcpt_20230121.3` (645 B,
sha256 5193c78dc0e8b3d54a5cc08137f4d89e5572e3527e226c2ac278bc72a520bd73),
`marginalpdbcpt_20230223.2` (713 B,
sha256 bd2577c30918b6c940fa104c4f14822ae03a2789d95dc3c6777bce05993db627), and
`marginalpdbcpt_20230528.2` (659 B,
sha256 1499ae5d9979dd8d66a4a0df997423da6e688023e38b42676aa117eec3c04f68).
Raw files are not redistributed in this repository; the builder script
`src/build_omie_ledger.py` re-downloads and re-verifies them.

## Finding: the mapping is exact, on a fixed UTC+1 label clock

Parsing all 365 delivery days gives 8,760 OMIE Portugal delivery periods
(363 days × 24, plus 23 periods on 2023-03-26 and 25 on 2023-10-29). The
cleaned price column equals this period sequence row for row:
**8,760/8,760 exact matches** (max absolute difference ~1e-13 EUR/MWh, float
representation only). Row *i* of the cleaned series is the *i*-th OMIE
Portugal delivery period of 2023, and the naive dataset timestamp is that
period's start expressed on a **fixed UTC+1 clock** (no daylight-saving
adjustment). The first price column of `marginalpdbcpt` files is the Portugal
price; the second column is Spain (they differ in 464 periods, and only the
first column matches the cleaned series).

Consequences, all verified in `data/external/omie_2023_price_ledger.csv`:

- All 70 zero-price rows map to genuine OMIE zero-price periods; OMIE 2023
  has exactly 70 zero Portugal periods. The earlier "62 same-period / 8
  next-period" split was an artifact of assuming period = label hour + 1 on
  the same calendar date, which is wrong during CEST (2023-03-26 to
  2023-10-28), when the fixed-UTC+1 label lags the market clock by one hour.
- 217 rows (the 23:00 labels during CEST) carry period 1 of the *next* OMIE
  delivery date. On 2023-03-26 the 24 dataset rows are OMIE periods 1–23
  plus 2023-03-27 period 1; on 2023-10-29 they are OMIE periods 2–25.
- The label clock is not Europe/Lisbon local time (which would skip/repeat
  an hour at DST transitions) and not the CET/CEST market clock. In absolute
  time each label is exactly the delivery period start.

## What this closes, and what it does not

Closed: the OMIE period/timezone/DST mapping of the **price column**. The
ledger covers 8,760/8,760 timestamps with zero unmapped rows, states the
convention, and records per-row source file, SHA-256, and URL. Price values
themselves are unchanged, so price-sensitive analyses need no numeric rerun;
the Sec. 5.3 period-shift sensitivity is reinterpreted as the exposure to a
one-period misalignment, which is now a bounded hypothetical rather than an
open semantic question.

Not closed by this audit:

- **PV/load clock semantics.** The price alignment proves the label clock
  for the price column only. Whether PV and load observations share the
  fixed-UTC+1 label clock, or were recorded in Europe/Lisbon local time and
  merged onto these labels (which would misalign them against price by one
  hour during WEST), cannot be determined from the price column. This needs
  source-author confirmation, like the unit question.
- **Information availability.** Day-ahead prices for delivery date *D* are
  scheduled on *D*−1. A2 applies its cutoff at 13:00 on the dataset's fixed
  UTC+1 label clock, not at 13:00 Europe/Lisbon in every season. Official 2021
  and 2023 CNMC rules schedule provisional matching results to agents before
  13:00 CET; on the study clock, the cutoff is 13:00 CET in winter and 14:00
  CEST in summer. OMIE's 2023 report also gives 12:45 as the scheduled
  preliminary result, though its 12:45 line does not restate a timezone.
  These sources support normal scheduled availability, not actual release
  times or revisions for every 2023 session. The A2 timing gate therefore
  remains open; see `a2_price_availability_audit.md`.
- **Retail tariff.** OMIE day-ahead remains a market-price proxy; no bill
  claim is licensed.

Statistics: `results/revision/omie_ledger_stats.json`.
