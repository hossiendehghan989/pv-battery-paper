# Auditing the Raw-to-Model Chain in PV–Battery Studies: A Protocol-Aware Probabilistic Forecast Benchmark, Adaptive Conformal Intervals, and a Pre-specified External-Eligibility Gate

**Authors and affiliations:** [To be completed and approved by the authors]

## Abstract

Implicit units, information sets, price contracts, and evaluation protocols confound PV–battery comparisons. We audit a 2023 Portuguese building dataset and benchmark probabilistic forecasts, not a new optimizer. The hourly series has 8,760 records and 8,592 post-warm-up targets. Maximum PV and load are 5.429 and 11.866 under an unconfirmed W-to-kW conversion. OMIE Portugal day-ahead prices match all 8,760 delivery periods but remain a market proxy, not a retail tariff. Seven families—three target-hour references, two origin-updated references, and two quantile models—are scored at h=1–24. Under the declared fixed-tail inverse-CDF CRPS, adaptive conformal quantile regression improves load and price CRPS and raises 90% coverage from 0.805–0.822 to 0.887–0.900, with 13–36% wider intervals, but worsens PV CRPS. At h=1, adaptive CQR beats origin persistence only for PV; simultaneous 7/14-day intervals exclude zero. All 36 pooled checks meet ±3 percentage points; positive-PV coverage (0.852–0.856) remains below exact-zero coverage (0.965–0.970), so pooled coverage is not conditional calibration. An audit of 18 scheduling trajectories finds energy-balance residuals below 1.8×10−15 kWh. At λ=0.01, the probabilistic receding-horizon policy beats its median by €6.84 but costs €8.31 more than persistence. Policy ordering varies across modeled throughput penalties; λ is not a measured battery cost. Cross-baseline totals are not terminal-inventory-neutral. The external screen finds zero eligible site-years among seven registered candidates; Estonia’s coverage and timestamp/aggregation gates remain not_attempted, so no external benchmark is reported. We provide a reproducible single-site audit protocol, not external validation, general controller superiority, or a unit-specific aging estimate.

**Keywords:** photovoltaic forecasting; battery scheduling; conformal prediction; adaptive calibration; reproducibility; data provenance; external validation

## Highlights

- Protocol-aware PV–battery benchmark separating forecast and decision quality
- All 36 pooled coverage checks pass within ±3 percentage points
- Pooled coverage hides a PV zero-atom split: 0.852–0.856 vs 0.965–0.970 at 90%
- 18 delivered scheduling cells pass physical audits to 1.776×10−15 kWh
- Pre-specified external screen: zero eligible site-years among seven candidates

## 1. Introduction

Behind-the-meter PV–battery systems must coordinate uncertain generation, demand, and prices with a stateful device whose actions affect future feasibility. Forecast-aware scheduling studies commonly combine predictive models with linear, stochastic, robust, or model-predictive optimization [1–12]. Yet numerical comparisons are difficult when two studies use different definitions of an hour, different access to future prices, different terminal SOC rules, or different interpretations of a price column. A lower forecast loss does not automatically imply lower realized operating cost, and a lower modeled energy-cost proxy is not automatically a lower electricity bill.

A second challenge is that energy data often have provenance defects that are invisible in an optimizer. Unit labels may conflict with physical scale; a timezone-naive sequence may not identify an OMIE delivery period; and a wholesale day-ahead price may be mistaken for a retail tariff. Open-modeling and intercomparison work has repeatedly emphasized the importance of explicit data, assumptions, code, splits, and evaluation contracts [13–17]. We apply that principle to a compact PV–battery benchmark.

Forecast-aware PV–battery scheduling itself is well established. Stochastic and robust model-predictive control with scenario or uncertainty-set representations has been demonstrated for residential and microgrid systems [1–12], probabilistic PV forecasts have been evaluated economically for market bidding [18], and decision-focused learning now trains PV forecasters directly on downstream battery scheduling cost, improving cost while worsening forecast error [19]. Probabilistic energy forecasting and short-term solar forecasting have long treated calibration and sharpness as joint requirements [20,21]. Conformal prediction has likewise entered energy forecasting: conformalized quantile regression combined with temporal convolutional networks for wind power intervals [22], and conformal variants applied to day-ahead PV point forecasts improve interval reliability over linear quantile regression [23] and support stochastic bidding decisions under imbalance risk [24]. Our adaptive conformal quantile implementation therefore claims no methodological novelty; it adapts conformalized quantile regression [25] with an adaptive feedback update in the spirit of adaptive conformal inference [26], under temporal dependence, weekly resets, and post-processing that void the source methods' finite-sample and long-run guarantees, and we report empirical coverage only.

Standardization precedents exist on both sides of the forecast–decision interface, but they standardize different objects. GEFCom2014 fixed probabilistic scoring across load, price, wind, and solar tracks [27]; CityLearn provides an open control environment for replicable demand-response comparison [28]; Open Power System Data provides versioned system-level series [29]; and community benchmarking and transparency work in energy-system modelling [13–17] sets the reporting standard these efforts share. None of these audits the raw-to-model chain of a single building dataset—whether PV and load units are physically coherent, whether a price column maps to a stated market period, what information was available at each forecast origin, whether pooled interval coverage survives conditioning on the exact-zero PV atom, and whether delivered battery trajectories satisfy their own balance and SOC equations—under one frozen protocol with pre-specified criteria for admitting external site-years. That audit is the contribution here. It is deliberately narrower than a controller benchmark: one Portuguese building-year, seven forecast families on common causal targets, a physical audit of delivered scheduling trajectories, and an external-eligibility gate that returns zero eligible site-years among seven registered candidates; Estonia’s data-dependent gates remain unattempted.

The study addresses four research questions (RQs):

1. **Provenance RQ:** Which input, unit, timestamp, price, and information-set contracts are reproducible, and which remain unresolved?
2. **Forecast RQ:** How do seven forecast families compare under common chronological targets using coverage, width, pinball loss, the project’s announced inverse-CDF CRPS, and PIT diagnostics?
3. **Decision RQ:** Under one execution contract, does the probabilistic forecast layer improve realized modeled cost over its own median and over persistence scheduling?
4. **Transfer RQ:** Do external candidates pass the access, license, paired-signal, unit/time, aggregation, and same-market-price gates required before external controller or pooled inference?

The paper does not answer whether a stochastic or robust controller is universally superior. It does not present a validated, unit-specific battery-aging model or a verified retail-bill study. Historical 18-cell scheduling artifacts are included only as a clearly bounded physical and execution audit that demonstrates what the delivered trajectories satisfy; they are not used to claim general information value or controller superiority. A separate forecast-driven receding-horizon experiment (Section 5.4) provides bounded forecast-to-control evidence under the same proxy contract.

## 2. Data, provenance, and audit contract

### 2.1 Source and working series

The source is version 1.1 of *Dataset for Daily Energy Management: Renewable Generation, Consumption and Storage*, archived in Zenodo under DOI 10.5281/zenodo.15394961 and CC BY 4.0 [30,31]. The associated data paper attributes PV and demand observations to building N of the GECAD research centre at ISEP in Porto, Portugal, and describes three battery units with 2.4 kWh capacity [30]. The delivered cleaned input contains four columns—date, PV, load, and price—and 8,760 ordered hourly rows from 2023-01-01 00:00 to 2023-12-31 23:00. It has 8,759 one-hour differences, no duplicate timestamps, and no invalid timestamps.

The review archive does not redistribute the two source workbooks or the raw daily OMIE files (362 manifest-listed files, plus three delivery dates that exist on OMIE only as higher file versions). Their URLs, hashes, and sizes are listed in the project manifest, and the OMIE files were re-downloaded and hash-verified for the ledger audit in Section 2.3. Consequently, the cleaned CSV is executable input for the reported diagnostics, while a complete raw-to-cleaned reconstruction requires re-downloading the manifest-listed sources. This distinction matters: reproducible execution from a frozen derived input is not identical to proving every upstream transformation.

### 2.2 Unit contract and unresolved semantics

The official source metadata are internally inconsistent. The high-level Zenodo description calls the annual hourly PV and consumption data kWh, whereas the sheet description and the associated paper label the corresponding columns kW [30,31]. The raw maxima are 5,429 for PV and 11,866 for load. An independent source describes a 7.5 kW PV peak [32], making raw/1,000 physically plausible and literal raw-kW interpretation implausible. We therefore use the working interpretation

\[
\bar p_t=\mathrm{rawPV}_t/1000,\qquad
\bar l_t=\mathrm{rawLoad}_t/1000, \tag{1}
\]

where \(\bar p_t\) and \(\bar l_t\) are treated as hourly-average power in kW. With \(\Delta t=1\) h, interval energies are \(\bar p_t\Delta t\) and \(\bar l_t\Delta t\) in kWh. If the source authors confirm that the raw observations are interval energy rather than average power, the model must instead use kWh-per-interval observations and revise any power-constrained interpretation. Numerical equality at a one-hour interval does not resolve this dimensional ambiguity.

The cleaned working series has PV minimum/maximum/mean 0/5.429/0.714990 and load minimum/maximum/mean 0/11.866/2.514263 in the project’s working scale. These are descriptive values, not independent confirmation of source units.

A unit-contract evidence package (`revision/unit_contract_evidence.md`, quantities recomputed by `src/revision_unit_plausibility.py`) bounds the ambiguity without closing it. The literal-kW reading is excluded arithmetically: a 5,429 kW PV maximum would be 723.9 times the documented 7.5 kW building peak [32], with an implied capacity factor of 95.3. Under raw/1,000, annual PV and load energies are 6,263.31 and 22,024.94 kWh, the PV maximum is 72.4% of nameplate, mean load is 0.279 kW per office across the nine documented offices, and one 2.4 kWh battery unit equals 0.955 h of the full-year mean load (calculated over all 8,760 rows). The implied PV specific yield, 835 kWh/kWp, sits below typical Porto PVGIS yields, so the scale check is supportive at order-of-magnitude level rather than a tight confirmation; orientation, shading, downtime, metering boundary, or a 2023 capacity below the documented peak could each contribute. Average-power and interval-energy readings remain numerically identical at a one-hour interval and are distinguished nowhere in the public source material. The gate therefore stays open pending author confirmation; a precise confirmation request covering unit, scale, recorded quantity, aggregation, interval convention, and timestamp clock is drafted in `paper/unit_confirmation_email_draft.md` and has not been sent.

### 2.3 Price contract and timestamp audit

The source provides EUR/MWh and EUR/kWh price fields. We use the dimensionally correct conversion

\[
\pi_t[€/\mathrm{kWh}]=\pi_t[€/\mathrm{MWh}]/1000, \tag{2}
\]

and multiply price by interval energy when computing the model’s energy-price proxy. The price is a Portuguese OMIE day-ahead market proxy, not a building retail tariff. No network charges, taxes, fixed charges, demand charges, export remuneration, or settlement rule is represented.

