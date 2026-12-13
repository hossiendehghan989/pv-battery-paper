# Battery-parameter sensitivity under the frozen 2023 dispatch protocol

This is a conditional model sensitivity, not a validation of the installed Porto battery. It re-optimizes the committed information-set LP and the five-policy receding-horizon design using the separately versioned deterministic v2 first-action tie-break, while holding the cleaned 2023 series, frozen forecasts, λ=€0.01/kWh throughput proxy, policy information, price convention, scenario seed, interpolation, execution rule, and lower-bound-only terminal condition fixed.

## Parameter design

The grid is one-factor-at-a-time around the manuscript's assumed 2.4 kWh / 2.4 kW / ηc=ηd=0.95 / 10–90% reference, with 50% initial SOC for every capacity/window. It tests 1.2 and 7.2 kWh at fixed 2.4 kW; 1.2 and 4.8 kW at fixed 2.4 kWh; symmetric ηc=ηd values 0.90 and 0.98; and 5–95% and 20–80% windows. A separate 7.2 kWh / 7.2 kW case checks a coupled three-unit, 1C-style stress scenario. The repository does not establish how many cited units serve Building N or the aggregate inverter power; none of these settings is verified here as an installed hardware specification. Asymmetric charge/discharge efficiencies and full factorial interactions are not tested.

The SOC bounds are scaled as fractions of capacity, and initial SOC is fixed at 50% of the corresponding capacity. λ stays at 0.01 €/kWh; aging is a separate workstream. The single-site 18-cell panel has 8,592 hours; receding-horizon has 8,569 hours, so their absolute totals are not compared. The no-battery SOC value remains an accounting placeholder; battery-versus-no-battery costs are not terminal-inventory-neutral unless adjusted separately.

| Case | Capacity / power | ηc / ηd | SOC window | Lowest 18-cell | Best implementable | A2B1C1 − A1B1C1 (€; 7d / 14d CI) | Scenario − q50 (€; 7d CI) | Scenario − persistence (€; 7d CI) |
|---|---:|---:|---:|---|---|---|---|---|
| baseline | 2.4 / 2.4 | 0.95/0.95 | 10–90% | A3B1C3 (€1429.32) | A2B1C1 (€1432.41) | -7.39 [-9.34, -5.25] / [-9.79, -4.79] | -7.21 [-9.65, -4.74] | +8.01 [+4.92, +11.15] |
| capacity_1p2 | 1.2 / 2.4 | 0.95/0.95 | 10–90% | A3B1C3 (€1452.35) | A2B1C2 (€1454.43) | -3.86 [-4.83, -2.80] / [-5.06, -2.56] | -4.05 [-5.53, -2.52] | +4.04 [+2.25, +5.84] |
| capacity_7p2 | 7.2 / 2.4 | 0.95/0.95 | 10–90% | A3B1C3 (€1362.46) | A2B1C1 (€1366.88) | -18.29 [-23.40, -13.22] / [-23.94, -12.39] | -2.39 [-7.42, +2.68] | +22.64 [+15.76, +29.78] |
| power_1p2 | 2.4 / 1.2 | 0.95/0.95 | 10–90% | A3B1C3 (€1431.14) | A2B1C1 (€1433.41) | -6.52 [-8.32, -4.59] / [-8.69, -4.23] | -4.61 [-6.62, -2.52] | +8.28 [+5.55, +11.03] |
| power_4p8 | 2.4 / 4.8 | 0.95/0.95 | 10–90% | A3B1C3 (€1429.32) | A2B1C1 (€1432.59) | -7.26 [-9.23, -5.10] / [-9.68, -4.68] | -7.21 [-9.65, -4.74] | +8.01 [+4.92, +11.15] |
| efficiency_0p90 | 2.4 / 2.4 | 0.90/0.90 | 10–90% | A3B1C3 (€1436.53) | A2B1C1 (€1439.24) | -7.47 [-9.82, -4.95] / [-10.26, -4.45] | -4.85 [-6.96, -2.75] | +6.10 [+3.60, +8.72] |
| efficiency_0p98 | 2.4 / 2.4 | 0.98/0.98 | 10–90% | A3B1C3 (€1424.13) | A2B1C1 (€1427.02) | -8.16 [-9.94, -6.01] / [-10.33, -5.71] | -8.23 [-10.43, -5.99] | +9.85 [+6.67, +13.06] |
| soc_5_95 | 2.4 / 2.4 | 0.95/0.95 | 5–95% | A3B1C3 (€1424.03) | A2B1C1 (€1427.61) | -8.12 [-10.25, -5.72] / [-10.79, -5.23] | -7.89 [-10.53, -5.16] | +8.84 [+5.47, +12.34] |
| soc_20_80 | 2.4 / 2.4 | 0.95/0.95 | 20–80% | A3B1C3 (€1440.49) | A2B1C1 (€1443.11) | -5.66 [-7.15, -4.02] / [-7.48, -3.70] | -5.78 [-7.79, -3.79] | +6.04 [+3.63, +8.50] |
| capacity_power_7p2 | 7.2 / 7.2 | 0.95/0.95 | 10–90% | A3B1C3 (€1358.72) | A2B1C1 (€1364.25) | -19.83 [-25.17, -14.36] / [-26.05, -13.17] | -11.02 [-17.32, -5.09] | +19.12 [+11.69, +26.91] |

