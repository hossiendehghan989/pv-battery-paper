# Candidate audit: StoreNet House 4 (2020)

**Decision:** House 4 is now a concrete forecast-only prospect. Its published one-minute power file contains 8,271 candidate complete naive-clock hours when an hour is defined as 60 distinct minute labels with nonmissing PV production and consumption. That exceeds the protocol's 8,000-hour screen, but it is **not a gate pass**: the public processing code min-resamples source power to one minute, and the timezone, DST, timestamp-label and physical interval semantics needed for a defensible hourly target remain unresolved. Do not count the fully populated Wh file as observed coverage: the linked processing code linearly interpolates it. StoreNet remains ineligible; the candidate registry and eligible-site-year count are unchanged.

## File-level check

The public Figshare API records identify both House 4 files as CC0. Their published sizes and MD5 values matched the downloaded files before parsing. Only these two files were fetched; the linked processing code was read as text and never executed.

| File | Rows × columns | Timestamp labels | Valid paired PV/load minutes | File-level notes |
|---|---:|---|---:|---|
| [`H4_W.csv`](https://api.figshare.com/v2/articles/25927198) | 526,980 × 8 | 2020-01-01 01:00 through 2020-12-31 23:59; timezone-naive | 524,471 / 526,980 | `Production(W)`, `Consumption(W)`, `Discharge(W)`, `Charge(W)`, `State of Charge(%)` and the `H4_W` identifier each have 2,509 blanks; `Unnamed: 6` has 212,238 blanks. No nonnumeric/nonfinite data values, duplicate or out-of-order timestamps; all 526,979 successive gaps are one minute. The initial 00:00–00:59 labels are absent. |
| [`H4_Wh.csv`](https://api.figshare.com/v2/articles/25927180) | 526,979 × 8 | 2020-01-01 01:01 through 2020-12-31 23:59; timezone-naive | 526,979 / 526,979 in the delivered file | No blank or nonnumeric values in numeric columns; no duplicate or out-of-order timestamps; all 526,978 successive gaps are one minute. The initial 00:00–01:00 labels are absent. These filled values are not treated as observed because the processing source specifies linear interpolation. |

The power file has 526,979 exact timestamp matches with the Wh file; `H4_W.csv` has one additional label, 01:00. There are 524,470 shared timestamps with nonmissing PV and load in the power file. The power file also contains an `Unnamed: 6` column with 212,238 blanks and an `H4_W` identifier column; these were not used as signals.

Completeness calculations below use the **naive calendar year** (527,040 minute labels; 8,784 hours), without timezone conversion or DST adjustment. In the power file, 22 of 366 dates have all 1,440 minute labels with paired PV/load values; daily paired coverage ranges from 0 to 1,440 minutes, with median 1,439. Thirty naive-clock hours have no valid paired power minutes; 483 have some but fewer than 60.

| Month | Valid paired power minutes / nominal minutes | Full paired days | Strict 60/60 power hours / nominal hours |
|---|---:|---:|---:|
| Jan | 44,304 / 44,640 (99.25%) | 2 / 31 | 701 / 744 |
| Feb | 40,242 / 41,760 (96.36%) | 3 / 29 | 636 / 696 |
| Mar | 44,479 / 44,640 (99.64%) | 1 / 31 | 708 / 744 |
| Apr | 43,154 / 43,200 (99.89%) | 3 / 30 | 684 / 720 |
| May | 44,586 / 44,640 (99.88%) | 6 / 31 | 710 / 744 |
| Jun | 43,163 / 43,200 (99.91%) | 2 / 30 | 690 / 720 |
| Jul | 44,596 / 44,640 (99.90%) | 4 / 31 | 712 / 744 |
| Aug | 44,582 / 44,640 (99.87%) | 0 / 31 | 703 / 744 |
| Sep | 43,083 / 43,200 (99.73%) | 0 / 30 | 653 / 720 |
| Oct | 44,568 / 44,640 (99.84%) | 1 / 31 | 696 / 744 |
| Nov | 43,124 / 43,200 (99.82%) | 0 / 30 | 670 / 720 |
| Dec | 44,590 / 44,640 (99.89%) | 0 / 31 | 708 / 744 |

## Candidate hourly coverage, not an eligibility result

For `H4_W.csv`, a strict candidate hour is the arithmetic mean of 60 minute values labelled W, with both PV and load nonmissing at every distinct minute label. No fill or interpolation was applied in this audit. This gives **8,271 / 8,784** naive-clock hours. Partial-hour diagnostics give 8,746 hours with at least 54/60 paired minutes, 8,752 with at least 45/60, 8,754 with at least 30/60, and 8,754 with any paired minutes; these partial bins are not counted as strict complete hours.

The specific public [`data_processing.py`](https://springernature.figshare.com/ndownloader/files/46659085) linked to the dataset shows `pd.to_datetime` without timezone localization and power resampling to one minute using `.min()`. It does **not** show KNN imputation for the power file. It shows energy resampling with `.min()` followed by `interpolate('linear')`. Thus, the 8,271 count is based on the available nonblank values in an already minute-resampled power file, not untouched logger samples. If KNN processing was used in a separate, unlinked workflow, these consulted materials do not establish it.

For comparison only, `H4_Wh.csv` would yield 8,782 full 60-record naive-hour bins if its Wh rows were summed. This is not an observed-coverage count: the published script interpolates the energy series, and it does not establish interval-label semantics or an hourly-energy aggregation rule. The descriptor's labels W and Wh do not by themselves establish whether values represent interval means, instantaneous readings, or interval energy.

## Gate implications

- **Forecast-only:** the power-file screen supports further investigation; 8,271 strict candidate bins exceed the numerical threshold under the stated naive-clock rule. A genuine independent site-year forecast test remains unqualified until an authoritative clock/DST and timestamp-label rule, the source measurement/interval meaning, and a defensible hourly aggregation are established. The hour count is a diagnostic, not evidence that those bins are valid hourly observations under the protocol.
- **Economic PV-battery evaluation:** not qualified. The previously audited SEMOpx materials identify a public historical 2020 lookback workbook and hourly ROI-DA/UTC delivery semantics, but no reuse license for that workbook or unambiguous price denominator was established. A defensible same-market hourly price join is therefore still missing. An actual-bill or savings claim would additionally require the applicable household tariff and settlement terms.
- **Registry:** no status change is justified. StoreNet is not one of the seven registered candidates, and its remaining clock/aggregation gates prevent eligibility. The registry remains at zero eligible site-years.

## Reproducibility and handling

The exact file sizes were 29,035,442 bytes for `H4_W.csv` and 28,145,851 bytes for `H4_Wh.csv`; published MD5 values `c01f226bc199d6cb0bcaf99ebf51413d` and `0928b1c9c174e0ee15655ece87cb4553` matched before parsing. Diagnostics used a standard-library CSV parser, the original timestamp strings were retained as naive, and no imputation, timezone localization, price join, or source-script execution occurred. Both temporary CSV files and their owned scratch directory were removed after inspection; no row-level observations were retained in the repository.

## Sources

1. [StoreNet descriptor, including House 4 and the 2020 minute-level dataset](https://www.nature.com/articles/s41597-024-03454-2).
2. [Figshare API: `H4_W`](https://api.figshare.com/v2/articles/25927198) and [Figshare API: `H4_Wh`](https://api.figshare.com/v2/articles/25927180) (file metadata, CC0 license, size and checksums).
3. [Published StoreNet data-processing source](https://springernature.figshare.com/ndownloader/files/46659085) (read as text, not executed).
4. [SEMOpx historical-market-data archive guide](https://www.semopx.com/sites/semo/files/market-data/static-reports/semopx-historical-market-data-final-v2.pdf) and [SEMOpx Data Publication Guide, Issue 7.5](https://www.semopx.com/sites/semo/files/documents/general-publications/SEMOpx-Data-Publication-Guide-Issue-7.5.pdf).
