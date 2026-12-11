# Cover letter draft — not for submission

**Target journal:** Operations Research and Decisions (formatting and current author instructions not yet verified)  
**Manuscript title:** A Protocol-Aware PV–Battery Scheduling Benchmark: Data Audit and a Three-Axis Information-Value Study at One Portuguese Research Building

Dear Editor,

We are preparing a manuscript on protocol-aware comparison of photovoltaic–battery scheduling policies using one hourly year from a Portuguese research building. The work's scope is a reproducibility-oriented data audit and three-axis information-value study, not a new optimizer or a general controller ranking.

The manuscript makes the input scale, forecast information sets, SOC protocol, price assumptions, no-export constraint, and provisional throughput proxy explicit. It reports a corrected 18-cell rolling-horizon comparison with paired 7-/14-day moving-block intervals, while retaining the older baseline and daily-reset results only as documented legacy diagnostics. A controlled action-level audit supports—but does not establish for every hour—a degeneracy/solver-path explanation for legacy-to-constrained trajectory differences.

The supplemental price-aware baseline comparison separates operationally deployable history-only rules from a same-day-price hindsight comparator. The rolling-percentile and two-threshold rules capture approximately 43.3% and 48.0% of modeled oracle-versus-no-battery headroom, respectively. The daily price-ranking comparator captures 71.3%, but it uses realized same-day price ranks and is therefore compared only with cells that have the corresponding A2/A3 price information: it is €7.79 above A2B0C1 (€1,435.63) and €11.01 above A2B1C1 (€1,432.41). It is not compared as an information-matched policy with A1B1C1. These figures remain conditional diagnostics, not claims that a deployable rule or optimizer is generally superior. Absolute costs and some contrast sizes depend on unresolved price provenance and solver-path choices.

Economic conclusions remain conditional: the raw PV/load scale is plausible but not confirmed by source metadata; official-price alignment has unresolved timestamp/DST semantics; the publication-time contract is assumed; the battery-aging term is a proxy; probabilistic forecasts were scored but are not yet calibrated or connected to a completed stochastic MPC; and external validation is limited to one site-year. The V3 tie-break study covers seven selected cells and 20 variants per cell, not every possible solver configuration.

This letter is a draft only. Reference verification is complete for all 26 numbered entries, with six corrected records and one misattributed DOI corrected in the manuscript; author approval, author list and affiliations, declarations, funding, data/code availability terms, journal formatting, and external-validity gates have not been finalized. The manuscript must not be submitted until these matters are checked with and approved by the authors. No submission, email, or publication has been made.

Sincerely,

[Corresponding author name]  
[Affiliation]  
[Email]  
[ORCID]
