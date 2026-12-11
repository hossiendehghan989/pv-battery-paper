# روش STEP 2b و قرارداد بازتولید

این گام فقط پیش‌بینی احتمالاتی PV، بار و قیمت را بررسی می‌کند. دریافت منابع خارجی به‌عنوان STEP 1b پذیرفته شده است؛ هیچ کنترل‌گر، بهینه‌سازی باتری، سناریوسازی وابسته یا STEP 3 در این گام اجرا نشده است. نتایج تاریخی V3 جایگزین نتایج این گام نیستند.

## ساعت‌های مشترک و اطلاعات مجاز

ورودی مشتق‌شده همان سال ۲۰۲۳ با ۸٬۷۶۰ ردیف ساعتی پیوسته است. برای **هر افق** `h=1..24`، اهداف دقیقاً اندیس‌های `168..8759`، یعنی ۸٬۵۹۲ ساعت از `2023-01-08 00:00` تا `2023-12-31 23:00` هستند. آخرین ساعت مشاهده‌شده `o=t-h` است و پیش‌بینی پس از مشاهدهٔ ساعت `o` صادر می‌شود. بنابراین اولین پیش‌بینی ۲۴ساعته برای هدف ۱۶۸، مبدأ مشاهده‌شدهٔ ۱۴۴ دارد. هیچ هدف انتهای سال تکرار، برون‌یابی یا حذف نشده است.

این قرارداد «اهداف مشترک» است، نه «مبدأهای مشترک». استفاده از مبدأهای یکسان برای همهٔ افق‌ها بدون دادهٔ سال بعد، برای افق ۲۴ساعته ۲۳ هدف کمتر می‌داد. افق‌ها در این بسته عمداً هدف‌هم‌راستا هستند تا شرط ۸٬۵۹۲ ساعت برای همه برقرار بماند.

قیمت صرفاً از تاریخچهٔ P0 استفاده می‌کند. فرض انتشار روزبعد، قیمت محقق‌شدهٔ آینده، آب‌وهوای آینده و ورودی oracle وارد مدل نشده‌اند. ابهام‌های قبلی مقیاس توان و timezone/period/DST قیمت حل‌شده محسوب نمی‌شوند؛ واحد توان «kW با مقیاس کاری قبلی» و قیمت EUR/kWh است.

## مدل‌ها و ویژگی‌ها

`persistence` مقدار همان ساعت روز قبل، `y[t-24]` است. `seven_day_mean` میانگین هفت مشاهدهٔ `y[t-24*k]` برای `k=1..7` است. این دو مدل نقطه‌ای‌اند و برای محاسبهٔ CRPS، pinball و PIT به‌صورت توزیع Dirac، یعنی همهٔ کوانتایل‌ها برابر پیش‌بینی نقطه‌ای، تعریف شده‌اند. پهنای آن‌ها صفر است؛ مقایسهٔ sharpness به‌تنهایی مزیت پیش‌بینی محسوب نمی‌شود. جدول کالیبراسیون برای آن‌ها نیز وجود دارد، ولی آن‌ها مدل احتمالاتیِ کالیبره‌شده قلمداد نمی‌شوند.

`hour_season_empirical` از حداکثر ۹۰ روز گذشته، فقط همان ساعت و فصل هدف را برمی‌دارد. در صورت کمتر از هفت مشاهدهٔ فصل، به همان ساعت بدون شرط فصل برمی‌گردد. آخرین مشاهدهٔ همهٔ این مبناها `t-24` است؛ بنابراین برای هدف ثابت و همهٔ افق‌های حداکثر ۲۴ ساعت، خروجی مبناها یکسان است. فصل‌های تقویمی زمستان، بهار، تابستان و پاییز به کار می‌روند.

