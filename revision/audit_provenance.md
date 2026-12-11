# ممیزی منشأ داده، واحد، زمان و قیمت

**تهیه‌کننده:** Manus AI  
**تاریخ ممیزی:** ۲۶ اکتبر ۲۰۲۶  
**دامنه:** منشأ داده، معنای واحدها، timestamp/تاریخ بازار، قرارداد قیمت و واجدشرایط‌بودن سایت خارجی. این ممیزی به کد، ورودی‌ها و نتایج عددی موجود تغییری نداده است.

## نتیجه ممیزی

منشأ اصلی داده و مجوز آن قابل ردیابی است، اما واحد PV/بار و نگاشت timestamp به ساعت و period بازار به‌طور منبع‌تأییدشده بسته نشده‌اند. بنابراین تبدیل فعلی `raw / 1000` یک **فرض مهندسیِ قوی اما تأییدنشده** است؛ نباید آن را «واحد قطعی منبع» یا «اثبات‌شده توسط نویسندگان داده» نامید. سری قیمت نیز منبع OMIE پرتغال دارد، ولی ۷۰ صفر و قرارداد time-zone/period آن هنوز اجازهٔ تصحیح فراگیر یا ادعای صرفه‌جویی قبض را نمی‌دهد.

STEP 3b یک اعتبارسنجی خارجی کامل نیست: گیت‌ها عملاً اجرا شده‌اند و به **صفر site-year واجد شرایط** رسیده‌اند؛ از این رو هیچ مدل‌سازی، bootstrap، inference یا نتیجهٔ کنترل خارجی به‌وجود نیامده است. این یک توقف پروتکلی صحیح است، نه دادهٔ خارجی یا تأیید بیرونی نتایج پرتغال.

## ۱. منشأ و زنجیرهٔ بازتولیدپذیری

رکورد رسمی Zenodo نسخهٔ v1.1، منتشرشده در ۱۳ مه ۲۰۲۵، مجموعه‌داده را با DOI `10.5281/zenodo.15394961` و مجوز CC BY 4.0 ثبت می‌کند و برای `Dataset.xlsx` مقدار MD5 `5bca1590f3146a3c9e82835da376d1c7` نشان می‌دهد. این با `data/SOURCE.md` سازگار است. رکورد همچنین دادهٔ سالانهٔ ساعتی، سناریوهای فصلی و سه پروفایل باتری ۱۵ دقیقه‌ای را توصیف می‌کند. [1]

مقالهٔ داده بیان می‌کند که PV و تقاضا در ساختمان N مرکز GECAD در ISEP، پورتو، برداشت شده‌اند؛ سری قیمت از OMIE و برای پرتغال است؛ و بخش سال ۲۰۲۳ شامل ۸٬۷۶۰ مقدار، یعنی یک مقدار برای هر ساعت سال، است. ظرفیت هر یک از سه BESS برابر ۲٫۴ kWh گزارش شده است. [2]

بستهٔ بازبینی فقط ورودی مشتق‌شدهٔ `data/cleaned_2023_hourly.csv` را نگه داشته است. طبق `research/omitted_files_manifest.md`، دو workbook Zenodo و ۳۶۲ فایل روزانهٔ خام OMIE عمداً در ZIP نیستند؛ URL، hash و حجم آن‌ها در manifest ثبت شده‌اند. این سیاست با بازنشر نکردن دادهٔ خام فرق دارد، اما سبب می‌شود بازسازی کامل تبدیل خام‌به‌پاک‌شده از خود ZIP ممکن نباشد. اجرای نتایج با CSV پاک‌شده ممکن است؛ بازسازی provenance خام مستلزم دریافت مجدد منابع و استفاده از manifest است.

