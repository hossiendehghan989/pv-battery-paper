# v2 battery degradation model screen — gate remains open

**Result:** No alternate aging model was implemented or used in the v2 decision optimization. The existing €0.01/kWh charge-plus-discharge throughput term remains a transparent sensitivity proxy, not a sourced estimate of degradation or replacement cost. No parameter value or formula is introduced here without a verified source-to-parameter trace.

## Candidate sources inspected

| Candidate source | What was checked | Why not used as a parameterized model in v2 |
|---|---|---|
| *Energies* 13(11), 2816 (2020), publisher page: https://www.mdpi.com/1996-1073/13/11/2816 | The publication page was opened. | The exact model inputs, chemistries, test conditions, end-of-life definition, and mapping to the Porto 2.4-kWh unit were not validated and transcribed into code. No coefficient was copied. |
| Wiley article DOI 10.1002/est2.588: https://onlinelibrary.wiley.com/doi/abs/10.1002/est2.588 | Publisher landing page was opened. | Full model assumptions/parameter table and an appropriate application to this battery were not verified. |
| NREL/DOE Storage Cost and Performance Characterization Report: https://www.energy.gov/sites/prod/files/2019/07/f65/Storage%20Cost%20and%20Performance%20Characterization%20Report_Final.pdf | Government-hosted report URL was queried. | No auditable parameter extraction and reproducible translation into the current LP objective was completed. |
| OSTI-hosted report record: https://www.osti.gov/servlets/purl/1393934 | Official repository resource was queried. | No verified, unit-consistent aging equation and parameter set was imported into an experiment. |
| NREL report 85472: https://docs.nrel.gov/docs/fy23osti/85472.pdf | The URL could not be resolved in the available source access during the pass. | Not used; no citation or parameter is claimed from it. |

## Required before claiming validated aging

Select a chemistry and replacement-cost basis compatible with the source battery, independently extract cycle-life versus depth-of-discharge data under stated temperature/rate conditions, specify usable-capacity/end-of-life convention, convert the model to €/kWh throughput or a convex/linear approximation with units documented, unit-test it, and rerun the relevant key cells and simple baselines. At least two distinct, source-verified model specifications and a clear sensitivity comparison are required by the research prompt. Until then, the ranking is conditional on the proxy and aging-model gate stays open.