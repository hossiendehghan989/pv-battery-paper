# Data availability and cohort decision

No new raw external measurement or price file has been admitted to the v5 analytic cohort. The external-site screening evaluated seven public or conditionally accessible candidate sources against the original seven mandatory criteria. The detailed reports and final QC matrix are stored in `external_research/`. All 49 candidate–criterion assessments were preserved. Every candidate has at least one mandatory failure, so `eligible_candidate = false` and `eligible = false` throughout the final matrix.

Accordingly, no external file was downloaded into `v5/data/clean/`, no new site-specific forecast was fitted, and no pooled estimate or multi-site controller result was computed. This is deliberate: replacing a missing same-market, official, open day-ahead price with an observed dispatch price, price forecast, retail tariff, proxy market or subscription-only series would violate the frozen protocol.

The supplied Porto derived CSV remains accessible in the parent project solely as a labelled exploratory pilot input. It cannot be used for v5 confirmatory economic claims because the source unit/interval and timestamp/OMIE delivery-period contracts are unresolved. Raw sources, if later acquired under valid licences, must remain outside Git/ZIP unless their redistribution conditions expressly permit inclusion; each must be recorded in a data card with URL, version, hash, licence and transformations.

The highest-value next action is a **price-first** screen of a new source: first prove paired gross PV/load, a potential full calendar-year site record, and an official public same-market historical day-ahead series. Only then should a raw archive be downloaded and audited.
