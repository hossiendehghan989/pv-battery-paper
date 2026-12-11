# Verified new references

The following references were checked against official proceedings/publisher records on 2026-10-26. They should be added to the manuscript only where the corresponding method or scoring claim is made.

1. Romano, Y., Patterson, E., & Candès, E. (2019). **Conformalized Quantile Regression.** *Advances in Neural Information Processing Systems 32 (NeurIPS 2019)*, 3538–3548. Official proceedings record: https://proceedings.neurips.cc/paper/2019/hash/5103c3584b063c431bd1268e9b5e76fb-Abstract.html. Preprint: https://arxiv.org/abs/1905.03222.

   Positioning for this project: the paper is the source for combining quantile regression with conformal calibration to obtain intervals that adapt to heteroscedasticity. The present implementation is a modified, time-ordered split/adaptive procedure; it must not inherit CQR’s general finite-sample guarantee because this project uses temporal dependence, weekly resets, finite-buffer feedback, clipping, and post-processing.

2. Gibbs, I., & Candès, E. (2021). **Adaptive Conformal Inference Under Distribution Shift.** *Advances in Neural Information Processing Systems 34 (NeurIPS 2021).* Official OpenReview record: https://openreview.net/forum?id=6vaActvpcp3. Preprint: https://arxiv.org/abs/2106.00170.

   Positioning for this project: the paper is the source for online adaptation of a conformal calibration parameter under distribution shift. The present feedback update is inspired by this idea but is a project-specific modification around adaptive-CQR intervals. Report empirical coverage verdicts only; do not claim ACI’s theoretical long-run coverage result for this implementation.

3. Gneiting, T., & Raftery, A. E. (2007). **Strictly Proper Scoring Rules, Prediction, and Estimation.** *Journal of the American Statistical Association, 102*(477), 359–378. https://doi.org/10.1198/016214506000001437. Publisher record: https://www.tandfonline.com/doi/abs/10.1198/016214506000001437.

   Positioning for this project: this is the reference for proper probabilistic scoring rules and CRPS. The reported CRPS is computed for the project’s announced inverse-CDF construction from the 0.05–0.95 quantile grid with fixed tails; it is not evidence of calibration, control improvement, or a complete predictive distribution beyond that construction.