This mapping was resolved by re-downloading the raw OMIE files. All 362 manifest-listed daily files match their recorded SHA-256 hashes and sizes, and the three delivery dates missing from the manifest exist on OMIE only as higher file versions (2023-01-21.3, 2023-02-23.2, 2023-05-28.2). Parsing all 365 delivery days gives 8,760 Portugal delivery periods—363 days of 24 periods, 23 periods on 2023-03-26, and 25 on 2023-10-29—and the cleaned price column equals that period sequence row for row: 8,760/8,760 exact matches. Row $i$ of the cleaned series is the $i$-th OMIE Portugal delivery period of 2023, and its naive timestamp is the period start on a fixed UTC+1 clock, with no daylight-saving adjustment. The label clock is therefore neither Europe/Lisbon local time nor the CET/CEST market clock; during CEST (2023-03-26 to 2023-10-28) it lags the market clock by one hour, so the 217 summer 23:00 labels carry period 1 of the next delivery date. All 70 zero-price rows are genuine OMIE zero-price periods. An earlier audit that assumed period = label hour + 1 on the same calendar date reported a spurious 62/8 zero-price split; that assumption is wrong during CEST and is superseded by the machine-readable ledger (`data/external/omie_2023_price_ledger.csv`, built by `src/build_omie_ledger.py`), which records delivery date, period, period start in UTC, Europe/Lisbon, and market time, both price columns, and the source file hash for every row. Price values are unchanged by this resolution, so price-sensitive analyses need no numeric rerun; the period-shift sensitivity in Section 5.3 now bounds a hypothetical one-period misalignment rather than an open semantic question.

Two timestamp questions remain open. First, the ledger proves the label clock for the price column only: whether PV and load share the fixed-UTC+1 clock, or were recorded in Europe/Lisbon local time and merged onto these labels—which would misalign them against price by one hour during WEST—cannot be determined from the price column and needs source-author confirmation, like the unit question. Second, day-ahead prices for a delivery date are published the previous day (market session 12:00 CET [33]), and the ledger makes that boundary explicit. The A2 cutoff is 13:00 on the dataset's fixed UTC+1 timestamp labels, not 13:00 Europe/Lisbon local time; session-specific 2023 release times and any schedule changes remain unverified, so A2 is a conditional information set rather than a validated historical release contract.

### 2.4 External-site eligibility

The external gate requires access and license, paired PV and gross load, at least 8,000 valid hourly observations, explicit unit and timestamp/aggregation semantics, and an official same-market day-ahead price. The committed candidate registry contains seven records; the gate matrix and STEP 3b report show zero eligible site-years. This is the status of the registered screened set, not a census of open datasets. A `not_attempted` gate is not a pass.

For Estonia 2023, the committed audit verifies source-level access, CC BY 4.0, paired PV and meter-side measurements described in kW, and an official Elering API path for Estonia day-ahead prices. It also states that the 2.6 GB archive was not downloaded. The valid-hour and timestamp/aggregation gates therefore remain `not_attempted`; the repository does not establish a valid-hour count, an audited timestamp/DST contract, a complete 2023 price series, or an Estonia benchmark. No Estonia benchmark results are reported here. Evidence: `data/external_sites/candidate_registry.csv`, `results/step3b/external_site_year_gate_matrix.csv`, and `results/step3b/evidence/estonia_residential_2023_candidate_audit.md`.

The other six registered candidates retain their committed pass, fail, and `not_attempted` statuses in the registry and per-candidate audits. No unregistered source category is counted as screened or eligible. With zero eligible site-years, external benchmarking and pooled inference remain blocked until candidates pass every gate.

## 3. Forecast benchmark

### 3.1 Targets, horizons, and information discipline

The first 168 hours form a warm-up period. The common evaluation panel has 8,592 target hours for each variable at every horizon \(h=1,\ldots,24\), with causal alignment \(\mathrm{origin}=\mathrm{target}-h\). The frozen forecast arrays contain 19 quantiles, \(q\in\{0.05,0.10,\ldots,0.95\}\), for PV, load, and price; the earlier selected-horizon export reports \(h\in\{1,6,12,24\}\).

The seven families are (i) **target-hour persistence**, the previous-day same-hour observation $y_{t-24}$; (ii) a seven-day same-hour mean; (iii) empirical hour-by-season distributions from at most the previous 90 days (same-hour fallback below seven seasonal observations); (iv) **origin persistence**, the latest available observation $y_o=y_{t-h}$; (v) an **origin-updated 90-day empirical reference**, using all hourly observations in $[\max(0,o-2159),o]$ inclusive; (vi) boosted quantile regression; and (vii) adaptive CQR on the boosted quantiles. The first three references are target-anchored: their latest input is $t-24$ for every horizon, so their scores are invariant across horizons on the common target panel. Origin persistence and the empirical reference instead update through the forecast origin; origin persistence equals target-hour persistence at $h=24$. The rolling empirical reference is unconditional on hour or season, and its startup window expands from 145 to 2,160 observations. Persistence, seven-day mean, and origin persistence are Dirac point forecasts, so their CRPS equals MAE and their interval width is zero; their inclusive coverage is an exact-hit diagnostic, not a calibration claim.

Boosted quantile regression fits 19 LightGBM quantile models per variable ($q=0.05,\ldots,0.95$), pooling horizons in training with horizon as a known feature. The 29 features are origin lags (1, 24, 48, 72, 120 h), 24 h window mean/SD/min/max, 72 and 120 h window mean/SD, target daily lags (24–168 h), seven-day same-hour mean, and calendar terms (hour, weekday, day-of-year harmonics, season, horizon); every observed source is at or before the origin. Hyperparameters were fixed before evaluation (48 trees, 15 leaves, learning rate 0.08, minimum 24 leaf samples, 31 bins, $\ell_2$ penalty 1; seed 20261026, single-threaded deterministic fits). Retraining is weekly (every 168 h); training targets end 168 h before the retraining origin and the intervening week forms a split-calibration set whose historical origins are also causal, giving 145–168 calibration samples per horizon. The first two retraining times per variable are cold starts (first fit at origin 480); until then the boosted output falls back to the empirical family and no evaluation target is dropped. The complete run records 156 retraining events, 150 successful fits and six cold starts.

The adaptive layer adjusts each boosted central pair by a CQR conformity radius from a buffer of at most 672 observed scores per horizon, reset at each successful retraining to split-calibration scores of the new model version; late scores from an older version never enter the new buffer. After each observed target, the effective miscoverage updates as $\alpha\leftarrow\mathrm{clip}(\alpha+0.01(\alpha_{\mathrm{nominal}}-\mathrm{miss}),0.001,0.999)$, in the spirit of ACI [26]. Rank and alpha clipping, crossed-pair repair to the raw median, outward nesting, median-error correction, and nonnegative PV/load post-processing are all applied before scoring. We do not call any method theoretically calibrated, and we do not claim a complete predictive law beyond the declared quantile grid and fixed tails. Price is forecast from its own history only, although day-ahead prices are in practice published before delivery; the price benchmark therefore measures series predictability under a history-only information set, not the information set a scheduler would normally hold (compare the A2 branch in Section 5.2).

### 3.2 Metrics and verdict rule

For nominal central level \(\gamma\), the inclusive coverage is

\[
\widehat C_\gamma=\frac{1}{n}\sum_{i=1}^n
\mathbf 1\{y_i\ge L_{i,\gamma}\;\land\; y_i\le U_{i,\gamma}\}. \tag{3}
\]

Interval width is \(U-L\), pinball loss is averaged over the 19 quantiles, and MAE is computed from q50. CRPS is computed using the project’s inverse-CDF construction: linear interpolation between q=.05–.95 and constant tails below .05 and above .95 [34]. It is not a three-quantile approximation. Randomized generalized PIT is retained as a diagnostic for atoms, especially exact-zero PV.

The project’s empirical verdict rule is that pooled coverage at 50/80/90% must fall within ±3 percentage points of its nominal level. This is a criterion-based marginal diagnostic over the common panel, not a confidence interval, hypothesis test, conditional-calibration guarantee, or future-period guarantee. Because the adaptive sequence and target series are temporally dependent, IID p-values and ordinary independent-bootstrap interpretations are inappropriate. Existing STEP 2b paired 7- and 14-day moving-block intervals cover model-minus-point-baseline differences (self-comparisons omitted) for all 24 horizons and 28 metrics; they do not estimate coverage deviation from nominal or directly compare adaptive CQR with boosted quantile regression. We regenerated STEP 2b per-target arrays using explicit round-trip float parsing after finding that the current pandas default changed 1,731 price values by at most 1×10−16; the recorded model-input hash, runner signature, and all three frozen forecast hashes then matched exactly. We report pointwise 95% percentile and separate-family 95% max-|t| simultaneous intervals for coverage deviation across 216 variable–horizon–nominal endpoints and paired CRPS(adaptive CQR) − CRPS(boosted quantile) across 72 variable–horizon endpoints, using 5,000 non-circular moving-block resamples of 358 complete target days at both 7- and 14-day block lengths. The same resampled days are used across endpoints. These intervals are conditional on the hash-verified frozen forecasts and realized adaptive path; they exclude training, model-selection, and forecast-generation uncertainty and do not support inference to another site or year. Horizons share targets, coverage levels are nested, and variables are correlated; max-|t| intervals adjust within each declared endpoint family but do not remove dependence, seasonal nonstationarity, or block-length uncertainty. Full methods and results are in `results/revision/full_horizon_uncertainty_assessment.md`.

## 4. Battery execution contract and physical audit

The delivered scheduling trajectories use a 24-step linear program at each hourly origin, in the tradition of mixed-integer scheduling formulations for renewable micro-grids [35]. Let \(c_{t,k}\), \(d_{t,k}\), \(g_{t,k}\), \(q_{t,k}\), and \(s_{t,k}\) denote planned charge power, discharge power, grid import, PV curtailment, and SOC at horizon step \(k\), and let \(\hat p_{t,k}\), \(\hat l_{t,k}\), and \(\hat\pi_{t,k}\) be the information-set-dependent forecasts or revealed values. With \(\Delta t=1\) h, the working objective is

\[
\min \sum_{k=0}^{H-1}\left(\hat\pi_{t,k}g_{t,k}\Delta t
+\lambda(c_{t,k}+d_{t,k})\Delta t\right),
\qquad \lambda=0.01\;€/\mathrm{kWh}, \tag{4}
\]

subject to

\[
g_{t,k}+\hat p_{t,k}-q_{t,k}+d_{t,k}
=\hat l_{t,k}+c_{t,k}\quad\forall k, \tag{5}
\]
\[
s_{t,k+1}=s_{t,k}+\eta_c c_{t,k}\Delta t
-\frac{d_{t,k}\Delta t}{\eta_d}, \tag{6}
\]
\[
0\le q_{t,k}\le\hat p_{t,k},\quad
c_{t,k}\ge0,\ d_{t,k}\ge0,\ g_{t,k}\ge0, \tag{7}
\]
\[
c_{t,k}+d_{t,k}\le P_{\max},\qquad
S_{\min}\le s_{t,k}\le S_{\max},
\qquad s_{t,H}\ge S_{\min}. \tag{8}
\]

