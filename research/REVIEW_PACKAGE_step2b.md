# REVIEW PACKAGE — STEP 2b

مدل نهایی adaptive CQR در تمام ۷۲ ترکیب متغیر/افق، هر سه پوشش ۵۰/۸۰/۹۰٪ را در ±۳ واحد درصد اسمی نگه داشته است. این فقط معیار تجربیِ درخواست‌شده روی ۸٬۵۹۲ ساعت مشترک است، نه تضمین آینده یا کالیبراسیون کل توزیع. STEP 1b پذیرفته شده و STEP 3 شروع نشده است.

## دقیقاً کدام فایل‌ها را باز کنید

همهٔ مسیرهای زیر نسبت به پوشهٔ ریشهٔ ZIP یعنی `solar_battery_project_v2/` هستند. ردیف‌های ۱ تا ۸ نتایج علمی را می‌دهند؛ بقیه روش، عدم نشت، آزمون و بازتولید را پوشش می‌دهند. لازم نیست نتایج قدیمی V1–V3 یا کل پوشه‌ها را باز کنید. نمودارهای REPORT به‌صورت محلی همراه آن هستند.

| ترتیب | مسیر دقیق فایل | دلیل بازکردن |
| --- | --- | --- |
| 1 | `results/step2b/REPORT.md` | نتیجه، verdict اصلی، تفاوت CRPS و MAE و محدودیت‌ها |
| 2 | `results/step2b/primary_calibration_verdicts.csv` | ۷۲ verdict اصلی متغیر/افق؛ هر سه پوشش و بیشترین اختلاف |
| 3 | `results/step2b/coverage_width.csv` | پوشش در برابر اسمی ۵۰/۸۰/۹۰، پهنا/sharpness برای همهٔ مدل‌ها |
| 4 | `results/step2b/calibration_verdicts.csv` | calibrated / not-calibrated همهٔ پنج مدل |
| 5 | `results/step2b/scores.csv` | CRPS دقیق، MAE، pinball_mean، سنجه‌های PIT برای هر افق |
| 6 | `results/step2b/quantile_reliability.csv` | pinball هر q=.05:.05:.95، reliability و tie |
| 7 | `results/step2b/pit_histogram.csv` | ۱۰ bin PIT برای هر متغیر/افق/مدل |
| 8 | `results/step2b/bootstrap_comparisons.csv` | CI جفت‌شدهٔ ۷/۱۴روزه در برابر persistence و 7-day mean |
| 9 | `research/STEP2B_METHODS.md` | روش دقیق، مرز اطلاعات، signed CQR، عدم تضمین عام، فرمان بازتولید |
| 10 | `results/step2b/manifest.json` | panel ثابت، پارامترها، seed، مدل‌ها، واحدها و عدم اجرای STEP 3 |
| 11 | `results/step2b/retraining_audit.csv` | ۱۵۶ رویداد واقعی، fit/cal counts، cutoff و hash اندیس‌ها |
| 12 | `results/step2b/issuance_audit.csv` | تعداد ۸٬۵۹۲ هر افق، مرز منابع، fallback، rank clips و ترمیم‌ها |
| 13 | `results/step2b/test_summary.json` | شمار واقعی test item از XML و تفکیک ماژول‌ها |
| 14 | `results/step2b/tests.log` | خروجی کامل pytest، نتیجه و هشدارها |
| 15 | `results/step2b/tests.xml` | مدرک machine-readable تمام test caseها؛ نه تخمین تعداد |
| 16 | `results/step2b/run.log` | پیشرفت واقعی background تا completion، بدون صرفاً ادعای اجرا |
| 17 | `results/step2b/checkpoints/pv_history.jsonl` | checkpointهای PV با زمان UTC، اندازه و SHA-256 |
| 18 | `results/step2b/checkpoints/load_history.jsonl` | checkpointهای load با زمان UTC، اندازه و SHA-256 |
| 19 | `results/step2b/checkpoints/price_history.jsonl` | checkpointهای price با زمان UTC، اندازه و SHA-256 |
| 20 | `results/step2b/pv_completion.json` | اتمام PV و hash forecast/daily-score حذف‌شده از ZIP |
| 21 | `results/step2b/load_completion.json` | اتمام load و hash forecast/daily-score حذف‌شده از ZIP |
| 22 | `results/step2b/price_completion.json` | اتمام price و hash forecast/daily-score حذف‌شده از ZIP |
| 23 | `src/step2b_core.py` | ۲۹ ویژگی علّی، fit split، CQR، CRPS، pinball و PIT |
| 24 | `src/step2b_run.py` | موتور rolling-origin، maturity، model-version و background checkpoint |
| 25 | `tests/test_step2b_core.py` | آزمون هر ویژگی و زمان‌بندی، سنجه‌ها و refit |
| 26 | `tests/test_step2b_artifacts.py` | هر بازآموزی واقعی، هر panel و future-poison موتور |
| 27 | `requirements.step2b.lock.txt` | وابستگی‌های دقیقِ اجرای آزمایش و تست |
| 28 | `data/MODELING_INPUT_step2b.md` | ورودی مشتق‌شده، حذف ستون‌های خام و ثابت‌ماندن hash سری مدل |
| 29 | `results/v4/STEP1B_REPORT.md` | گزارش تاریخی fetch-external؛ STEP 1b پذیرفته‌شده، نه STEP 2 |
| 30 | `src/step2b_report.py` | بازتولید گزارش و نمودارها از جدول و XML واقعی |
| 31 | `results/step2b/artifact_manifest.csv` | اندازه و SHA-256 فایل‌های گام برای کنترل یکپارچگی |

