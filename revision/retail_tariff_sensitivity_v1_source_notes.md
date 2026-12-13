# ERSE 2023 mainland BTN simple-tariff source notes

This source extraction supports the counterfactual schedule used by `retail_tariff_sensitivity_v1`. It records the published CUR transitional final-customer tariff for mainland standard BTN simple pricing, not an identified customer contract. Rates are pre-tax; they are not evidence of the study site's actual tariff.

## Effective periods and energy rates

| Effective dates | BTN simple energy rate, 1.15 or 2.30 kVA (EUR/kWh) | BTN simple energy rate, 3.45–20.70 kVA (EUR/kWh) | Official source/table |
|---|---:|---:|---|
| 1 Jan–31 Mar 2023 | 0.1578 | 0.1624 | [ERSE Directive 3/2023, Article 26(b)–(c)](https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf) |
| 1 Apr–30 Jun 2023 | 0.1521 | 0.1567 | [ERSE Directive 9/2023, Article 3(b)–(c)](https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf) |
| 1 Jul–31 Dec 2023 | 0.1521 | 0.1567 | [ERSE Directive 14/2023, Article 18(b)–(c)](https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf) |

Directive 3/2023 states that its prices have effect from 1 January 2023; Directive 9/2023 from 1 April; Directive 14/2023 from 1 July. Directive 14/2023's Article 18 table repeats the standard BTN simple final-customer rates in force after the April update. For the two low-power tiers the table has a distinct simple energy rate from the >2.3 kVA group.

## Contracted-power daily term

The published BTN simple contracted-power term is in EUR/day. The table below reproduces Directive 3/2023, Article 26(b)–(c); the same term schedule appears in the subsequent 2023 final-customer tables used for April and July.

| Contracted power (kVA) | Daily term (EUR/day) | Applicable simple-rate band |
|---:|---:|---|
| 1.15 | 0.0803 | 1.15/2.30 kVA group |
| 2.30 | 0.1335 | 1.15/2.30 kVA group |
| 3.45 | 0.1688 | >2.30–20.70 kVA group |
| 4.60 | 0.2197 | >2.30–20.70 kVA group |
| 5.75 | 0.2703 | >2.30–20.70 kVA group |
| 6.90 | 0.3210 | >2.30–20.70 kVA group |
| 10.35 | 0.4729 | >2.30–20.70 kVA group |
| 13.80 | 0.6249 | >2.30–20.70 kVA group |
| 17.25 | 0.7768 | >2.30–20.70 kVA group |
| 20.70 | 0.9288 | >2.30–20.70 kVA group |

The >20.7 kVA table uses medium-/long-utilization options, not the simple-rate option selected for this sensitivity; those tiers are outside the declared scenario.

## Applicability boundary

ERSE's [2023 consumer guide](https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf) distinguishes the regulated CUR transitional tariff from supplier-specific liberalized offers and shows taxes/charges as separate components. Its household example does not identify the study site. ERSE's [self-consumption FAQ](https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf), [Decree-Law 15/2022, Article 288](https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288), and [Regulation 815/2023](https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023) describe conditional surplus-sale routes; this sensitivity does not add export remuneration.

The rates and daily terms are therefore applied only as a transparent hypothetical reference. The customer's eligibility, actual supplier, contracted power, meter settlement, taxes and export contract remain unknown.