The working parameters are nominal capacity 2.4 kWh, \(P_{\max}=2.4\) kW, \(\eta_c=\eta_d=0.95\), \(S_{\min}=0.24\) kWh, and \(S_{\max}=2.16\) kWh, with initial SOC 1.2 kWh. Only the 2.4 kWh unit capacity is sourced, and the source describes three such units without stating whether all three serve building N; the power limit (1C), efficiencies, and 10–90% SOC window are modeling assumptions, not nameplate values. The reference results are conditional on a single-unit, 1C parameterization. Section 5.3 reports a bounded capacity, power, efficiency, and SOC-window stress grid; it tests model sensitivity but does not identify the installed configuration.

The aggregate cap alone does not impose complementarity. Appendix C proves that every optimum of the continuous deterministic LP and of the implemented 20-scenario LP is complementary under explicit assumptions: \(\lambda>0\), \(0<\eta_c,\eta_d\le1\) with \(\theta=\eta_c\eta_d<1\), nonnegative planned PV and load, free curtailment \(0\le q\le\hat p\), a lower-bound-only terminal SOC condition, and the strict price bound \(\hat\pi_{s,k}>-\lambda(1+\theta)/(1-\theta)\) in every scenario and step. The proof covers shared initial SOC and first-stage charge/discharge with scenario-specific recourse, and includes the saturated-curtailment/zero-import corner when a future SOC upper bound binds. It is an all-optima result for the stated continuous LP, not merely an explanation of delivered paths.

At the configured \(\lambda=0.01\) €/kWh $>0$ and \(\eta_c=\eta_d=0.95\), the strict cutoff is approximately −0.195128 €/kWh. The cleaned 8,760-row price series has a minimum of 0 and 70 exact-zero hours. Raw forecast price anchors reach −0.123718895 €/kWh, but remain above the cutoff; the production trajectory functions clip forecast and scenario prices to zero before optimization. A replay of all 8,569 origins found minimum LP input price 0, no negative or non-finite price inputs, and nonnegative PV/load inputs across all four policy families, including all 20 scenarios (reproducible audit: `src/revision_complementarity_input_audit.py`; results: `results/revision/complementarity_input_domain_audit.md` and `.json`). Thus, a −1 €/kWh counterexample is outside the theorem's domain and does not refute it. The delivered-path result \(\max\min(c,d)=0\) remains an empirical audit distinct from the LP proof. The theorem does not cover prices at or below the strict cutoff, \(\lambda=0\), terminal-SOC equality, must-absorb PV, or additional cross-scenario couplings; such variants require separate analysis or an explicit complementarity/binary-mode formulation. Neither the proof nor the empirical audit validates the assumed battery parameters or establishes global optimality of the closed-loop controller.

The coefficient \(\lambda=0.01\) €/kWh is retained as an explicit throughput-penalty proxy for comparability with the delivered trajectories; it is not a measured or validated degradation cost for the Porto units. For context only, combining LFP cycle-life inputs at 80% depth of discharge to 80% rated energy (2,400 laboratory cycles and 4,550 assigned developer cycles in PNNL-33283 [36]) with pack-only cost inputs of $115/kWh (2024 global-average pack price [37]) and $252/kWh (NREL residential battery-pack assumption [38]) gives illustrative \(\lambda\) values of about 0.015–0.064 €/kWh under the 0.90 mean-capacity and 0.95 efficiency assumptions (see `results/revision/aging_lambda_derivation.md`). These public inputs differ in vintage and are not matched to the installed unit. PNNL-33634’s $534/kWh is labeled “Storage Block & BOS,” not pack-only, and its 6,050-cycle manufacturer average does not state a common end-of-life threshold [39]; neither is used to set this pack-only interval. The sweep grid extends beyond these illustrative combinations as a model stress test, not a source-derived or unit-specific cost range. The Porto units’ chemistry, manufacturer, number in service, replacement cost, and temperature exposure remain unknown; calendar fade is not modeled [40–42]. Section 5.3 reports modeled sensitivity only.

Only the first planned action is executed. The realized state is then carried to the next origin. For realized PV and load, discharge is clipped to \(\max(0,l_t+c_t-p_t)\), preventing export under the execution contract. The realized balance is therefore

\[
g_t+p_t-q_t+d_t=l_t+c_t, \tag{9}
\]

and the realized SOC transition is

\[
s_{t+1}=s_t+0.95c_t-d_t/0.95. \tag{10}
\]

The lower-bound-only terminal rule is not an initial-SOC equality. The no-battery path stores 1.2 kWh as a ledger placeholder and has zero battery actions; it is not a physical storage endpoint. Battery-policy comparisons share the modeled terminal lower bound, but comparisons with no-battery are not terminal-inventory-neutral: its placeholder is neither dispatched nor assigned an end-inventory value. A3 and C3 are finite-horizon clairvoyant comparators with terminal source padding near the dataset boundary, not global lower bounds or deployable policies.

The read-only audit covers 20 matched paths—18 LP cells, a stateful rule, and no-battery—over 8,592 hours. Every path matches the common PV/load/P0 inputs, and every LP cell reports optimal at every audited hour. Maximum absolute energy-balance residual is 1.776×10−15 kWh; maximum SOC-transition residual is 2.220×10−16 kWh; maximum SOC violation is below 4.441×10−16 kWh; maximum curtailment excess and discharge-above-realized-deficit are zero. These are numerical execution checks, not proof of economic validity.

## 5. Results

### 5.1 Pooled forecast diagnostics

Table 1 reports the independently recalculated adaptive-CQR metrics for the selected horizons. Each row contains 8,592 targets. Prices are in EUR/kWh; PV and load use the working kW scale.

**Table 1. Pooled adaptive-conformal metrics from the frozen selected-horizon export (n = 8,592 targets per row; PV and load in working kW scale, price in EUR/kWh; Cov50/80/90 are inclusive empirical coverage at nominal 50/80/90%).**

| Variable | h | CRPS | MAE(q50) | Pinball | Cov50 | Cov80 | Cov90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| PV | 1 | 0.156744 | 0.208816 | 0.081727 | 0.519669 | 0.805982 | 0.906308 |
| PV | 6 | 0.158766 | 0.210466 | 0.082772 | 0.515712 | 0.805633 | 0.906192 |
| PV | 12 | 0.158655 | 0.210554 | 0.082737 | 0.517342 | 0.805750 | 0.906308 |
| PV | 24 | 0.159547 | 0.212880 | 0.083214 | 0.523859 | 0.805982 | 0.906308 |
| Load | 1 | 0.374077 | 0.491398 | 0.195489 | 0.501397 | 0.801210 | 0.899791 |
| Load | 6 | 0.384274 | 0.499685 | 0.200696 | 0.501513 | 0.801327 | 0.897114 |
| Load | 12 | 0.387421 | 0.500126 | 0.202350 | 0.501513 | 0.801210 | 0.893273 |
| Load | 24 | 0.396527 | 0.511226 | 0.207123 | 0.502793 | 0.798650 | 0.886755 |
| Price | 1 | 0.013916 | 0.018848 | 0.007295 | 0.499185 | 0.798999 | 0.899209 |
| Price | 6 | 0.015047 | 0.020445 | 0.007887 | 0.498836 | 0.797719 | 0.896532 |
| Price | 12 | 0.015391 | 0.020767 | 0.008063 | 0.497905 | 0.795275 | 0.893389 |
| Price | 24 | 0.015900 | 0.021403 | 0.008331 | 0.497905 | 0.790037 | 0.887686 |

All 36 selected-horizon pooled checks pass the ±3 percentage-point project rule. The maximum absolute pooled deviation is 2.385940 percentage points, for PV at h=24 and nominal 50% coverage. Recalculation agrees with the stored STEP 2b export to at most 1.142147×10−11 in CRPS, 7.969247×10−11 in q50 MAE, and 7.260498×10−12 in mean pinball loss. These differences are rounding-level differences, not a refit or data change.

Table 1 covers the adaptive family only. Table 2 and Fig. 1 compare the seven families at $h=1$ and $h=24$; full-horizon scores and the paired origin-baseline intervals are in `results/revision/forecast_family_comparison_origin_updated.csv`, `results/revision/origin_updated_baseline_crps_bootstrap.csv`, and `results/revision/origin_updated_baseline_audit.md`. Under the declared fixed-tail inverse-CDF CRPS, adaptive CQR improves load and price scores over boosted quantile regression by 0.3–2.8% and 2.3–5.7%, respectively, while raising 90% coverage from 0.805–0.822 to 0.887–0.900 at the cost of 13–36% wider intervals. For PV, boosted quantile regression has the lowest CRPS at every horizon; adaptive CQR is 0.4–0.9% worse on CRPS and pinball while improving central coverage. The point-estimate skill against target-hour persistence is 22.0–26.4% for load and 17.1–27.5% for price, but 9.9–11.4% for PV; PV median MAE is also worse than persistence. The origin-updated comparisons show why both information sets matter. At $h=1$, adaptive-CQR minus origin-persistence CRPS is $-0.121075$ for PV, $+0.162257$ for load, and $+0.005700$ for price. In the 432-endpoint max-$|t|$ family, simultaneous 95% intervals exclude zero at both block lengths: for 7-day blocks, [−0.159773, −0.082377], [0.047187, 0.277328], and [0.002631, 0.008769]; for 14-day blocks, [−0.170368, −0.071782], [0.025810, 0.298705], and [0.002058, 0.009342], respectively. Thus at this shortest horizon adaptive CQR beats origin persistence on PV but not on load or price. At $h=24$, origin persistence is exactly target-hour persistence, so the h=24 persistence comparison is unchanged. The all-hour rolling empirical reference is intentionally unconditioned on hour or season and is a weak score comparator in this sample; its empirical coverage and width are descriptive, not evidence of calibration. The distributional score gain over boosted quantile regression remains a CRPS result, not a general point-accuracy gain. Regime-conditional coverage is available only for adaptive CQR and is not a comparative conditional-calibration claim.

Across all 24 horizons, the equal-weight discrete quantile-score approximation, calculated as twice the mean pinball loss across the 19 supplied quantile levels (0.05–0.95), retains boosted quantile as the top PV family and adaptive CQR as the top price family, but changes the load winner from adaptive CQR to boosted quantile at h=23–24. For PV the top family is unchanged, while hour-by-season moves below the original persistence and seven-day-mean references. The approximation uses only the 19 supplied quantiles and omits the explicit constant-tail integrals in the primary CRPS, so the long-horizon load advantage and secondary PV rankings are construction-sensitive. These alternate-construction rankings are point estimates; no uncertainty interval is reported for the ranking changes themselves (`revision/crps_construction_sensitivity_2026-12-12.md`).