**اصلاح دست‌یافتنی:** در انتشار بعدی، بدون بازتوزیع فایل خام، یک mapping machine-readable برای هر تبدیل منتشر شود: hash فایل ورودی، sheet/column، حذف پنج ردیف پایانی، تعریف interval، قانون مقیاس، UTC/zone مفروض، URL و زمان بازیابی OMIE، و hash خروجی. این کار مسئلهٔ معنایی واحد/زمان را حل نمی‌کند، اما مسیر بازتولید را قابل حسابرسی می‌کند.

## ۲. واحد PV و بار: ابهام واقعی و قرارداد صحیح مدل

در متادیتای رسمی یک تناقض وجود دارد. توضیح سطح‌بالای Zenodo، generation و consumption ساعتی را **kWh** توصیف می‌کند؛ اما فهرست sheet `2023 data` همان رکورد، و نیز مقالهٔ داده، ستون‌های `PV generation` و `Consumption` را **kW** نام می‌برند. [1] [2] این دو گزاره هم‌ارز نیستند و یکی را نباید برای رفع دیگری انتخاب یا بی‌صدا بازبرچسب‌گذاری کرد.

بررسی فقط-خواندنی CSV پاک‌شده این حقایق را تأیید کرد: ۸٬۷۶۰ سطر، timestamp از `2023-01-01 00:00:00` تا `2023-12-31 23:00:00`، ۸٬۷۵۹ فاصلهٔ دقیق یک‌ساعته، صفر duplicate و صفر timestamp نامعتبر. مقادیر `pv_kw` و `load_kw` به‌ترتیب حداقل/حداکثر/میانگین `0/5.429/0.714989726` و `0/11.866/2.51426267` دارند. این اعداد با تبدیل کاری `/1000` سازگارند و نام ستون‌های CSV قرارداد پروژه را نشان می‌دهد، نه اثبات واحد اصلی.

گزارش داخلی `research/data_validation_report.md` به‌درستی استدلال مقیاس را از سقف PV مستقل ۷٫۵ kW و بیشینهٔ خام ۵٬۴۲۹ استخراج می‌کند: تفسیر W به ۵٫۴۲۹ kW می‌رسد و تفسیر literal-kW نامعقول است. این یک دلیل مهندسی قوی برای **مقیاس W-to-kW** است، ولی پاسخ به پرسش دیگری است: «نمونهٔ ساعتی توان متوسط است یا انرژیِ دوره؟» متادیتای رسمی این پرسش را حل نکرده است.

برای گام زمانی \(\Delta t=1\) ساعت، «۱ kWh در یک ساعت» و «توان متوسط ۱ kW در همان ساعت» از نظر عددی برابرند، اما از نظر بعد فیزیکی برابر نیستند:

- اگر مقدار ورودی توان متوسط باشد، مدل باید از \(\bar p_t\) و \(\bar l_t\) بر حسب kW استفاده کند و انرژی دوره را به‌ترتیب \(\bar p_t\Delta t\) و \(\bar l_t\Delta t\) بر حسب kWh بسازد.
- اگر مقدار ورودی انرژی دوره باشد، همان مقدار باید kWh برای interval نامیده شود؛ مقایسه با حد توان باتری (kW) و معادلهٔ توان باید با تقسیم بر مدت interval یا بازنویسی انرژی‌محور انجام شود.
- در این پروژه، با \(\Delta t=1\) ساعت، برابری عددی به‌تنهایی حق تغییر نام واحد را نمی‌دهد. در نتیجه خروجی‌های موجود فقط تحت قرارداد کاریِ «توان متوسط ساعتی پس از تقسیم بر ۱٬۰۰۰» تفسیرپذیرند.

**وضعیت:** خطای عددی اثبات‌شده‌ای در CSV پاک‌شده مشاهده نشد. مسئله، ابهام متادیتای منبع است؛ لذا عبارت‌های قطعی مانند «دادهٔ خام واقعاً W بود» یا «مقالهٔ منبع kW را اشتباه نوشته است» قابل پشتیبانی نیستند.

