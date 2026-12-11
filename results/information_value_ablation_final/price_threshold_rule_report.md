# Calibrated price-threshold heuristic (diagnostic only)

Charge when observed price is at or below the first-60-day 10th percentile (0.018000 EUR/kWh); discharge when price is at or above the 80th percentile (0.146108 EUR/kWh), subject to SOC and no-export limits. The thresholds were frozen before the remaining 305-day evaluation. It was not worse than no battery over that holdout and is excluded from headline comparisons.

The first 60 days are calibration only and are not used in this heuristic holdout comparison. Its terminal SOC and 0.01 EUR/kWh throughput proxy are reported; this is not a validated tariff/aging model.