**Table 2. Seven-family forecast comparison at horizons h = 1 and h = 24 h (n = 8,592 common targets each; CRPS under the declared inverse-CDF construction; skill is CRPS improvement over target-hour persistence at h = 24, where origin persistence is identical; family labels use “pers.” for persistence; Cov90 and Width90 are 90% inclusive coverage and mean interval width at h = 24; Dirac families have zero width).**

| Variable | Family | CRPS h=1 | CRPS h=24 | Skill (%) | Cov90 h=24 | Width90 h=24 |
|---|---|---:|---:|---:|---:|---:|
| PV | Boosted quantile | 0.156157 | 0.158923 | 10.21 | 0.908752 | 1.109351 |
| PV | Adaptive conformal | 0.156744 | 0.159547 | 9.86 | 0.906308 | 1.178164 |
| PV | Hour-by-season empirical | 0.169991 | 0.169991 | 3.96 | 0.848580 | 0.785976 |
| PV | Seven-day mean (Dirac) | 0.171230 | 0.171230 | 3.26 | 0.444134 | 0 |
| PV | Target-hour pers. (Dirac) | 0.176997 | 0.176997 | 0 | 0.460661 | 0 |
| PV | Origin pers. (Dirac) | 0.277818 | 0.176997 | 0 | 0.460661 | 0 |
| PV | Origin 90-day empirical | 0.531691 | 0.532396 | −200.79 | 0.939129 | 3.264385 |
| Load | Adaptive conformal | 0.374077 | 0.396527 | 22.00 | 0.886755 | 2.681416 |
| Load | Boosted quantile | 0.385014 | 0.397742 | 21.76 | 0.807495 | 1.968484 |
| Load | Hour-by-season empirical | 0.435436 | 0.435436 | 14.34 | 0.820647 | 2.185538 |
| Load | Seven-day mean (Dirac) | 0.568159 | 0.568159 | −11.77 | 0.000466 | 0 |
| Load | Target-hour pers. (Dirac) | 0.508339 | 0.508339 | 0 | 0.022812 | 0 |
| Load | Origin pers. (Dirac) | 0.211820 | 0.508339 | 0 | 0.022812 | 0 |
| Load | Origin 90-day empirical | 0.561534 | 0.568548 | −11.84 | 0.891178 | 3.781018 |
| Price | Adaptive conformal | 0.013916 | 0.015900 | 17.14 | 0.887686 | 0.097303 |
| Price | Boosted quantile | 0.014751 | 0.016281 | 15.15 | 0.804586 | 0.075196 |
| Price | Hour-by-season empirical | 0.019319 | 0.019319 | −0.68 | 0.812966 | 0.091426 |
| Price | Seven-day mean (Dirac) | 0.022357 | 0.022357 | −16.51 | 0 | 0 |
| Price | Target-hour pers. (Dirac) | 0.019189 | 0.019189 | 0 | 0.007332 | 0 |
| Price | Origin pers. (Dirac) | 0.008216 | 0.019189 | 0 | 0.007332 | 0 |
| Price | Origin 90-day empirical | 0.022151 | 0.022491 | −17.21 | 0.895950 | 0.126885 |

The three target-hour references are horizon-invariant on the common target panel. Origin persistence varies with horizon and becomes exactly target-hour persistence at h = 24; the rolling empirical reference also updates as the origin moves.

Across 24 horizons, all 216 coverage point estimates meet ±3 pp; every max-|t| interval includes zero at both block lengths, which is not evidence of equivalence or future calibration. For paired CRPS (adaptive CQR − boosted quantile), 18/72 7-day simultaneous intervals exclude zero (six favor adaptive, 12 boosted); all 72 14-day intervals include zero, so the direction is block-length-sensitive. The analysis is conditional on the frozen 2023 path; full endpoint tables and methods are in `results/revision/full_horizon_uncertainty_assessment.md`.

![Seven forecast families: h=24 CRPS skill and empirical coverage, with weak PV reference marked off-scale](../figures/revision/fig1_family_comparison.png)

**Fig. 1. Seven-family forecast comparison at h = 24 h on 8,592 common targets per variable. Bars show CRPS skill against target-hour persistence (% improvement; at h = 24 this is identical to origin persistence), using the declared 19-quantile inverse-CDF construction. Coverage labels are placed above positive and below negative distributional bars and give inclusive empirical coverage of the nominal 90% range. The target-hour persistence, origin persistence, and seven-day mean are Dirac point forecasts with zero width; the two persistence bars coincide and are shown once. The origin 90-day empirical reference is unconditional on hour or season. Its PV bar is clipped at −30% for legibility; the true skill is −200.79% (90% coverage 0.939). Adaptive CQR improves load and price CRPS over boosted quantile regression but does not improve PV CRPS.**

Pooled coverage should not be read as conditional calibration. At 90%, positive-PV coverage is 0.852314–0.856189 over 4,645 positive targets per horizon, whereas exact-zero coverage is 0.965290–0.969851 over 3,947 zero targets. The exact-zero atom therefore makes pooled coverage look closer to nominal than the positive-PV subset alone. At 90%, the positive subset is 4.38–4.77 percentage points below nominal while the exact-zero subset is 6.53–6.99 points above it.

**Table 3. Adaptive-conformal PV coverage split by outcome atom (4,645 positive-PV and 3,947 exact-zero targets per horizon; entries are inclusive empirical coverage at h = 1, 6, 12, 24 h).**

| Nominal level | Positive PV coverage (h=1,6,12,24) | Exact-zero PV coverage (h=1,6,12,24) |
|---|---|---|
| 50% | 0.357374, 0.347901, 0.339505, 0.341012 | 0.710666, 0.713200, 0.726628, 0.739042 |
| 80% | 0.731755, 0.732400, 0.724650, 0.723358 | 0.893337, 0.891817, 0.901191, 0.903218 |
| 90% | 0.854467, 0.855759, 0.856189, 0.852314 | 0.967317, 0.965543, 0.965290, 0.969851 |

The high-outcome strata reinforce the same caution. Thresholds are defined once from the first 168 warm-up hours, without future leakage: PV 0.830600 kW (n=2,276), load 5.222600 kW (n=483), and price 0.148968 EUR/kWh (n=371) per horizon. At the four horizons, 90% coverage ranges from 0.818541–0.823374 for high PV, 0.517598–0.559006 for high load, and 0.681941–0.698113 for high price. These outcome-conditioned labels are descriptive post-outcome strata, not available signals and not formal conditional-calibration tests. The high-load and high-price strata are small (483 and 371 targets, clustered in time), so their coverage values carry wide, unquantified sampling uncertainty; the qualitative message is the size of the shortfall, not its second decimal.

![Conditional 90% coverage by outcome regime](../figures/revision/fig2_conditional_coverage.png)

**Fig. 2. Inclusive empirical coverage of nominal 90% adaptive-conformal intervals, shown as the range over horizons h = 1, 6, 12, and 24 h. Pooled PV coverage (n = 8,592 targets per horizon) sits inside the ±3 percentage-point project rule only because positive-PV under-coverage (0.852–0.856, n = 4,645) and exact-zero over-coverage (0.965–0.970, n = 3,947) cancel. High-outcome strata use thresholds fixed from the first 168 warm-up hours (PV > 0.831 kW, n = 2,276; load > 5.223 kW, n = 483; price > 0.149 EUR/kWh, n = 371) and are descriptive post-outcome diagnostics, not deployable conditioning variables or formal conditional-calibration tests.**

The stored randomized-PIT KS distances for h=1,6,12,24 are 0.189160, 0.195091, 0.190185, 0.191751 for PV; 0.091662, 0.095398, 0.097363, 0.097506 for load; and 0.058543, 0.057495, 0.057379, 0.059707 for price. PIT is diagnostic here because atoms, adaptive feedback, and serial dependence invalidate a simple IID p-value interpretation. The KS distances are largest for PV (about 0.19), consistent with the zero-atom mixture, and smallest for price (about 0.06); they corroborate the coverage split rather than adding an independent calibration verdict.

### 5.2 Delivered 18-cell physical and information-value audit

The delivered 18-cell trajectories vary information axes A (price), B (current PV/load), and C (future PV/load). Two comparators accompany them: no-battery accounting and a price-blind stateful rule that charges from PV surplus and discharges against realized deficit under the same SOC bounds; the rule uses realized current PV/load by construction and is not information-matched to the LP cells. A1 uses history-only price; A2 uses the stated 13:00 availability assumption; A3 uses realized future price. B0 withholds current PV/load and B1 reveals the current realized values. C1 uses a trailing 168-hour hourly mean, C2 uses previous-day values with the coded fallback, and C3 reveals future PV/load. A3/C3 are clairvoyant comparators inside the finite protocol.

**Table 4. Selected delivered scheduling-trajectory totals from the read-only physical audit (8,592 h; modeled total is the market-price proxy objective including the λ = 0.01 EUR/kWh throughput term, not a retail bill).**

| Method | End SOC (kWh) | Charge (kWh) | Discharge (kWh) | Grid import (kWh) | Curtailment (kWh) | Modeled total (€) |
|---|---:|---:|---:|---:|---:|---:|
| no_battery | 1.200 | 0.000 | 0.000 | 16,338.018 | 1,012.146 | 1,478.441 |
| stateful_rule | 0.240 | 307.105 | 278.074 | 16,059.944 | 705.041 | 1,461.055 |
| A1B1C1 | 0.240 | 921.909 | 832.934 | 16,152.943 | 738.097 | 1,439.806 |
| A2B1C1 | 0.240 | 971.717 | 877.887 | 16,173.295 | 753.593 | 1,432.411 |
| A3B1C3 | 0.240 | 972.790 | 878.855 | 16,126.215 | 706.408 | 1,429.315 |

These totals are outputs of the stated simplified objective \(\sum_t \pi_tg_t+0.01\sum_t(c_t+d_t)\), not retail-bill savings. The no-battery row's 1.2 kWh end-SOC value is an unchanged ledger placeholder, not physical stored energy; battery rows end at 0.24 kWh, and the objective assigns no terminal-inventory value. Battery-versus-no-battery totals are therefore not terminal-inventory-neutral; Section 5.3 gives a non-optimized bound for valuing the 0.96 kWh difference. The nominal 2.4 kWh capacity equals 0.956640 mean-load hours, 0.765312 usable-window mean-load hours, and 3.985998% of the mean daily delivered load. The 2.4 kW power limit is 20.225855% of peak hourly load. The denominators are from the delivered 8,592-hour evaluation panel after the 168-hour warm-up: panel mean load for the load-hour ratios, panel mean daily delivered load for the daily-load ratio, and panel peak hourly load for the power ratio. These are scale ratios, not a sizing result.

![Modeled proxy totals for the 18 delivered information cells](../figures/revision/fig3_information_cells.png)