## ۳. قیمت، تبدیل واحد و قرارداد اقتصادی

هر دو منبع رسمی تأیید می‌کنند که ستون‌های sheet شامل `Energy price (EUR/MWh)` و `Energy price (EUR/kWh)` هستند و مقاله قیمت \(€/MWh\) را منتسب به OMIE و بازتاب‌دهندهٔ شرایط پرتغال می‌داند. [1] [2] قرارداد محاسباتی پروژه، یعنی

\[
\text{price}_{€/kWh}=\text{price}_{€/MWh}/1000,
\]

بعدی و درست است. اگر PV/بار به صورت توان متوسط kW مدل شوند، هزینهٔ هر interval باید \(price_{€/kWh}\times power_{kW}\times1\,h\) باشد؛ اگر ورودی انرژی interval باشد، باید مستقیم در \(price_{€/kWh}\times energy_{kWh}\) وارد شود. بیشینهٔ ۰٫۲۲ €/kWh در CSV پاک‌شده با بیشینهٔ ۲۲۰ €/MWh گزارش داخلی سازگار است. این رابطه، مسئلهٔ صفرها یا زمان را حل نمی‌کند.

در CSV پاک‌شده ۷۰ قیمت صفر وجود دارد. ممیزی داخلی پرتغال در `results/v2_data_price_audit/time_price_audit_summary.json` می‌گوید ۶۲ مورد با صفر همان period رسمی پرتغال و ۸ مورد با قیمت ناصفر همان period تطابق دارد؛ هر هشت مورد با صفر period بعدی تطابق دارند. مقایسهٔ full-series نیز برای ۸٬۳۲۶ جفت درون‌تاریخی، MAE برابر ۶٫۰۲ برای period یکسان و ۴٫۷۲ €/MWh برای period بعدی می‌دهد، ولی هنوز ۶۲ تطابق period یکسان وجود دارد. نتیجهٔ منصفانه این است: نشانه‌ای از offset هست، اما شاهد کافی برای shift سراسری، حذف صفرها یا جایگزینی آن‌ها نیست.

OMIE در صفحهٔ رسمی price، period اول را از `00:00` تا `00:15 CET` بیان می‌کند و نتایج را برای سیستم‌های اسپانیا و پرتغال جداگانه عرضه می‌کند. صفحهٔ رسمی بازار نیز جلسهٔ day-ahead را در `12:00 CET` برای تعیین قیمت و انرژی ۲۴ ساعت روز بعد توصیف می‌کند. [3] [4] این دو صفحهٔ بازیابی‌شده صفحه‌های جاری هستند: ساعت جلسه و نقطهٔ آغاز period را تأیید می‌کنند، اما قرارداد انتشارِ نتیجه در سال ۲۰۲۳، نام/تعریف دقیق فیلد فایل‌های دانلودشده و نگاشت آن‌ها به timestampهای پروژه را تأیید نمی‌کنند.

بنابراین عبارت کنونی مقاله که A2 را از «۱۳:۰۰ local time» در دسترس می‌داند، به‌درستی با برچسب **assumption** آمده است؛ اما نباید به‌عنوان زمان انتشار رسمی OMIE، یا به‌عنوان واقعیت deployable برای ۲۰۲۳، خوانده شود. «۱۲:۰۰ CET جلسهٔ بازار» با «۱۳:۰۰ local زمان دسترس‌پذیری نتیجه» یک چیز نیست. تا وقتی local zone و زمان انتشارِ فایل مشخص نشود، هیچ تعارض قطعی یا تأیید قطعی میان آن‌ها نمی‌توان نتیجه گرفت.

