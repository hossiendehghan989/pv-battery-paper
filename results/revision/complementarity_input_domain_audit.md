# Input-domain audit for the battery complementarity proof

This audit checks the PV, load and price arrays supplied to the four LP policy families in the committed receding-horizon run. It reconstructs every origin with the production `load_inputs`, `interp_traj` and `scenario_trajs` functions and the recorded scenario seed; it does not solve LPs, refit forecasts or change data.

The strict price condition in Appendix C is π > -0.195128205128 EUR/kWh (λ = 0.01, ηc = ηd = 0.95).

The 8,760-row cleaned series has minima PV = 0 kW, load = 0 kW and price = 0 EUR/kWh; its price column has 0 negative, 70 exact-zero and 0 at-or-below-threshold values.

Raw price forecast anchors reach -0.123718895 EUR/kWh, including 12586 negative anchors, but none are at or below the strict threshold. The production trajectory builder clips interpolated forecasts and scenario draws to zero before optimization.

Across all 8,569 origins (hours 168–8736) the minimum price supplied to each LP policy is 0 EUR/kWh; no LP price input is negative, non-finite, or at/below the threshold. The scenario LP scan includes all 20 scenarios at each origin.

| LP policy | Minimum PV (kW) | Minimum load (kW) | Minimum price (EUR/kWh) | Price values at/below threshold |
|---|---:|---:|---:|---:|
| persistence_det | 0 | 0 | 0 | 0 |
| adaptive_q50_det | 0 | 1.46726668 | 0 | 0 |
| clairvoyant_det | 0 | 0 | 0 | 0 |
| adaptive_scenario | 0 | 0 | 0 | 0 |

A −1 EUR/kWh counterexample lies below the stated price condition and does not contradict this conditional result. This input audit confirms the assumptions for the committed trajectories; the all-optima claim itself is established by the finite-horizon exchange proof in Appendix C, not by this scan or by the delivered-path audit.

Source-file SHA-256 values are recorded in `complementarity_input_domain_audit.json`.