**Fig. 3. Modeled total proxy cost of the 18 delivered information cells over 8,592 h (market-price proxy plus λ = 0.01 EUR/kWh throughput term; not a retail bill). Colour encodes the price-information axis (A1 history-only, A2 stated 13:00 availability, A3 realized future price) and marker shape the future PV/load axis (C1 trailing mean, C2 previous-day, C3 realized future); B0/B1 withhold/reveal current PV and load. Cells differ in information access by construction, so vertical ordering is not an information-value ranking; A3/C3 are finite-horizon clairvoyant comparators, not bounds on deployable policies.**

The physical audit found $\max\min(c,d)=0$ exactly in every delivered path, as the complementarity argument in Section 4 requires under the stated price condition. Grid import can coexist with charge or discharge in a single nodal balance; the audit reports this as accounting overlap, not a claim about the physical origin of electrons. A3 and C3 use terminal source padding in 23 final origins (276 planned slots each), while A2 uses padding in 11 final origins (198 planned slots). This further limits any use of “oracle” as a global bound.

For the descriptive joint high-price/high-load/low-PV slice (11 hours), no-battery imports 57.870 kWh at modeled cost €8.933; A1B1C1 imports 50.574 kWh at €7.828; A2B1C1 imports 52.398 kWh at €8.061; and A3B1C3 imports 52.398 kWh at €8.061. These are selected realized outcomes, not a significance test or a bill-saving claim.

### 5.3 Sensitivity of the audit quantities

Four sensitivity analyses (`results/revision/sensitivity_analyses.csv`) bound how much of the preceding picture survives the unresolved contracts. Unit scaling, price-period shift, and terminal-SOC analyses reprice or rescale delivered artifacts without refitting or re-optimizing; the throughput-proxy analysis uses delivered re-optimized trajectories at each $\lambda$.

*Unit scaling.* Coverage (including the zero-atom split), randomized PIT, method rankings, and relative scores are invariant to a common positive rescaling of PV and load, provided forecasts scale equivariantly; MAE, pinball, CRPS, and width scale by the same factor. Scheduling quantities are not invariant when the battery stays fixed at 2.4 kWh/2.4 kW, which is the actual ambiguity: at raw scale (divisor 1 instead of 1,000) the modeled LP total rises from €1,448.87 to €1,478,407.99 while absolute modeled savings stay of order €10, so relative savings collapse from 2.00% to 0.002%. Feasibility never breaks—grid import and curtailment are unbounded—but economic meaning does. The kW-average versus kWh-interval ambiguity is numerically inert at $\Delta t=1$ h for every hourly energy, cost, and SOC quantity; what it leaves unidentified is intra-hour peaks, demand charges, and whether the 2.4 kW cap binds instantaneously or only as a 2.4 kWh-per-interval energy cap.

*Price-period shift.* Repricing the fixed delivered trajectories under next-period ($\pi_{t+1}$) and previous-period ($\pi_{t-1}$) mappings—accounting sensitivity, not re-optimization—moves modeled energy cost by −0.85% to +1.66% depending on cell and direction. Cell ranking is unchanged under both shifts, but gaps are not: the A1B1C1–A2B1C1 total-cost gap falls from €7.39 under P0 to €2.49 (next-period) and €1.34 (previous-period), and the €8–23 repricing exposure exceeds the €3.10 A2–A3 contrast. A one-period misalignment exposure of this size would exceed several headline information contrasts, which is why no information-value ranking is claimed; the ledger audit in Section 2.3 has since verified that the delivered alignment itself is exact, so this sensitivity bounds a hypothetical misalignment, not an unresolved price mapping. It is an accounting bound only: if PV/load were later shown to follow a different label clock, forecasts, targets, and dispatch would all change, and repricing fixed trajectories would not capture that effect.

*Throughput coefficient.* Across $\lambda\in\{0,0.005,0.01,0.02,0.05\}$ €/kWh in the delivered 18-cell sensitivity trajectories, throughput falls 78–83% per cell and modeled total cost rises €57–63; the clairvoyant and price-aware cells keep first and second place at every $\lambda$, and the only ranking flip is A1B1C1 overtaking A2B0C1 for third at $\lambda=0.05$. That insensitivity does not extend to the receding-horizon contrasts of Section 5.4. Re-running that experiment unchanged at $\lambda\in\{0.01,0.02,0.03,0.05,0.08,0.11,0.14\}$ €/kWh (`src/revision_aging_lambda_sweep.py`; `results/revision/aging_lambda_sweep.csv`, `aging_lambda_bootstrap.csv`) spans the $\lambda=0.01$ proxy, illustrative pack-only combinations of about 0.015–0.064 €/kWh, and larger stress-test values. The scenario-versus-q50 advantage shrinks from €6.84 (CI €4.35–9.28) at the proxy to €3.23 (CI €1.53–4.93) at $\lambda=0.02$; the scenario-versus-persistence gap is +€4.59 (CI €2.09–7.19). At $\lambda=0.03$, both headline contrast intervals span zero (scenario−q50 −€0.12, CI −€1.67 to €1.38; scenario−persistence +€2.05, CI −€0.39 to €4.36). At $\lambda=0.05$, scenario beats persistence by €5.63 (CI €3.79–7.71), while persistence is €5.52 worse than no battery and the scenario policy nearly stops cycling (6 kWh throughput over the 8,569-h panel against 1,056 kWh at the proxy). At $\lambda\ge0.08$ €/kWh—above the illustrative pack-only combinations—every policy lies within €1.62 of the no-battery modeled total. These are outcomes of the specified model sensitivity grid, not evidence of measured or unit-specific aging costs; interpretation also inherits the no-battery endpoint caveat below.

*Terminal SOC.* Every battery trajectory in the 18-cell panel and the stateful rule ends at $S_{\min}=0.24$ kWh, 0.96 kWh below the common initial SOC. The no-battery path retains a 1.2 kWh ledger placeholder, not a physical battery endpoint; the objective assigns no value to terminal inventory, so battery-versus-no-battery comparisons are not terminal-inventory-neutral. For a battery path, the recorded non-optimized cost of restoring the 0.96 kWh to initial SOC ranges from €0 to €0.2112 over the tested price references (maximum at the highest observed price); a common terminal value cancels within battery-only comparisons. This accounting bound does not re-optimize dispatch. Response to an equality terminal rule inside each 24-step solve remains untested.

*Battery-parameter stress grid.* A ten-case grid evaluates the 18-cell information-set design on its 8,592-hour panel and the five-policy receding-horizon experiment on its 8,569-hour panel; the nine non-reference settings are re-optimized, and the latter experiment uses the separately versioned deterministic v2 first-action tie-break. Both reference baselines pass trajectory-replay checks. The data, forecasts, information sets, $\lambda=0.01$ €/kWh, scenario seed, execution rule, 50% initial SOC, and lower-bound-only terminal rule are fixed. Capacity is varied to 1.2 or 7.2 kWh at 2.4 kW; power to 1.2 or 4.8 kW at 2.4 kWh; symmetric one-way efficiency to 0.90 or 0.98; and the SOC window to 5–95% or 20–80%, with a separate coupled 7.2 kWh / 7.2 kW stress case. The lowest-cost 18-cell point estimate remains the future-information comparator A3B1C3 in all cases; it is not deployable. A2B1C1 minus A1B1C1 remains negative across the grid (−€19.83 to −€3.86 over the 358-day panel), with unadjusted 7- and 14-day pointwise intervals excluding zero; the A2 comparison retains the unverified 13:00 availability assumption. In the receding-horizon panel, adaptive-scenario minus adaptive-q50 modeled cost is negative in all ten cases (−€11.02 to −€2.39); the 7.2 kWh / 2.4 kW case is the one whose 7-day interval spans zero (−€7.42 to +€2.68), while the other nine pointwise intervals exclude zero. The 18-cell intervals use 5,000 paired non-circular 7/14-day blocks over 358 complete days; receding-horizon intervals use 2,000 paired circular 7-day blocks over 8,569 hours. Neither family is adjusted for multiplicity across contrasts or parameter cases. These are conditional modeled outcomes for one site-year, not a hardware validation, retail-bill result, or inference to other years or sites. Reproducible code and outputs: `src/revision_battery_parameter_sensitivity.py` and `results/revision/battery_parameter_sensitivity_v2_{summary.csv,18cell_bootstrap.csv,receding_bootstrap.csv,manifest.json}`.

### 5.4 Forecast-driven receding-horizon experiment

The 18-cell audit cannot show whether the benchmarked forecasts improve realized operation, because its cells differ in information access by construction. We therefore ran a separate receding-horizon experiment (`src/revision_receding_horizon.py`; design and full outputs in `results/revision/receding_horizon_design.md`) in which every policy plans with the Section 4 LP at each hourly origin, executes only the first action, and carries the realized SOC forward under the same no-export clipping. The execution panel is 8,569 hours (t = 168–8736); the final 23 panel hours are dropped because a 24-step plan issued at origin t−1 needs the h = 24 anchor target t+23. The frozen export contains horizons 1/6/12/24 only, so intermediate plan steps are completed by linear interpolation of each quantile level across steps — a declared construction that smooths intra-day structure and may handicap the adaptive variants. Five policies share the panel and contract: no battery; deterministic persistence (previous-day same-hour PV, load, and price); deterministic adaptive q50; a two-stage stochastic variant with 20 stratified quantile-trajectory scenarios (comonotonic within each variable, independent pairing across variables, common executed first action, scenario recourse thereafter; seed 20261212); and a finite-horizon clairvoyant comparator using realized future values, which is not a bound on deployable policies. The comparison is not information-symmetric in trajectory shape: persistence plans on an exact previous-day trajectory, whereas both adaptive variants plan on interpolated anchors, and no boosted-q50, seven-day-mean, or hour-by-season policy is included. The persistence contrast therefore mixes forecast quality with trajectory-completion handicap.

**Table 5. Realized modeled proxy totals in the forecast-driven receding-horizon experiment (8,569 h panel, 24-step plans, first action executed; totals are market-price proxies under λ = 0.01 EUR/kWh, not bill savings).**

| Policy | Modeled total (€) | Throughput (kWh) | Grid import (kWh) | Curtailment (kWh) |
|---|---:|---:|---:|---:|
| no_battery | 1,477.07 | 0.0 | 16,297.78 | 1,012.15 |
| persistence_det | 1,446.19 | 1,842.4 | 16,181.64 | 802.54 |
| adaptive_q50_det | 1,461.34 | 1,231.1 | 16,222.07 | 874.30 |
| adaptive_scenario | 1,454.50 | 1,055.7 | 16,131.17 | 792.40 |
| clairvoyant_det | 1,428.09 | 1,847.8 | 16,085.78 | 706.41 |