The 18-cell bootstrap uses paired non-circular 7-/14-day moving blocks over complete daily cost totals (5,000 replicates); its reported contrast total is over the 358-day evaluation panel, not annualized. It includes all committed cell-vs-rule and information-axis contrasts. Receding-horizon intervals reuse the original paired 7-day circular hourly bootstrap (2,000 replicates). Intervals are not multiplicity-adjusted across contrasts, parameter cases, or both experiments; the 18-cell ordering is descriptive, not a formal rank test.

## Reproducibility and limits

- Baseline A1B1C1 replay: 1439.805891988442 EUR versus committed 1439.805891988442 EUR; difference 0 EUR, with max balance residual 1.78e-15 kWh.
- Historical input/run provenance remains open. `data/MODELING_INPUT_step2b.md` and `data/external/porto_2023_manifest.csv` record an initial 688,447-byte, eight-column input with SHA-256 `5716257f4ae6fcfc3b3851d7725ef284183ab715d83af63bb9a187aca39eddce`; those original bytes are not retained in the current repository. The replay record `battery_parameter_sensitivity_v2_manifest.json` records current cleaned-data SHA-256 `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878` and manifest-source SHA-256 `5716257f4ae6fcfc3b3851d7725ef284183ab715d83af63bb9a187aca39eddce`, with `manifest_source_data_hash_matches: false`. This documents the mismatch but cannot independently verify the missing eight-column file's bytes or contents. A read-only audit reproduces the current four-column CSV (356,929 bytes; SHA-256 `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`) byte-for-byte from the official 2025 Zenodo v1.1 workbook (1,552,222 bytes; MD5 `5bca1590f3146a3c9e82835da376d1c7`; SHA-256 `889e282c228a1e7c80969df375497a40f24ef08eb9690318ffb97928526bd9c8`). The procedure and verifier are in `data/zenodo_v1_1_derivative_audit.md` and `src/revision_verify_zenodo_derivative.py`. This confirms a reproducible path to the current derivative, but does not verify the historical hash or establish that the exact v1.1 workbook was the input to the earlier run. The historical manifest was not altered. All 20 saved 18-cell/simple-rule/no-battery trajectories were re-run from the current CSV and matched within 1.78e-15 maximum absolute hourly difference; this validates replay from the current file, not the original historical input.
- Receding-horizon v2 baseline replay: 5 policies × 8569 hours; maximum hourly cost difference 4.99e-10 EUR and maximum total difference 4.65e-07 EUR versus validated v2 rounded outputs.
- Baseline bootstrap reproduction: 102 18-cell rows (maximum absolute difference 2.13e-14) and 8 receding rows (maximum absolute difference 4.81e-09).
- Feasibility checks are enforced for every re-optimized cell/policy: solver optimality, SOC bounds, aggregate c+d power cap, energy and SOC residuals, no-export execution, and no simultaneous charge/discharge. Full per-case metrics and endpoint SOC are in the summary CSV; paired intervals are in the two bootstrap CSVs.
- The results are conditional on one site-year, the unresolved PV/load scale and timestamp contracts, the stated market-price proxy, and the frozen forecast/input protocol. They do not estimate an installed configuration, retail bill, or validated degradation cost; the latter remains separate.
- Input hashes:
  - `cleaned_2023_hourly_csv`: `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`
  - `frozen_h01_h06_h12_h24_forecasts`: `c3e930e01f15730b86ac4c9e72f1c5e908a6e693434fe17b8ba2731d5d524af7`
  - `baseline_18cell_manifest`: `bfb656cc53286166cc50d6388c9cc2f8d2ba4deb86bb4a5b5cd89b61d276677d`
  - `baseline_18cell_summary`: `f0dc5ac7bcf10fce6281f147c7ffcb2d41c825f99b6782572844c1a50ea41c2f`
  - `baseline_18cell_bootstrap`: `cc55428278a8db149f468b6effdf0620deea81a8d3a7e7116b36116c286955db`
  - `baseline_receding_v2_manifest`: `6452781689161dd8f006917dc41d3f99f74cc85a3059567c59ae20211a76e149`
  - `baseline_receding_v2_summary`: `9d8b655c922eaac7c0d1677955ec29212c6d3f315fe2c079d50d35c99b4c8a3f`
  - `baseline_receding_v2_hourly`: `e46fc81326924e1fcb64b5e6c3a2eab94629f489d8748b68b325a89ec12040b3`
  - `baseline_receding_v2_bootstrap`: `64c78753a03c45a6fcb4df42c78e74a77246ca568e99a2e3ba9bcc850c6790d0`
  - `baseline_receding_v2_design`: `1b5658402424a0735a0730ca8407c6208ea83d85fbc685381bbe87c1231e09e6`
  - `receding_horizon_v2_solver`: `4d7de45729cc0cb7ddcf76215d54b064210b417acec9b4718ce9259b51efe348`
  - `baseline_18cell_hourly_A1B0C1`: `d7dcee3cdc1235bc52d72df2c5216bfb7cc572288deeddc1b3812a1f98ad9792`
  - `baseline_18cell_hourly_A1B0C2`: `0492e8c470cc548093159d92cc6ba2090712ad56d05cdf43b535f3f3d0cf6f5f`
  - `baseline_18cell_hourly_A1B0C3`: `2d45e848d83476e27fc950e81760632e792a3d5910d89a1ac3cae13c4c957c7b`
  - `baseline_18cell_hourly_A1B1C1`: `b045de674d8f58079d8886a0b4f1a69ea1f1482bec055f7bddbff3d63712fe92`
  - `baseline_18cell_hourly_A1B1C2`: `4ba03ef20f20809f547bbc351e7c8228b13e9cab623fe3619d8d95cee8e5b946`
  - `baseline_18cell_hourly_A1B1C3`: `1f9e9358d7119437bd24979369032d6fcba607b799ff3cf4572bca688a215484`
  - `baseline_18cell_hourly_A2B0C1`: `6c515944c2dfe2c87241d4fb00c0f90d3a37ef42beba1c029aa1b3aa93a2b8ae`
  - `baseline_18cell_hourly_A2B0C2`: `b20f33b62b2a0781e6884becd790cbe49301c816005a9f264164cd9d24608947`
  - `baseline_18cell_hourly_A2B0C3`: `053f9e10fa2a36a50c57013b9b05511f1673ca26453ff7f2c7aae015eff3314f`
  - `baseline_18cell_hourly_A2B1C1`: `936b72f96b5e7286183875162c10da5502c1526cb8de11b567319c2de41acd9f`
  - `baseline_18cell_hourly_A2B1C2`: `239437d39bcd626127a598bcd0c73f4ae82f05fd0b7c0d5b7a3b1264bcfb40bf`
  - `baseline_18cell_hourly_A2B1C3`: `7d49fbc9aa28662b9b99ab7516cc205344f066ec4e84ce7c6635468b2d5d65f6`
  - `baseline_18cell_hourly_A3B0C1`: `60af10fb4d76c3a6aed6117f51a56f25a4c08abc568b978e25602d1430cbbb3b`
  - `baseline_18cell_hourly_A3B0C2`: `0495072c6757f6ef9d4ad510bd5244d054f81a407fb56cd6eccebff0e16a466c`
  - `baseline_18cell_hourly_A3B0C3`: `07fab11ad1ff9dbed6ad7e3ddba41d085bb0bab23989aba9d93e067d34175359`
  - `baseline_18cell_hourly_A3B1C1`: `8594a73019354c33a77654f13f675970f990b9649b4c4b96dd589f45961b863b`
  - `baseline_18cell_hourly_A3B1C2`: `8ed86063889915b9e3891fab3abbcec3342c82e2ac1a4d6b9f772e0410385798`
  - `baseline_18cell_hourly_A3B1C3`: `a5f2cd80473221278bc5a0b1dfe0dd90b65efbe32d94ce88234ff809c2ced177`
  - `baseline_18cell_hourly_stateful_rule`: `a42041b31629b96338a40efc2a92fe9049db41cd46f3261ab582d6f1d973cd58`
  - `baseline_18cell_hourly_no_battery`: `85108561f3862330e6811cf4ba6d867856cd1ee223977adcad123dc8ab820a78`

Code: `src/revision_battery_parameter_sensitivity.py`. Versioned outputs: `battery_parameter_sensitivity_v2_summary.csv`, `battery_parameter_sensitivity_v2_18cell_bootstrap.csv`, `battery_parameter_sensitivity_v2_receding_bootstrap.csv`, and `battery_parameter_sensitivity_v2_manifest.json`.
