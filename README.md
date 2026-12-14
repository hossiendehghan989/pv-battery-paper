# PV–Battery Forecast Benchmark and Audit — Current Review Package

این پوشه نسخهٔ کاری بازبینی‌شدهٔ پروژه است. **entry point فعلی برای خواندن مقاله `paper/manuscript_final.md` است.** manuscript اصلی در `paper/manuscript_full_draft.md` عمداً دست‌نخورده باقی مانده و فایل‌های V2/V3/V4 تاریخی برای traceability نگه‌داری شده‌اند؛ آن‌ها نباید با شواهد جاری STEP 2b/2c/3b به‌عنوان یک اجرای واحد مخلوط شوند.

## وضعیت علمی جاری

این بسته یک benchmark/data-audit برای یک ساختمان و سال پرتغالی است، نه کنترل‌گر جدید، global optimum، verified bill saving یا ادعای برتری عمومی. STEP 2b/2c شامل forecast export فریز‌شده و diagnostics بازتولیدپذیر است. در افق‌های منتخب ۱، ۶، ۱۲ و ۲۴ ساعت، هر ۳۶ بررسی pooled پوشش ۵۰/۸۰/۹۰٪ در قاعدهٔ تجربی ±۳ واحد درصد قبول شد؛ این marginal pooled coverage است، نه conditional calibration یا تضمین آینده. PV-positive و exact-zero و high-outcome diagnostics محدودیت‌های مهم را آشکار می‌کنند.

غربال تاریخی STEP 3b تحت پروتکل پیشین **۰ site-year واجد شرایط از ۷ کاندیدای ثبت‌شده** یافت. re-screen نسخه‌دار ۱۴ دسامبر ۲۰۲۶، با شرط سال تقویمی کامل محلی، نیز **۰ از ۸** نامزد را واجدشرایط یافت. در FfE Customer 1، اعدادِ وابسته به اندازه‌گیری تا رفع تعارض provenance پذیرفته نمی‌شوند؛ پوشش و انطباق داده هنوز `not_attempted` است. برای Estonia 2023، دسترسی منبع، مجوز CC BY 4.0، سیگنال‌های paired با واحد kW و مسیر API رسمی Elering ثبت شده‌اند؛ آرشیو ۲٫۶ گیگابایتی دانلود نشده، بنابراین شمار ساعت معتبر `not_attempted` و timestamp/aggregation نامعتبر باقی مانده‌اند. هیچ benchmark خارجی گزارش نمی‌شود. OPSD با ۸٬۷۶۰ رکورد معتبر سیگنال و ۸٬۷۶۰ قیمت day-ahead خالی رد شد. λ=0.01 فقط پروکسیِ جریمهٔ throughput است؛ sweep یک حساسیت مدل‌شده است، نه هزینهٔ اندازه‌گیری‌شده یا اعتبارسنجی‌شدهٔ باتری Porto. هیچ external controller، pooled inference یا dependent-scenario stochastic MPC تکمیل نشده است. STEP 4 همچنان blocked است.

## اسناد اصلی

- مقالهٔ جاری: `paper/manuscript_final.md`
- راهنمای بازتولید خروجی‌های DOCX/PDF: `paper/export_pipeline.md`
- نسخهٔ قبلیِ اصلاح‌شده برای traceability: `paper/manuscript_revised.md`
- یادداشت تحویل نهایی: `revision/FINAL_DELIVERY_NOTE.md`
- قفل ادعاها: `revision/claims_lock.md`
- گزارش تخصصی فارسی: `revision/گزارش_تخصصی_و_اصلاحات.md`
- چک‌لیست نویسنده: `paper/author_completion_checklist.md`
- گیت‌های جاری: `paper/submission_gates.md`
- changelog نهایی: `revision/CHANGELOG_FINAL.md`
- audit provenance: `revision/audit_provenance.md`
- audit forecast: `revision/audit_forecast.md`
- audit physical: `revision/audit_physical.md`
- audit reproducibility: `results/revision/audit_reproducibility.md`

## بازتولیدپذیری (اجرا از ریشهٔ ریپو، فقط مسیر نسبی)

