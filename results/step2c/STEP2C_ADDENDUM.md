# STEP 2c addendum — forecast diagnostics and reproducible quantiles

**Provenance:** original forecast artifact hashes match all completion manifests. The frozen STEP 2b specification was replayed unchanged using the same source code, pinned requirements, seeds, input panel, and 8,592 targets. No new parameters or model changes were introduced. This file is a post-processing addendum; the original STEP 2b tables remain unchanged.

## PV coverage by realized-output stratum

`PV-positive_daylight_proxy` means target PV > 0; `PV-zero_night_proxy` means target PV == 0. These are outcome-conditioned proxies, not astronomical day/night labels or formal conditional-calibration groups. For each stratum, coverage is the empirical mean of `(actual >= lower) & (actual <= upper)`; exact equality at either boundary counts as covered. Forecasts are physically clipped at zero, so an exact-zero realization is included whenever the interval lower bound is zero (and the upper bound is nonnegative). This inclusive atom can raise pooled coverage without demonstrating calibration on positive-generation targets. The table `pv_positive_zero_coverage.csv` reports counts and the number of zero realizations with a zero lower endpoint.

There are 8,592 target hours per horizon; the retained panel contains 4645 PV-positive and 3947 exact-zero targets. The complete selected-horizon quantile export has 103,104 rows.

