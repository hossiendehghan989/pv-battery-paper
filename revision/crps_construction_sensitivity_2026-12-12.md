# CRPS construction sensitivity — 2026-12-12

## What was compared

The primary score is the declared exact integral for the bounded piecewise-linear inverse CDF in `src/step2b_core.py`: linear interpolation between quantiles 0.05–0.95, with constant tails outside that range. Its numerical integration is checked in `tests/test_step2b_core.py`.

The sensitivity comparator is the equal-weight discrete quantile-score approximation

\[
\mathrm{CRPS}_{Q}=2\,\frac{1}{19}\sum_{\tau\in\{0.05,0.10,\ldots,0.95\}}\rho_{\tau}(y-\hat q_{\tau}),
\]

where \(\rho_\tau(e)=\max(\tau e,(\tau-1)e)\). This is a finite-grid approximation to the integrated quantile-score representation of CRPS (Gneiting and Raftery, 2007, §6.4, Eq. 48); unlike the primary score, it averages only the reported quantile levels and does not add the primary score's constant-tail integrals. The repository stores the 19-quantile mean pinball loss as `pinball_mean`, so the comparator is exactly `2 * pinball_mean` for each committed model/variable/horizon row.

Input was the committed `results/step2b/scores.csv`: 360 rows (3 variables × 24 horizons × 5 families), with 8,592 targets per row. Its SHA-256, `86d6e819241d601de7a43f25dc57af922ed2ae4c74c2dde98b373be02945dfcd`, matches `results/step2b/artifact_manifest.csv`. No forecast was refit, and no existing score, result file, test record, or XML was changed.

## Findings

Lower scores rank better. The winners under the primary and discrete scores are:

| Variable | Primary exact inverse-CDF CRPS | Equal-weight quantile-score approximation |
|---|---|---|
| PV | Boosted quantile, all 24 horizons | Boosted quantile, all 24 horizons |
| Load | Adaptive CQR, all 24 horizons | Adaptive CQR at h=1–22; boosted quantile at h=23–24 |
| Price | Adaptive CQR, all 24 horizons | Adaptive CQR, all 24 horizons |

The complete PV ordering changes at every horizon: the primary score ranks hour-by-season above seven-day mean and persistence, while the discrete approximation ranks seven-day mean and persistence above hour-by-season. The complete price ordering is unchanged. For load, only the top two families switch at h=23–24. The adaptive-minus-boosted load score difference is −0.001659 (primary) versus +0.000122 (approximation) at h=23, and −0.001215 versus +0.000536 at h=24.

Thus the primary winner is stable for PV and price, but the long-horizon load winner and some secondary rankings depend on score construction. The manuscript's load-CRPS advantage is explicitly tied to its predeclared fixed-tail inverse-CDF CRPS. This is a point-estimate ranking sensitivity, not a confidence interval, a new CRPS estimator validation, or evidence that either method is universally preferable. The separate block-bootstrap score/coverage uncertainty gate remains open.

## Reproduction

From the repository root, the ranking comparison can be reproduced from the committed aggregate scores without loading forecasts:

```python
import csv
from collections import defaultdict

groups = defaultdict(list)
for row in csv.DictReader(open("results/step2b/scores.csv", newline="")):
    groups[(row["variable"], int(row["horizon_h"]))].append(row)
for (variable, horizon), rows in sorted(groups.items()):
    exact = min(rows, key=lambda r: float(r["crps"]))["model"]
    discrete = min(rows, key=lambda r: 2 * float(r["pinball_mean"]))["model"]
    print(variable, horizon, exact, discrete)
```

The CRPS–quantile-score relationship is described in Gneiting and Raftery (2007), *Strictly Proper Scoring Rules, Prediction, and Estimation*, §6.4, Eq. 48: https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf.