همچنین قیمت OMIE قیمت clearing day-ahead بازار است، نه به‌خودی‌خود تعرفه/قبض ساختمان. صفحهٔ OMIE از bid عاملان بازار و سازوکار بازار روزبعد صحبت می‌کند و مقالهٔ داده نیز فقط منبع قیمت را OMIE معرفی می‌کند. [2] [4] بدون قرارداد خرده‌فروشی، اجزای شبکه/مالیات/عوارض، export remuneration و قانون تسویه، نتایج یورویی فقط **day-ahead energy-market-cost proxy** هستند، نه صرفه‌جویی تأییدشدهٔ قبض.

## ۴. timestamp، تاریخ بازار و DST

ستون `date` در ورودی پاک‌شده timezone-naive است. پیوستگی ۸٬۷۶۰ ساعته و نبود duplicate، صرفاً ترتیب کامل index را ثابت می‌کند؛ UTC، `Europe/Lisbon`، برچسب ساعت شروع یا پایان interval، و تاریخ عملیاتی OMIE را تعیین نمی‌کند. به‌ویژه، نمایش محلی DST بدون offset عموماً ساعت حذف‌شده/تکراری دارد؛ سری naive نه امکان تمایز دو ساعت تکراری پاییز را دارد و نه ثابت می‌کند که نمایش محلی نبوده است. پس تاریخ‌های نمایش‌داده‌شده را نباید بی‌دلیل «تاریخ واقعی بازار» نامید.

ممیزی داخلی قبلی به‌درستی days با ۲۳، ۲۴ و ۲۵ period در فایل‌های OMIE و مورد mismatch روز ۲۵-period را ثبت کرده است. با این حال، نتایج موجود فقط مقایسهٔ sensitivity هستند: آن‌ها نه UTC-to-Portugal conversion را اثبات می‌کنند و نه با یک offset، price series تصحیح‌شده تولید می‌کنند. نگه‌داشتن P0 و برچسب‌گذاری صفرها تا پایان ممیزی قرارداد، درست است.

**اصلاح دست‌یافتنی و لازم پیش از ادعای اقتصادی قوی:** یک ledger رسمی برای کل ۲۰۲۳ بسازید که برای هر فایل OMIE، URL، hash، زمان بازیابی، میدان تاریخ، شماره period، منطقهٔ Portugal، resolution، timezone نوشته‌شده در فایل/سند، و تعریف start/end interval را نگه دارد. سپس نگاشت کاندید به index پروژه را جداگانه برای روزهای ۲۳/۲۴/۲۵-period و boundary روز انجام دهید. تنها اگر یک نگاشت منبع‌پذیر همهٔ این موارد را حل کرد، سری قیمت جدید را نسخه‌بندی کنید و همهٔ تصمیم‌های قیمت‌محور را از ابتدا اجرا کنید. تا آن زمان، P1/P2/P3 فقط sensitivity هستند و P0 نباید بی‌صدا overwrite شود.

## ۵. واجدشرایط‌بودن external-site: نتیجهٔ واقعی، اما نه external validation

این ممیزی گیت‌های هفت نامزد را دوباره اجرا نکرد. خوانش `results/step3b/REVIEW_PACKAGE_step3b.md`، `STEP3B_GATE_REPORT.md` و ماتریس نشان می‌دهد نتیجهٔ ثبت‌شده **۰ site-year واجد شرایط** است. بنابراین ادعای «external validation completed» نادرست است، ولی عبارت «گیت external-site به‌درستی شکست خورد و هیچ نتیجهٔ خارجی تولید نشد» مستند است.

نکته‌های مهم و محدود به provenance عبارت‌اند از:

