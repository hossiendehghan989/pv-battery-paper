# نتیجهٔ STEP 2b — پیش‌بینی احتمالاتی و کالیبراسیون

**تمام ۷۲ ترکیب متغیر/افقِ مدل نهایی adaptive CQR معیار درخواستی را گذرانده‌اند:** در هر ترکیب، پوشش inclusive هر سه سطح ۵۰/۸۰/۹۰٪ داخل ±۳ واحد درصد از مقدار اسمی است. مجموعاً ۲۱۶ بررسی پوشش انجام شده است. این verdict فقط معیار تجربی روی ساعت‌های مشخص این بسته است؛ کالیبراسیون شرطی، کل توزیع یا دورهٔ آینده را تضمین نمی‌کند.

| variable | horizons | calibrated | max_abs_error_pp |
| --- | --- | --- | --- |
| pv | 24 | 24 | 2.525605 |
| load | 24 | 24 | 1.324488 |
| price | 24 | 24 | 1.231378 |

## تحویل و دامنه

STEP 1b، یعنی fetch-external، پذیرفته و از STEP 2 جدا شده است. **STEP 3 شروع نشده است.** هیچ نتیجهٔ اقتصادی تازه، کنترل‌گر باتری یا stochastic MPC از این ارزیابی استخراج نشده است. پوشش ضعیف و conformal قبلی V3 مبنای این verdict نیستند و صرفاً آرشیو تاریخی باقی مانده‌اند.

برای هر مدل و هر افق، اهداف دقیقاً همان ۸٬۵۹۲ ساعت `2023-01-08 00:00` تا `2023-12-31 23:00` هستند. آخرین ساعت مشاهده‌شده برای هدف t و افق h، `o=t-h` است. بنابراین 618,624 پیش‌بینی متغیر/افق/هدف برای هر مدل، و 3,093,120 مورد برای پنج مدل وجود دارد. جدول‌ها هیچ target padding یا کاهش نمونه در افق‌های بلند ندارند.

![خطای پوشش بر حسب واحد درصد](../../figures/step2b/coverage_error_heatmap.png)

## سنجه‌ها و مقایسه‌های واقعی

هر پنج مدل، یعنی persistence، میانگین هفت‌روزه، empirical ساعت×فصل، boosted quantile و adaptive CQR روی همان panel ارزیابی شده‌اند. `coverage_width.csv` دارای ۱٬۰۸۰ ردیف مدل/متغیر/افق/سطح است. `scores.csv` دارای ۳۶۰ ردیف، `quantile_reliability.csv` دارای ۶٬۸۴۰ ردیف برای هر ۱۹ q از ۰٫۰۵ تا ۰٫۹۵، و `pit_histogram.csv` دارای ۳٬۶۰۰ ردیف bin است. verdict تمام مدل‌ها در `calibration_verdicts.csv` و verdict اصلی در `primary_calibration_verdicts.csv` قرار دارد.

جدول زیر میانگین سنجه‌ها روی ۲۴ افق را نشان می‌دهد؛ سنجه‌ها و CI هر افق در CSV اصلی موجودند. واحد CRPS، MAE و پهنا برای توان همان kW با مقیاس کاریِ قبلی و برای قیمت EUR/kWh است.

| variable | model | crps | mae_q50 | width80 |
| --- | --- | --- | --- | --- |
| pv | persistence | 0.176997 | 0.176997 | 0.000000 |
| pv | seven_day_mean | 0.171230 | 0.171230 | 0.000000 |
| pv | adaptive_cqr | 0.158636 | 0.210998 | 0.690544 |
| load | persistence | 0.508339 | 0.508339 | 0.000000 |
| load | seven_day_mean | 0.568159 | 0.568159 | 0.000000 |
| load | adaptive_cqr | 0.387983 | 0.502983 | 1.786907 |
| price | persistence | 0.019189 | 0.019189 | 0.000000 |
| price | seven_day_mean | 0.022357 | 0.022357 | 0.000000 |
| price | adaptive_cqr | 0.015338 | 0.020769 | 0.072188 |

کاهش CRPS نسبت به دو baseline نقطه‌ای، به معنای کاهش همهٔ خطاهای نقطه‌ای نیست. به‌خصوص MAE میانهٔ CQR برای PV و price از persistence بیشتر است؛ مزیت توزیعی را نباید به برتری عمومی پیش‌بینی نقطه‌ای یا صرفه‌جویی باتری تبدیل کرد. مقایسهٔ پهنای صفر مدل‌های Dirac با interval احتمالاتی نیز به‌تنهایی سنجهٔ کیفیت نیست. CQR برای PV ممکن است CRPS را نسبت به boosted خام اندکی بدتر کند؛ جدول کامل هر دو را بدون حذف نتیجه نشان می‌دهد.

`bootstrap_comparisons.csv` شامل ۳۲٬۲۵۶ اختلاف score با دو baseline است: بلوک ۷ و ۱۴ روزه، ۱٬۰۰۰ replicate، CI جفت‌شدهٔ percentile ۹۵٪، ۳۵۸ روز کامل. علامت اختلاف `model-baseline` برای CRPS، MAE و pinball منفی به نفع مدل است. شمار افق‌هایی که اختلاف CRPS مدل نهایی منفی است و CI کاملاً زیر صفر دارد در جدول زیر آمده است؛ این CIهای نقطه‌ای تصحیح چندگانگی ندارند.