`boosted_quantile` برای هر متغیر، ۱۹ مدل LightGBM با objective کوانتایلی برای `q=.05,.10,...,.95` می‌سازد. افق‌ها در آموزش یک مدل متغیر تجمیع شده‌اند؛ افق یک ویژگیِ معلوم است و خروجی/ارزیابی هر افق جداست. ویژگی‌ها شامل lagهای مبدأ ۱، ۲۴، ۴۸، ۷۲ و ۱۲۰ ساعت؛ میانگین/انحراف معیار/کمینه/بیشینهٔ پنجرهٔ ۲۴ساعته؛ میانگین/انحراف معیار پنجره‌های ۷۲ و ۱۲۰ساعته؛ lagهای روزانهٔ هدف از ۲۴ تا ۱۶۸ ساعت؛ میانگین هفت روز همان ساعت؛ ساعت، روز هفته، روز سال با مؤلفه‌های سینوسی/کسینوسی، فصل و افق است. انحراف معیار با `ddof=0` محاسبه می‌شود. همهٔ ۲۹ ویژگی در `FEATURES` اعلام شده‌اند؛ هر منبع مشاهده‌ای حداکثر تا مبدأ همان نمونه است.

پارامترها پیش از دیدن نتایج ارزیابی ثابت‌اند: ۴۸ درخت، ۱۵ برگ، نرخ یادگیری ۰٫۰۸، حداقل ۲۴ نمونهٔ برگ، ۳۱ bin و `reg_lambda=1`. بازآموزی هر ۱۶۸ ساعت انجام می‌شود. حداکثر ۲٬۱۶۰ ساعت هدف آموزشی نگه داشته می‌شود و مبدأهای آموزشی با stride ثابت ۶ ساعت، همراه با **همهٔ ۲۴ افق**، انتخاب می‌شوند. نمونه‌برداری بر اساس مبدأ است، نه هدف؛ ساعت‌های هدف به شش ساعت ثابت محدود نمی‌شوند. seed برابر ۲۰۲۶۱۰۲۶، اجرای مدل تک‌ریسمانی و deterministic است. انتخاب ابرپارامتر با دادهٔ ارزیابی یا گزینش پسینی مدل وجود ندارد.

در هر بازآموزیِ مبدأ `o`، برچسب‌های آموزش تا `fit_end=o-168` هستند. کالیبراسیون فقط برچسب‌های پس از آن و تا `o` را دارد؛ علاوه بر جدایی برچسب‌ها، **مبدأ تاریخیِ هر نمونهٔ کالیبراسیون باید حداقل `fit_end` باشد**. این شرط از استفادهٔ مدلِ آموزش‌دیده با اطلاعات بعد از مبدأ تاریخی کالیبراسیون جلوگیری می‌کند. بنابراین تعداد نمونهٔ split-calibration برای افق h در بازآموزی‌های کامل، `168-h+1`، یعنی ۱۴۵ تا ۱۶۸ است. تعداد ردیف‌ها و hash اندیس‌های واقعی آموزش/کالیبراسیون در `retraining_audit.csv` ثبت می‌شود.

آموزش supervised پیش از فراهم‌شدن تاریخچهٔ کافی اجرا نمی‌شود. دو زمان بازآموزی اول حالت سرد دارند؛ اولین fit در مبدأ ۴۸۰ است. تا آن زمان خروجی raw مدل boosted صریحاً به empirical برمی‌گردد. تعداد این fallbackها برای هر متغیر/افق در `issuance_audit.csv` هست و **هیچ ساعت ارزیابی حذف نشده است**.

## لایهٔ split / adaptive CQR

`adaptive_cqr` روی کوانتایل‌های خام boosted، یا empirical در حالت سرد، قرار می‌گیرد. برای هر جفت کوانتایل متناظر با خطای اسمی `alpha=2*q`، score عبارت است از:

`score = max(raw_lower - actual, actual - raw_upper)`.

در بازآموزی موفق، buffer با پیش‌بینی‌های split-calibration مدل جدید که از دادهٔ fit جدا هستند بازنشانی می‌شود. پس از آن فقط scoreهای هدف‌های **مشاهده‌شده** و پیش‌بینی‌های صادرشده با همان نسخهٔ مدل وارد buffer می‌شوند؛ scoreهای دیررس نسخهٔ قدیمی به buffer مدل جدید اضافه نمی‌شوند. طول buffer حداکثر ۶۷۲ هدف ساعتی برای هر افق است. در حالت سرد، buffer اولیه از اهداف ۲۴ تا ۱۴۴ با پیش‌بینی‌های empirical علّی ساخته می‌شود؛ همگی پیش از اولین هدف ارزیابی مشاهده شده‌اند.

