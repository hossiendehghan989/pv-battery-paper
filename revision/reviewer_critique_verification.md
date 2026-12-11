# Reviewer-critique verification — Applied Energy (Q1)

**Date:** 2026-12-12
**Manuscript:** `paper/manuscript_final.md` at commit `65527b9`
**Method:** every critique point checked against the manuscript, `paper/submission_gates.md`,
`revision/claims_lock.md`, `paper/author_completion_checklist.md`, audit reports and
results artifacts. Verdicts: **Correct** / **Partially correct** / **Incorrect**.
Where a fix was executed in this revision round, the fixing artifact/commit is named;
where closure needs new data or author input, the gate stays open and is scoped in
`paper/submission_gates.md` (deep-fix plan). No gate is marked closed without evidence.

## Overall assessment

| Critique claim | Verdict | Evidence |
|---|---|---|
| Honesty/transparency/reproducibility are genuine strengths | Correct | Claims lock, submission gates with open items stated plainly, frozen exports, 474-test suite record, residual audits to 1e-15 kWh (`results/revision/physical_constraint_audit.csv`). |
| In current form, high desk/first-round rejection risk at Applied Energy; "incomplete work packaged as a finished paper" | Correct | The project itself states "not submission-ready" (`paper/submission_gates.md:5`, manuscript Sec. 8). Single site-year, zero eligible external site-years, unresolved units/price semantics, no forecast-to-control experiment. |
| Recommendation: major revision / reject-and-resubmit territory | Correct as an assessment of the current version | Follows from the open gates below; it is a judgement about fit and completeness, not about execution quality of what was done. |

## Major concerns

### 1. Novelty/contribution insufficient for Applied Energy
**Verdict: Correct.** Manuscript Sec. 1 states the contribution is "deliberately
methodological"; CQR [27]/ACI [28] are used as sources with engineering modifications
(weekly resets, clipping, nonnegativity, zero handling) and no guarantee analysis under
dependence (Sec. 1, Sec. 3.1). No new controller or formulation is claimed
(`revision/claims_lock.md` forbids it). The defensible contribution is the protocol /
quality-gate framework plus the zero-atom and conditional-coverage findings; the
manuscript now says so explicitly in title, abstract, introduction and discussion
(this revision round).

### 2. Single site-year; external validation failed completely
**Verdict: Correct.** One Portuguese research building, 2023 (Sec. 2.1); preregistered
screen returns zero eligible site-years because OPSD `DE_LU_price_day_ahead` is entirely
missing (Sec. 2.4, Sec. 6). "Benchmark for PV–battery studies" wording is therefore
narrowed to a protocol/quality-gate framing in this revision; multi-site claims remain
forbidden until ≥3 site-years pass all gates (submission gates).

### 3. Unresolved data/contract integrity (units, OMIE mapping, tariff)
**Verdict: Correct.** kW vs kWh metadata conflict and unconfirmed raw/1000 working
interpretation: Sec. 2.2, gate open. Timestamp/timezone/DST/OMIE period mapping
unresolved; 62/70 zero-price rows match same Portuguese period, 8 match next period
(Sec. 2.3). Wholesale day-ahead proxy only; no retail tariff, network charges, taxes,
export remuneration or settlement rule (Sec. 2.3) — euro totals are proxies, never bill
savings (claims lock). Partial mitigation executed this round: unit-scaling invariance
analysis and OMIE period-shift accounting sensitivity on fixed trajectories
(`results/revision/sensitivity_analyses.csv`); these bound the exposure, they do not
close the gates. Full OMIE ledger and source-author unit confirmation are scoped in the
deep-fix plan.

### 4. Forecast-to-decision gap; no forecast-driven control
**Verdict: Correct.** No dependent-scenario stochastic MPC, robust optimization, or
forecast-driven receding-horizon experiment with realized-cost feedback exists; the
18-cell audit varies information axes on delivered trajectories and cannot be read as
value of information (Sec. 5.2, Sec. 7; gate "Forecast-to-control evidence: Open").
Complementarity was only empirically observed — see point 4b below; this round adds the
exact conditions under which it is provable for this formulation/parameter set.
A concrete forecast-driven experiment design is scoped in the deep-fix plan.

