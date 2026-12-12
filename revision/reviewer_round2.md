# Reviewer round 2 — adversarial review of the current manuscript

**Manuscript:** `paper/manuscript_final.md` at GitHub head `c7009d6` (figures
uploaded), reviewed 2026-12-12 as a strict Applied Energy reviewer.
**Companion fixes:** committed together with this report; each concern below is
marked **[fixed]**, **[bounded]** (wording/caveat tightened, evidence
unchanged), or **[open]** (needs new work; entered in
`paper/submission_gates.md` §8 with acceptance criteria). Workstreams C
(external validation), D (aging), and H (reproducibility) are referenced, not
duplicated.

## Verdict

**Major revision; desk-rejection risk reduced but not removed.** The revision
round genuinely strengthened the paper: the OMIE ledger is exact, the
receding-horizon experiment gives direct forecast-to-control evidence, the
five-family comparison is decision-relevant, and claims mostly stay inside the
evidence. What still blocks an Applied Energy acceptance is not sloppiness but
scope and unresolved contracts: one building-year, an unconfirmed unit/clock
contract for PV/load, a market-price proxy with unsourced battery parameters,
no external site-year, and author metadata still placeholder. A reviewer who
values protocol rigor could support this after major revision; a reviewer who
requires demonstrated transfer or bill-level relevance will still reject. The
manuscript should not be submitted until at least the author-only items and
one of {unit confirmation, external site-year, sourced aging} move.

## Major concerns

### M1. "Preregistered" is not evidenced — it was pre-specified internally [fixed]
Title, abstract, highlights, and §1 called the external gate "preregistered,"
but the repo contains an internal protocol document
(`research/STEP3_EXTERNAL_SITE_YEARS_PROTOCOL.md`) with no public registration,
timestamped registry entry, or frozen hash predating the screen. Applied
Energy reviewers treat preregistration as a verifiable claim. All instances
now read "pre-specified," and the abstract/highlights state the screened-set
size (three candidates), since "zero eligible site-years" without a
denominator invites a census reading the evidence does not support (§2.4
likewise).

### M2. Reference baselines are target-anchored, not origin-updated [fixed wording; open experiment]
Persistence is $y_{t-24}$ and the seven-day/empirical families also stop at
$t-24$ for every horizon (§3.1, `research/STEP2B_METHODS.md`), so their scores
are identical at $h=1$–24 by construction. Calling this "persistence" without
qualification overstates the baseline at short horizons and understates what
an origin-updated forecaster would do; it also means every horizon trend in
Table 2/Fig. 1 comes from two families only. §3.1 now defines the families
exactly, labels them climatology-like reference forecasts, and states the
consequence. An origin-updated persistence/climatology arm remains open
(gates §8) because it needs a refit/export, not a wording change.

### M3. Forecast methods were not reproducible from the manuscript [fixed]
§3.1 named families but omitted everything a reviewer needs: LightGBM with 19
quantile models per variable, horizon pooled as a feature, the 29 feature
groups, fixed hyperparameters, weekly retraining with a 168 h
fit/calibration split (145–168 calibration samples), cold-start empirical
fallback until origin 480, buffer size 672 with version-locked scores, the
$\alpha$ update rate 0.01, rank/alpha clipping, crossed-pair repair, nesting,
and median correction. All are now stated in §3.1 from
`research/STEP2B_METHODS.md` and `src/step2b_core.py`. The price information
set is also now explicit: price is forecast history-only although day-ahead
prices are published before delivery, so the price benchmark is not the
scheduler's information set.

### M4. Statistical verdict is weaker than its presentation [bounded]
The ±3 pp rule is project-chosen; the 36 checks share targets, nested levels,
and correlated variables; no multiplicity correction; only 4 of 24 horizons
tabulated; coverage reported without sampling intervals (§3.2, §5.1). The text
now says all of this. What remains open is quantification: block-bootstrap
intervals for coverage deviations and score differences across all horizons
exist partly in the repo but are not reported; gates §8 asks for them in the
manuscript or supplement. High-load (0.518–0.559, $n=483$) and high-price
(0.682–0.698, $n=371$) 90% coverage is a severe stress-regime failure that
the discussion previously under-weighted; §5.1 now flags the small clustered
strata and the qualitative size of the shortfall.

### M5. Battery parameterization is mostly assumed [bounded; open sensitivity]
Only the 2.4 kWh unit capacity is sourced, and the source describes three
units without stating whether all three serve building N. $P_{\max}=2.4$ kW
(1C), $\eta_c=\eta_d=0.95$, the 10–90% SOC window, and initial SOC are
assumptions (§4). Every euro total, throughput, and ranking is conditional on
them, yet no capacity/power/efficiency sensitivity exists. §4 and §8 now state
this plainly. A parameter sweep (capacity including a possible 7.2 kWh
three-unit reading, power, efficiency) is open work (gates §8); aging itself
is workstream D.

### M6. Complementarity "proof" has an unproven corner [bounded]
The exchange argument (§4) is convincing except in the saturated-curtailment,
zero-import, binding-$S_{\max}$ corner, where the compensating step was
asserted rather than shown. Random LP search during this review found no
counterexample, and $\max\min(c,d)=0$ in all delivered paths, so the claim is
probably true; but "proven for every LP optimum" overstates a sketch. The
manuscript now calls it an exchange argument, names the corner, and gates §8
requires a formal proof or dual-certificate check before "proven" language
returns. The submission-gates complementarity row should be read with this
qualification.