| variable | baseline | block_days | negative_point_differences | ci95_entirely_below_zero |
| --- | --- | --- | --- | --- |
| load | persistence | 7 | 24 | 24 |
| load | persistence | 14 | 24 | 24 |
| load | seven_day_mean | 7 | 24 | 24 |
| load | seven_day_mean | 14 | 24 | 24 |
| price | persistence | 7 | 24 | 24 |
| price | persistence | 14 | 24 | 24 |
| price | seven_day_mean | 7 | 24 | 24 |
| price | seven_day_mean | 14 | 24 | 24 |
| pv | persistence | 7 | 24 | 17 |
| pv | persistence | 14 | 24 | 1 |
| pv | seven_day_mean | 7 | 24 | 0 |
| pv | seven_day_mean | 14 | 24 | 0 |

## reliability، PIT و محدودیت تعبیر کالیبراسیون

![Reliability و PIT](../../figures/step2b/reliability_pit.png)

Reliability شامل هر دو فراوانی `actual<q_forecast` و `actual<=q_forecast` و جرم tie است. PIT از همان توزیع piecewise-linear inverse-CDF محاسبه می‌شود؛ در اتم‌ها randomization با seed ثابت دارد. پوشش intervalها همچنان inclusive و بدون randomization است. عبور از گیت پوشش به معنای uniform بودن تمام PITها نیست. اتم صفر PV، clipping فیزیکی و nesting می‌توانند تفاوت مهمی میان پوشش مرکزی و کالیبراسیون کل توزیع ایجاد کنند. KS-distance فقط توصیفی است و p-value مبتنی بر IID ندارد.

CRPS انتگرال دقیق inverse-CDF خطی میان qهای .05 تا .95 با tailهای انتهایی ثابت است، نه تقریب سه‌کوانتایلی. جزئیات، فرمول‌ها، hyperparameterهای ثابت و مرزهای اطلاعاتی در `research/STEP2B_METHODS.md` مستند است. هیچ پارامتر یا verdict با گزینش پسینی بر اساس این نتایج تنظیم نشده است.

## بازآموزی، checkpoint و آزمون‌ها

هر متغیر ۵۲ رویداد زمان‌بندی بازآموزی دارد: دو cold-start و ۵۰ fit موفق. مجموعاً ۱۵۶ رویداد و 2,850 مدل کوانتایل fitted ثبت شده است. fit و split-calibration از نظر target جدا هستند و آخرین برچسب fit پیش از یا برابر مبدأ تاریخی **هر** پیش‌بینی calibration است. نسخهٔ جدید scoreهای دیررس نسخهٔ قدیمی را وارد buffer خود نمی‌کند؛ feedback نهایی فقط پس از مشاهدهٔ هدف اعمال می‌شود. تعداد fallbackها، rank clipping و ترمیم جفت‌های interval در `issuance_audit.csv` آمده است. rank clipping و alpha clipping، سیاست bounded CQR هستند و تضمین عام conformal از آن‌ها ادعا نمی‌شود.

سه worker محدود اجرا شدند؛ checkpointهای هفتگی اتمی دارای SHA-256 و زمان UTC هستند. `run.log`، سه history JSONL و manifest اتمام هر متغیر در بسته وجود دارند. runtimeهای fitted و forecastهای ساعتی حجیم خارج از ZIP نگه داشته شده‌اند؛ hash آن‌ها در manifest اتمام است و کد بازتولیدشان در بسته موجود است. ورودی مشتق‌شدهٔ چهارستونی حفظ شده، اما workbook و OMIE خام، sample خام و ستون‌های خامِ تکراری حذف شده‌اند.

**تعداد واقعی pytest: 460 passed، صفر failure/error/skip.** از این تعداد، ۲۹ مورد قبلی، ۱۹۵ مورد هسته و ۲۳۶ مورد خروجی/موتور STEP 2b هستند. شمار بالا test itemهای parametrized واقعیِ JUnit است، نه جمع assertها یا تخمین از تعداد توابع. ۱۵۶ مورد جدید به تک‌تک بازآموزی‌های واقعی متغیرها اختصاص دارند؛ ۷۲ مورد panel هر متغیر/افق را بررسی می‌کنند. آزمون هر ویژگی، همهٔ زمان‌های بازآموزی، آینده‌ـ‌poison مبناها، refit واقعی سه متغیر، و موتور rolling/CQR با دست‌کاری تمام داده‌های پس از آخرین مبدأ مجاز پوشش داده شده است. log آزمون ۶۰ هشدار deprecation از pandas دارد؛ هیچ‌کدام شکست نیستند و نسخهٔ اجرا pin شده است.

خطای اولیهٔ preflight مربوط به sentinel حالت بدون fit محفوظ است؛ قبل از تولید نتیجه اصلاح شد. هم‌زمان مرز مبدأ تاریخی calibration سخت‌گیرانه‌تر شد. هیچ نتیجهٔ اجرای اولیه پذیرفته یا با اجرای نهایی مخلوط نشده است. آزمایش کامل نهایی از شروعِ تمیز انجام شده است.

بستهٔ تحویلی ورودی اصلی کاربر را دست‌کاری نمی‌کند و STEP 3 را اجرا نمی‌کند. برای شروع بازبینی، فقط فهرست دقیق `research/REVIEW_PACKAGE_step2b.md` را دنبال کنید.
