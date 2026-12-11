# V3 one-page research summary

**Scope.** Porto, 2023, one building and 8,592 evaluation hours. The project remains a conditional benchmark, not a new optimizer or a general superiority claim.

**Quality gate.** The current locked-environment run passed 23 tests on 2026-10-26. This supersedes the historical 22-test count in the original V3 changelog entry; forecast, multisite, aging and stochastic-MPC gate statuses are stated below.

## Completed results

| Gate | Completed result | Interpretation |
|---|---|---|
| Tie-break uncertainty | 7 cells × 20 variants. Ranges: A1B0C1 €0.576; A1B1C1 €0.602; A1B1C2 €0.802; A2B0C1 €0.742; A2B1C1 €0.662; A2B1C3/A3B1C3 €0.000. | Key A2-vs-A1, B1-vs-B0 and C3-vs-C1 contrasts exceed observed spread. C2-vs-C1 also exceeds its €0.265 contrast spread in this run. No effects are declared robust beyond tested variants and price series. |
| Price sensitivity | P0/P1/P2/P3 plus whole-series −1 h/+1 h shifts were re-optimized for four key LP cells. P0/P1/P2/P3 A1B1C1 costs: €1,439.81/€1,430.42/€1,446.86/€1,434.21. P0/P1/P2/P3 A2B1C1: €1,432.41/€1,422.56/€1,438.70/€1,426.89. | Absolute costs move materially; the tested information ordering remains in the same direction. P2 is a sensitivity, not a correction. Unmatched official records retain P0 and are flagged. |
| Price-aware framing | Deployable history-only rolling-percentile and two-parameter rules capture approximately 43% and 48% of modeled oracle saving. The daily realized-price ranking comparator captures 71.3% but is hindsight/A2-A3 information. | Do not compare the hindsight rule with A1B1C1 as if information matched; compare it with A2 cells. The rolling-percentile interval against the stateful rule includes zero. |
| References | 26/26 checked: 19 verified, 6 corrected, 1 misattributed. | Ref. 15's supplied DOI belonged to another article; corrected DOI is stored. Refs. 16–19 and 24 were corrected. DOI presence is unit-tested against the stored CSV. |
| External data | PTProsumer and OPSD were opened and audited at repository level; 0 site-years passed all requested gates. | No site-year was synthesized. PTProsumer raw data access/full-year pairing and OPSD same-market German price access remain open. |
| Probabilistic forecasts | Causal hourly×season empirical quantiles. 90% coverage: PV 0.797, load 0.655, price 0.626; approximate CRPS: 0.103, 0.326, 0.014 in project units. | Forecast diagnostics are real and leakage-free. Scenario-based stochastic MPC was not completed; no control improvement is claimed. |
| Aging | Sourced cycle-life and DoD-dependent models not added. | The 0.01 EUR/kWh term remains a proxy. No battery chemistry, replacement cost, or cycle-life parameter was invented. |

## Surprises and contradictions

The full tie-break run did not make the C2-versus-C1 effect indistinguishable under the tested protocol; its mean contrast was about €1.13 while the contrast spread was about €0.27. This narrows, but does not eliminate, the earlier concern about solver-path ambiguity. Price provenance changed absolute costs by roughly €9–€12 for key cells, confirming that the 42–58% official-price disagreement is scientifically consequential even though the tested ordering did not reverse.

## Remaining ranked gates

1. Resolve the dataset price timestamp/period/DST provenance with the data authors or an auditable source and decide whether P0 or another contract is defensible.
2. Implement and test dependence-preserving scenario MPC against A1B1C1 and A2B1C1.
3. Obtain at least three site-years that pass license, raw access, paired PV/load, unit, same-market official price, and ≥8,000-hour gates.
4. Verify primary battery aging sources and rerun the key cells only after chemistry and parameter mapping are defensible.
5. Complete author metadata, journal formatting, final figure/table review and author approval. No submission or publication was performed.

Evidence files: `results/v3_tiebreak/`, `results/v3_price_sensitivity/`, `results/v3_probabilistic/`, `results/v3_multisite/`, `results/v3_aging/`, `research/reference_verification.md`, and `research/reference_verification.csv`.