رتبهٔ شعاع CQR برابر `ceil((n+1)*(1-alpha_effective))` است. در این پیاده‌سازی رتبه به `1..n` و alpha به `.001..999` محدود می‌شود. clipping رتبه به جای interval نامتناهی، سیاست محدود و عملی این آزمایش است و تضمین عامِ finite-sample را حذف می‌کند؛ تعداد آن در ممیزی گزارش می‌شود.

پس از مشاهدهٔ هر هدف، خطای پوششِ **interval نهاییِ صادرشده** feedback را می‌سازد:

`alpha_effective <- clip(alpha_effective + .01*(alpha_nominal - miss), .001, .999)`.

feedback تنها در زمان مشاهدهٔ هدف اعمال می‌شود؛ حالت adaptive میان نسخه‌های مدل حفظ می‌شود. این الگوریتم از CQR و ACI الهام گرفته است [1] [2]، اما با وابستگی زمانی، reset هفتگی، clipping و post-processing، مدعی تضمین نظریِ عمومی یا کالیبراسیون شرطی نیست.

**شعاع score می‌تواند منفی باشد** و interval خام را باریک کند. این روش «صرفاً پهن‌کنندهٔ interval خام» نیست. جفت‌های معکوس‌شده به تک‌نقطهٔ میانهٔ خام تبدیل می‌شوند؛ سپس intervalهای بیرونی نسبت به intervalهای تنظیم‌شدهٔ داخلی به بیرون nesting می‌شوند. میانه با median خطای علامت‌دارِ buffer اصلاح و داخل نزدیک‌ترین جفت محدود می‌شود. برای PV و load خروجی‌ها به صفر محدود می‌شوند. تمامی سنجه‌ها **پس از این مراحل** محاسبه شده‌اند. شمار جفت‌های ترمیم‌شده در ممیزی موجود است.

## پوشش، CRPS، pinball و PIT

جدول `coverage_width.csv` برای هر مدل، متغیر، افق و سطح ۵۰/۸۰/۹۰ درصد، پوشش inclusive، اختلاف با اسمی بر حسب واحد درصد، میانگین پهنا یا sharpness، میانه و صدک ۹۰ پهنا را می‌دهد. نتیجهٔ اصلی در `primary_calibration_verdicts.csv` است: یک متغیر/افق فقط زمانی `calibrated` نامیده می‌شود که **هر سه** پوشش در فاصلهٔ ±۳ واحد درصد از اسمی باشند. این واژه دقیقاً برچسب معیار تجربی درخواستی است، نه ادعای کالیبراسیون کل توزیع یا همهٔ زیرگروه‌ها.

CRPS انتگرال تحلیلیِ دقیقِ توزیع اعلام‌شده است: inverse CDF میان کوانتایل‌های ۰٫۰۵ تا ۰٫۹۵ خطی و در دو tail انتهایی ثابت است. به‌صورت `2*integral(pinball(q), q=0..1)` محاسبه می‌شود؛ تقریب trapezoidal سه‌کوانتایلی نیست. بیرون از گسترهٔ grid، tail آزاد یا پارامتری تخمین زده نشده است. برای Dirac، CRPS دقیقاً MAE است. `quantile_reliability.csv` pinball هر ۱۹ q و نسبت `actual<forecast_q` و `actual<=forecast_q` را، همراه با جرم tie، ثبت می‌کند. `pinball_mean` میانگین بدون وزن ۱۹ loss است و جایگزین CRPS نامیده نشده است.

PIT از همان توزیع inverse-CDF محاسبه می‌شود. در اتم‌ها از `F(y-)+U*(F(y)-F(y-))` با uniform دارای seed ثابت استفاده می‌شود؛ uniform برای همهٔ مدل‌ها و متغیرها روی panel مشترک یکسان است. PIT histogram و KS-distance توصیفی هستند؛ p-value با فرض IID گزارش نشده است. جرم صفر PV و اتم‌های دیگر می‌توانند پوشش inclusive را بیش از اسمی کنند. PIT تصادفی‌شده **جایگزین پوشش inclusive نیست** و verdict را تغییر نمی‌دهد.

