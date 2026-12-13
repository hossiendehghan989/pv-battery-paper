# REVIEW PACKAGE — STEP 3b: اعتبارسنجی واقعی external site-year

**نتیجهٔ علمی STEP 3b: ۰ site-year خارجی از هدف حداقل ۳ site-year همهٔ هفت گیت را گذراند.** بنابراین هیچ ۱۸-cell ablation، کنترل‌گر stateful، rolling-percentile یا two-parameter baseline، bootstrap سایت، inference خوشه‌ای pooled یا آزمون tie-break اجرا نشده است. این امتناع از مدل‌سازی یک نتیجهٔ عمدیِ گیت است، نه یک داده یا قیمت جایگزین.

## OPSD Household Data: اجرای واقعی روی فایل‌های خام

فایل رسمی `household_data_60min_singleindex.csv` از release `2020-04-15` با HTTP 200 دریافت شد: 15,654,559 بایت و SHA-256 برابر `15956440b27465686eae2abf5895cbc3dab80f934a891bcb2f4f944428e97d60`. فایل رسمی `time_series_60min_singleindex.csv` از release `2020-10-06` نیز با HTTP 200 دریافت و با checksum منتشرشده تطبیق داده شد: 130,339,665 بایت و SHA-256 برابر `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8`. هر دو فایل فقط زیر `data/external_sites/raw/` هستند و در ZIP یا Git وارد نشده‌اند. لاگ URL، status، bytes، hash و خطاهای کوشش قیمت در `results/step3b/evidence/price_source_attempts.jsonl` ثبت شده است.

در household file، `DE_KN_residential6` در سال UTC 2017 انتخاب شد. پس از حذف هر ردیفی که یکی از `grid_import`، `grid_export` یا `pv` آن گمشده، نامتناهی، منفی یا در ستون `interpolated` پرچم‌دار بود، **8,760/8,760** ساعت باقی ماند. هیچ UTC تکراری یا gap ساعتی در فایل کامل وجود نداشت و هر `cet_cest_timestamp` با تبدیل offset-aware دقیقاً همان instant ستون `utc_timestamp` بود. تغییرهای CET/CEST در فایل خام مشاهده شد، اما کل join و grid ساعتی با UTC انجام شد؛ بنابراین هیچ index ساده‌شدهٔ CET، DST را دوبار یا حذف نکرد.

OPSD این فیلدها را energy در kWh برای دورهٔ شروع‌شونده در timestamp معرفی می‌کند، نه kW لحظه‌ای. **grid import، load ناخالص نیست.** برای residential6 تنها معنای قابل‌دفاع این است: `gross load = grid_import + PV − grid_export`. ممیزی خام، هیچ gross-load منفی برای این site-year پیدا نکرد. در یک دورهٔ یک‌ساعته، kWh دوره و average kW از نظر عددی هم‌مقدارند، ولی این گزارش این هم‌ارزی را فقط برای قرارداد کنترل ساعتی بیان می‌کند و واحد خام را به‌اشتباه kW نمی‌نامد. [1] [2]

## گیت قیمت OPSD: آزمون شد و رد شد

متادیتای OPSD ستون `DE_LU_price_day_ahead` را «day-ahead spot price for DE-LU (bidding zone) in EUR» با source `ENTSO-E Transparency` تعریف می‌کند. قرارداد رسمی ENTSO-E برای A44، currency را EUR و `price_Measure_Unit` را MWh تعریف می‌کند؛ پس اگر سری موجود بود، تبدیل شفاف هزینه `EUR/MWh ÷ 1000 = EUR/kWh` بود، نه یک تبدیل ضمنی. [3] [4]

