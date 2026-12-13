# ERSE 2023 mainland BTN simple-tariff reference sensitivity v1

## Result in one sentence

This post-hoc calculation reprices the nine frozen v3 modeled grid-import paths under ten published mainland BTN contracted-power tiers; it is a pre-tax tariff-reference sensitivity, not an actual customer bill, bill forecast, bill-saving result, or installed-system validation.

## Scope and calculation

- Frozen v3 panel: 8,568 hourly rows and 357 complete panel-days, 2023-01-08 00:00:00 through 2023-12-30 23:00:00; it omits 1–7 January and 31 December, so no full-year total is estimated.
- Period-specific simple energy rate × each policy's frozen hourly v3 grid-import value, plus the published daily contracted-power term × the number of covered panel-days. The CSV values are treated as kWh for arithmetic; the PV/load interval and physical-unit interpretation remains unresolved.
- The nine policies are repriced after the fact. Forecasts, dispatch, battery state, and model outputs are not re-optimized or changed. No export credit is applied; the inherited v3 paths prevent battery export and curtail PV surplus.
- ERSE's transitional final-customer tariff rate is used as published; no separate network-access term is added. VAT, IEC, CAV, DGEG fees, social discounts, supplier-specific market-offer terms and other customer-specific adjustments are excluded. The throughput proxy is shown separately and is not included in the tariff-reference total.
- The tariff is a selected counterfactual for mainland BTN simple pricing (standard, non-social CUR transitional schedule), not evidence that the study building had this customer class, CUR supplier, contracted power or contract. No result establishes bill savings. Existing no-battery comparisons also retain the v3 terminal-inventory limitation.

## Official schedule applied

| Effective period | BTN ≤2.3 kVA simple rate (€/kWh) | BTN >2.3–20.7 kVA simple rate (€/kWh) | Source |
|---|---:|---:|---|
| 2023-01-01–2023-03-31 | 0.1578 | 0.1624 | [ERSE Directive 3/2023, Article 26(b)-(c)](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) |
| 2023-04-01–2023-06-30 | 0.1521 | 0.1567 | [ERSE Directive 9/2023, Article 3(b)-(c)](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) |
| 2023-07-01–2023-12-31 | 0.1521 | 0.1567 | [ERSE Directive 14/2023, Article 18(b)-(c)](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) |

The contracted-power tiers and their EUR/day terms are in `tariff_rates.csv`; all tier/period energy rates are recorded there as well.

## Panel period coverage

| Tariff effective period | Included panel days | Included hours |
|---|---:|---:|
| 2023-01-01–2023-03-31 | 83 | 1992 |
| 2023-04-01–2023-06-30 | 91 | 2184 |
| 2023-07-01–2023-12-31 | 183 | 4392 |

## Pre-tax reference-cost envelope across the ten power tiers

The lower and upper totals below are the minimum and maximum across the published 1.15–20.7 kVA tiers; they are a sweep envelope, not a recommended customer tier. Full policy × tier values are in `summary.csv`; per-period imports and charges are in `period_totals.csv`.

| Frozen v3 policy | Modeled imports (kWh assumed) | Reference total min (€) | Tier at min (kVA) | Reference total max (€) | Tier at max (kVA) | Throughput proxy (€; separate) |
|---|---:|---:|---:|---:|---:|---:|
| no_battery | 16295.72 | 2534.38 | 1.15 | 2912.25 | 20.70 | 0.00 |
| target_hour_persistence_det | 16177.82 | 2516.48 | 1.15 | 2893.81 | 20.70 | 18.42 |
| origin_persistence_det | 16295.58 | 2534.36 | 1.15 | 2912.23 | 20.70 | 0.00 |
| seven_day_mean_det | 16152.43 | 2512.64 | 1.15 | 2889.85 | 20.70 | 17.50 |
| hour_season_empirical_q50_det | 16155.40 | 2513.14 | 1.15 | 2890.37 | 20.70 | 17.40 |
| boosted_q50_det | 16161.73 | 2514.07 | 1.15 | 2891.33 | 20.70 | 13.15 |
| adaptive_q50_det | 16158.26 | 2513.54 | 1.15 | 2890.78 | 20.70 | 12.98 |
| adaptive_scenario | 16103.67 | 2505.12 | 1.15 | 2882.11 | 20.70 | 10.82 |
| clairvoyant_det | 16089.88 | 2502.99 | 1.15 | 2879.92 | 20.70 | 18.48 |

## Sources and interpretation

- [ERSE Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) establishes the initial 2023 final-customer schedule effective 1 January, including contracted-power terms.
- [ERSE Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) updates the transitional final-customer energy prices effective 1 April.
- [ERSE Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) sets the exceptional schedule effective 1 July; the standard BTN simple rates in the final-customer table are unchanged from the April values.
- ERSE's [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) distinguishes tariff components and taxes; its household example does not identify this study site's contract.
- ERSE's [self-consumption FAQ](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf), [Decree-Law 15/2022 Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288) and [Regulation 815/2023](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911) govern conditional surplus-sale routes. This sensitivity assigns no export remuneration and makes no claim about the site's actual export route.

### Limits that remain open

The actual-bill gate remains open: no 2023 customer contract/invoice, applicable tariff selection, contracted power, tax status, meter import/export, or surplus-sale settlement is in the repository. PV/load units and interval semantics remain unresolved. This analysis does not validate the physical battery, controller, or tariff applicability and does not support a retail-bill or bill-savings claim.