| variable | model | horizon_h | nominal | stratum | n | covered_n | coverage | coverage_error_pp | within_3pp | lower_quantile | upper_quantile | actual_zero_and_lower_endpoint_zero_n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pv | adaptive_cqr | 1 | 0.5 | PV-positive_daylight_proxy | 4645 | 1660 | 0.357374 | -14.262648 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 1 | 0.5 | PV-zero_night_proxy | 3947 | 2805 | 0.710666 | 21.066633 | False | 0.25 | 0.75 | 2805 |
| pv | adaptive_cqr | 1 | 0.8 | PV-positive_daylight_proxy | 4645 | 3399 | 0.731755 | -6.824543 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 1 | 0.8 | PV-zero_night_proxy | 3947 | 3526 | 0.893337 | 9.333671 | False | 0.1 | 0.9 | 3526 |
| pv | adaptive_cqr | 1 | 0.9 | PV-positive_daylight_proxy | 4645 | 3969 | 0.854467 | -4.553283 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 1 | 0.9 | PV-zero_night_proxy | 3947 | 3818 | 0.967317 | 6.731695 | False | 0.05 | 0.95 | 3818 |
| pv | adaptive_cqr | 2 | 0.5 | PV-positive_daylight_proxy | 4645 | 1647 | 0.354575 | -14.542519 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 2 | 0.5 | PV-zero_night_proxy | 3947 | 2810 | 0.711933 | 21.193311 | False | 0.25 | 0.75 | 2810 |
| pv | adaptive_cqr | 2 | 0.8 | PV-positive_daylight_proxy | 4645 | 3406 | 0.733262 | -6.673843 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 2 | 0.8 | PV-zero_night_proxy | 3947 | 3517 | 0.891056 | 9.105650 | False | 0.1 | 0.9 | 3517 |
| pv | adaptive_cqr | 2 | 0.9 | PV-positive_daylight_proxy | 4645 | 3971 | 0.854898 | -4.510226 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 2 | 0.9 | PV-zero_night_proxy | 3947 | 3816 | 0.966810 | 6.681024 | False | 0.05 | 0.95 | 3816 |
| pv | adaptive_cqr | 3 | 0.5 | PV-positive_daylight_proxy | 4645 | 1633 | 0.351561 | -14.843918 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 3 | 0.5 | PV-zero_night_proxy | 3947 | 2820 | 0.714467 | 21.446668 | False | 0.25 | 0.75 | 2820 |
| pv | adaptive_cqr | 3 | 0.8 | PV-positive_daylight_proxy | 4645 | 3404 | 0.732831 | -6.716900 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 3 | 0.8 | PV-zero_night_proxy | 3947 | 3520 | 0.891817 | 9.181657 | False | 0.1 | 0.9 | 3520 |
| pv | adaptive_cqr | 3 | 0.9 | PV-positive_daylight_proxy | 4645 | 3971 | 0.854898 | -4.510226 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 3 | 0.9 | PV-zero_night_proxy | 3947 | 3815 | 0.966557 | 6.655688 | False | 0.05 | 0.95 | 3815 |
| pv | adaptive_cqr | 4 | 0.5 | PV-positive_daylight_proxy | 4645 | 1634 | 0.351776 | -14.822390 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 4 | 0.5 | PV-zero_night_proxy | 3947 | 2814 | 0.712947 | 21.294654 | False | 0.25 | 0.75 | 2814 |
| pv | adaptive_cqr | 4 | 0.8 | PV-positive_daylight_proxy | 4645 | 3413 | 0.734769 | -6.523143 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 4 | 0.8 | PV-zero_night_proxy | 3947 | 3510 | 0.889283 | 8.928300 | False | 0.1 | 0.9 | 3510 |
| pv | adaptive_cqr | 4 | 0.9 | PV-positive_daylight_proxy | 4645 | 3976 | 0.855974 | -4.402583 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 4 | 0.9 | PV-zero_night_proxy | 3947 | 3810 | 0.965290 | 6.529009 | False | 0.05 | 0.95 | 3810 |
| pv | adaptive_cqr | 5 | 0.5 | PV-positive_daylight_proxy | 4645 | 1604 | 0.345318 | -15.468245 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 5 | 0.5 | PV-zero_night_proxy | 3947 | 2830 | 0.717000 | 21.700025 | False | 0.25 | 0.75 | 2830 |
| pv | adaptive_cqr | 5 | 0.8 | PV-positive_daylight_proxy | 4645 | 3409 | 0.733907 | -6.609257 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 5 | 0.8 | PV-zero_night_proxy | 3947 | 3513 | 0.890043 | 9.004307 | False | 0.1 | 0.9 | 3513 |
| pv | adaptive_cqr | 5 | 0.9 | PV-positive_daylight_proxy | 4645 | 3978 | 0.856405 | -4.359526 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 5 | 0.9 | PV-zero_night_proxy | 3947 | 3808 | 0.964783 | 6.478338 | False | 0.05 | 0.95 | 3808 |
| pv | adaptive_cqr | 6 | 0.5 | PV-positive_daylight_proxy | 4645 | 1616 | 0.347901 | -15.209903 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 6 | 0.5 | PV-zero_night_proxy | 3947 | 2815 | 0.713200 | 21.319990 | False | 0.25 | 0.75 | 2815 |
| pv | adaptive_cqr | 6 | 0.8 | PV-positive_daylight_proxy | 4645 | 3402 | 0.732400 | -6.759957 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 6 | 0.8 | PV-zero_night_proxy | 3947 | 3520 | 0.891817 | 9.181657 | False | 0.1 | 0.9 | 3520 |
| pv | adaptive_cqr | 6 | 0.9 | PV-positive_daylight_proxy | 4645 | 3975 | 0.855759 | -4.424112 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 6 | 0.9 | PV-zero_night_proxy | 3947 | 3811 | 0.965543 | 6.554345 | False | 0.05 | 0.95 | 3811 |
| pv | adaptive_cqr | 7 | 0.5 | PV-positive_daylight_proxy | 4645 | 1587 | 0.341658 | -15.834230 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 7 | 0.5 | PV-zero_night_proxy | 3947 | 2838 | 0.719027 | 21.902711 | False | 0.25 | 0.75 | 2838 |
| pv | adaptive_cqr | 7 | 0.8 | PV-positive_daylight_proxy | 4645 | 3397 | 0.731324 | -6.867600 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 7 | 0.8 | PV-zero_night_proxy | 3947 | 3524 | 0.892830 | 9.283000 | False | 0.1 | 0.9 | 3524 |
| pv | adaptive_cqr | 7 | 0.9 | PV-positive_daylight_proxy | 4645 | 3973 | 0.855328 | -4.467169 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 7 | 0.9 | PV-zero_night_proxy | 3947 | 3813 | 0.966050 | 6.605016 | False | 0.05 | 0.95 | 3813 |
| pv | adaptive_cqr | 8 | 0.5 | PV-positive_daylight_proxy | 4645 | 1590 | 0.342304 | -15.769645 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 8 | 0.5 | PV-zero_night_proxy | 3947 | 2832 | 0.717507 | 21.750697 | False | 0.25 | 0.75 | 2832 |
| pv | adaptive_cqr | 8 | 0.8 | PV-positive_daylight_proxy | 4645 | 3384 | 0.728525 | -7.147470 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 8 | 0.8 | PV-zero_night_proxy | 3947 | 3537 | 0.896124 | 9.612364 | False | 0.1 | 0.9 | 3537 |
| pv | adaptive_cqr | 8 | 0.9 | PV-positive_daylight_proxy | 4645 | 3972 | 0.855113 | -4.488698 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 8 | 0.9 | PV-zero_night_proxy | 3947 | 3813 | 0.966050 | 6.605016 | False | 0.05 | 0.95 | 3813 |
| pv | adaptive_cqr | 9 | 0.5 | PV-positive_daylight_proxy | 4645 | 1574 | 0.338859 | -16.114101 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 9 | 0.5 | PV-zero_night_proxy | 3947 | 2851 | 0.722321 | 22.232075 | False | 0.25 | 0.75 | 2851 |
| pv | adaptive_cqr | 9 | 0.8 | PV-positive_daylight_proxy | 4645 | 3386 | 0.728956 | -7.104413 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 9 | 0.8 | PV-zero_night_proxy | 3947 | 3535 | 0.895617 | 9.561692 | False | 0.1 | 0.9 | 3535 |
| pv | adaptive_cqr | 9 | 0.9 | PV-positive_daylight_proxy | 4645 | 3974 | 0.855544 | -4.445640 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 9 | 0.9 | PV-zero_night_proxy | 3947 | 3812 | 0.965797 | 6.579681 | False | 0.05 | 0.95 | 3812 |
| pv | adaptive_cqr | 10 | 0.5 | PV-positive_daylight_proxy | 4645 | 1587 | 0.341658 | -15.834230 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 10 | 0.5 | PV-zero_night_proxy | 3947 | 2846 | 0.721054 | 22.105397 | False | 0.25 | 0.75 | 2846 |
| pv | adaptive_cqr | 10 | 0.8 | PV-positive_daylight_proxy | 4645 | 3392 | 0.730248 | -6.975242 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 10 | 0.8 | PV-zero_night_proxy | 3947 | 3530 | 0.894350 | 9.435014 | False | 0.1 | 0.9 | 3530 |
| pv | adaptive_cqr | 10 | 0.9 | PV-positive_daylight_proxy | 4645 | 3973 | 0.855328 | -4.467169 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 10 | 0.9 | PV-zero_night_proxy | 3947 | 3813 | 0.966050 | 6.605016 | False | 0.05 | 0.95 | 3813 |
| pv | adaptive_cqr | 11 | 0.5 | PV-positive_daylight_proxy | 4645 | 1569 | 0.337783 | -16.221744 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 11 | 0.5 | PV-zero_night_proxy | 3947 | 2868 | 0.726628 | 22.662782 | False | 0.25 | 0.75 | 2868 |
| pv | adaptive_cqr | 11 | 0.8 | PV-positive_daylight_proxy | 4645 | 3393 | 0.730463 | -6.953714 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 11 | 0.8 | PV-zero_night_proxy | 3947 | 3530 | 0.894350 | 9.435014 | False | 0.1 | 0.9 | 3530 |
| pv | adaptive_cqr | 11 | 0.9 | PV-positive_daylight_proxy | 4645 | 3971 | 0.854898 | -4.510226 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 11 | 0.9 | PV-zero_night_proxy | 3947 | 3816 | 0.966810 | 6.681024 | False | 0.05 | 0.95 | 3816 |
| pv | adaptive_cqr | 12 | 0.5 | PV-positive_daylight_proxy | 4645 | 1577 | 0.339505 | -16.049516 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 12 | 0.5 | PV-zero_night_proxy | 3947 | 2868 | 0.726628 | 22.662782 | False | 0.25 | 0.75 | 2868 |
| pv | adaptive_cqr | 12 | 0.8 | PV-positive_daylight_proxy | 4645 | 3366 | 0.724650 | -7.534984 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 12 | 0.8 | PV-zero_night_proxy | 3947 | 3557 | 0.901191 | 10.119078 | False | 0.1 | 0.9 | 3557 |
| pv | adaptive_cqr | 12 | 0.9 | PV-positive_daylight_proxy | 4645 | 3977 | 0.856189 | -4.381055 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 12 | 0.9 | PV-zero_night_proxy | 3947 | 3810 | 0.965290 | 6.529009 | False | 0.05 | 0.95 | 3810 |
| pv | adaptive_cqr | 13 | 0.5 | PV-positive_daylight_proxy | 4645 | 1600 | 0.344456 | -15.554360 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 13 | 0.5 | PV-zero_night_proxy | 3947 | 2860 | 0.724601 | 22.460096 | False | 0.25 | 0.75 | 2860 |
| pv | adaptive_cqr | 13 | 0.8 | PV-positive_daylight_proxy | 4645 | 3373 | 0.726157 | -7.384284 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 13 | 0.8 | PV-zero_night_proxy | 3947 | 3551 | 0.899671 | 9.967064 | False | 0.1 | 0.9 | 3551 |
| pv | adaptive_cqr | 13 | 0.9 | PV-positive_daylight_proxy | 4645 | 3973 | 0.855328 | -4.467169 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 13 | 0.9 | PV-zero_night_proxy | 3947 | 3815 | 0.966557 | 6.655688 | False | 0.05 | 0.95 | 3815 |
| pv | adaptive_cqr | 14 | 0.5 | PV-positive_daylight_proxy | 4645 | 1609 | 0.346394 | -15.360603 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 14 | 0.5 | PV-zero_night_proxy | 3947 | 2866 | 0.726121 | 22.612110 | False | 0.25 | 0.75 | 2866 |
| pv | adaptive_cqr | 14 | 0.8 | PV-positive_daylight_proxy | 4645 | 3371 | 0.725727 | -7.427341 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 14 | 0.8 | PV-zero_night_proxy | 3947 | 3553 | 0.900177 | 10.017735 | False | 0.1 | 0.9 | 3553 |
| pv | adaptive_cqr | 14 | 0.9 | PV-positive_daylight_proxy | 4645 | 3976 | 0.855974 | -4.402583 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 14 | 0.9 | PV-zero_night_proxy | 3947 | 3812 | 0.965797 | 6.579681 | False | 0.05 | 0.95 | 3812 |
| pv | adaptive_cqr | 15 | 0.5 | PV-positive_daylight_proxy | 4645 | 1620 | 0.348762 | -15.123789 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 15 | 0.5 | PV-zero_night_proxy | 3947 | 2865 | 0.725868 | 22.586775 | False | 0.25 | 0.75 | 2865 |
| pv | adaptive_cqr | 15 | 0.8 | PV-positive_daylight_proxy | 4645 | 3377 | 0.727018 | -7.298170 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 15 | 0.8 | PV-zero_night_proxy | 3947 | 3548 | 0.898911 | 9.891056 | False | 0.1 | 0.9 | 3548 |
| pv | adaptive_cqr | 15 | 0.9 | PV-positive_daylight_proxy | 4645 | 3968 | 0.854252 | -4.574812 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 15 | 0.9 | PV-zero_night_proxy | 3947 | 3821 | 0.968077 | 6.807702 | False | 0.05 | 0.95 | 3821 |
| pv | adaptive_cqr | 16 | 0.5 | PV-positive_daylight_proxy | 4645 | 1626 | 0.350054 | -14.994618 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 16 | 0.5 | PV-zero_night_proxy | 3947 | 2868 | 0.726628 | 22.662782 | False | 0.25 | 0.75 | 2868 |
| pv | adaptive_cqr | 16 | 0.8 | PV-positive_daylight_proxy | 4645 | 3363 | 0.724004 | -7.599569 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 16 | 0.8 | PV-zero_night_proxy | 3947 | 3563 | 0.902711 | 10.271092 | False | 0.1 | 0.9 | 3563 |
| pv | adaptive_cqr | 16 | 0.9 | PV-positive_daylight_proxy | 4645 | 3963 | 0.853175 | -4.682454 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 16 | 0.9 | PV-zero_night_proxy | 3947 | 3826 | 0.969344 | 6.934381 | False | 0.05 | 0.95 | 3826 |
| pv | adaptive_cqr | 17 | 0.5 | PV-positive_daylight_proxy | 4645 | 1621 | 0.348977 | -15.102260 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 17 | 0.5 | PV-zero_night_proxy | 3947 | 2878 | 0.729161 | 22.916139 | False | 0.25 | 0.75 | 2878 |
| pv | adaptive_cqr | 17 | 0.8 | PV-positive_daylight_proxy | 4645 | 3365 | 0.724435 | -7.556512 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 17 | 0.8 | PV-zero_night_proxy | 3947 | 3561 | 0.902204 | 10.220421 | False | 0.1 | 0.9 | 3561 |
| pv | adaptive_cqr | 17 | 0.9 | PV-positive_daylight_proxy | 4645 | 3972 | 0.855113 | -4.488698 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 17 | 0.9 | PV-zero_night_proxy | 3947 | 3817 | 0.967064 | 6.706359 | False | 0.05 | 0.95 | 3817 |
| pv | adaptive_cqr | 18 | 0.5 | PV-positive_daylight_proxy | 4645 | 1633 | 0.351561 | -14.843918 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 18 | 0.5 | PV-zero_night_proxy | 3947 | 2874 | 0.728148 | 22.814796 | False | 0.25 | 0.75 | 2874 |
| pv | adaptive_cqr | 18 | 0.8 | PV-positive_daylight_proxy | 4645 | 3359 | 0.723143 | -7.685684 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 18 | 0.8 | PV-zero_night_proxy | 3947 | 3568 | 0.903978 | 10.397770 | False | 0.1 | 0.9 | 3568 |
| pv | adaptive_cqr | 18 | 0.9 | PV-positive_daylight_proxy | 4645 | 3964 | 0.853391 | -4.660926 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 18 | 0.9 | PV-zero_night_proxy | 3947 | 3825 | 0.969090 | 6.909045 | False | 0.05 | 0.95 | 3825 |
| pv | adaptive_cqr | 19 | 0.5 | PV-positive_daylight_proxy | 4645 | 1631 | 0.351130 | -14.886975 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 19 | 0.5 | PV-zero_night_proxy | 3947 | 2878 | 0.729161 | 22.916139 | False | 0.25 | 0.75 | 2878 |
| pv | adaptive_cqr | 19 | 0.8 | PV-positive_daylight_proxy | 4645 | 3346 | 0.720344 | -7.965554 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 19 | 0.8 | PV-zero_night_proxy | 3947 | 3580 | 0.907018 | 10.701799 | False | 0.1 | 0.9 | 3580 |
| pv | adaptive_cqr | 19 | 0.9 | PV-positive_daylight_proxy | 4645 | 3959 | 0.852314 | -4.768568 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 19 | 0.9 | PV-zero_night_proxy | 3947 | 3830 | 0.970357 | 7.035723 | False | 0.05 | 0.95 | 3830 |
| pv | adaptive_cqr | 20 | 0.5 | PV-positive_daylight_proxy | 4645 | 1624 | 0.349623 | -15.037675 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 20 | 0.5 | PV-zero_night_proxy | 3947 | 2883 | 0.730428 | 23.042817 | False | 0.25 | 0.75 | 2883 |
| pv | adaptive_cqr | 20 | 0.8 | PV-positive_daylight_proxy | 4645 | 3353 | 0.721851 | -7.814855 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 20 | 0.8 | PV-zero_night_proxy | 3947 | 3573 | 0.905244 | 10.524449 | False | 0.1 | 0.9 | 3573 |
| pv | adaptive_cqr | 20 | 0.9 | PV-positive_daylight_proxy | 4645 | 3972 | 0.855113 | -4.488698 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 20 | 0.9 | PV-zero_night_proxy | 3947 | 3815 | 0.966557 | 6.655688 | False | 0.05 | 0.95 | 3815 |
| pv | adaptive_cqr | 21 | 0.5 | PV-positive_daylight_proxy | 4645 | 1609 | 0.346394 | -15.360603 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 21 | 0.5 | PV-zero_night_proxy | 3947 | 2904 | 0.735749 | 23.574867 | False | 0.25 | 0.75 | 2904 |
| pv | adaptive_cqr | 21 | 0.8 | PV-positive_daylight_proxy | 4645 | 3356 | 0.722497 | -7.750269 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 21 | 0.8 | PV-zero_night_proxy | 3947 | 3570 | 0.904484 | 10.448442 | False | 0.1 | 0.9 | 3570 |
| pv | adaptive_cqr | 21 | 0.9 | PV-positive_daylight_proxy | 4645 | 3965 | 0.853606 | -4.639397 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 21 | 0.9 | PV-zero_night_proxy | 3947 | 3823 | 0.968584 | 6.858373 | False | 0.05 | 0.95 | 3823 |
| pv | adaptive_cqr | 22 | 0.5 | PV-positive_daylight_proxy | 4645 | 1629 | 0.350700 | -14.930032 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 22 | 0.5 | PV-zero_night_proxy | 3947 | 2875 | 0.728401 | 22.840132 | False | 0.25 | 0.75 | 2875 |
| pv | adaptive_cqr | 22 | 0.8 | PV-positive_daylight_proxy | 4645 | 3369 | 0.725296 | -7.470398 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 22 | 0.8 | PV-zero_night_proxy | 3947 | 3557 | 0.901191 | 10.119078 | False | 0.1 | 0.9 | 3557 |
| pv | adaptive_cqr | 22 | 0.9 | PV-positive_daylight_proxy | 4645 | 3956 | 0.851668 | -4.833154 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 22 | 0.9 | PV-zero_night_proxy | 3947 | 3830 | 0.970357 | 7.035723 | False | 0.05 | 0.95 | 3830 |
| pv | adaptive_cqr | 23 | 0.5 | PV-positive_daylight_proxy | 4645 | 1619 | 0.348547 | -15.145318 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 23 | 0.5 | PV-zero_night_proxy | 3947 | 2888 | 0.731695 | 23.169496 | False | 0.25 | 0.75 | 2888 |
| pv | adaptive_cqr | 23 | 0.8 | PV-positive_daylight_proxy | 4645 | 3358 | 0.722928 | -7.707212 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 23 | 0.8 | PV-zero_night_proxy | 3947 | 3567 | 0.903724 | 10.372435 | False | 0.1 | 0.9 | 3567 |
| pv | adaptive_cqr | 23 | 0.9 | PV-positive_daylight_proxy | 4645 | 3965 | 0.853606 | -4.639397 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 23 | 0.9 | PV-zero_night_proxy | 3947 | 3823 | 0.968584 | 6.858373 | False | 0.05 | 0.95 | 3823 |
| pv | adaptive_cqr | 24 | 0.5 | PV-positive_daylight_proxy | 4645 | 1584 | 0.341012 | -15.898816 | False | 0.25 | 0.75 | 0 |
| pv | adaptive_cqr | 24 | 0.5 | PV-zero_night_proxy | 3947 | 2917 | 0.739042 | 23.904231 | False | 0.25 | 0.75 | 2917 |
| pv | adaptive_cqr | 24 | 0.8 | PV-positive_daylight_proxy | 4645 | 3360 | 0.723358 | -7.664155 | False | 0.1 | 0.9 | 0 |
| pv | adaptive_cqr | 24 | 0.8 | PV-zero_night_proxy | 3947 | 3565 | 0.903218 | 10.321763 | False | 0.1 | 0.9 | 3565 |
| pv | adaptive_cqr | 24 | 0.9 | PV-positive_daylight_proxy | 4645 | 3959 | 0.852314 | -4.768568 | False | 0.05 | 0.95 | 0 |
| pv | adaptive_cqr | 24 | 0.9 | PV-zero_night_proxy | 3947 | 3828 | 0.969851 | 6.985052 | False | 0.05 | 0.95 | 3828 |

