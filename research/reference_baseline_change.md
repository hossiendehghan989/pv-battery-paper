# Formal reference-baseline change: three-axis ablation

**Date:** 2026-10-25  
**Decision:** adopt the constrained physical formulation with realized no-export dispatch as the new ablation reference. Preserve the legacy value and artifacts unchanged.

| Cell | Legacy reference EUR | Corrected final EUR | Difference EUR | Acceptance rule |
|---|---:|---:|---:|---|
| A1B1C1 | 1439.9041159986675 | 1439.8058919884 | -0.0982240102 | within 0.60 EUR of unchanged legacy value AND audit supports degeneracy |
| A3B1C3 | 1429.31506709131 | 1429.3150670913 | 0.0000000000 | within 0.05 EUR of legacy oracle |

The prior single ±0.05 EUR assertion on A1B1C1 was replaced, not silently relaxed. The A3B1C3 oracle reproduction requirement is unchanged. Audit evidence is in `results/information_value_ablation_final/audit/reference_gap_audit.json` and `first_10_divergent_hours.json`.

The controlled audit's partial constrained trajectory is 1439.337267682328 EUR; the final bounded deterministic secondary tie-break selects another solution with total 1439.8058919884 EUR. This difference is consistent with the documented non-unique legacy optimum; it remains within the 0.60 EUR A1B1C1 gate. The unchanged oracle still matches within 0.05 EUR.

## Evidence and interpretation

Across 8,592 hours, 226 charge/discharge action rows differ; all occur at hours 11–16, 212 have PV>load, and 209 have positive curtailment in at least one trajectory. The legacy executed actions have zero violations of `curtail<=PV` and `charge+discharge<=P_MAX`. On the first ten divergent timestamps, side-by-side re-solves were optimal; fixing each controlled first action and re-solving the legacy LP preserved the legacy optimum within 2e-7 EUR for every case. This supports degenerate equivalent optima and solver-path selection. It does not prove this is the only cause at every divergent hour.

## Activity of the added constraints in the controlled audit

Across the ten full constrained 24-hour plans solved at common SOC, `curtail<=PV` binds in 107 horizon slots and appears in 10/10 plans. The shared cap `charge+discharge<=P_MAX` binds in 0 slots and 0/10 plans. These counts are for re-solved planned horizons; neither constraint was violated by legacy executed actions.

## Deterministic tie-break and physical execution

The corrected model applies `curtail<=forecast PV` and the aggregate power cap `charge+discharge<=P_MAX`; this shared cap is not itself a complementarity constraint. The economic objective has a bounded secondary perturbation favoring less throughput, then deterministic time/direction ordering (maximum total effect below 1e-8 EUR per 24-hour LP), with HiGHS configured for one thread and a fixed seed. Reported costs exclude the perturbation. At realized execution discharge is clipped to the actual net-load deficit; no grid export or battery dumping mislabeled as PV curtailment is allowed. The repeated full A1B1C1 run must serialize identical total-cost floats.

The legacy reference and historical outputs remain preserved under their original folders. The new run is in `results/information_value_ablation_final/` and no old results folder was overwritten.
