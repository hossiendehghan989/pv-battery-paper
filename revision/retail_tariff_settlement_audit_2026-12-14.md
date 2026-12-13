# Portuguese 2023 retail tariff and settlement audit

**Review date:** 2026-12-14

**Verdict:** The repository cannot support a claim about the building’s actual retail bill or bill savings. Official sources support a clearly labelled, pre-tax tariff-reference sensitivity, now computed on the frozen v3 imports; this does not establish the customer’s real contract or invoice.

## What the 2023 rules establish

ERSE’s regulated prices were not a single unchanged annual rate. [Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) set the 2023 schedules from 1 January. [Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) updated the CUR energy tariff and related final-customer prices from 1 April. [Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) made an exceptional tariff change effective 1 July, changing energy and system/access components while retaining other tariff terms. ERSE’s [historical tariff page](https://www.erse.pt/atividade/regulacao/tarifas-e-precos-eletricidade/?filtro=Anos+anteriores) links the decision documents and the dated rate tables. Mainland BTN tables distinguish simple, bi-hourly and tri-hourly energy prices and contracted-power terms; other customer/tension classes have different tables.

The CUR transitional tariff is not automatically the tariff for every Portuguese customer. ERSE’s [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) separates regulated network access from energy/commercialization and taxes, and distinguishes regulated CUR supply from liberalized offers whose supplier terms, discounts and add-ons depend on the offer. The guide’s 3.45 kVA, 1,900 kWh household example is illustrative only; it does not identify the contract for the study building.

Taxes and charges also depend on customer and installation attributes. ERSE’s [July 2023 simulator manual](https://www.erse.pt/media/0chfzsgb/manual-simulador-de-precos-de-energia_julho23.pdf) describes the conditional VAT bands (including power and consumption thresholds), the €0.001/kWh IEC and its social-tariff exemption, the €2.85/month CAV with a reduced €1/month rate for specified eligible groups, and the DGEG fee, which varies by installation type and is omitted from that simulator. These are not universal flat additions that can be assigned to this site from the CSV.

Surplus is not automatically credited against retail imports. ERSE’s [31 May 2023 self-consumption FAQ](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf) says surplus may be stored, ceded to the grid without payment, or sold; sale requires a contract, and the FAQ describes a market-indexed CUR route. [Decree-Law 15/2022, Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288) specifies a conditional CUR purchase route for qualifying producers up to 1 MW while no last-resort aggregator licence is assigned: the producer requests and signs a purchase/sale contract, and monthly remuneration is exported energy multiplied by the Portuguese MIBEL day-ahead hourly-price average adjusted to the producer’s profile, less defined representation costs, including imbalance and network-access costs. This is not a fixed feed-in rate or ordinary retail netting. From 28 July 2023, [Regulation 815/2023, Article 8](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911) lists sale through an aggregator, organized market/bilateral contract or peer-to-peer mechanism; surplus not transacted by those routes is accounted for as network-loss reduction. The actual installation’s capacity, sale route, counterparty, contract and exported metering are unknown.

## What the repository models

`data/cleaned_2023_hourly.csv` has only `date`, PV, load and OMIE price columns. It contains no supplier or contract, customer class, contracted power, tariff option/cycle, taxes, actual import/export meter readings, billing periods or surplus-sale terms. PV/load scale and interval semantics are still open elsewhere in the submission gates.

The manuscript’s Section 2.3 correctly calls the price an OMIE day-ahead proxy and says the model excludes network charges, taxes, fixed/demand charges, export remuneration and settlement. The v3 model cost is wholesale price × modeled grid import plus the throughput penalty; it prevents battery export and can curtail PV surplus. The throughput penalty is a modeling proxy, not an invoice line. The model therefore does not reconstruct a retail bill, and its existing euro totals cannot be described as verified bill savings.

## Completed counterfactual tariff-reference sensitivity

The completed **“ERSE 2023 mainland BTN simple-tariff, pre-tax reference sensitivity”** is an analyst-selected reference scenario, not a claim that the site was a BTN customer or supplied by the CUR. It applies the published final-customer simple-rate schedule and sweeps all ten published BTN contracted-power tiers from 1.15 to 20.7 kVA:

| Effective period | BTN ≤2.3 kVA simple rate (€/kWh) | BTN >2.3–20.7 kVA simple rate (€/kWh) | Official source |
|---|---:|---:|---|
| 1 January–31 March | 0.1578 | 0.1624 | [Directive 3/2023, Article 26(b)–(c)](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) |
| 1 April–30 June | 0.1521 | 0.1567 | [Directive 9/2023, Article 3(b)–(c)](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) |
| 1 July–31 December | 0.1521 | 0.1567 | [Directive 14/2023, Article 18(b)–(c)](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) |

- The calculation post-hoc reprices all nine frozen v3 import paths without re-optimizing forecasts, dispatch, or battery state. It adds the published contracted-power EUR/day term only for covered panel-days, adds no separate network-access term, assigns no export credit, excludes VAT/IEC/CAV/DGEG and customer-specific terms, and reports the €0.01/kWh throughput proxy separately.
- The panel contains 8,568 hourly rows and 357 complete days from 8 January through 30 December. Coverage is 83 days/1,992 hours, 91/2,184, and 183/4,392 across the three periods. The omitted 1–7 January and 31 December are not imputed; no annualization is performed.
- Across all nine policies and ten power tiers, the pre-tax arithmetic spans €2,502.99 (clairvoyant-det benchmark, 1.15 kVA) to €2,912.25 (no-battery path, 20.70 kVA). The separately reported throughput proxy spans €0.00–€18.48. These are scenario totals conditional on treating the frozen modeled import values as kWh; they are not observed bills, savings, or evidence of an installed system.
- Reproducible artifacts are [`design.md`](../results/revision/retail_tariff_sensitivity_v1/design.md), [`summary.csv`](../results/revision/retail_tariff_sensitivity_v1/summary.csv), [`period_totals.csv`](../results/revision/retail_tariff_sensitivity_v1/period_totals.csv), [`tariff_rates.csv`](../results/revision/retail_tariff_sensitivity_v1/tariff_rates.csv), and [`manifest.json`](../results/revision/retail_tariff_sensitivity_v1/manifest.json). The exact rate extraction and source references are recorded in [`retail_tariff_sensitivity_v1_source_notes.md`](retail_tariff_sensitivity_v1_source_notes.md); the manifest pins the frozen v3 inputs/outputs and new artifact hashes.

The sensitivity does not close the actual-bill gate. The physical scale and interval semantics of the PV/load data remain unresolved, and no customer tariff, contract, invoice, meter settlement or surplus-sale route is identified. The new files are only post-hoc sensitivity outputs; the frozen v3 model results were not changed. Any battery-versus-no-battery savings interpretation also remains limited by the separate terminal-inventory-neutral baseline gate.

## Evidence needed for an actual bill

To reconstruct the site’s 2023 bill, obtain the actual supply contract and invoices (or an authoritative bill ledger) showing the supplier/product and effective dates, customer/tension class, contracted power, simple/bi/tri-horary option and cycle, energy and fixed terms, discounts/add-ons, billing days, taxes and exemptions. Also obtain interval meter imports and exports, the self-consumption registration/connection arrangement, and any surplus-sale/aggregation contract and settlement records (including price formula, representation/network charges and imbalance deductions). Without those records, the gate stays open even if the reference sensitivity is completed.

## Primary sources

- ERSE tariff decisions: [Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf), [Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf), [Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf), and [historical tariff tables](https://www.erse.pt/atividade/regulacao/tarifas-e-precos-eletricidade/?filtro=Anos+anteriores).
- ERSE [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) and [July 2023 simulator manual](https://www.erse.pt/media/0chfzsgb/manual-simulador-de-precos-de-energia_julho23.pdf).
- ERSE [self-consumption FAQ, 31 May 2023](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf), [Decree-Law 15/2022 consolidated text, Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288), and [Regulation 815/2023](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911).
