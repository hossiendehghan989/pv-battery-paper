# Data provenance

## Canonical source

Dataset for Daily Energy Management: Renewable Generation, Consumption, and Storage, version 1.1, Zenodo, published 2025-05-13.

- DOI: https://doi.org/10.5281/zenodo.15394961
- File URL: https://zenodo.org/records/15394961/files/Dataset.xlsx?download=1
- License: CC BY 4.0
- Authors: Lima Tayenne, Ribeiro Bruno, Pedro Faria, Luis Gomes, Zita Vale
- Funded/developed under the NGS Innovation Pact and GECAD facilities according to the official record.
- Dataset article: de Lima et al. (2025), *Daily data for energy management: Renewable generation, consumption and storage*, https://doi.org/10.1016/j.dib.2025.111717

The v1.1 `Dataset.xlsx` has the same MD5 as the previously downloaded v1.0 file: `5bca1590f3146a3c9e82835da376d1c7`; the Zenodo API lists 1,552,222 bytes. Its SHA-256 (`889e282c228a1e7c80969df375497a40f24ef08eb9690318ffb97928526bd9c8`) matches `data/external/omitted_raw_source_manifest.csv`. Raw workbook copies are not tracked in the current checkout. The current four-column CSV can be rebuilt byte-for-byte from the official v1.1 workbook; see `data/zenodo_v1_1_derivative_audit.md` and `src/revision_verify_zenodo_derivative.py`. This does not identify the missing historical eight-column input or link it to an earlier model run.

## Official unit documentation

The official v1.1 README labels the full-year PV and consumption columns as kW, the price columns as EUR/MWh and EUR/kWh, and the consumption p.u. column as normalized by annual peak load. The file contains 2023 hourly data, representative seasonal scenarios, and three 24-hour/15-minute SOC profiles.

## Open issue before publication

The original dataset article confirms that the data come from building N at the GECAD research center in Porto, and that the three measured BESS units each have 2.4 kWh capacity. It repeats the workbook's kW labels but does not resolve the apparent scale ambiguity. An independent official GECAD building page reports that the building PV has a 7.5 kW peak; the workbook's raw PV maximum is 5,429 and raw consumption maximum is 11,866. These values are physically consistent with W-scale readings converted to 5.429 kW and 11.866 kW, but not with literal kW readings. The prototype therefore creates `load_kw` and `pv_kw` by dividing the raw PV/consumption columns by 1,000. This is now a strongly supported working interpretation, not author-confirmed metadata; the sensitivity and limitation are recorded in `research/data_validation_report.md`.

The workbook contains 70 zero-price hourly records. Most are isolated or occur during daylight-saving/time-change or boundary periods, while all prices on 2023-01-01 00:00–12:00 are zero. The prototype currently retains them, but the project does not treat them as verified market prices. The values remain flagged and a sensitivity analysis with retained versus missing/imputed zeros is required before any arbitrage or savings conclusion.

The dataset article also warns that DTW/k-medoids scenario reduction can omit extreme conditions. Representative scenarios must therefore not be treated as a complete uncertainty distribution for resilience claims.

## Citation

Tayenne, L., Bruno, R., Faria, P., Gomes, L., & Vale, Z. (2025). *Dataset for Daily Energy Management: Renewable Generation, Consumption, and Storage* (Version 1.1). Zenodo. https://doi.org/10.5281/zenodo.15394961


## Review-package inclusion note — 2026-10-26

The Step 1 review ZIP intentionally excludes both local copies of the raw Zenodo workbook and all local daily OMIE source files to avoid redistributing raw external data. The cleaned hourly modeling input is retained. The workbook source/DOI/license and the SHA-256/size of omitted files are listed in `data/external/omitted_raw_source_manifest.csv` and summarized in `research/omitted_files_manifest.md`. This packaging choice does not change the source license or imply that the omitted raw files are unavailable from their source.
