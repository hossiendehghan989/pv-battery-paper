# ممیزی تحریریهٔ مقاله و پیشنهاد بازآرایی

## حکم کلی

نسخهٔ فعلی از نظر صداقت علمی نسبتاً محتاط است، اما از نظر وضعیت نسخه و معماری مقاله یک ناسازگاری مهم دارد: بدنهٔ اصلی هنوز نتایج اقتصادی/کنترل تاریخی V3 را به‌عنوان «final 18-cell run» و کار انجام‌شده عرضه می‌کند، در حالی‌که README و گزارش STEP 3b بستهٔ جاری می‌گویند که در این increment، به‌دلیل صفر site-year واجد شرایط، هیچ 18-cell ablation، کنترل‌گر stateful، baseline قیمت‌محور، bootstrap چندسایتی یا tie-break خارجی مجاز و اجرا نشده است. بنابراین مقاله باید یا صریحاً به‌عنوان گزارش تاریخی V3 برچسب بخورد، یا ــ گزینهٔ منسجم‌تر ــ به مقالهٔ جاری STEP 2b/2c تبدیل شود و نتایج V3 اقتصادی فقط به پیوست/پروندهٔ تاریخی منتقل شوند. در هر دو حالت، نباید خروجی‌های تاریخی با نتایج جاری به‌صورت یک مطالعهٔ واحد معرفی شوند.

ادعای قابل‌دفاع مقاله، «benchmark و پروتکل ممیزی داده/اطلاعات برای پیش‌بینی احتمالاتی و ارزیابی‌پذیری زمان‌بندی PV–battery در یک سایت» است؛ نه کنترل‌گر جدید، نه برتری عمومی optimizer، نه صرفه‌جویی قبض. نوآوری در این محدوده، یک پروتکل قابل‌ردیابی برای جداسازی کیفیت پیش‌بینی از کیفیت تصمیم، ثبت اطلاعات مجاز، ممیزی واحد/قیمت/زمان، و گزارش صریح گیت‌های منفی است. خود CQR/ACI روش جدید مقاله نیستند و نباید به‌عنوان contribution نظری عرضه شوند.

## یافته‌های ساختاری و contribution

1. عنوان فعلی («Scheduling Benchmark … Three-Axis Information-Value Study») خواننده را به نتایج کنترل و 18 سلول هدایت می‌کند؛ این با وضعیت جاری README تعارض دارد. عنوان پیشنهادی برای نسخهٔ جاری: **“A Protocol-Aware Probabilistic Forecast Benchmark for PV–Battery Studies: Data Audit, Adaptive Conformal Intervals, and a Failed Multi-Site Eligibility Gate”**. اگر نویسندگان اصرار به حفظ نتایج V3 دارند، باید روی جلد بنویسند «historical V3 economic diagnostics, not part of the current STEP 2b/2c evidence».

2. پرسش اصلی فعلی در §1 یک پرسش کنترل‌محور است: آیا deterministic/stochastic/robust بهترند؟ این سؤال با STEP 3b پاسخ داده نشده است. برای نسخهٔ جاری، پرسش‌ها باید به سه سؤال محدود شوند: (الف) آیا قرارداد raw-to-model و اطلاعات زمانی/قیمت قابل‌ردیابی است؟ (ب) آیا مدل‌های نقطه‌ای/کوانتایلی و adaptive-CQR از نظر score، coverage و width قابل‌مقایسه‌اند؟ (ج) کدام گیت‌های داده‌ای برای تعمیم چندسایتی شکست می‌خورند و چه چیزی را نمی‌توان از یک site-year نتیجه گرفت؟ پرسش کنترل اقتصادی باید به «کار آینده/پیوست تاریخی» تنزل یابد.

3. contributionها را به چهار مورد قابل‌تحویل محدود کنید: قرارداد هدف‌هم‌راستا برای 8,592 ساعت و افق‌های 1 تا 24؛ benchmark پنج‌مدلی با split زمانی و audit بازآموزی؛ لایهٔ modified split/adaptive CQR با پوشش‌های 50/80/90 درصد، CRPS/pinball/PIT و strata مرحلهٔ 2c؛ و گزارش گیت STEP 3b که صفر site-year خارجی را واجد شرایط نشان می‌دهد. مورد چهارم «نتیجهٔ منفیِ طراحی‌شده» است، نه شکست یا کمبود دادهٔ پنهان.

4. CQR و ACI باید به‌عنوان منشأ روش و نه ادعای روش جدید جای گیرند. پیاده‌سازی موجود با CQR و ACI الهام گرفته، اما طبق قرارداد STEP2b با وابستگی زمانی، reset هفتگی، feedback، clipping رتبه/alpha، post-processing، nonnegativity برای PV/load و buffer محدود اجرا شده است. بنابراین نه تضمین finite-sample عمومی CQR، نه تضمین long-run ACI، و نه calibration شرطی ادعا شود. عبارت «calibrated» فقط برچسب verdict تجربیِ سه پوشش در فاصلهٔ ±3 واحد درصد است.

