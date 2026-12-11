# Raw external files omitted from the Step 1 review ZIP

The ZIP excludes raw external source files rather than redistributing them. The cleaned, 8,760-row hourly model input remains included. The itemized source path, byte size, SHA-256, time coverage, sampling note, source URL and license/terms status for each omitted file are in `data/external/omitted_raw_source_manifest.csv`.

| Source group | Omitted files | Total bytes | Source | Reuse terms recorded |
|---|---:|---:|---|---|
| Zenodo source workbooks | 2 | 3,104,444 | [Zenodo record 15394961](https://zenodo.org/records/15394961) | CC BY 4.0; attribution required |
| OMIE daily official price files | 362 | 240,156 | [OMIE day-ahead price results](https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price) | Public market results; exact reuse license not independently confirmed here |

Raw source files are not copied into `data/external/`; this directory contains only small manifests, a column dictionary and a short sample from the retained cleaned file. Their omission does not change the analytical record or imply that their source has been verified beyond the status stated above.
