# DECISIONS

| ID | Decision | Rationale | Consequence |
|---|---|---|---|
| D-001 | Historical files are immutable; all new work lives in `v5/`. | Preserves the supplied audit trail. | Input hashes are recorded before development. |
| D-002 | The provisional target is *Applied Energy*. | Scope matches storage, forecasting and energy decision-making. | Submission is disallowed if multi-site confirmatory evidence is incomplete. |
| D-003 | The primary thesis is evidence-led: forecast quality versus realized dispatch value. | Existing literature already contains conformal forecasting and stochastic MPC. | No “first/new method” claim without evidence. |
| D-004 | Zero-aware, ex-ante-regime stratified conformal forecasting is a prespecified secondary method. | The supplied audit establishes a PV zero-atom problem. | It is retained even if it produces a negative result. |
| D-005 | External eligibility requires all seven original protocol gates. | Prevents proxy price series and net load from silently entering the sample. | A promising candidate is not an eligible site-year. |
| D-006 | Weather/reanalysis values may be used only as lagged observations unless a historically issued forecast product is evidenced. | Avoids hindsight leakage. | The manuscript will state the information set exactly. |
| D-007 | Economic outputs are labelled scenario outcomes, not verified bills. | No site retail contracts/settlement data are present. | Wholesale, flat retail and export cases remain declared scenarios. |
| D-008 | Confirmatory results require an untouched final temporal block per eligible site-year. | Avoids reuse of tuning/diagnostic data. | Exploratory choices cannot unlock headline claims. |
| D-009 | Stochastic MPC uses a common first action and residual-block scenarios; a deterministic MPC, robust MPC, rule, no-battery and perfect-foresight comparator are required. | Gives a common operational comparison. | VSS/regret are reported only after execution. |
| D-010 | No author, funding, affiliation, COI, ethics, licence, or tariff fact is inferred. | Prevents fabrication. | Outstanding items are assigned to `author_todo.md`. |

## Scope trigger

If fewer than three external site-years have complete raw-data, licence, paired gross PV/load, coverage, unit, time/aggregation and same-market price evidence, v5 must downscope and must not represent itself as an Applied Energy submission package.