5. CRPS در متن باید با [3] به‌عنوان proper scoring rule برای توزیع پیش‌بینی معرفی شود، اما نتیجهٔ پروژه فقط score توزیع اعلام‌شده روی grid کوانتایل 0.05 تا 0.95 با tail ثابت است. آن را به «توزیع کاملِ درست‌مشخص‌شده» یا بهبود کنترل تبدیل نکنید. برای مدل‌های persistence و seven-day mean، توزیع Dirac به‌کار رفته و CRPS با MAE یکی است؛ این باید در جدول روش‌ها و تفسیر sharpness روشن باشد.

## ناسازگاری‌هایی که پیش از ارسال باید رفع شوند

- §6.7، §6.8 و §10 نتایج 18 سلول، tie-break هفت سلول، baselineهای قیمت‌محور و هزینه‌های EUR را نتیجهٔ مقالهٔ جاری می‌خوانند. README/STEP3b می‌گوید این مسیرها در increment جاری اجرا نشده‌اند. یا این بخش‌ها باید به پیوست «V3 historical diagnostics» منتقل و در متن اصلی فقط با ارجاع وضعیت‌دار ذکر شوند، یا نسخهٔ جاری باید کاملاً آن‌ها را حذف کند.
- عبارت‌هایی مانند “The final 18-cell run” و “completed tie-break experiment” در نسخهٔ جاری آینده‌نما نیستند، اما از نظر نسخه‌شناسی گمراه‌کننده‌اند؛ با “historical V3 artifact, excluded from current STEP 2b/2c/3b claims” جایگزین شوند.
- نتیجهٔ §6.8 دربارهٔ CQR فعلاً فقط empirical intervals/CRPS را گزارش می‌کند و نام CQR/ACI را در مراجع ندارد. این دو مرجع باید در روش، محدودیت و مراجع جدید بیایند.
- جملهٔ §10 که «selected V3 tie-break study and 26-reference check are complete» را در conclusion نگه ندارید؛ این جمله نتیجهٔ علمی جدید نیست و با بستهٔ جاری مرز نسخه‌ها را مخدوش می‌کند. آن را به reproducibility note یا appendix منتقل کنید.
- §3.2 و §3.3 هنوز ابهام واحد توان و price/time/period/DST را درست گزارش می‌کنند، اما باید در abstract و conclusion نیز صریحاً گفته شود که این ابهام‌ها مانع تفسیر اقتصادی بیرونی‌اند.
- نام author، affiliation، corresponding author، funding، conflict of interest، ethics، data/code availability نهایی و تأیید نویسندگان در دسترس نیست. هیچ declaration یا نامی اضافه نشود؛ placeholder مشخص باقی بماند.

## طرح پیشنهادی مقالهٔ اصلی

### 1. Introduction

مسئله را از reproducibility و اطلاعات پیش‌بینی شروع کنید. ادعا را به benchmark/audit محدود کنید. سه research question بالا را بیاورید و صریح بگویید که کنترل‌گر جدید، stochastic MPC تکمیل‌شده و external multi-site validation وجود ندارد.

### 2. Study object, data provenance, and audit contract

Zenodo/دادهٔ پرتغالی، 8,760 رکورد، تفسیر raw/1000 به‌عنوان فرض کاری، و unresolved price period/time/DST را یک‌جا و بدون تکرار توضیح دهید. سپس گیت‌های eligibility و مفهوم site-year را معرفی کنید. جزئیات audit قیمت را در یک subsection کوتاه نگه دارید.

### 3. Forecast benchmark and information protocol

هدف‌های مشترک 8,592 ساعته، horizonهای 1–24، مبناهای persistence، seven-day mean، empirical، boosted quantile و adaptive-CQR را تعریف کنید. نشتی اطلاعات، chronological retraining، cold-start و buffer/feedback را همین‌جا توضیح دهید. STEP 2c را به‌صورت تحلیل PV-positive و exact-zero، با تصریح اینکه daylight/night رسمی نیست، ادغام کنید.

### 4. Scoring and calibration verdicts

Coverage inclusive در 50/80/90 درصد، width/sharpness، pinball، inverse-CDF CRPS و randomized PIT را تعریف کنید. verdict سه‌سطحیِ ±3 واحد درصد را «criterion-based empirical label» بنامید. در یک پاراگراف مستقل، فرق پوشش marginal/long-run با conditional calibration و تضمین نظری را توضیح دهید.

### 5. Results: forecast and calibration

به‌جای جدول‌های اقتصادی تاریخی، نتایج اصلی STEP 2b را گزارش کنید: scoreها، coverage/width، reliability، PIT، مقایسه‌های paired block bootstrap 7/14 روزه و STEP2c برای PV-positive/zero. فقط نتایجی را بیاورید که در `results/step2b` و `results/step2c` موجودند و status آن‌ها روشن است. پوشش ضعیف یا tail/zero-mass را پنهان نکنید.