### STEP 2c addendum (post-processing only)

The STEP 2c addendum exports PV target outcomes into `PV-positive` (`actual>0`) and exact-zero (`actual==0`) strata, separately by horizon and nominal interval. These are outcome-conditioned daylight/night proxies, not astronomical daylight and not formal conditional-calibration groups. Inclusive coverage continues to use `actual >= lower` and `actual <= upper`; an exact-zero outcome is included when its lower endpoint is exactly zero (upper endpoints are physically nonnegative). The addendum also exports all 19 adaptive-CQR quantiles for h=1,6,12,24 and all 8,592 target hours for independent coverage recalculation, and reports all 72 primary PIT KS distances.

The accepted frozen rerun is a recovery step solely because the original NPZ forecast arrays were intentionally omitted from the review ZIP. It uses the same runner/core code, locked dependencies, data, seed and fixed config; outputs are in a separate runtime directory, and hashes are compared against the original completion manifests. If any byte-level hash differs, the original STEP 2b aggregates remain untouched and the addendum labels the rerun separately while reporting absolute differences in coverage, CRPS and pinball. No NPZ is packaged.

## bootstrap و بازتولید

برای هر متغیر/افق/مدل، scoreهای ۲۴ هدف هر روز ابتدا میانگین گرفته می‌شوند؛ ۳۵۸ روز کامل باقی می‌ماند. مقایسه‌ها جفت‌شده‌اند: همان اندیس‌های bootstrap برای مدل و persistence یا میانگین هفت‌روزه به کار می‌رود. بلوک‌های متحرک **غیرمدور** ۷ و ۱۴ روزه از شروع‌های قانونی برداشت، به هم چسبانده و فقط انتهای replicate به ۳۵۸ روز محدود می‌شود. ۱٬۰۰۰ replicate، seed ثابت و فاصلهٔ percentile ۹۵٪ به کار می‌رود. مقایسهٔ یک مبنا با خودش حذف شده؛ همهٔ مدل‌های دیگر با هر دو مبنا مقایسه دارند.

برای CRPS، MAE و pinball، اختلاف `model - baseline` منفی به نفع مدل است. اختلاف پهنا و پوشش توصیفی است. CIها نقطه‌ای‌اند، تصحیح چندگانگی ندارند و برتری هم‌زمان همهٔ افق‌ها از آن‌ها نتیجه نمی‌شود. این CIها CI اختلاف score هستند، نه تضمین پوشش intervalهای پیش‌بینی.

```bash
python3 -m venv .venv-step2b
.venv-step2b/bin/pip install -r requirements.step2b.lock.txt
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  .venv-step2b/bin/python -u src/step2b_run.py \
  --output results/step2b_reproduction --runtime ../step2b_runtime_reproduction --workers 3
# آزمون بستهٔ تحویلی و نتایج موجود:
.venv-step2b/bin/python -m pytest -q tests
```

اجرای کامل را در background قرار دهید و stdout را به فایل log هدایت کنید. هر هفته checkpoint اتمی و hash آن ثبت می‌شود. اجرای قطع‌شده با همان `--output` و `--runtime` از checkpoint ادامه می‌یابد؛ تغییر input، config یا دو فایل کد اصلی موجب رد signature می‌شود. پس از ترکیب نتایج، اجرای دوباره در همان مسیر از بازآموزی ناخواسته جلوگیری می‌کند. برای آزمایش مجدد، مسیرهای جدید نمونهٔ بالا را استفاده کنید. فایل‌های restart محلی pickle فقط تولید خود این کد هستند؛ فایل pickle ناشناس را وارد runtime نکنید.

## References

[1]: https://arxiv.org/abs/1905.03222 "Romano, Patterson and Candes: Conformalized Quantile Regression"
[2]: https://arxiv.org/abs/2106.00170 "Gibbs and Candes: Adaptive Conformal Inference Under Distribution Shift"
