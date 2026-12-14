# Cover letter — Applied Energy (draft, pending author approval)

**Target journal:** *Applied Energy* (Elsevier) — Full Length Research Article
**Manuscript title:** Auditing the Raw-to-Model Chain in PV–Battery Studies: A Protocol-Aware Probabilistic Forecast Benchmark, Adaptive Conformal Intervals, and a Versioned External Eligibility Screen

Dear Editor,

We submit the above manuscript for consideration in *Applied Energy*. The paper sits at the interface the journal emphasizes — forecasting, energy storage, and decision-making for energy systems — but its contribution is deliberately different from a new controller or forecasting model. It audits the raw-to-model chain that PV–battery studies usually leave implicit: whether PV and load units are physically coherent, whether a price column maps to a stated market delivery period, what information was available at each forecast origin, whether pooled interval coverage survives conditioning on the exact-zero PV atom, and whether delivered battery trajectories satisfy their own balance and state-of-charge equations. The external-eligibility criteria are explicit and versioned; the latest local-calendar-year assessment is reported as a re-screen, not as a preregistered analysis.

Three findings should interest the journal's readers. First, all 36 pooled 50/80/90% coverage checks pass a ±3 percentage-point rule, yet 90% coverage is 0.852–0.856 on positive-PV targets against 0.965–0.970 on exact-zero targets. Second, a full-horizon, nine-policy receding-horizon replay uses target-aligned h=1–24 forecasts without interpolation. The scenario policy's cost differences from adaptive q50 (−€0.48) and target-hour persistence (+€2.00) have simultaneous 7- and 14-day intervals that include zero; its modeled cost is higher than the seven-day mean (+€6.96) and hour-by-season empirical q50 (+€4.47), with intervals above zero at both block lengths. These are conditional results for one site-year under a wholesale-price proxy, not controller-superiority claims. Third, a direct source audit resolved the price alignment: re-downloading and hash-verifying all 362 raw OMIE daily files showed that the price column matches the OMIE Portugal delivery-period sequence on fixed UTC+1 labels (8,760/8,760), documented in a machine-readable ledger.

We state the limits plainly, in the manuscript and here. This is a single Portuguese building-year; the historical seven-candidate screen found no eligible site-year under its then-current criteria, and a later versioned re-screen under a revised full-local-calendar-year rule found none among eight candidates. FfE measurement-derived coverage remains unresolved because the claimed response payloads lack reproducible provenance, so no external validation or pooled inference is claimed. PV/load units rest on a physically plausible but source-unconfirmed interpretation, prices are a day-ahead market proxy rather than a retail tariff (euro totals are modeled proxies, not bill savings), and the throughput coefficient is unsourced. We believe this honesty is the paper's value for a field where comparisons are routinely confounded by exactly these implicit contracts: the protocol, quality gates, and documented eligibility gaps give subsequent studies a reproducible standard to meet or explicitly depart from.

The data and code are public (https://github.com/hossiendehghan989/pv-battery-paper); the source dataset is cited with its Zenodo DOI under CC BY 4.0. Declarations, including the Elsevier statement on generative AI use in manuscript preparation, are included in the manuscript and in `paper/declarations.md`. [AUTHOR TO CONFIRM: the manuscript is not under consideration elsewhere, all authors approve submission, and any suggested or opposed reviewers.]

Thank you for your consideration.

Sincerely,

[Corresponding author name]
[Affiliation, full postal address]
[Email] · [ORCID]
