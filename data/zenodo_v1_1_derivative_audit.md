# Zenodo v1.1 to current four-column input: provenance audit

## What is reproducible

The public [Zenodo v1.1 record](https://zenodo.org/records/15394961) describes the 2023 hourly sheet and identifies `Dataset.xlsx` as a CC BY 4.0 asset. The official record lists 1,552,222 bytes and MD5 `5bca1590f3146a3c9e82835da376d1c7`. The downloaded asset also matches SHA-256 `889e282c228a1e7c80969df375497a40f24ef08eb9690318ffb97928526bd9c8`, recorded for the omitted source workbook in `data/external/omitted_raw_source_manifest.csv`.

A read-only comparison reproduced `data/cleaned_2023_hourly.csv` **byte-for-byte** from that workbook. On sheet `2023 data`, the transformation retains rows whose column A is a date-time in 2023, selects columns A, B, C, and F, divides B (PV) and C (consumption) by 1,000 under the project's existing working-scale convention, and keeps F (EUR/kWh) unchanged. The timestamps are written as `YYYY-MM-DD HH:MM:SS`. The retained 8,760 hourly records run from 2023-01-01 00:00 through 2023-12-31 23:00. The generated CSV has the same 356,929 bytes and SHA-256 `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878` as the committed four-column file.

Run the verifier with a local copy of the official workbook; it makes no network requests and writes no data:

```bash
python3 src/revision_verify_zenodo_derivative.py /path/to/Dataset.xlsx
```

`openpyxl` 3.1.5 is already pinned in the project requirements. The verifier checks the official workbook's size, MD5 and SHA-256; the source sheet headers and 2023 hourly sequence; and exact byte equality against the current CSV. It does not reconstruct the historical eight-column file.

The associated [Data in Brief article](https://pmc.ncbi.nlm.nih.gov/articles/PMC12175720/) attributes the 2023 PV and consumption observations to GECAD Building N at ISEP in Porto and the prices to OMIE. It describes the 2023 sheet as six fields (A–F). The real battery SOC traces described in that article are a separate dataset collected in 2024 and are not part of the annual 2023 CSV.

## Direct workbook observations and their limits

Inspection of the hash-verified v1.1 workbook with `openpyxl` 3.1.5 confirms the A–F headers exactly as listed above. All 8,760 2023 values in columns E and F are numeric, and, when parsed as workbook numeric values, `E / 1000 == F` for every row (zero mismatches). This independently supports the arithmetic consistency of the two labeled price fields; the derivative selects F unchanged. It does not establish OMIE's publication time or resolve the separate A2 availability gate.

Column A is stored as Excel date-time values which decode as timezone-naive datetimes. The 8,760 unique values span 2023-01-01 00:00 to 2023-12-31 23:00 with 8,759 one-hour steps; both 2023-03-26 and 2023-10-29 contain the full sequence of 24 hourly labels. This describes the stored labels only: it does not identify UTC, fixed UTC+1, Europe/Lisbon local time, daylight-saving treatment, or whether a label marks an interval start or end. The workbook labels B/C as kW, but neither its numeric cells nor the `/1000` transformation document whether those values are power, interval energy, or another scale. The source-unit and PV/load timestamp gates therefore remain open.

## What remains unresolved

This establishes a reproducible public-source transformation to the **current four-column derivative**, not the byte identity or run history of the earlier input. `data/MODELING_INPUT_step2b.md` and `data/external/porto_2023_manifest.csv` document an initial 688,447-byte, eight-column file with SHA-256 `5716257f4ae6fcfc3b3851d7725ef284183ab715d83af63bb9a187aca39eddce`; those original bytes are not present in the current repository. The replay record `results/revision/battery_parameter_sensitivity_v2_manifest.json` preserves both the current cleaned-data hash (`7e5a…1cc5878`) and the separate manifest-source hash (`571625…9eddce`), and explicitly sets `manifest_source_data_hash_matches` to `false`. That record documents the mismatch but cannot independently verify the missing eight-column file's bytes or contents. The public workbook is a different asset (1,552,222 bytes; six documented source fields), so this check cannot verify or replace the historical hash or establish that the v1.1 workbook's exact bytes were the input to the earlier run. The historical manifest has not been changed, and the historical input-to-run provenance gate remains open.

The `/1000` operation reproduces the repository's current working-scale data, but the source workbook labels PV and consumption as kW and does not establish that the stored values are W. The timestamp strings are timezone-naive; this workbook match does not resolve their market-clock or daylight-saving interpretation. Those unit and time-contract gates remain open as well.