### M7. Receding-horizon comparison mixes forecast quality with completion handicap [bounded; open arms]
Persistence plans on an exact previous-day trajectory; both adaptive variants
plan on quantile interpolation across four anchors (§5.4). The €8.31
persistence gap therefore cannot be attributed to forecast quality alone, and
no boosted-q50, seven-day, or empirical policy arm exists to separate the
effects. §5.4 now states the asymmetry and the missing arms. The clairvoyant
comparator was also described as bounding the information gap; as a receding
finite-horizon policy it is not a lower bound, and the wording is corrected.
Bootstrap intervals (≈51 weekly blocks, seasonal dependence, multiple
contrasts, no adjustment) are now scoped as within-panel statements. Missing
policy arms and a full-horizon export remain open (gates §8).

### M8. Sensitivity section contradicted itself and over-bounded misalignment [fixed]
§5.3 claimed all sensitivities avoided re-optimization, but the $\lambda$
analysis uses re-optimized trajectories (throughput falls 78–83%). The intro
now distinguishes repricing/rescaling from re-optimized $\lambda$ runs. The
price-shift analysis reprices fixed trajectories; §5.3 now states it is an
accounting bound only and would not capture a PV/load clock error, which would
change forecasts, targets, and dispatch together.

### M9. Numeric ranges in abstract/text were rounded past the tables [fixed]
Verified against `results/revision/forecast_family_comparison.csv`: adaptive
90% coverage repair is 0.805–0.822 → 0.887–0.900 (not 0.81–0.82 → 0.89–0.90;
$h=24$ sits below 0.89 for load and price); PV CRPS penalty is 0.4–0.9%;
CRPS skill ranges are load 22.0–26.4%, price 17.1–27.5%, PV 9.9–11.4%.
Abstract and §5.1 now carry the exact ranges. Abstract maxima now carry units
(working kW). Highlights were stale (no OMIE ledger, no receding-horizon
result, "preregistered"); replaced within the 85-character limit. Abstract
remains within 250 words (248).

### M10. Scope/generalizability and practical bridge remain the acceptance risk [open]
One Portuguese building-year, zero eligible external site-years among three
screened candidates (Estonia not attempted), market-price proxy, no tariff,
no emissions or self-consumption accounting, no second temporal holdout, and
no extreme/OOD validation. The discussion now ends the audit with five
practitioner checks, which helps the research–implementation bridge, but it
does not substitute for transfer evidence. External validation is workstream
C; tariff/bill claims remain forbidden until contract data exist.

### M11. Submission package is not submittable [open, author-only]
Authors/affiliations are placeholders; CRediT, competing interests, funding,
and the complete AI-tool list are `[AUTHOR TO CONFIRM]`; graphical abstract
must be author-produced; editable source and final PDF proofread are pending.
Any of these alone justifies desk rejection if submitted as-is. Reference
[32] carried an accessed-date placeholder (now dated); reference [29] is
incomplete ("Wiese F, et al.") and [28] is an arXiv preprint — acceptable if
deliberate, but a copy-editor will query both.

## Minor concerns

- **Introduction repetition [fixed].** The contribution was stated twice
  (§1, paragraphs 4–5); the duplicate paragraph is removed and a Decision RQ
  added, since §5.4 previously answered a question the introduction never
  asked.
- **Stateful rule undefined [fixed].** §5.2 now defines the price-blind rule
  and states it is not information-matched to the LP cells.
- **PIT KS values uninterpreted [fixed].** §5.1 now ties the PV ≈0.19 /
  price ≈0.06 pattern to the zero-atom split.
- **Reproducibility commands stale [fixed].** §6 listed three scripts, called
  them "the latter two," and omitted the ledger builder, unit-plausibility,
  and figure scripts; corrected, with the network requirement for the ledger
  and a re-verify note on the 474-test count. Deeper reproducibility is
  workstream H.
- **Appendix A incomplete [fixed].** "Complete audit tables" omitted the
  receding-horizon, unit-plausibility, and OMIE-ledger artifacts; now listed.
- **Scale-ratio denominators [bounded].** §2.2 (0.955 h, annual mean load) and
  §5.2 (0.957 h, delivered-panel mean) use different means without saying so;
  a reviewer will flag the third decimal. Left as-is numerically; gates §8
  asks for denominator labels at proof stage.
- **CRPS construction [bounded].** Fixed-tail inverse-CDF CRPS is declared
  (§3.2), but its ranking sensitivity versus a standard quantile-score
  approximation is untested; Dirac families are scored exactly while
  distributional families carry tail truncation. Gates §8.
- **Title length and "raw-to-model" [open].** The title is long, and the raw
  workbooks were never audited (cleaned input plus OMIE raw files only).
  "Raw-to-model" is defensible for the price chain, weaker for PV/load.
  Consider shortening at proof stage; not changed here to avoid churn with
  the cover letter.
- **Figure 4 truncated axis [bounded].** Declared in the caption; exact totals
  labelled. Acceptable, but expect a reviewer comment.

## What would change the verdict

1. Author metadata/declarations completed and final PDF proofread (author-only).
2. Unit/clock confirmation from the dataset authors, or a documented
   non-response with the plausibility bounds promoted to the main text.
3. At least one eligible external site-year run under the frozen protocol
   (workstream C), or a screened set large enough that "zero eligible" is
   itself a finding about open-data readiness.
4. Sourced aging range replacing $\lambda$ (workstream D) plus battery
   parameter sensitivity (capacity/power/efficiency).
5. Origin-updated baselines and missing receding-horizon policy arms, so the
   persistence contrast isolates forecast quality.
6. Coverage/score uncertainty reported across all 24 horizons with dependence
   handled explicitly.

Until then: **major revision, not submission-ready** — consistent with
`paper/submission_gates.md`.