### 6. External-site gate and negative result

گزارش کنید که OPSD residential6 در 2017 از نظر PV/load/time پاک و کامل بود، اما ستون `DE_LU_price_day_ahead` دقیقاً 8,760 مقدار خالی داشت؛ آزمون‌های دیگر نیز هیچ site-year را به سه site-year هدف نرساندند. نتیجهٔ علمی: baseline اقتصادی هم‌قیمت و pooled inference قابل‌اجرا نبود و قیمت جایگزین/ساختگی مجاز نشد. جدول فشردهٔ هفت candidate و دلیل fail/not_attempted کافی است؛ جزئیات hash و URL در appendix/manifest بماند.

### 7. Discussion

معنای benchmark برای مطالعات PV–battery، اهمیت audit اطلاعات و خطر تبدیل score پیش‌بینی به صرفه‌جویی کنترلی را بحث کنید. CQR/ACI را روش‌های پایهٔ موجود بدانید و تفاوت modified implementation را شفاف کنید، بدون claim نظری. شکست STEP3b را به‌عنوان محدودیت تعمیم و quality gate تفسیر کنید.

### 8. Limitations and declarations

ابهام واحد و قیمت، یک سایت/سال، عدم کالیبراسیون شرطی، عدم dependent-scenario stochastic MPC، نبود aging sourced، نبود external site-year واجد شرایط، و نبود extreme/OOD validation را فهرست کنید. author/journal/declarations را placeholder بگذارید.

### 9. Reproducibility and references

دستورهای STEP2b/2c و validation را کوتاه و دقیق بدهید. وضعیت V3 اقتصادی را با لینک داخلی به appendix/manifest توضیح دهید. مراجع جدید CQR، ACI و proper scoring را به متن وصل کنید.

## محل انتقال legacy 6.1–6.6

بخش‌های فعلی 6.1 daily-reset، 6.2 true hourly receding horizon، 6.3 degradation، 6.4 IID paired statistics، 6.5 earlier information-value و 6.6 stateful day-ahead باید از متن اصلی خارج شوند و به **Appendix B — Historical V3 economic diagnostics** منتقل شوند. در آغاز appendix یک هشدار برجسته بگذارید: این خروجی‌ها با مدل/قیمت/پروتکل تاریخی تولید شده‌اند، برای current STEP2b/2c/3b evidence نیستند، و نباید با نتایج forecast یا external-site gate pooled شوند. جدول‌های V3 را حذف نکنید اگر برای traceability لازم‌اند، اما هر جدول باید status، commit/run path و limitation خودش را داشته باشد.

§6.7 و §6.8 نیز دو وضعیت متفاوت دارند: §6.8 forecast diagnostics را می‌توان با بازنویسی در Results اصلی نگه داشت؛ بخش اقتصادی §6.7 و tie-break/price-baselineهای §6.8 باید به همان appendix تاریخی منتقل شوند. عبارت‌های duplicated دربارهٔ daily reset، oracle، price mismatch، proxy aging و «not a superiority claim» در متن اصلی فقط یک‌بار در limitation بیایند.

## جمع‌بندی تحریریه

نسخهٔ قابل‌ارسال باید یک مقالهٔ forecast/data-audit باشد که از منفی‌بودن گیت چندسایتی و محدودیت ادعای CQR/ACI استقبال می‌کند. نگه‌داشتن جدول‌های V3 در متن اصلی، حتی با هشدار، سلسله‌مراتب contribution را خراب می‌کند و داور را دربارهٔ انجام‌شدن STEP 3 و کنترل اقتصادی جاری دچار خطا می‌سازد. مقاله پس از تفکیک نسخه‌ها می‌تواند contribution معقولی به‌عنوان پروتکل شفاف benchmark داشته باشد؛ در وضعیت فعلی، «final» و «completed» برای بستهٔ جاری قابل‌دفاع نیستند.

## منابع جدید مورد استفاده در این ممیزی

[1]: https://proceedings.neurips.cc/paper/2019/hash/5103c3584b063c431bd1268e9b5e76fb-Abstract.html "Conformalized Quantile Regression — NeurIPS 2019"

[2]: https://openreview.net/forum?id=6vaActvpcp3 "Adaptive Conformal Inference Under Distribution Shift — NeurIPS 2021"

[3]: https://doi.org/10.1198/016214506000001437 "Strictly Proper Scoring Rules, Prediction, and Estimation"

[4]: https://arxiv.org/abs/1905.03222 "Conformalized Quantile Regression — arXiv record"

[5]: https://arxiv.org/abs/2106.00170 "Adaptive Conformal Inference Under Distribution Shift — arXiv record"
