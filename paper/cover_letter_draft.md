# Cover letter — Applied Energy (draft, pending author approval)

**Target journal:** *Applied Energy* (Elsevier) — Full Length Research Article
**Manuscript title:** Auditing the Raw-to-Model Chain in PV–Battery Studies: A Protocol-Aware Probabilistic Forecast Benchmark, Adaptive Conformal Intervals, and a Pre-specified External-Eligibility Gate

Dear Editor,

We submit the above manuscript for consideration in *Applied Energy*. The paper sits at the interface the journal emphasizes — forecasting, energy storage, and decision-making for energy systems — but its contribution is deliberately different from a new controller or forecasting model. It audits the raw-to-model chain that PV–battery studies usually leave implicit: whether PV and load units are physically coherent, whether a price column maps to a stated market delivery period, what information was available at each forecast origin, whether pooled interval coverage survives conditioning on the exact-zero PV atom, and whether delivered battery trajectories satisfy their own balance and state-of-charge equations. All of this is done under one frozen protocol, with pre-specified criteria for admitting external site-years.

Three findings should interest the journal's readers. First, pooled coverage can certify what conditional coverage contradicts: all 36 pooled 50/80/90% checks pass a ±3 percentage-point rule, yet 90% coverage is 0.852–0.856 on positive-PV targets against 0.965–0.970 on exact-zero targets. Second, forecast quality and decision value separate cleanly in a forecast-driven receding-horizon experiment: the probabilistic (scenario) policy improves realized modeled cost over its own median by €6.84 (95% CI €4.35–9.28) but still trails persistence scheduling by €8.31 (CI €5.32–11.44). Third, provenance defects are resolvable when audited directly: re-downloading and hash-verifying all 362 raw OMIE daily files showed the price column is the exact OMIE Portugal delivery-period sequence on fixed UTC+1 labels (8,760/8,760), replacing a spurious timestamp ambiguity with a machine-readable ledger.

We state the limits plainly, in the manuscript and here. This is a single Portuguese building-year; a pre-specified external-eligibility screen finds zero eligible site-years among seven candidates, so no external validation or pooled inference is claimed. PV/load units rest on a physically plausible but source-unconfirmed interpretation, prices are a day-ahead market proxy rather than a retail tariff (euro totals are modeled proxies, not bill savings), and the throughput coefficient is unsourced. We believe this honesty is the paper's value for a field where comparisons are routinely confounded by exactly these implicit contracts: the protocol, quality gates, and negative external result give subsequent studies a reproducible standard to meet or explicitly depart from.

The data and code are public (https://github.com/hossiendehghan989/pv-battery-paper); the source dataset is cited with its Zenodo DOI under CC BY 4.0. Declarations, including the Elsevier statement on generative AI use in manuscript preparation, are included in the manuscript and in `paper/declarations.md`. [AUTHOR TO CONFIRM: the manuscript is not under consideration elsewhere, all authors approve submission, and any suggested or opposed reviewers.]

Thank you for your consideration.

Sincerely,

[Corresponding author name]
[Affiliation, full postal address]
[Email] · [ORCID]