Paired circular 7-day block-bootstrap intervals (2,000 replicates) separate the contrasts cleanly. With about 51 weekly blocks and seasonal dependence beyond one week, these intervals are within-panel uncertainty statements, not sampling distributions for another year or site. They condition on the frozen forecast export and resulting policy trajectories: the bootstrap resamples paired hourly cost differences without refitting the forecasting models, so it does not propagate model-refitting uncertainty. No multiplicity adjustment is applied across contrasts. The scenario policy beats its own q50 deterministic counterpart by €6.84 (95% CI €4.35–9.28) at 14% lower throughput, so the probabilistic layer carries genuine decision value relative to the median trajectory. Neither adaptive variant beats persistence scheduling at $\lambda=0.01$: q50 is €15.15 worse (CI €12.00–18.46) and the scenario policy €8.31 worse (CI €5.32–11.44). The previous-day trajectory preserves the shape of price, PV, and load and cycles the battery about 1.7 times more than the scenario policy (1,842 vs 1,056 kWh throughput); on this panel that shape preservation is worth more than the adaptive layer's coverage repair. The clairvoyant comparator sits €26.41 below the scenario policy and €18.10 below persistence, which indicates the scale of the remaining information gap inside this finite-horizon protocol; as a receding finite-horizon policy it is not a lower bound. Feasibility is exact under the contract: maximum absolute energy-balance residual 1.8×10−15 kWh, max min(c,d) = 0, and SOC stays inside [0.24, 2.16] kWh. Every battery policy ends at 0.24 kWh, while no_battery has zero battery actions and retains a 1.2 kWh ledger placeholder; battery-policy contrasts share an endpoint, but comparisons with no_battery are not terminal-inventory-neutral and the objective assigns no terminal value (Section 5.3). These totals are market-price proxies at the declared throughput coefficient $\lambda=0.01$ €/kWh, below the illustrative pack-only combinations in Section 4; they are not bill savings, and their ordering is conditional on the modeled penalty (Section 5.3), interpolation completion, scenario dependence assumptions, and this single site-year.

![Receding-horizon policy totals and paired contrasts](../figures/revision/fig4_receding_horizon.png)

**Fig. 4. Forecast-driven receding-horizon experiment on the 8,569 h panel (24-step plans, first action executed, realized SOC feedback). (a) Realized modeled proxy totals under λ = 0.01 EUR/kWh (market-price proxy, not bill savings); axis truncated at €1,420 to show between-policy differences, with exact totals labelled. (b) Paired policy differences with 95% intervals from a 7-day block bootstrap (2,000 replicates): the scenario policy beats adaptive q50 by €6.84 but trails persistence by €8.31. Intermediate plan steps are interpolated from frozen h = 1/6/12/24 quantile anchors and scenarios are comonotonic within variables and independent across them.**

## 6. External gate and reproducibility

The committed external-site gate matrix reports zero eligible site-years among the seven registered candidates. No external benchmark, cross-site model, site-level bootstrap, or pooled inference is reported; these remain blocked until at least three site-years pass all gates.

For Estonia 2023, the committed audit verifies source-level access, CC BY 4.0 reuse rights, paired PV and meter-side measurements described in kW, and an official Elering API path for Estonia day-ahead prices. The 2.6 GB archive was not downloaded, so the valid-hour and timestamp/aggregation gates remain `not_attempted`; no valid-hour count, audited timestamp/DST contract, complete annual price series, or Estonia benchmark is established by the repository. The gate evidence is recorded in `results/step3b/external_site_year_gate_matrix.csv` and `results/step3b/evidence/estonia_residential_2023_candidate_audit.md`.

An earlier clean-checkout report records 477 tests passed under the pinned project environment, with no failures, errors, or skips and 60 pandas deprecation warnings. However, the checked-in JUnit records and audit note report 474 tests, and a later workspace run outside the lockfile produced 476 passes and one `np.allclose` failure on an object-dtype Series. The pinned replay has not been completed in the current workspace, so 477 is a historical report rather than an independently verified result here; the count discrepancy and failure cause remain unresolved. The canonical cleaned-input SHA-256 is `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`. The review-only diagnostics are deterministic and write under `results/revision/`; no historical numerical artifact was overwritten.

The main reproducibility commands are:

```bash
make review-audit PYTHON=python3
python3 src/revision_forecast_diagnostics.py
python3 src/revision_physical_audit.py
python3 src/revision_receding_horizon.py
python3 src/revision_aging_lambda_sweep.py
python3 src/revision_unit_plausibility.py
python3 src/revision_journal_figures.py
python3 src/build_omie_ledger.py
```

The first command runs tests, compilation, and JUnit validation without invoking forecast fitting, optimization, external fetch, or packaging. The diagnostics and physical audit are no-fit, read-only recalculations of the frozen forecast export and delivered trajectories; the receding-horizon script re-runs the Section 5.4 experiment from the frozen export; the ledger builder re-downloads the OMIE source files and therefore needs network access. Test counts above refer to the suite as run for this revision and should be re-verified at submission.

## 7. Discussion

The principal finding is procedural: forecast coverage, physical feasibility, and decision value are different objects. The pooled adaptive-CQR checks pass the project’s empirical rule, but the PV-positive/exact-zero split demonstrates that marginal coverage can conceal a material mixture problem. Under-coverage in high-load and high-price outcomes shows why a pooled verdict cannot stand for stress-condition reliability. Because the high-outcome labels use realized targets, they are useful diagnostics but not deployable conditioning variables.

The source and price audits are equally important. Raw/1,000 is a defensible working scale supported by physical plausibility, yet the source does not resolve kW versus kWh semantics. The price side is now in better shape: re-downloading and hash-verifying the raw OMIE files showed the price column is the exact OMIE Portugal period sequence on fixed UTC+1 labels (Section 2.3), so no corrected price series or rerun is needed. What remains is the PV/load label clock, which the price ledger cannot prove, and the fact that OMIE is a market-price proxy, not a retail tariff.

The delivered 18-cell audit shows how information axes can be made explicit: all paths share input rows, physical parameters, a lower-bound terminal rule, and a no-export execution safeguard. It does not show that one information cell is operationally superior. A history-only policy, a current-price assumption, and a future-information comparator do not share the same information set. The modeled euro totals also omit tariff components and use a throughput coefficient below the illustrative pack-only combinations; those combinations are not matched to the installed unit. A lower total under this contract cannot be translated into a verified bill reduction.

CQR and ACI provide useful conceptual foundations [25,26], while CRPS is a proper scoring rule for a declared predictive distribution [34]. The present results should be read as empirical scores for the declared 19-quantile inverse-CDF construction with fixed tails. They do not establish a full distribution, conditional calibration, or long-run coverage. In particular, the receding-horizon experiment of Section 5.4 consumes quantile-trajectory scenarios that are comonotonic within variables and independent across them; richer dependent-scenario generation remains future work, and its result — probabilistic value over the median, but not over persistence — should not be read as general controller superiority.

For practitioners, the audit reduces to five checks that should precede any PV–battery comparison: confirm the unit and interval semantics of every series with the data provider, not from plausibility; map price columns to named market delivery periods, including DST days, before aligning them with meter data; state what was knowable at each forecast origin, including day-ahead publication times; report interval coverage conditioned on the PV zero atom and on high-load/high-price regimes, not only pooled; and publish the execution contract (initial and terminal SOC, export rule, power and efficiency assumptions) alongside any euro total, labeled as bill or proxy. Each check is cheap relative to controller development, and each failure mode above was present in, or narrowly excluded from, this single building-year.

The external gate changes the appropriate narrative: the committed screen has zero eligible site-years among seven registered candidates, and this is a status for that screened set rather than a census of open datasets. Estonia has source-level access, license, paired-signal, and price-path evidence, but its coverage and timestamp/aggregation gates remain `not_attempted`; therefore it contributes no external benchmark result. The next scientific step is to complete data-level audits for candidates with compatible gross load, PV, unit, timestamp, aggregation, and same-market price contracts, and to obtain at least three eligible site-years before fitting external controllers or pooling inference.

## 8. Limitations and required author actions

First, source confirmation is needed for PV/load units, scale, and whether each value is average power or interval energy. Second, the PV/load label clock remains unproven: the OMIE ledger verifies the price column exactly (Section 2.3), but whether PV and load share its fixed UTC+1 labels or were recorded in Europe/Lisbon local time needs source-author confirmation, as does the assumed 13:00 price-availability rule. Third, the site retail tariff and settlement rules are required before any bill-saving statement. Fourth, external benchmarking remains blocked: zero of the seven registered candidates is eligible. Estonia's valid-hour and timestamp/aggregation gates are `not_attempted` because its 2.6 GB archive was not downloaded; at least three site-years must pass every gate before pooled inference. Fifth, the throughput coefficient is a modeled proxy, not a validated aging cost for these units. The illustrative LFP pack-only combinations in Section 4 are not matched to the installation; chemistry, temperature exposure, and replacement cost are unidentified, calendar fade is not modeled, and the higher values in the λ sweep are stress tests rather than evidence of actual cost. Sixth, the adaptive forecast results are marginal empirical diagnostics on one site-year and do not support conditional calibration or future guarantees. Seventh, the forecast-to-control experiment is bounded by interpolated trajectory completion from four frozen horizons, by comonotonic-within-variable, independent-across-variable scenarios, by target-anchored reference baselines, and by unsourced battery power/efficiency/SOC-window assumptions on one site-year. Eighth, extreme/OOD validation, a second temporal holdout, and author-approved metadata/declarations remain open.

Appendix C proves complementarity for every optimum of the stated continuous LP when its explicit price, efficiency, curtailment, SOC, and scenario-recourse assumptions hold; the input-domain audit verifies those price and nonnegative PV/load conditions for the committed trajectories. This theorem is distinct from the empirical delivered-path audit and does not establish global optimality of the closed-loop controller or validate the modeled battery parameters. Prices at or below about −0.195128 €/kWh, \(\lambda=0\), terminal-SOC equality, must-absorb PV, and additional cross-scenario couplings remain outside the proof. The manuscript should not be labelled submission-ready until authors complete metadata, declarations, journal formatting, and approval of the final PDF.

## 9. Conclusion

This work provides a protocol-aware, reproducible benchmark for probabilistic PV–battery studies. It audits a 2023 Portuguese single-site series, evaluates seven forecast families on common causal targets, independently recalculates selected-horizon coverage and scores, separates the PV zero atom from positive generation, and verifies deterministic feasibility of delivered 18-cell trajectories. The frozen adaptive-CQR export passes all 36 selected pooled coverage checks within ±3 percentage points, with a maximum deviation of 2.386 points; however, positive-PV 90% coverage is only 0.852–0.856 while exact-zero coverage is 0.965–0.970. The new origin-updated comparisons show that baseline ordering depends on the forecast origin; at h = 24, origin persistence coincides exactly with target-hour persistence. The physical audit passes tight residual checks, but its modeled euro totals are conditional energy-market proxies. At λ = 0.01 €/kWh, the receding-horizon experiment shows the probabilistic layer improving modeled cost over its own median by €6.84 while trailing persistence by €8.31; these are proxy results, and their ordering changes across the modeled λ grid, with both headline contrasts spanning zero at λ = 0.03 and the scenario–persistence contrast reversing at λ = 0.05. The λ sweep is a model sensitivity, not a measured or validated Porto battery cost. The no-battery comparison also retains an unvalued 1.2 kWh ledger placeholder, whereas battery paths end at 0.24 kWh, so those cross-baseline comparisons are not terminal-inventory-neutral. The external gate finds zero eligible site-years among seven registered candidates; Estonia's coverage and timestamp/aggregation gates remain `not_attempted`, and no external benchmark or pooled inference is reported. The defensible contribution is therefore a transparent benchmark and quality-gate protocol, not a globally optimal controller, a verified bill-saving system, or a completed multi-site study.

