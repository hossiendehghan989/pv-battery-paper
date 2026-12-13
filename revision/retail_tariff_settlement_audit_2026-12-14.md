# Portuguese 2023 retail tariff and settlement audit

**Review date:** 2026-12-14

**Verdict:** The repository cannot support a claim about the building’s actual retail bill or bill savings. Official sources do support a clearly labelled, pre-tax tariff-reference sensitivity, but it has not been run and would not establish the customer’s real contract or invoice.

## What the 2023 rules establish

ERSE’s regulated prices were not a single unchanged annual rate. [Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) set the 2023 schedules from 1 January. [Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) updated the CUR energy tariff and related final-customer prices from 1 April. [Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) made an exceptional tariff change effective 1 July, changing energy and system/access components while retaining other tariff terms. ERSE’s [historical tariff page](https://www.erse.pt/atividade/regulacao/tarifas-e-precos-eletricidade/?filtro=Anos+anteriores) links the decision documents and the dated rate tables. Mainland BTN tables distinguish simple, bi-hourly and tri-hourly energy prices and contracted-power terms; other customer/tension classes have different tables.

The CUR transitional tariff is not automatically the tariff for every Portuguese customer. ERSE’s [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) separates regulated network access from energy/commercialization and taxes, and distinguishes regulated CUR supply from liberalized offers whose supplier terms, discounts and add-ons depend on the offer. The guide’s 3.45 kVA, 1,900 kWh household example is illustrative only; it does not identify the contract for the study building.

Taxes and charges also depend on customer and installation attributes. ERSE’s [July 2023 simulator manual](https://www.erse.pt/media/0chfzsgb/manual-simulador-de-precos-de-energia_julho23.pdf) describes the conditional VAT bands (including power and consumption thresholds), the €0.001/kWh IEC and its social-tariff exemption, the €2.85/month CAV with a reduced €1/month rate for specified eligible groups, and the DGEG fee, which varies by installation type and is omitted from that simulator. These are not universal flat additions that can be assigned to this site from the CSV.

Surplus is not automatically credited against retail imports. ERSE’s [31 May 2023 self-consumption FAQ](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf) says surplus may be stored, ceded to the grid without payment, or sold; sale requires a contract, and the FAQ describes a market-indexed CUR route. [Decree-Law 15/2022, Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288) specifies a conditional CUR purchase route for qualifying producers up to 1 MW while no last-resort aggregator licence is assigned: the producer requests and signs a purchase/sale contract, and monthly remuneration is exported energy multiplied by the Portuguese MIBEL day-ahead hourly-price average adjusted to the producer’s profile, less defined representation costs, including imbalance and network-access costs. This is not a fixed feed-in rate or ordinary retail netting. From 28 July 2023, [Regulation 815/2023, Article 8](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911) lists sale through an aggregator, organized market/bilateral contract or peer-to-peer mechanism; surplus not transacted by those routes is accounted for as network-loss reduction. The actual installation’s capacity, sale route, counterparty, contract and exported metering are unknown.

## What the repository models

`data/cleaned_2023_hourly.csv` has only `date`, PV, load and OMIE price columns. It contains no supplier or contract, customer class, contracted power, tariff option/cycle, taxes, actual import/export meter readings, billing periods or surplus-sale terms. PV/load scale and interval semantics are still open elsewhere in the submission gates.

The manuscript’s Section 2.3 already correctly calls the price an OMIE day-ahead proxy and says the model excludes network charges, taxes, fixed/demand charges, export remuneration and settlement. The v3 model cost is wholesale price × modeled grid import plus the throughput penalty; it prevents battery export and can curtail PV surplus. The throughput penalty is a modeling proxy, not an invoice line. The model therefore does not reconstruct a retail bill, and its existing euro totals cannot be described as verified bill savings.

## Proposed sensitivity — not run

A technically feasible counterfactual is an **“ERSE 2023 mainland BTN simple-tariff, pre-tax reference sensitivity”**. It would be explicitly an analyst-selected scenario, not a claim that the site was a BTN customer or supplied by the CUR:

- Apply the published CUR transitional final-customer **simple** tariff using the rates effective from 1 January, 1 April and 1 July 2023; sweep the published BTN contracted-power tiers instead of selecting an unverified power. Use the final-customer tariff table as published and do not add its network component a second time.
- Post-hoc reprice the existing frozen v3 modeled grid-import paths; do not re-optimize the controllers under this tariff. Include the contracted-power daily term in each tier, but exclude VAT, IEC, CAV, DGEG and any customer-specific fees. Keep the throughput proxy separate from the tariff-cost metric.
- Use the model’s no-export/curtailment convention and assign no export credit. Simple pricing avoids inventing a time-of-use cycle, but the results remain conditional on the open PV/load scale and interval interpretation.
- Label results only as a **pre-tax regulated-reference sensitivity**, not a bill, forecast of a bill, or bill-saving claim. Any battery-versus-no-battery saving claim also remains subject to the separate terminal-inventory-neutral baseline gate.

The reference sensitivity is proposed but not run pending approval of its assumptions. It would not close the actual-bill gate. No manuscript or model outputs were changed in this audit.

## Evidence needed for an actual bill

To reconstruct the site’s 2023 bill, obtain the actual supply contract and invoices (or an authoritative bill ledger) showing the supplier/product and effective dates, customer/tension class, contracted power, simple/bi/tri-horary option and cycle, energy and fixed terms, discounts/add-ons, billing days, taxes and exemptions. Also obtain interval meter imports and exports, the self-consumption registration/connection arrangement, and any surplus-sale/aggregation contract and settlement records (including price formula, representation/network charges and imbalance deductions). Without those records, the gate stays open even if the reference sensitivity is completed.

## Primary sources

- ERSE tariff decisions: [Directive 3/2023](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf), [Directive 9/2023](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf), [Directive 14/2023](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf), and [historical tariff tables](https://www.erse.pt/atividade/regulacao/tarifas-e-precos-eletricidade/?filtro=Anos+anteriores).
- ERSE [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) and [July 2023 simulator manual](https://www.erse.pt/media/0chfzsgb/manual-simulador-de-precos-de-energia_julho23.pdf).
- ERSE [self-consumption FAQ, 31 May 2023](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf), [Decree-Law 15/2022 consolidated text, Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288), and [Regulation 815/2023](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911).