اما در فایل واقعیِ checksum-verified OPSD، برای سال 2017 دقیقاً `0` قیمت متناهی و `8760` مقدار خالی از `8760` ساعت وجود دارد. بنابراین even though household side is complete, قیمت ساعتی قابل‌استفاده‌ای برای همان site-year وجود ندارد. تاریخچهٔ رسمی SMARD نیز صراحتاً می‌گوید zone مشترک Germany–Austria–Luxembourg تا اکتبر 2018 برقرار بود؛ index عمومی تأییدشدهٔ SMARD 4169 از همان اکتبر 2018 شروع می‌شود و 2017 را نمی‌دهد. آزمون مستقیم ENTSO-E A44 بدون security token با HTTP 401 و پیام `Authentication failed.` پایان یافت. فایل OPSD time-series نیز attribution دارد ولی در `datapackage.json` آن `licenses` object ندارد؛ این گزارش raw price را بازنشر نمی‌کند. [5] [6]

پس گیت ۷ OPSD `fail` است: هیچ سری رسمی، آزاد و بازتولیدپذیرِ دارای مقادیر ساعتی برای همان site-year در این اجرا به‌دست نیامد. استفاده از قیمت SMARD 2018/2019، OMIE، retail tariff یا price ساختگی نقض پروتکل بود.

## ماتریس گیت‌های STEP 3b

`not_attempted` به‌معنای «دلیل صریح ثبت شده و گیت pass نیست» است؛ دیگر هیچ status با عنوان `unverified` در رجیستری نیست.

| candidate | region | raw | license | PV+load | ≥8000h | units | time | same-market price | all pass | eligible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ptprosumer_madeira | Madeira Portugal | pass | pass | fail | pass | pass | pass | fail | false | 0 |
| opsd_household_de | South Germany | pass | pass | pass | pass | pass | pass | fail | false | 0 |
| nrel_rsf_2011 | Golden Colorado United States | pass | pass | pass | not_attempted | pass | not_attempted | fail | false | 0 |
| ausgrid_solar_home | New South Wales Australia | pass | pass | pass | not_attempted | not_attempted | not_attempted | fail | false | 0 |
| ukpn_pv | London United Kingdom | pass | pass | not_attempted | not_attempted | not_attempted | not_attempted | not_attempted | false | 0 |
| pecan_street | Austin Texas United States | pass | fail | pass | fail | pass | pass | pass | false | 0 |
| estonia_residential_2023 | Estonia | pass | pass | pass | not_attempted | pass | not_attempted | pass | false | 0 |

## تصمیم هر نامزد

- **PTProsumer Madeira:** raw access، CC BY، coverage گزارش‌شده و UTC/Watt مستند است، اما signal مصرف، net-load/grid draw است نه gross household load. افزون بر آن، Madeira سامانه‌ای ایزوله است و OMIE/MIBEL mainland قیمت هم‌بازار آن نیست؛ گیت paired-load و price هر دو fail هستند. [7] [8]
- **OPSD Household Data:** این تنها نامزدی بود که با فایل‌های واقعی دانلود و پاک‌سازی شد. residential6/2017 از نظر data-side شش گیت را گذراند، ولی 8,760 price blank گیت قیمت را fail کرد.
- **NREL RSF 2011:** دسترسی، CC BY و PV/load measured مستند است؛ Golden Colorado مسیر official organized day-ahead clearing-price هم‌بازار ندارد. coverage و time `not_attempted` هستند، چون CSV کامل بعد از این شکست ساختاری دانلود نشد.
- **Ausgrid:** mirror عمومی، CC BY و paired signals مستند است، ولی NEM pre-dispatch forecast است نه price clearing روز-بعد. سه گیت داده‌ای `not_attempted` با دلیل هستند، زیرا archive بعد از شکست ساختاری قیمت دانلود نشد.
- **UKPN:** Ofgem documents net import/export at 10 of 10 customer-premises sites, generation at 6 of 10, and defines customer consumption as their sum; this supports potential gross-load derivation but does not verify archive-level site/time pairing. The 2013–14 London period is geographically and temporally separate from Porto 2023, but method-compatible hourly inputs and an official same-year GB day-ahead series remain unverified. NESO describes its current price portal as five-year rolling. Pairing, coverage, units, time, and same-year price are therefore `not_attempted`; the candidate remains ineligible. [9] [10]
- **Pecan Street:** sample عمومی سه‌روزه paired UTC kW و ERCOT DAM دارد، ولی حداکثر 720 home-hour است و license آن `Unknown` است؛ coverage و reuse fail هستند.
- **Estonia 2023:** access، CC BY، paired kW و Nord Pool price path مستند است. archive 2.6 GB برای شمارش valid-hour و audit زمان دانلود نشد، پس آن دو گیت صریحاً `not_attempted` هستند.