## Declarations

**Data availability.** The data and code supporting this study are openly available at https://github.com/hossiendehghan989/pv-battery-paper, including the cleaned hourly 2023 input, frozen forecast exports, audit and experiment code, the machine-readable OMIE 2023 price ledger, and all cited result tables. The source dataset is archived in Zenodo under DOI 10.5281/zenodo.15394961 (CC BY 4.0). Raw source workbooks and daily OMIE files are not redistributed; their URLs, hashes, and sizes are recorded in the repository manifest for re-download and verification.

**CRediT author statement.** [AUTHOR TO CONFIRM: assign CRediT roles to named authors; structure in `paper/declarations.md`.]

**Declaration of competing interests.** [AUTHOR TO CONFIRM; Elsevier declarations tool to be completed at submission.]

**Funding.** [AUTHOR TO CONFIRM: funding sources and grant numbers, or the standard no-specific-grant statement.]

**Ethics.** Not applicable: the study analyzes building-level energy time series from a published open dataset, with no human subjects, animals, or personal data.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author(s) used Muse (Meta AI), an AI-assisted tool, to support literature positioning, manuscript drafting and revision, code and data audits, and submission-package preparation. After using this tool, the author(s) reviewed and edited the content as needed and take(s) full responsibility for the content of the published article. [AUTHOR TO CONFIRM: complete list of AI tools used.]

## References

[1] van der Meer D, Wang GC, Munkhammar J. An alternative optimal strategy for stochastic model predictive control of a residential battery energy management system with solar photovoltaic. Appl Energy 2021;283:116289. https://doi.org/10.1016/j.apenergy.2020.116289.
[2] Rezaeimozafar M, Duffy M, Monaghan RFD, Barrett E. Residential PV-battery scheduling with stochastic optimization and neural network-driven scenario generation. Energy Reports 2024;12:418-29. https://doi.org/10.1016/j.egyr.2024.06.017.
[3] Hafiz F, Awal MA, de Queiroz AR, Husain I. Real-time stochastic optimization of energy storage management using deep learning-based forecasts for residential PV applications. IEEE Trans Ind Appl 2020;56(3):2216-26. https://doi.org/10.1109/TIA.2020.2968534.
[4] Parisio A, Rikos E, Glielmo L. A model predictive control approach to microgrid operation optimization. IEEE Trans Control Syst Technol 2014;22(5):1813-27. https://doi.org/10.1109/TCST.2013.2295737.
[5] Zhang Y, Gatsis N, Giannakis GB. Robust energy management for microgrids with high-penetration renewables. IEEE Trans Sustain Energy 2013;4(4):944-53. https://doi.org/10.1109/TSTE.2013.2255135.
[6] Rauf A, Kassas M, Khalid M. Data-driven optimal battery storage sizing for grid-connected hybrid distributed generations considering solar and wind uncertainty. Sustainability 2022;14(17):11002. https://doi.org/10.3390/su141711002.
[7] Nammouchi A, Aupke P, D'Andreagiovanni F, Ghazzai H, Theocharis A, Kassler A. Robust opportunistic optimal energy management of a mixed microgrid under asymmetrical uncertainties. Sustain Energy Grids Netw 2023;36:101184. https://doi.org/10.1016/j.segan.2023.101184.
[8] Deng X, Deng Z, Song Z, Lin X, Hu X. Economic control for a residential photovoltaic-battery system by combining stochastic model predictive control and improved correction strategy. J Energy Resour Technol 2022;144(5):054501. https://doi.org/10.1115/1.4051735.
[9] Wang S, Gangammanavar H, Ekşioğlu SD, Mason SJ. Stochastic optimization for energy management in power systems with multiple microgrids. IEEE Trans Smart Grid 2019;10(1):1068-79. https://doi.org/10.1109/TSG.2017.2759159.
[10] Shen F, Zhao L, Du W, Zhong W, Peng X, Qian F. Data-driven stochastic robust optimization for industrial energy system considering renewable energy penetration. ACS Sustain Chem Eng 2022;10(11):3690-703. https://doi.org/10.1021/acssuschemeng.2c00211.
[11] Abdelghany MB, Al-Durra A, Zeineldin H, Gao F. Integrating scenario-based stochastic-model predictive control and load forecasting for energy management of grid-connected hybrid energy storage systems. Int J Hydrogen Energy 2023;48(91):35624-38. https://doi.org/10.1016/j.ijhydene.2023.05.249.
[12] Razmi D, Babayomi O, Davari A, Rahimi T, Miao Y, Zhang Z. Review of model predictive control of distributed energy resources in microgrids. Symmetry 2022;14(8):1735. https://doi.org/10.3390/sym14081735.
[13] Henry CL, Eshraghi H, Lugovoy O, Waite MB, DeCarolis JF, Farnham DJ, et al. Promoting reproducibility and increased collaboration in electric sector capacity expansion models with community benchmarking and intercomparison efforts. Appl Energy 2021;304:117745. https://doi.org/10.1016/j.apenergy.2021.117745.
[14] Süsser D, Pickering B, Hülk L, Pfenninger S. Open energy system modelling to support the European Green Deal. F1000Res 2022;11:531. https://doi.org/10.12688/f1000research.121619.1.
[15] Hülk L, Müller B, Glauer M, Förster E, Schachler B. Transparency, reproducibility, and quality of energy system analyses—a process to improve scientific work. Energy Strategy Rev 2018;22:264-9. https://doi.org/10.1016/j.esr.2018.08.014.
[16] Bazilian M, Rice A, Rotich J, Howells M, DeCarolis J, Macmillan S, et al. Open source software and crowdsourcing for energy analysis. Energy Policy 2012;49:149-53. https://doi.org/10.1016/j.enpol.2012.06.032.
[17] Cao KK, Cebulla F, Gómez Vilchez JJ, Mousavi B, Prehofer S. Raising awareness in model-based energy scenario studies—a transparency checklist. Energy Sustain Soc 2016;6:28. https://doi.org/10.1186/s13705-016-0090-z.
[18] Visser LR, AlSkaif TA, Khurram A, Kleissl J, van Sark WGHJM. Probabilistic solar power forecasting: an economic and technical evaluation of an optimal market bidding strategy. Appl Energy 2024;370:123573. https://doi.org/10.1016/j.apenergy.2024.123573.
[19] Depoortere J, Kazmi H, Driesen J. Decision-focused learning for optimal PV-battery scheduling. J Energy Storage 2026;154(Pt A):121152. https://doi.org/10.1016/j.est.2026.121152.
[20] Pinson P. Wind energy: forecasting challenges for its operational management. Statist Sci 2013;28(4):564-85. https://doi.org/10.1214/13-STS445.
[21] Bacher P, Madsen H, Nielsen HA. Online short-term solar power forecasting. Sol Energy 2009;83(10):1772-83. https://doi.org/10.1016/j.solener.2009.05.016.
[22] Hu J, Luo Q, Tang J, Heng J, Deng Y. Conformalized temporal convolutional quantile regression networks for wind power interval forecasting. Energy 2022;248:123497. https://doi.org/10.1016/j.energy.2022.123497.
[23] Renkema Y, Visser L, AlSkaif T. Enhancing the reliability of probabilistic PV power forecasts using conformal prediction. Sol Energy Adv 2024;4:100059. https://doi.org/10.1016/j.seja.2024.100059.
[24] Renkema Y, Brinkel N, Alskaif T. Conformal prediction for stochastic decision-making of PV power in electricity markets. Electr Power Syst Res 2024;234:110750. https://doi.org/10.1016/j.epsr.2024.110750.
[25] Romano Y, Patterson E, Candès E. Conformalized quantile regression. Adv Neural Inf Process Syst 2019;32:3538-48. https://proceedings.neurips.cc/paper/2019/hash/5103c3584b063c431bd1268e9b5e76fb-Abstract.html.
[26] Gibbs I, Candès E. Adaptive conformal inference under distribution shift. Adv Neural Inf Process Syst 2021;34. https://openreview.net/forum?id=6vaActvpcp3.
[27] Hong T, Pinson P, Fan S, Zareipour H, Troccoli A, Hyndman RJ. Probabilistic energy forecasting: Global Energy Forecasting Competition 2014 and beyond. Int J Forecast 2016;32(3):896-913. https://doi.org/10.1016/j.ijforecast.2016.02.001.
[28] Vázquez-Canteli JR, Dey S, Henze G, Nagy Z. CityLearn: standardizing research in multi-agent reinforcement learning for demand response and urban energy management. arXiv preprint arXiv:2012.10504; 2020.
[29] Wiese F, et al. Open Power System Data—frictionless data for electricity system modelling. Appl Energy 2019;236:401-9. https://doi.org/10.1016/j.apenergy.2018.11.097.
[30] Dias de Lima T, Ribeiro B, Faria P, Gomes L, Vale Z. Daily data for energy management: renewable generation, consumption and storage. Data Brief 2025;61:111717. https://doi.org/10.1016/j.dib.2025.111717.
[31] [dataset] Lima TD, Ribeiro B, Faria P, Gomes L, Vale Z. Dataset for daily energy management: renewable generation, consumption, and storage. Zenodo; 2025. Version 1.1. https://doi.org/10.5281/zenodo.15394961.
[32] GECAD. Call for competition on building energy consumption forecasting. https://www.gecad.isep.ipp.pt/ERM-competitions/2021-building-consumption/ [accessed 12 December 2026].
[33] OMIE. Day-ahead market price results. https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price; 2026 [accessed 25 October 2026].
[34] Gneiting T, Raftery AE. Strictly proper scoring rules, prediction, and estimation. J Am Stat Assoc 2007;102(477):359-78. https://doi.org/10.1198/016214506000001437.
[35] Morais H, Kádár P, Faria P, Vale ZA, Khodr HM. Optimal scheduling of a renewable micro-grid in an isolated load area using mixed-integer linear programming. Renew Energy 2010;35(1):151-6. https://doi.org/10.1016/j.renene.2009.02.031.
[36] Viswanathan V, Mongird K, Franks R, Li X, Sprenkle V, Baxter R. 2022 Grid energy storage technology cost and performance assessment. PNNL-33283, Pacific Northwest National Laboratory; 2022.
[37] BloombergNEF. Lithium-ion battery pack prices see largest drop since 2017, falling to $115 per kilowatt-hour. Press release, 10 December 2024.
[38] National Renewable Energy Laboratory. Annual Technology Baseline: residential battery storage. https://atb.nrel.gov/electricity/2022/residential_battery_storage; 2022.
[39] Viswanathan V, Mongird K, Kerby J. Native Renewables, Inc. analysis of small-scale storage options. PNNL-33634, Pacific Northwest National Laboratory; 2022.
[40] Naumann M, Schimpe M, Keil P, Hesse HC, Jossen A. Analysis and modeling of calendar aging of a commercial LiFePO4/graphite cell. J Energy Storage 2018;17:153-69. https://doi.org/10.1016/j.est.2018.01.019.
[41] Naumann M, Spingler FB, Jossen A. Analysis and modeling of cycle aging of a commercial LiFePO4/graphite cell. J Power Sources 2020;451:227666. https://doi.org/10.1016/j.jpowsour.2019.227666.
[42] Schimpe M, von Kuepach ME, Naumann M, Hesse HC, Smith K, Jossen A. Comprehensive modeling of temperature-dependent degradation mechanisms in lithium iron phosphate batteries. J Electrochem Soc 2018;165(2):A181-93.