پیش‌نیاز: Python 3.12. وابستگی‌های علمی در `requirements.txt` پین شده‌اند و
`requirements.lock.txt` مجموعهٔ کاملِ حل‌شدهٔ همان محیط تست‌شده است
(بدون وابستگی اضافی). از یک checkout تمیز:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
make test smoke PYTHON=.venv/bin/python
```

در 2026-12-13، اجرای عمومی [GitHub Actions 49146216217](https://github.com/hossiendehghan989/pv-battery-paper/actions/runs/49146216217)
روی commit `dceedcdd` وابستگی‌های `requirements.lock.txt` را نصب کرد و با موفقیت
534 آزمون و smoke (`SMOKE_OK cells=18 origin=2023-01-08 00:00:00`) را گذراند؛
63 warning در 41.65 ثانیه ثبت شد. این نتیجه، suite دقیق lockfile را برای درخت
کد/آزمون آن commit تأیید می‌کند؛ commitهای بعدی فقط مستندات و خروجی‌های manuscript
را تغییر داده‌اند، نه کد یا آزمون‌ها. XML با 474 مورد و گزارش قدیمی 477-pass
به‌عنوان سابقه حفظ شده‌اند و نتیجهٔ جاری آزمون نیستند. اگر کد یا آزمون تغییر کند،
اجرای دقیق lockfile باید دوباره انجام شود. جزئیات در `paper/submission_gates.md`
آمده است؛ CI نیز روی هر push اجرا می‌شود.

بازحساب no-fit و auditها (فقط زیر `results/revision/` می‌نویسند، بدون
fetch خارجی و بدون refit):

```bash
make review-audit PYTHON=.venv/bin/python
.venv/bin/python src/revision_forecast_diagnostics.py
.venv/bin/python src/revision_physical_audit.py
.venv/bin/python src/revision_unit_plausibility.py
```

اسکریپت‌های revision دور 2026-12-12:

```bash
# دفتر کل قیمت OMIE 2023: 362 فایل روزانه را از manifest دوباره دانلود،
# hashها را verify و data/external/omie_2023_price_ledger.csv (8760 ردیف)
# + results/revision/omie_ledger_audit.md را بازسازی می‌کند.
# نیازمند شبکه؛ فایل‌های خام در --raw-dir کش می‌شوند (پیش‌فرض: ../omie_raw).
.venv/bin/python src/build_omie_ledger.py --raw-dir ../omie_raw

# آزمایش receding-horizon پیش‌بینی‌محور (چند دقیقه): پنج سیاست روی
# پنل 8569 ساعته؛ خروجی results/revision/receding_horizon_summary.csv با
# مجموع‌های پروکسی persistence=1446.19، adaptive q50=1461.34،
# scenario=1454.50، clairvoyant=1428.09 یورو.
.venv/bin/python src/revision_receding_horizon.py

# کمیت‌های plausibility واحد از data/cleaned_2023_hourly.csv؛
# خروجی results/revision/unit_plausibility.csv.
.venv/bin/python src/revision_unit_plausibility.py
```

خروجی‌های audit/diagnostic بازتولیدشده با artifacts کامیت‌شده
بایت‌به‌بایت یکسان‌اند (به‌جز `retrieved_utc` در
`omie_ledger_stats.json`). اجرای مجدد receding-horizon مجموع‌های
adaptive/scenario/clairvoyant را دقیق بازتولید می‌کند؛ مجموع persistence
به‌اندازهٔ €0.004 جابه‌جا می‌شود (جواب‌های بدیل LP در ساعات قیمت صفر) و
هیچ نتیجه‌ای عوض نمی‌شود.

## محدودیت‌های باز

واحد و معنای interval توان/انرژی (بستهٔ شواهد کامل، تأیید منبع باز)، قرارداد tariff و settlement، حداقل سه site-year خارجی واجد شرایط، extreme/OOD، هزینهٔ aging اختصاصی واحد، metadata نویسندگان و تأیید نهایی PDF باز هستند. نگاشت OMIE period/timezone/DST با دفتر کل ماشین‌خوان بسته شد و آزمایش receding-horizon پیش‌بینی‌محور اجرا شد؛ جزئیات و وضعیت هر گیت در `paper/submission_gates.md` است. بنابراین بسته هنوز **submission-ready اعلام نمی‌شود**.

## سیاست artifacts تاریخی

دادهٔ پاک‌شده و گزارش‌های audit برای اجرای فعلی حفظ شده‌اند. workbookهای Zenodo و فایل‌های خام روزانه OMIE در بستهٔ بازبینی بازتوزیع نشده‌اند و manifest آن‌ها در پروژه موجود است. نتایج اقتصادی و tie-break تاریخی V3 صرفاً برای traceability در مسیرهای تاریخی‌اند و نباید به‌عنوان شواهد جاری external validation یا bill saving نقل شوند.

## Repository structure

- `paper/` — manuscript (current entry point: `paper/manuscript_final.md`), cover-letter draft, author checklist, submission gates, and export guide.
- `data/` — cleaned hourly dataset, data-source notes, and external-site inputs/manifests.
- `figures/` — manuscript and diagnostic figures.
- `research/` — methods notes, literature/gap review, and step reports.
- `results/` — benchmark, forecast-diagnostic, audit, and gate outputs (CSV/JSON/logs), including `results/revision/`.
- `delivery_pdf/` — PDF delivery copies of the manuscript.
- `revision/` — final delivery note, claims lock, changelog, and audit reports.
- `src/` — analysis, benchmark, and audit scripts.
- `tools/` — checked manuscript export script.
- `tests/` — test suite for the analysis and packaging steps.
- `v5/` — v5 release package: reports, provenance/manifests, supplementary material, and external-research screening.
- `.github/workflows/` — CI workflow.
- Root files — `Makefile`, `requirements*.txt`, `PROJECT_CHECKLIST.md`, and historical changelogs.
