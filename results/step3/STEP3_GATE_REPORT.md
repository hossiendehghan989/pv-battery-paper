# گزارش STEP 3 — غربال site-year خارجی

**نتیجهٔ preflight: 0 site-year خارجی eligible از هدف حداقل ۳ است.** بنابراین گیت external-site هنوز باز است و هیچ پیش‌بینی، کنترل‌گر باتری، بازبهینه‌سازی، نتیجهٔ اقتصادی یا pooled inference در STEP 3 اجرا نشده است.

این اجرا فقط رجیستری نامزدها را طبق `research/STEP3_EXTERNAL_SITE_YEARS_PROTOCOL.md` اعتبارسنجی کرد. هر نامزد فقط وقتی eligible است که هر هفت گیت raw access، license/reuse، PV/load زوج‌شده، حداقل ۸٬۰۰۰ ساعت معتبر، واحدها، قرارداد زمان/aggregation و قیمت روز-بعد رسمیِ همان بازار صریحاً `pass` باشند. `fail` و `not_attempted` هر دو مانع‌اند؛ دادهٔ جانشین، شبیه‌سازی یا قیمت بازار دیگر استفاده نشده است.

| candidate | region | raw | license | PV+load | ≥8000h | units | time | same-market price | all pass | eligible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ptprosumer_madeira | Madeira Portugal | pass | pass | fail | pass | pass | pass | fail | false | 0 |
| opsd_household_de | South Germany | pass | pass | pass | pass | pass | pass | fail | false | 0 |
| nrel_rsf_2011 | Golden Colorado United States | pass | pass | pass | not_attempted | pass | not_attempted | fail | false | 0 |
| ausgrid_solar_home | New South Wales Australia | pass | pass | pass | not_attempted | not_attempted | not_attempted | fail | false | 0 |
| ukpn_pv | London United Kingdom | pass | pass | fail | not_attempted | not_attempted | not_attempted | pass | false | 0 |
| pecan_street | Austin Texas United States | pass | fail | pass | fail | pass | pass | pass | false | 0 |
| estonia_residential_2023 | Estonia | pass | pass | pass | not_attempted | pass | not_attempted | pass | false | 0 |

## تصمیم هر نامزد

- **ptprosumer_madeira** — گیت‌های برآورده‌نشده: `paired_pv_load;same_market_official_day_ahead_price`. Tested. Public CC BY 4.0 raw access and UTC/Watt metadata are documented, but the paired household signal is net-load/grid draw rather than gross load, which the protocol does not accept as a load substitute. Madeira has no evidenced same-market day-ahead auction price; mainland OMIE/MIBEL is structurally mismatched to an isolated island system. Evidence: `results/step3b/evidence/ptprosumer_madeira_candidate_audit.md`.
- **opsd_household_de** — گیت‌های برآورده‌نشده: `same_market_official_day_ahead_price`. Tested on downloaded raw files. DE_KN_residential6 has 8,760 unflagged nonnegative 2017 hourly PV/import/export records and gross load is derived as import + PV - export. However DE_LU_price_day_ahead is blank for all 8,760 2017 rows in the checksum-verified OPSD time-series file; the official SMARD HTTP path begins in October 2018 and direct ENTSO-E API access without a security token returned HTTP 401 Authentication failed. Evidence: `results/step3b/evidence/opsd_DE_LU_price_availability_by_year.json`.
- **nrel_rsf_2011** — گیت‌های برآورده‌نشده: `coverage_8000_valid_hourly;timestamp_aggregation;same_market_official_day_ahead_price`. Tested structural price gate: Golden Colorado lacks an official organized same-market day-ahead clearing-price series. Not attempted: the 470,556-byte CSV was not fully downloaded because the structural price failure already makes it ineligible; therefore valid-hour count and timestamp interval convention were not claimed. Evidence: `results/step3b/evidence/nrel_rsf_2011_candidate_audit.md`.
- **ausgrid_solar_home** — گیت‌های برآورده‌نشده: `coverage_8000_valid_hourly;units_semantics;timestamp_aggregation;same_market_official_day_ahead_price`. Tested structural price gate: AEMO next-day pre-dispatch is a forecast, not an official day-ahead market-clearing price. Not attempted: the 57 MB public mirror was not downloaded after this decisive failure, so site-level valid-hour counts, exact units and timezone/aggregation were not inferred. Evidence: `results/step3b/evidence/ausgrid_solar_home_candidate_audit.md`.
- **ukpn_pv** — گیت‌های برآورده‌نشده: `paired_pv_load;coverage_8000_valid_hourly;units_semantics;timestamp_aggregation`. Tested paired-signal failure: the public record describes PV/electrical monitoring rather than paired household load. Not attempted: the 821.6 MB archive was not downloaded because the paired-load failure already makes it ineligible; the stated 480-day span alone does not prove or disprove 8,000 valid hourly site observations. Evidence: `results/step3b/evidence/ukpn_pv_candidate_audit.md`.
- **pecan_street** — گیت‌های برآورده‌نشده: `license_reuse;coverage_8000_valid_hourly`. Tested. The public 10-home sample has paired 1-minute UTC kW PV/load and ERCOT DAM pricing, but covers only three days (at most 720 home-hours) and is listed with an Unknown license; broader Dataport use is license-bound. Evidence: `results/step3b/evidence/pecan_street_candidate_audit.md`.
- **estonia_residential_2023** — گیت‌های برآورده‌نشده: `coverage_8000_valid_hourly;timestamp_aggregation`. Not attempted: the public raw archive is 2.6 GB and was not downloaded, so post-cleaning valid-hour count and exact timestamp/hourly-aggregation contract were not inferred. Source-level access, CC BY 4.0, paired kW measurements and an official Estonia Nord Pool day-ahead API path were verified. Evidence: `results/step3b/evidence/estonia_residential_2023_candidate_audit.md`.

## مرز بسته‌بندی

فقط رجیستری، evidence متنی، کد و خروجی‌های کوچک این preflight در ZIP می‌آیند. هر دادهٔ خام نامزد باید زیر `data/external_sites/raw/` بماند و توسط packager و Git حذف می‌شود. این گزارش، یک شکست شفاف گیت است؛ آن را اعتبارسنجی چندسایتی یا عبور STEP 3 تفسیر نکنید.