## Appendix A. Supporting artifacts and figure

The audit and experiment tables are in `results/revision/`, including `receding_horizon_summary.csv`, `receding_horizon_bootstrap.csv`, `unit_plausibility.csv`, and `omie_ledger_stats.json`, together with: `forecast_aggregate_recalculation.csv`, `forecast_subgroup_coverage.csv`, `forecast_subgroup_scores.csv`, `forecast_pv_zero_atom_coverage.csv`, `physical_constraint_audit.csv`, `physical_endpoint_soc.csv`, `physical_capacity_load_ratios.csv`, `physical_operating_outcomes.csv`, `physical_horizon_boundary_audit.csv`, `forecast_family_comparison.csv`, `sensitivity_analyses.csv`, `aging_lambda_derivation.md`, `aging_lambda_sweep.csv`, `aging_lambda_bootstrap.csv`, and `coverage_deviation_block_bootstrap.csv`. The selected-horizon component remains in `results/revision/coverage_uncertainty_assessment.md`; the hash-verified full-horizon arrays, parser/runner manifest, coverage and paired-CRPS intervals, and report are in `results/revision/full_horizon_forecasts/`, `results/revision/full_horizon_forecast_manifest.json`, `results/revision/full_horizon_coverage_block_bootstrap.csv`, `results/revision/adaptive_vs_boosted_crps_block_bootstrap.csv`, and `results/revision/full_horizon_uncertainty_assessment.md`, generated by `src/revision_full_horizon_uncertainty.py`. Figures 1–4 are regenerated from the frozen result tables by `src/revision_journal_figures.py` (300 dpi, colourblind-safe palette); the earlier information-value cost plot is retained at `figures/revision/information_value_costs.png` for traceability.

The source and current status reports are `revision/audit_provenance.md`, `revision/audit_forecast.md`, `revision/audit_physical.md`, and `results/revision/audit_reproducibility.md`. The external gate report remains under `results/step3b/`, with per-candidate evidence in `results/step3b/evidence/`; the committed gate matrix reports zero eligible site-years, and no Estonia benchmark results are included in the current evidence.

## Appendix B. Historical V3 boundary

Historical daily-reset, price-sensitive, tie-break, and other V3 economic artifacts remain in their original directories for traceability. They are not current STEP 2b/2c/3b evidence, are not pooled with the forecast results, and do not establish verified bill savings, global optimality, a unit-specific battery-aging cost, or deployable controller superiority. Any future use of those artifacts must identify the exact run, terminal convention, price mapping, and information set.


## Appendix C. Complementarity of the continuous LP

**Proposition.** Consider the deterministic LP or the implemented 20-scenario LP with one-hour steps, balance

\[
g_{s,k}+\hat p_{s,k}-q_{s,k}+d_{s,k}=\hat\ell_{s,k}+c_{s,k},\qquad
s_{s,k+1}=s_{s,k}+\eta_c c_{s,k}-d_{s,k}/\eta_d,
\]

and objective equal to the equal-weight scenario mean of

\[
J_s=\sum_{k=0}^{H-1}\left[\hat\pi_{s,k}g_{s,k}+\lambda(c_{s,k}+d_{s,k})\right].
\]

Assume \(\lambda>0\), \(\eta_c,\eta_d\in(0,1]\), \(\theta=\eta_c\eta_d<1\), nonnegative planned PV and load, \(0\le q_{s,k}\le\hat p_{s,k}\), nonnegative charge, discharge, and grid import, and the aggregate limit \(c_{s,k}+d_{s,k}\le P_{\max}\). Every SOC state is bounded by \(S_{\min}\le s_{s,k}\le S_{\max}\); the initial SOC is fixed and common across scenarios, and the terminal condition is lower-bound-only, with no terminal equality. In the scenario LP, charge and discharge at \(k=0\) are shared across scenarios, all later recourse is scenario-specific, there are no other cross-scenario constraints, and the objective gives every scenario positive weight (equal weights in the implementation). If, for every scenario and step,

\[
\hat\pi_{s,k}>-\frac{\lambda(1+\theta)}{1-\theta},
\]

then every optimal solution satisfies \(c_{s,k}d_{s,k}=0\) for all scenarios and steps. The deterministic LP is the one-scenario case.

**Proof.** Write \(\beta=1-\theta>0\) and \(\alpha=1/\eta_d-\eta_c=\beta/\eta_d>0\). Suppose a feasible plan has \(c_{s,k}>0\) and \(d_{s,k}>0\) at some scenario and step.

First consider a step that is not at the saturated-curtailment/zero-import corner; that is, either \(q_{s,k}<\hat p_{s,k}\) or \(g_{s,k}>0\). For sufficiently small \(\varepsilon>0\), reduce charge by \(\varepsilon\) and discharge by \(\theta\varepsilon\). The SOC change is zero. The balance requires a reduction of \(\beta\varepsilon\) in net grid-import-minus-curtailment: if curtailment has slack, increase \(q_{s,k}\) by \(\beta\varepsilon\); otherwise reduce \(g_{s,k}\) by \(\beta\varepsilon\). This preserves all constraints for sufficiently small \(\varepsilon\); the power-cap left side also decreases. The objective change for that scenario and step is

\[
\Delta J_{s,k}=\begin{cases}
-\lambda(1+\theta)\varepsilon,&q_{s,k}<\hat p_{s,k},\\
-\left[\lambda(1+\theta)+\hat\pi_{s,k}\beta\right]\varepsilon,&q_{s,k}=\hat p_{s,k},\ g_{s,k}>0.
\end{cases}
\]

Both branches are strictly negative by \(\lambda>0\) and the strict price condition. For overlap at a recourse step \(k\ge1\), this perturbation changes only that scenario's independent recourse, so it strictly lowers the positive-weight objective. If the shared first-stage actions overlap and no scenario is at the corner, apply the same charge/discharge reduction to the common actions and repair each scenario's balance through its own curtailment slack or grid import. Because there are finitely many scenarios and each has strictly positive repair slack, one sufficiently small common \(\varepsilon\) preserves every constraint and strictly reduces every scenario cost.

It remains to treat overlap at the corner \(g_{s,k}=0\), \(q_{s,k}=\hat p_{s,k}\). Balance then gives \(d_{s,k}=c_{s,k}+\hat\ell_{s,k}\), so the SOC increment at that step is

\[
\eta_c c_{s,k}-d_{s,k}/\eta_d=-\alpha c_{s,k}-\hat\ell_{s,k}/\eta_d<0.
\]

Reduce both charge and discharge by the same sufficiently small \(\varepsilon>0\). Balance is unchanged, throughput cost falls by \(2\lambda\varepsilon\), and SOC at every later state initially rises by \(\delta=\alpha\varepsilon\). The lower SOC bound and power cap remain satisfied. If the perturbed SOC path stays below \(S_{\max}\), choose \(\varepsilon\) small enough to fit within the minimum positive headroom over the finite remaining horizon; the terminal lower bound is also preserved.

If a later state reaches \(S_{\max}\), the first state after the corner is strictly below that ceiling. Let \(i>k\) be the first subsequent step with positive SOC increment; such a step must occur before the path can reach the ceiling. Before step \(i\), all intervening increments are nonpositive, so a sufficiently small \(\delta\) keeps the uplifted path below \(S_{\max}\). At step \(i\), positive SOC increment implies

\[
d_{s,i}<\theta c_{s,i}<c_{s,i},\qquad
g_{s,i}+\left(\hat p_{s,i}-q_{s,i}\right)=\hat\ell_{s,i}+c_{s,i}-d_{s,i}>0.
\]

Thus either curtailment can be increased or grid import can be reduced. Reduce charge at \(i\) by \(r=\delta/\eta_c=\beta\varepsilon/\theta\), and repair the balance by increasing curtailment by \(r\) if \(q_{s,i}<\hat p_{s,i}\), or otherwise by reducing positive grid import by \(r\). Taking \(\varepsilon\) small enough preserves the relevant variable bounds and slack. The SOC at state \(i+1\) is restored to its original value, and all subsequent states are unchanged. The total objective change across the corner and this repair is

\[
\Delta J_s=\begin{cases}
-2\lambda\varepsilon-\lambda r,&q_{s,i}<\hat p_{s,i},\\
-2\lambda\varepsilon-(\lambda+\hat\pi_{s,i})r,&q_{s,i}=\hat p_{s,i},\ g_{s,i}>0.
\end{cases}
\]

The first branch is strictly negative. In the second branch, the price condition implies \(2\lambda+(\lambda+\hat\pi_{s,i})\beta/\theta>0\); substituting \(r=\beta\varepsilon/\theta\) therefore also makes \(\Delta J_s<0\). This correction handles a binding future SOC ceiling without changing the terminal convention.

For overlap in a scenario-specific recourse step, the corner perturbation and any required later correction affect only that scenario. For shared first-stage overlap, if at least one scenario is at the corner, reduce the common first-stage charge and discharge equally. Their net balance is unchanged in every scenario. Choose the common \(\varepsilon\) small enough that the raised SOC after the first action remains strictly below \(S_{\max}\); this is possible because the original SOC increment is strictly negative in the corner scenario and the first-stage SOC is shared. Apply the preceding recourse correction separately in each scenario whose later SOC path would otherwise exceed the ceiling, choosing \(\varepsilon\) small enough for all finite slack margins. Every scenario then has a strictly lower cost, so the equal-weight objective strictly decreases. In either first-stage case, the feasible improving perturbation contradicts optimality. Hence no optimum can contain simultaneous positive charge and discharge. \(\square\)

The proof is for the stated continuous LP and its exact scenario information structure. The accompanying input-domain audit is reproducible with `src/revision_complementarity_input_audit.py`; it records the cleaned and forecast price domains, every LP policy input over all origins, scenario coverage, and source hashes in `results/revision/complementarity_input_domain_audit.md` and `results/revision/complementarity_input_domain_audit.json`. The audit verifies the assumptions for these committed trajectories; it is not a substitute for the proof, a claim about other price domains or model variants, or evidence that the assumed battery parameters match the installation.