## Primary verdict wording

`primary_calibration_verdicts_step2c.csv` preserves the pooled inclusive-coverage boolean. A PV horizon is labelled **“passes the inclusive-coverage criterion; not conditionally calibrated”** if its pooled criterion passes but not all PV-positive coverages are within ±3 percentage points. The PV-positive diagnostic is descriptive and does not establish conditional calibration even when within tolerance.

## PIT KS distance

`primary_pit_ks_selected_horizons.csv` reports the existing randomized-generalized-PIT KS distance in all 72 variable/horizon combinations. It is descriptive only; no IID p-value is reported because the rolling-origin panel is temporally dependent.

| variable | horizon_h | n | pit_ks_distance |
| --- | --- | --- | --- |
| load | 1 | 8592 | 0.091662 |
| load | 2 | 8592 | 0.091676 |
| load | 3 | 8592 | 0.093024 |
| load | 4 | 8592 | 0.093330 |
| load | 5 | 8592 | 0.094143 |
| load | 6 | 8592 | 0.095398 |
| load | 7 | 8592 | 0.096075 |
| load | 8 | 8592 | 0.094139 |
| load | 9 | 8592 | 0.094569 |
| load | 10 | 8592 | 0.096264 |
| load | 11 | 8592 | 0.097411 |
| load | 12 | 8592 | 0.097363 |
| load | 13 | 8592 | 0.096961 |
| load | 14 | 8592 | 0.094569 |
| load | 15 | 8592 | 0.095529 |
| load | 16 | 8592 | 0.094528 |
| load | 17 | 8592 | 0.093532 |
| load | 18 | 8592 | 0.093315 |
| load | 19 | 8592 | 0.093263 |
| load | 20 | 8592 | 0.093665 |
| load | 21 | 8592 | 0.095471 |
| load | 22 | 8592 | 0.095796 |
| load | 23 | 8592 | 0.096430 |
| load | 24 | 8592 | 0.097506 |
| price | 1 | 8592 | 0.058543 |
| price | 2 | 8592 | 0.059008 |
| price | 3 | 8592 | 0.059474 |
| price | 4 | 8592 | 0.058892 |
| price | 5 | 8592 | 0.058077 |
| price | 6 | 8592 | 0.057495 |
| price | 7 | 8592 | 0.056913 |
| price | 8 | 8592 | 0.057845 |
| price | 9 | 8592 | 0.057263 |
| price | 10 | 8592 | 0.057612 |
| price | 11 | 8592 | 0.058659 |
| price | 12 | 8592 | 0.057379 |
| price | 13 | 8592 | 0.057961 |
| price | 14 | 8592 | 0.057495 |
| price | 15 | 8592 | 0.057146 |
| price | 16 | 8592 | 0.057146 |
| price | 17 | 8592 | 0.057612 |
| price | 18 | 8592 | 0.057379 |
| price | 19 | 8592 | 0.058194 |
| price | 20 | 8592 | 0.059241 |
| price | 21 | 8592 | 0.058543 |
| price | 22 | 8592 | 0.059008 |
| price | 23 | 8592 | 0.059008 |
| price | 24 | 8592 | 0.059707 |
| pv | 1 | 8592 | 0.189160 |
| pv | 2 | 8592 | 0.185747 |
| pv | 3 | 8592 | 0.188627 |
| pv | 4 | 8592 | 0.187326 |
| pv | 5 | 8592 | 0.194409 |
| pv | 6 | 8592 | 0.195091 |
| pv | 7 | 8592 | 0.193282 |
| pv | 8 | 8592 | 0.190688 |
| pv | 9 | 8592 | 0.191485 |
| pv | 10 | 8592 | 0.194654 |
| pv | 11 | 8592 | 0.191669 |
| pv | 12 | 8592 | 0.190185 |
| pv | 13 | 8592 | 0.188573 |
| pv | 14 | 8592 | 0.186768 |
| pv | 15 | 8592 | 0.189164 |
| pv | 16 | 8592 | 0.186078 |
| pv | 17 | 8592 | 0.192762 |
| pv | 18 | 8592 | 0.188419 |
| pv | 19 | 8592 | 0.188044 |
| pv | 20 | 8592 | 0.185826 |
| pv | 21 | 8592 | 0.187657 |
| pv | 22 | 8592 | 0.187133 |
| pv | 23 | 8592 | 0.187766 |
| pv | 24 | 8592 | 0.191751 |

## Forecast export

`primary_quantile_forecasts_h01_h06_h12_h24.csv.gz` contains all 19 adaptive-CQR quantiles q=.05:.05:.95, target timestamp, origin timestamp/index, actual value, units, model version, and horizon for PV, load, and price. It covers 8,592 targets per variable/horizon and is sufficient to recompute inclusive coverage independently. The NPZ files and fitted models are not included in the ZIP.

## Deterministic reproduction audit

`reproduction_hashes.json` records original expected, completion-manifest and regenerated NPZ SHA-256 values. **Hash status: original_hash_match.** `reproduction_vs_step2b_metrics.csv` reports absolute differences in coverage, CRPS and pinball for each exported variable/horizon/level. If hashes differ, this reproduction is explicitly separate and no original STEP 2b number is replaced.
