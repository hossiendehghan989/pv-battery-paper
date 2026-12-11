# PV–Battery Forecast Benchmark and Audit — Current Review Package

این پوشه نسخهٔ کاری بازبینی‌شدهٔ پروژه است. **entry point فعلی برای خواندن مقاله `paper/manuscript_final.md` است.** manuscript اصلی در `paper/manuscript_full_draft.md` عمداً دست‌نخورده باقی مانده و فایل‌های V2/V3/V4 تاریخی برای traceability نگه‌داری شده‌اند؛ آن‌ها نباید با شواهد جاری STEP 2b/2c/3b به‌عنوان یک اجرای واحد مخلوط شوند.

## وضعیت علمی جاری

این بسته یک benchmark/data-audit برای یک ساختمان و سال پرتغالی است، نه کنترل‌گر جدید، global optimum، verified bill saving یا ادعای برتری عمومی. STEP 2b/2c شامل forecast export فریز‌شده و diagnostics بازتولیدپذیر است. در افق‌های منتخب ۱، ۶، ۱۲ و ۲۴ ساعت، هر ۳۶ بررسی pooled پوشش ۵۰/۸۰/۹۰٪ در قاعدهٔ تجربی ±۳ واحد درصد قبول شد؛ این marginal pooled coverage است، نه conditional calibration یا تضمین آینده. PV-positive و exact-zero و high-outcome diagnostics محدودیت‌های مهم را آشکار می‌کنند.

STEP 3b یک گیت external-site بود و **۰ site-year واجد شرایط** یافت. OPSD با ۸٬۷۶۰ رکورد معتبر سیگنال، ۸٬۷۶۰ قیمت day-ahead خالی داشت و رد شد. هیچ external controller، pooled inference، sourced aging validation یا dependent-scenario stochastic MPC تکمیل نشده است. STEP 4 همچنان blocked است.

## اسناد اصلی

- مقالهٔ جاری: `paper/manuscript_final.md`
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

## شواهد بازتولیدپذیری

اجرای نهایی `make review-audit PYTHON=/home/ubuntu/article_review/venv/bin/python` شامل ۴۷۴ آزمون موفق، صفر failure/error/skip و ۶۰ warning است. برای بازحساب no-fit:

```bash
cd /home/ubuntu/article_review/solar_battery_project_final
make review-audit PYTHON=/home/ubuntu/article_review/venv/bin/python
/home/ubuntu/article_review/venv/bin/python src/revision_forecast_diagnostics.py
/home/ubuntu/article_review/venv/bin/python src/revision_physical_audit.py
```

خروجی‌های جدید review فقط زیر `results/revision/` نوشته می‌شوند. hash ورودی canonical، نسخهٔ محیط و JUnit در همان مسیر ثبت شده‌اند.

## محدودیت‌های باز

واحد و معنای interval توان/انرژی، نگاشت رسمی OMIE period/timezone/DST، قرارداد tariff و settlement، حداقل سه site-year خارجی واجد شرایط، مدل aging منبع‌دار، stochastic MPC وابسته، extreme/OOD، metadata نویسندگان و تأیید نهایی PDF باز هستند. بنابراین بسته **submission-ready اعلام نمی‌شود**. نسخهٔ ZIP نهایی خارج از ریشهٔ پروژه تولید شده و با `unzip -t` بررسی شده است.

## سیاست artifacts تاریخی

دادهٔ پاک‌شده و گزارش‌های audit برای اجرای فعلی حفظ شده‌اند. workbookهای Zenodo و فایل‌های خام روزانه OMIE در بستهٔ بازبینی بازتوزیع نشده‌اند و manifest آن‌ها در پروژه موجود است. نتایج اقتصادی و tie-break تاریخی V3 صرفاً برای traceability در مسیرهای تاریخی‌اند و نباید به‌عنوان شواهد جاری external validation یا bill saving نقل شوند.

## Repository structure

- `paper/` — manuscript (current entry point: `paper/manuscript_final.md`), cover-letter draft, author checklist, and submission gates.
- `data/` — cleaned hourly dataset, data-source notes, and external-site inputs/manifests.
- `figures/` — manuscript and diagnostic figures.
- `research/` — methods notes, literature/gap review, and step reports.
- `results/` — benchmark, forecast-diagnostic, audit, and gate outputs (CSV/JSON/logs), including `results/revision/`.
- `delivery_pdf/` — PDF delivery copies of the manuscript.
- `revision/` — final delivery note, claims lock, changelog, and audit reports.
- `src/` — analysis, benchmark, and audit scripts.
- `tests/` — test suite for the analysis and packaging steps.
- `v5/` — v5 release package: reports, provenance/manifests, supplementary material, and external-research screening.
- `.github/workflows/` — CI workflow.
- Root files — `Makefile`, `requirements*.txt`, `PROJECT_CHECKLIST.md`, and historical changelogs.