### 5. Evaluation criteria and interpretation
**Verdict: Correct.** The ±3 pp pooled rule is a project criterion, not a confidence
interval or conditional-calibration test (Sec. 3.2, stated in the manuscript).
Positive-PV 90% coverage 0.852–0.856 vs exact-zero 0.965–0.970 (Table 2); high-load
0.518–0.559 and high-price 0.682–0.698 at 90% (Sec. 5.1) show pooled success is not
stress-regime reliability. CRPS uses the project's inverse-CDF construction with fixed
tails (Sec. 3.2) — disclosed, but not benchmarked against a standard-definition CRPS.
This round adds the five-family decision-relevant comparison (CRPS/MAE/pinball/width/
coverage and skill vs persistence) so the forecast claim no longer rests on coverage
alone (`results/revision/forecast_family_comparison.csv`).

### 6. Battery scale and aging proxy
**Verdict: Correct.** 2.4 kWh = 0.957 mean-load hours, 3.99% of mean daily load
(Sec. 5.2); λ = 0.01 €/kWh is an unsourced throughput proxy (Sec. 4; gate open).
This round quantifies λ sensitivity (0–0.05 €/kWh) from the delivered sensitivity
trajectories; a sourced aging model remains scoped, not claimed.

### 7. Literature positioning
**Verdict: Partially correct.** The reference list already covers stochastic/robust
PV–battery control [3–10,17–20], probabilistic solar forecasting in Applied Energy
[11], open-modeling/intercomparison [12–16], proper scoring [21], CQR [27] and ACI
[28], all verified (`research/reference_verification.csv`). What was missing is an
explicit positioning paragraph: recent conformal-prediction-in-energy work, existing
benchmarks/tools, and a precise statement of the gap this protocol fills. Added this
round using only verified references.

### 8. Submission package incomplete
**Verdict: Correct.** Authors/affiliations placeholder in the manuscript; declarations,
funding, COI, data-availability statement, journal formatting and final PDF all open
(`paper/author_completion_checklist.md`). Abstract/keywords/highlights were brought to
Applied Energy format at commit `65527b9`; the rest needs author input and is listed,
not fabricated.

## Minor / moderate points

| Point | Verdict | Evidence / action |
|---|---|---|
| Discussion/limitations defensive and repetitive | Correct | Negation-heavy phrasing throughout Sec. 7–8; trimmed and consolidated this round without weakening any claim boundary. |
| Tables could be more comparative across the five families | Correct | Manuscript Table 1 covered adaptive CQR only; five-family comparison added (Sec. 5.1 + CSV). |
| Sensitivity analyses incomplete (units, period mapping, terminal SOC, λ) | Correct | All four executed from existing artifacts this round; results in Sec. 5.3 and `results/revision/sensitivity_analyses.csv`. |
| Figures/supplementary must stand alone | Partially correct | One figure referenced in Appendix A, none embedded in the manuscript body; captions/standalone figures remain a formatting task in the deep-fix plan. |
| Language dense in places | Partially correct | Sec. 4/5.1 are dense; lightened where precision allowed, technical terms retained where load-bearing. |

## What the critique got wrong or overstated

- Nothing material. Two calibrations: (i) literature positioning was thin rather than
  absent — the verified reference base already spans the relevant areas (point 7);
  (ii) the "failed" external gate is a preregistered negative result that the
  manuscript already frames as a boundary, not as validation — the critique's
  generalizability concern stands, but the gate itself is a methodological asset when
  the narrative is positioned as protocol/quality-gate, which this revision does.

## Fixes executed this round (commits in repo history)

1. Narrative reframing: title/abstract/introduction/discussion position the contribution
   as a protocol-aware audit and quality-gate framework with decision-relevant
   conditional-coverage findings; defensive repetition cut; claims kept inside the
   permitted wording boundary.
2. Five-family forecast comparison (CRPS, MAE, pinball, width, coverage, skill vs
   persistence; regime-conditional coverage) — `results/revision/forecast_family_comparison.csv`.
3. Sensitivity analyses: unit-scaling invariance, OMIE period-shift accounting
   sensitivity, λ throughput sensitivity, terminal-SOC accounting bound —
   `results/revision/sensitivity_analyses.csv`.
4. Complementarity: exact sufficient conditions and proof sketch for this formulation,
   with the failure modes named; manuscript wording corrected accordingly.
5. Related-work positioning paragraph from verified references only.
6. Deep-fix plan with executable steps, data needs and acceptance criteria appended to
   `paper/submission_gates.md`. No gate falsely closed.
