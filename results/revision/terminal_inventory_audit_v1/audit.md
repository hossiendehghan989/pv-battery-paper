# Frozen v3 terminal-inventory accounting audit (v1)

## Finding

The saved v3 panel contains 9 policies over 8,568 hours. The solver starts every ledger/model path at 1.200 kWh, but each 24-hour LP constrains terminal planned SOC only to be at least 0.24 kWh; it does not require equality with the starting SOC.

Among the eight modeled battery paths, 7 end at the 0.24 kWh lower bound to saved-output precision and are about 0.96 kWh below their 1.2 kWh initial modeled SOC. Origin persistence ends at 1.054695 kWh, a 0.145305 kWh decline. The no-battery row has zero charge/discharge and a constant 1.2 kWh ledger placeholder; it has no physical battery endpoint and must not be read as a matched storage inventory.

## Saved trajectories and unadjusted proxy-cost contrasts

`No-battery minus policy` is the frozen modeled-proxy total for the no-battery row minus the policy's modeled-proxy total. A positive number means the battery policy's raw modeled proxy is lower in this run; it is not a bill saving or a terminal-inventory-adjusted contrast.

| Policy | Start SOC (kWh) | End SOC (kWh) | Change (kWh) | Modeled proxy (€) | No-battery minus policy (€) |
|---|---:|---:|---:|---:|---:|
| no_battery | 1.200000 | 1.200000 | +0.000000 | 1477.033705 | +0.000000 |
| target_hour_persistence_det | 1.200000 | 0.240000 | -0.960000 | 1446.450071 | +30.583634 |
| origin_persistence_det | 1.200000 | 1.054695 | -0.145305 | 1477.022937 | +0.010768 |
| seven_day_mean_det | 1.200000 | 0.240000 | -0.960000 | 1441.491041 | +35.542664 |
| hour_season_empirical_q50_det | 1.200000 | 0.240000 | -0.960000 | 1443.978897 | +33.054808 |
| boosted_q50_det | 1.200000 | 0.240000 | -0.960000 | 1448.751960 | +28.281745 |
| adaptive_q50_det | 1.200000 | 0.240000 | -0.960000 | 1448.930084 | +28.103621 |
| adaptive_scenario | 1.200000 | 0.240000 | -0.960000 | 1448.446768 | +28.586937 |
| clairvoyant_det | 1.200000 | 0.240000 | -0.960000 | 1428.053794 | +48.979911 |

Across the battery paths, the unadjusted modeled-cost contrasts range from €0.010768 to €48.979911 below the no-battery modeled proxy (including the small origin-persistence contrast). These are the frozen objective totals, not economic savings estimates.

## What this does and does not establish

- The serialized hourly charge/discharge totals reconcile with each saved terminal SOC change under the manifest's 0.95 efficiency within 1e-6 kWh; hourly cost sums reconcile with the frozen summary within 1e-5 EUR. The no-battery path's zero actions and unchanged ledger placeholder are confirmed from the hourly file.
- The observed model-state direction is unambiguous: battery paths deplete their starting SOC, while the no-battery placeholder stays constant. Treating the initial stored energy as free can favor battery-path proxy costs; assigning a future value or replacement cost to lower terminal SOC would move those costs in the opposite direction. The net euro effect is not identified by these outputs.
- No euro value is assigned to terminal SOC. The saved v3 files contain no terminal continuation rule, marginal inventory value, matched terminal-state counterfactual, or price/settlement rule for valuing stored energy at the boundary. PV/load physical units and interval meaning also remain unresolved, so SOC is reported as model-state arithmetic, not verified physical battery behavior.
- A no-battery policy cannot be made physically inventory-matched by comparing its constant SOC ledger placeholder to a battery state. Closing the battery-versus-no-battery economic gate requires a declared common accounting boundary and documented initial/terminal inventory valuation or continuation rule, followed by a versioned revaluation or rerun. For battery-controller comparisons, a matched battery terminal-state condition can be tested separately; it is not equivalent to a physical no-battery endpoint.
- The older `sensitivity_analyses.csv` terminal-SOC rows are a separate historical sensitivity and are not used as a v3 correction or valuation here.

## Provenance and reproduction

This is a read-only accounting audit: it reads the frozen v3 output set and writes only to its new versioned directory; no optimizer was run and no inventory valuation was performed. The script uses only the Python standard library:

```bash
python3 src/revision_terminal_inventory_audit.py
```

Pinned v3 manifest SHA-256: `15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3`.

| Frozen v3 artifact | SHA-256 |
|---|---|
| `design.md` | `9a73ee4734d01d44c87b3a9788ad12cbd1379871b8f24cb2618c2d6e307ae29b` |
| `manifest.json` | `15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3` |
| `receding_horizon_bootstrap.csv` | `6e5d30bebcb2081f1a01aa4b55fd02ad9cefa9d1ebf8a6a9f53fce25f281e860` |
| `receding_horizon_hourly.csv` | `08c78e87f69704b7eecdda7df8a28705849728a54c7cc04289e8d2d5b269bca5` |
| `receding_horizon_summary.csv` | `e7d77df8adee7b6569bf4982600e4b4ffaee66c04c05b3fe0ce5890416ef23a9` |
