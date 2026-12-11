# گزارش ممیزی بازتولیدپذیری محاسباتی

## دامنه و روش

این ممیزی فقط **بازتولیدپذیری محاسباتی** را بررسی کرد. هیچ refit کامل forecast، اجرای مجدد ۱۸ سلول ablation، دریافت دادهٔ خام خارجی، اعتبارسنجی aging، پیاده‌سازی stochastic MPC، یا ادعای اعتبارسنجی بیرونی انجام نشد. artifactهای عددی موجود read-only در نظر گرفته شدند و هیچ داده یا عدد تاریخی برای بهتر کردن نتیجه تغییر نکرد.

محیط از پیش موجود `/home/ubuntu/article_review/venv/bin/python` بود و نصب/ارتقای package انجام نشد. اجرای آزمون از ریشهٔ working copy زیر انجام شد:

`/home/ubuntu/article_review/solar_battery_project_final`

نسخه‌های کلیدی در `results/revision/environment_versions.txt` ثبت شده‌اند: Python 3.12.3، NumPy 2.5.4، pandas 3.1.0، SciPy 1.18.1، matplotlib 3.11.2، Pyomo 6.10.1، HiGHS bindings 1.15.1، pytest 9.1.1، LightGBM 4.7.0، scikit-learn 1.9.1 و threadpoolctl 3.7.0. وابستگی‌های اعلامی در `requirements.txt` و قفل کامل در `requirements.lock.txt` موجودند.

## نتیجهٔ آزمون کامل

فرمان کامل زیر واقعاً اجرا شد:

```bash
/home/ubuntu/article_review/venv/bin/python -m pytest -q tests \
  --junitxml=results/revision/full_tests.xml
```

نتیجهٔ fresh:

- **۴۷۴ passed**
- **۰ failed، ۰ error، ۰ skipped**
- **۶۰ warning**
- زمان اجرای target نهایی `make review-audit`: **۴۲٫۰۹ ثانیه**

خروجی‌ها در این دو فایل ثبت شده‌اند:

- `results/revision/full_tests.log`
- `results/revision/full_tests.xml`

۶۰ warning، هشدار API مربوط به pandas در `src/step2b_core.py` هستند (`dayofweek` و `dayofyear` که deprecated اعلام شده‌اند). این هشدارها failure نیستند و در این ممیزی به کد عددی دست زده نشد.

علاوه بر pytest، بررسی syntax/bytecode با فرمان زیر نیز موفق بود:

```bash
/home/ubuntu/article_review/venv/bin/python -m compileall -q src tests
```

## تغییرات محدود و غیرمخرب

دو target بازبینی به `Makefile` اضافه شد:

```bash
make review-test PYTHON=/home/ubuntu/article_review/venv/bin/python
make review-audit PYTHON=/home/ubuntu/article_review/venv/bin/python
```

`review-test` فقط `results/revision/full_tests.log` و `results/revision/full_tests.xml` را می‌نویسد. `review-audit` همین آزمون را اجرا می‌کند، سپس compile و zero failure/error/skip بودن JUnit را بررسی می‌کند. این targetها forecasting، optimization، external fetch، packaging یا pipelineهای تاریخی `all`، `ablation`، `step2b` و `step3b` را فراخوانی نمی‌کنند.

مستند انگلیسی روش و نتیجه در `results/revision/REPRODUCIBILITY.md` نوشته شد. هیچ اصلاح کد علمی یا تغییر عددی لازم تشخیص داده نشد؛ بنابراین test جدیدی برای defect فرضی یا alteration تاریخی اضافه نشد.

## بررسی مسیرها و نام پوشه

آزمون‌ها root را با `Path(__file__).resolve().parents[1]` به‌دست می‌آورند و به basename تاریخی `solar_battery_project_v2` وابسته نیستند. source moduleها نیز root را از محل فایل خود تعیین می‌کنند. در نتیجه جابه‌جایی working copy فعلی به نام `solar_battery_project_final` failure ایجاد نکرد و نیازی به workaround برای پنهان‌کردن خطا وجود نداشت.

کد packaging در `src/v4_package_zip.py` از root resolve‌شده استفاده می‌کند و در آزمون‌های موجود، exclusionهای cache، virtual environment، raw external input، nested ZIP و سایر payloadهای ممنوع را رعایت کرد. در این کار ZIP نهایی تولید نشد؛ مسئولیت آن با مرحلهٔ تحویل اصلی است.

## ورودی و محدودیت نتیجه

hash ورودی canonical بررسی‌شده:

`data/cleaned_2023_hourly.csv` — `7e5a418be422b4a28d65a36e24c49ebc64e6db0f956828238f982a3ca1cc5878`

manifest موجود `results/revision/physical_input_manifest.csv` مسیر و hash خروجی‌های عددی فیزیکی را ثبت می‌کند. نتیجهٔ این ممیزی فقط می‌گوید که suite آزمون و قراردادهای محاسباتی موجود در محیط pinned قابل اجرای موفق‌اند؛ این به‌تنهایی معادل refit کامل، تأیید دادهٔ بیرونی، aging validation، stochastic MPC یا ادعای تعمیم علمی نیست. این محدودیت‌ها عمداً حفظ شدند.

## جمع‌بندی کارشناسی

برای دامنهٔ مجاز این task، وضعیت reproducibility **قبول** است: full suite بدون failure/error/skip گذشت، compile نیز موفق بود، وابستگی‌ها و مسیر اجرا ثبت شدند، و نقص کدنویسی عینی که نیازمند patch حداقلی باشد مشاهده نشد. تنها مورد قابل پیگیری آینده، جایگزینی accessorهای deprecated pandas در `step2b_core.py` است؛ این مورد در این review اصلاح نشد، چون خروجی‌های عددی تاریخی نباید تغییر کنند و اکنون مانع اجرای آزمون نیست.