## تعداد واقعی آزمون و مرز ZIP

460 تست اجراشده و موفق، بدون failure/error/skip؛ مرجع شمارش `tests.xml` است. آزمون‌ها با دادهٔ واقعی پروژه اجرا شده‌اند؛ fixtureهای عددیِ مصنوعی فقط unit test هستند و دادهٔ پژوهش نیستند. ورودی مشتق‌شدهٔ `data/cleaned_2023_hourly.csv` برای بازتولید نگه داشته شده، ولی هیچ workbook یا سری OMIE خام، sample خام، ستون خام تکراری یا فایل restart/model pickle در ZIP نیست.

Forecastهای per-target حجیم، مدل‌های fitted و daily-score runtime حذف شده‌اند تا ZIP زیر ۲۵ MB بماند؛ SHA-256 آن‌ها در completionها و کد ساخت آن‌ها موجود است. تمام جدول‌های per-variable/per-horizon در بسته موجودند. فرمان اصلی بازتولید و ادامه از checkpoint در METHODS آمده است. قبل از تفسیر جدول‌ها، فرق مدل نقطه‌ای Dirac، signed CQR، پوشش inclusive و PIT تصادفی‌شده را در همان فایل بخوانید.

## STEP 2c and STEP 3 addendum

For the accepted follow-up review, open `results/step2c/STEP2C_ADDENDUM.md`, `results/step2c/primary_quantile_forecasts_h01_h06_h12_h24.csv.gz`, `results/step2c/pv_positive_zero_coverage.csv`, `results/step2c/primary_calibration_verdicts_step2c.csv`, `results/step2c/primary_pit_ks_selected_horizons.csv`, and `results/step2c/reproduction_hashes.json`. STEP 2c is post-processing of the frozen adaptive-CQR forecasts; the separate hash audit controls whether regenerated arrays are byte-identical, and no `.npz` is packaged. The daylight/night labels are outcome-conditioned PV-positive/zero proxies; exact zeros are included by the inclusive interval boundary rule. For STEP 3, read `research/STEP3_EXTERNAL_SITE_YEARS_PROTOCOL.md` and `results/step3/STEP3_GATE_REPORT.md`: the preflight found zero eligible external site-years, so no external forecast/controller/optimization/inference was run.
