# v2 research-quality update — historical snapshot, superseded by V3

> This dated V2 status snapshot is retained for history. Its tie-break, forecast and reference statuses were later updated in V3; use `v3_one_page_summary.md` and `paper/submission_gates.md` for current status. The current locked-environment test run passed 23 tests on 2026-10-26.

**Scope:** v2 branch of a one-site, one-year (Porto, 2023) scheduling study. This is an interim research update, not a submission-ready paper. Legacy outputs are preserved. Experiments continue to use the existing data/price contract, so the economics remain conditional.

## New results

| Experiment | Result | Interpretation |
|---|---|---|
| Price-aware simple baselines | On the same stateful 8,592-hour/358-day window, no-battery = €1,478.44; stateful PV/load rule = €1,461.06; daily price-ranking rule (k=1, calibrated on first 60 days) = €1,443.42; A1B1C1 = €1,439.81; A2B0C1 = €1,435.63; A2B1C1 = €1,432.41; oracle A3B1C3 = €1,429.32. | The price-ranking comparator captures 71.3% of the €49.13 modeled oracle-vs-no-battery headroom, but it uses realized same-day prices and is an A2/A3-information comparator. Information-matched total-cost comparisons are €7.79 above A2B0C1 and €11.01 above A2B1C1; the earlier €3.62 comparison with A1B1C1 is not information-matched and is not a headline comparison. |
| Historical paired block bootstrap | The earlier daily-rank contrasts against A1B1C1 and the price-blind stateful rule are preserved as descriptive historical calculations. | Because the daily-rank policy uses same-day realized prices, those contrasts are not information-matched; they are not used as evidence of deployable superiority. No A2-cell confidence interval is claimed in this summary. |
| External dataset gate | Six source families plus PTProsumer and Estonia were screened; 0 additional site-years passed license + raw access + paired load/PV + unit + official matching gates. | Multi-site/market validation remains open; no external data were silently synthesized or mixed into the experiment. PTProsumer is a promising follow-up but data license and price join were not completed. |
| OMIE time/price audit for Porto | 70 dataset-zero records; using Portugal's second official column, 62 match same-period zero and 8 do not. All 8 mismatches show zero in the next official period; one is on the 25-period clock-change day. On 8,326 paired within-date records, a +1 official-period shift improves Portugal alignment: MAE €4.72 vs €6.02/MWh, and 4,829 vs 3,531 records within €0.01/MWh. | The full-series evidence is consistent with a systematic label/offset issue, but direct same-period agreement on 62/70 zeros contradicts blanket correction. Keep the issue unresolved; naive timestamps, day-end, DST and 23/25-period dates require source clarification. Earlier v1 zero audit used the Spain column; its ten mismatches are retained as legacy. |
| Unit audit | Original v1.1 workbook labels PV/load as kW; maxima are 5,429/11,866 raw units. Independent GECAD building evidence gives PV peak 7.5 kW. Raw/1000 gives 5.429/11.866 kW and is physically plausible; author-confirmed scale is unavailable. | Keep division by 1000 as a strongly supported engineering interpretation, not as verified source metadata. |
| Reproducibility gate | Clean virtual environment from `requirements.lock.txt`; final `make all` ran 18 tests successfully plus the 18-cell smoke. Python 3.12.3 / pip 26.2.2; environment setup 44 seconds and tests+smoke 3 seconds. | CI workflow and one-command clean run are present; full log is `results/v2_clean_run_log.txt`. |

## V2 snapshot: work later completed in V3 or still open

- The tie-break study was completed in V3 for 7 selected cells × 20 variants; this does not close all possible solver-sensitivity questions.
- V3 added probabilistic forecast scores, but intervals remain under-covered and scenario-based stochastic MPC is not complete; no ≥3 additional site-years or sourced aging model is claimed.
- All 26 numbered references were checked in V3. Journal preparation, author approvals/declarations and external submission/publication remain incomplete.

## Surprising / manuscript-contradicting finding

The simple daily price-ranking benchmark reaches 71.3% of the modeled oracle-vs-no-battery headroom, versus only 35.4% for the stateful rule (A2B1C1 reaches 93.7%). This means the stateful price-blind baseline understated what a simple price-aware policy can capture. Separately, the Porto-specific official-price check uses Portugal's second OMIE price column; this reduces the legacy count of zero-price mismatches from 10 to 8, while retaining unresolved period/time semantics.

## Priority before submission

1. Expand beyond the selected V3 tie-break cells only if later research questions require it; the documented 7 × 20 study is complete.
2. Resolve raw price provenance/timezone/period labels and confirm units with authors; rerun with corrected market series if warranted.
3. Obtain licensed paired household/building PV+load site-years with same-market official day-ahead price series; target ≥3.
4. Improve calibration and complete dependent-scenario MPC; the current V3 forecast scores alone do not support a control-performance claim.
5. Replace/complement throughput proxy with fully sourced aging models and rerun decisions.
6. Complete author/declaration checks, verify current ORD instructions and apply journal formatting; the 26-reference bibliographic check is complete.

Files: experiment summaries are in `results/v2_tiebreak_price_baselines/`, source screen in `research/v2_external_dataset_audit.md`, and Porto time/price audit in `results/v2_data_price_audit/`.