- OPSD `DE_KN_residential6/2017` پس از screen، ۸٬۷۶۰ ساعت PV/import/export معتبر داشت و join با UTC انجام شد؛ اما قیمت `DE_LU_price_day_ahead` در همان سال ۸٬۷۶۰ مقدار خالی دارد. گیت price رد شده است. در OPSD، مقادیر خام انرژی kWh برای period شروع‌شونده در timestamp هستند، نه kW لحظه‌ای؛ در interval یک‌ساعته، average kW از نظر عددی با kWh دوره برابر است، اما معنا تغییر نمی‌کند. این تمایز در گزارش STEP 3b درست رعایت شده است.
- Estonia 2023 از نظر دسترسی، CC BY، سیگنال‌های paired، واحد kW و مسیر Nord Pool promising است، اما آرشیو ۲٫۶ GB دانلود و شمارش نشده و timestamp/aggregation بررسی نشده است؛ دو گیت `not_attempted` هستند، نه fail. گزارش نامزد نیز صراحتاً می‌گوید kW باید برای انرژی ساعتی aggregate/integrate شود، نه اینکه همان مقدار kWh خوانده شود.
- برای Madeira، ماتریس و تصمیم نهایی به‌درستی paired-load را به علت net-load/grid draw به‌جای gross load و price را به علت نبود مسیر same-market day-ahead رد می‌کنند. با این حال، جدول در `results/step3b/evidence/ptprosumer_madeira_candidate_audit.md` برای `paired_pv_load` به‌طور ناسازگار `pass` نوشته، در حالی که متن همان فایل و گزارش نهایی signal را برای پروتکل نامقبول می‌دانند. این یک **ناسازگاری مستندات status** است؛ نه نتیجهٔ عددی و نه مجوزی برای واجدشرایط دانستن Madeira.

**اصلاح دست‌یافتنی:** status نامزد Madeira در evidence باید با ماتریس (`fail`، همراه با دلیل `net-load is not gross load`) یکسان شود. برای ایجاد external validation، ابتدا باید دست‌کم سه site-year همهٔ گیت‌ها، شامل قیمت رسمی هم‌بازار و قرارداد واحد/زمان، را بگذرانند. فقط پس از آن اجرای کنترل، bootstrap یا inference مجاز است. دانلود و ممیزی دقیق Estonia یک مسیر بالقوه است، نه نتیجه یا تعهدِ تکمیل‌شده.

## ۶. موانع باز و تصمیم پیشنهادی برای ادعاها

| مانع دقیق | چرا هنوز باز است | اصلاح عملی و حد ادعا تا آن زمان |
|---|---|---|
| ماهیت و مقیاس PV/بار | Zenodo هم kWh و هم kW می‌گوید؛ استدلال `/1000` تأیید نویسنده نیست. | از نویسندگان/مستند اصلی، unit، scale، averaging/energy و interval را بگیرید. تا آن زمان فقط «working W-to-kW interpretation» بنویسید. |
| timezone، start/end interval و market date | `date` naive است؛ OMIE period/CET و فایل‌های ۲۳/۲۵-period با index پروژه نگاشت منبع‌دار نشده‌اند. | ledger و نگاشت رسمی ۲۰۲۳ بسازید. تا آن زمان «ordered naive hourly index» بنویسید، نه UTC/local market time. |
| صفرهای قیمت و offset | ۶۲/۷۰ match مستقیم با صفر است اما ۸ mismatch به period بعدی می‌خورند. | صفرها را نگه‌دارید و flag کنید؛ تصحیح یا imputation تنها پس از نگاشت کامل و rerun همهٔ مسیرهای قیمت‌محور. |
| فرض دسترس‌پذیری A2 | OMIE جلسهٔ ۱۲:۰۰ CET را می‌گوید؛ publish/availability زمان ۲۰۲۳ و معادل local مدل مستند نیست. | `13:00 Europe/Lisbon` را صریحاً engineering assumption بنویسید یا با مدرک آرشیوی OMIE جایگزین کنید. |
| «هزینه» در برابر «قبض» | OMIE wholesale/day-ahead و tariff ساختمان یکی نیستند. | همهٔ euro outputs را market-price proxy بنامید؛ برای bill saving tariff/settlement کامل لازم است. |
| external validation | zero eligible site-year؛ هیچ نتیجهٔ خارجی ساخته نشده است. | گیت‌ها را پیش از مدل‌سازی روی ≥۳ site-year کامل کنید؛ تا آن زمان هیچ generalization/multisite claim نکنید. |
| aging و stochastic MPC | با این ممیزی حل نمی‌شوند؛ گزارش‌های پروژه آن‌ها را باز اعلام می‌کنند. | proxy aging را proxy نگه دارید؛ از ادعای aging validation یا completed stochastic MPC خودداری کنید. |