## خروجی‌هایی که عمداً اجرا نشدند

| خروجی درخواست‌شده | وضعیت | دلیل دقیق |
| --- | --- | --- |
| 18-cell ablation برای هر site-year pass | اجرا نشد | eligible site-year = 0 |
| stateful / rolling-percentile / two-parameter baselines | اجرا نشد | بدون price gate pass، هزینه‌سازی غیرمجاز است |
| block bootstrap per site | اجرا نشد | هیچ trajectory واجد شرایطی وجود ندارد |
| pooled clustered inference | اجرا نشد | صفر cluster واجد شرایط؛ حتی با یک site هم inference خوشه‌ای قابل‌برآورد نبود |
| ≥5 tie-break variants در key cells | اجرا نشد | هیچ key cell مجاز برای solve وجود ندارد |

## STEP 4

STEP 4 شروع نشد و `results/step4/STEP4_BLOCKED.md` علت را ثبت می‌کند: در مخزن تعریف عملیاتی جداگانه‌ای برای STEP 4 وجود ندارد و gate prerequisite حداقل سه site-year واجد شرایط نیز برقرار نیست. ساختن STEP 4 یا ساختن نتیجهٔ کنترل/اقتصادی در این وضعیت، خارج از مجوز و ناقض پروتکل بود.

## QA

آخرین اجرای suite کامل در `results/step3b/full_tests.xml` ثبت شده است: `474` test، `0` failure، `0` error و `0` skip. hash فایل JUnit: `a0524516f9b4c0d08541458dfca6415f2e3f7e0e45be2f04b3ba7774ae54e9c9`.

## بازتولید و مرز بسته‌بندی

```bash
.venv-step3b/bin/python src/step3b_prepare_opsd.py --prepare
.venv-step3b/bin/python src/step3b_finalize.py
.venv-step3b/bin/python -m pytest -q tests
```

فرمان نخست در وضعیت صحیح کنونی باید با خطای controlledِ «8,760 missing price timestamps» متوقف شود؛ این failure evidence است، نه دستور برای fill. فرمان دوم hash، coverage و logs را بازاعتبارسنجی می‌کند و گزارش/ماتریس را می‌نویسد. دادهٔ raw در `data/external_sites/raw/`، محیط مجازی و فایل‌های موقت توسط packager حذف می‌شوند.

**References**

[1]: https://data.open-power-system-data.org/household_data/2020-04-15/README.md "OPSD Household Data README"
[2]: https://data.open-power-system-data.org/household_data/2020-04-15/datapackage.json "OPSD Household Data package metadata"
[3]: https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json "OPSD Time Series package metadata"
[4]: https://www.entsoe.eu/fileadmin/user_upload/_library/resources/Transparency/MoP%20Ref08%20-%20EMFIP-4-transmission-market-document-V3R0-2014-01-24.pdf "ENTSO-E Transmission Process Implementation Guide"
[5]: https://www.smard.de/page/en/wiki-article/5884/5976/wholesale-prices "SMARD Wholesale Prices"
[6]: https://transparency.entsoe.eu/content/static_content/Static%20content/web%20api/Guide.html "ENTSO-E Transparency Platform API access page"
[7]: https://osf.io/9xs3a/overview "PTProsumer OSF project"
[8]: https://clean-energy-islands.ec.europa.eu/system/files/2023-12/CE4EUI_100%25%20RES_EEM-Madeira-final.pdf "Madeira isolated electricity system briefing"
[9]: https://www.ofgem.gov.uk/ofgem-publications/93938/pvtoolcdrfinal-pdf "Ofgem UKPN PV monitoring project final report, Table 4"
[10]: https://www.neso.energy/data-portal/day-ahead-power-exchange-prices-nordpool "NESO Day-Ahead Power Exchange prices (Nord Pool)"