## ۷. متن انگلیسی پیشنهادی برای مقاله (بدون اعمال تغییر)

متن زیر برای جایگزینی/افزودن است؛ تغییر آن در manuscript در این مأموریت انجام نشده است.

**برای Section 3.2، پس از جملهٔ نخست یا به جای دو بند 3.2:**

> The official source metadata are internally inconsistent: the Zenodo record’s high-level description calls the annual hourly PV and consumption data kWh, whereas its sheet description and the associated data paper label the corresponding columns kW. We therefore do not claim source-confirmed physical units for the raw PV and load values. For the implemented one-hour discrete model, the transformed series are treated as hourly-average power in kW under a working W-to-kW scale interpretation, \\(\bar p_t=\mathrm{rawPV}_t/1000\\) and \\(\bar l_t=\mathrm{rawLoad}_t/1000\\). Interval energy is \\(\bar p_t\Delta t\\) and \\(\bar l_t\Delta t\\) in kWh, with \\(\Delta t=1\\) h. The scale interpretation is supported by physical-plausibility evidence but is not author-confirmed and does not resolve the kW-versus-kWh metadata conflict. If the raw observations are confirmed to be interval energy rather than average power, the input must be treated as kWh per interval and the power-constrained formulation revised accordingly.

**برای Section 3.3، پس از جملهٔ اول:**

> The data article attributes the EUR/MWh series to OMIE and to Portuguese market conditions. We use EUR/kWh = EUR/MWh/1000, so an hourly market-energy cost is price times interval energy. This is a day-ahead market-price proxy, not a building retail-bill calculation: no site-specific retail contract, network charge, tax, settlement, or export-remuneration rule is represented. The zero-price and period-alignment audit is retained without alteration. A single mapping from the dataset’s timezone-naive timestamps to OMIE delivery periods, including start/end-of-interval convention and 23/25-period days, has not been source-verified; P0 is therefore retained and alternative mappings are sensitivity analyses rather than corrections.

**برای Section 5، جایگزین جملهٔ A2 و جملهٔ بعد از آن:**

> A2 is evaluated on an ordered, timezone-naive hourly index. It assumes that remaining same-day prices and all next-day prices are available from 13:00 Europe/Lisbon; this is an engineering information-set assumption, not verified 2023 OMIE publication metadata. OMIE’s public market description identifies a 12:00 CET day-ahead market session, but the retrieved documentation does not by itself establish the availability time or field-to-timestamp mapping of the 2023 files used here. No actual UTC, local-clock, or OMIE delivery-period interpretation is inferred from the 8,760-row timestamp column.

**برای Sections 8–10 یا Data Availability:**

> No external validation result is reported. The pre-registered external-site screen found zero eligible site-years, so no external controller run, site-level bootstrap, or pooled inference was performed. The review archive contains the cleaned modelling input and source manifests, but not the raw Zenodo workbooks or raw daily OMIE files; exact reconstruction of the raw-to-cleaned chain requires re-downloading the listed source files and applying a documented mapping.

## منابع

[1]: https://zenodo.org/records/15394961 "Zenodo dataset record: Dataset for daily energy management"

[2]: https://pmc.ncbi.nlm.nih.gov/articles/PMC12175720/ "Daily data for energy management: Renewable generation, consumption and storage"

[3]: https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price "OMIE day-ahead price results"

[4]: https://www.omie.es/en/mercado-de-electricidad "OMIE electricity market description"
