# ارزیابی نامزد: Ausgrid Solar Home Electricity Data + قیمت رسمی AEMO NSW

**نتیجهٔ مقدماتی: `ineligible`.** این نتیجه، پذیرش یا رد کیفی دادهٔ Ausgrid نیست؛ دلیل قطعی آن گیت ۷ است. AEMO برای NEM قیمت واقعیِ dispatch/spot منتشر می‌کند، اما آن قیمت درون‌روز و ۵ دقیقه‌ای است. خروجی‌ای که تا پایان روز بازار بعد را پوشش می‌دهد، صراحتاً *forecast* و هر نیم‌ساعت بازنگری‌شونده است، نه یک قیمت تسویه‌شدهٔ day-ahead ثابت. پروتکل جایگزین کردن dispatch price را نیز منع می‌کند. افزون بر آن، گیت‌های ۱، ۴، ۵ و ۶ بدون دریافت و ممیزی فایل خام نباید `pass` شوند.

**زمان دسترسی و بررسی:** ۲۶ اکتبر ۲۰۲۶، ۱۸:۴۴ تا ۱۸:۴۷ UTC (برابر ۲۲:۱۴ تا ۲۲:۱۷ ‎+03:30). جست‌وجوی وب، سپس واکشی مستقیم صفحات رسمی Ausgrid، AEMO و NEMWeb انجام شد. دریافت آرشیو ۵۷ MB داده انجام نشد، مطابق با این‌که دانلود حجیم برای این غربال لازم نبود.

## جدول هفت‌گیت

| گیت | status | شواهد و داوری |
|---|---|---|
| ۱. فایل خام عمومی با URL/version/hash | `not_attempted` | یادداشت داده می‌گوید هر سال CSV جدا در ZIP بوده است، اما URL تاریخی Ausgrid اکنون محتوای قابل‌استخراج نمی‌دهد و فهرست جاری Ausgrid نیز فقط دو مجموعه‌دادهٔ دیگر را نشان می‌دهد، نه Solar Home [2] [4]. یک کپی ثالثِ قابل‌دسترسی در `https://pierreh.eu/downloads/Ausgrid_solar_home_data.zip` در زمان بررسی HTTP 200، اندازهٔ 57,038,633 بایت و آخرین‌تغییر ۲۷ مه ۲۰۲۶ داشت [5]؛ اما ناشر اصلی نیست، manifest/version رسمی یا hash رمزنگاری‌شدهٔ آن ارائه نشد، و hash فایل خام عمداً محاسبه نشد. بنابراین این گیت پاس نیست. |
| ۲. مجوز صریح بازاستفاده | `pass` | یادداشت دادهٔ Ausgrid برای همان ZIP می‌گوید «data for use by organisations and individuals»، با کاربردهای نمونه از جمله research و policy-making [4]. این برای استفادهٔ تحلیلی در مقاله مجوز صریحِ زمینه‌ای می‌دهد، هرچند نام مجوز استانداردی مانند CC ندارد و attribution یا حق بازنشر را جداگانه تعیین نمی‌کند. بند عمومی وب‌سایت Ausgrid نیز «unless otherwise indicated» است؛ یادداشت داده همان indication اختصاصی است [3] [4]. این pass فقط به دادهٔ اصلیِ توصیف‌شده در یادداشت مربوط است، نه به مجوز کپی ثالث. |
| ۳. PV و بار ناخالصِ زوج‌شده در یک site/time | `pass` | سند فنی، یک `Customer` ID، تاریخ، و ۴۸ بازهٔ نیم‌ساعتی برای هر ردیف تعریف می‌کند و سه دستهٔ همان ساختار را مشخص می‌سازد: `GG` = gross PV generation که جدا از بار خانوار اندازه‌گیری شده، `GC` = general consumption، و `CL` = controlled-load consumption [4]. رکورد CSIRO نیز همین سه اندازه‌گیری را برای ۳۰۰ خانه و بازهٔ نیم‌ساعتی تأیید می‌کند [1]. برای بازسازی بار کل، `GC` و هر `CL` موجود باید با همان Customer/date/interval نگه‌داری شوند؛ نبود CL نباید به‌صورت پنهان صفر یا fill شود. |
| ۴. حداقل ۸٬۰۰۰ ساعت معتبر در یک site-year پس از ممیزی | `not_attempted` | یادداشت می‌گوید ۳۰۰ مشتری برای ۲۰۱۰–۱۱ «full set of actual data» داشتند و `Row Quality` خالی یعنی همهٔ نیم‌ساعت‌ها actual؛ `NA` یعنی یک یا چند مقدار estimate/substitute است [4]. این، وجود دست‌کم ۳۰۰ site-yearِ بالقوه برای ۲۰۱۰–۱۱ را محتمل می‌کند، اما شمارش واقعیِ رکوردهای `Row Quality`، gap، duplicate، DST و تبدیل نیم‌ساعت به ساعت انجام نشده است. در نتیجه شرط پس از ممیزی اثبات نشده است. |
| ۵. واحد، علامت و تبدیل روشن | `not_attempted` | مستندات واحد و علامت پایه را روشن می‌کند: هر مقدار، انرژیِ kWh در نیم‌ساعتِ منتهی به برچسب زمان است و برای مصرف و تولید هر دو مثبت است؛ توان متوسط بازه در kW برابر `2 × E_kWh` است [4]. با این حال سند دربارهٔ clipping، حد/اشباع متر یا آزمون دامنهٔ مقادیر خام تصریحی ندارد و خود فایل برای این بررسی باز نشده است؛ بنابراین با استاندارد سخت‌گیرانهٔ پروتکل نباید pass ثبت شود. |
| ۶. timezone/DST/timestamp و aggregation روشن | `not_attempted` | یادداشت، برچسبِ پایان‌بازه را دقیق می‌گوید: ستون `0:30` انرژی ۰۰:۰۰ تا ۰۰:۳۰ و ستون آخر انرژی ۲۳:۳۰ تا ۰۰:۰۰ است؛ ۴۸ ستون در روز دارد؛ و زمان را EST و در تابستان EDT معرفی می‌کند [4]. اما قرارداد عملیِ روزهای گذار DST—وجود/نبود ساعت تکراری یا حذف‌شده و نگاشت ۴۸ ستون به timestamp یکتای UTC—صریح نیست. تا مشاهدهٔ فایل خام و ثبت یک قرارداد تبدیل قابل‌بازتولید، این گیت pass نیست. |
| ۷. قیمت day-ahead رسمی، آزاد و هم‌بازار/ناحیه/سال | `fail` | AEMO دادهٔ عمومی ۵دقیقه‌ای dispatch و RRP منطقه‌ای را در CSV/ZIP منتشر می‌کند [7] [10] و Dashboard آن `TradingPrice.RRP` را spot price 5-min می‌نامد [8]. اما منبع رسمی AEMO صریحاً Pre-dispatch را «30-minute predispatch **forecast** … to the end of the next market day» و هر نیم‌ساعت به‌روزشونده توصیف می‌کند [6]. Dashboard نیز آن را `PreDispatchPrice.RRP` و «Forecast Spot price» می‌نامد [8]. در NEM، dispatch هر ۵ دقیقه اجرا می‌شود و قیمت spot از آن ساخته می‌شود [9]. پس هیچ‌یک یک قیمت day-aheadِ تسویه‌شده و ثابت برای NSW در سال‌های دادهٔ Ausgrid نیست: dispatch ممنوعِ پروتکل است و pre-dispatch forecast جایگزینِ آن نمی‌شود. |

## شواهد فنی دادهٔ Ausgrid

رکورد CSIRO/NEAR، منبع داده را Ausgrid و محتوا را «half-hourly gross solar generation, net controlled load and general electricity consumption» برای ۳۰۰ خانهٔ دارای پنل معرفی می‌کند و می‌گوید این خانه‌ها سه سال پیوستهٔ تولید خورشیدی ۲۰۱۰–۱۱ تا ۲۰۱۲–۱۳ دارند [1]. یادداشت فنی ۲۲ اوت ۲۰۱۴، نسخه‌بندی عملی را سه سال مالی جداگانه—۱ ژوئیهٔ ۲۰۱۰ تا ۳۰ ژوئن ۲۰۱۳—و ساختار CSV را توضیح می‌دهد [4].

این یادداشت از یک مخزن ثالث واکشی شد، نه از Ausgrid؛ برای قابلیت ردگیری، SHA-256 فایل PDF واکشی‌شده چنین است:

```text
05efccf64d45356d368a6b5c7d8f4e0990bd07ddf92afa3cf303cfbf3f39b156
```

این hash فقط hash یادداشت است، نه hash دادهٔ خام، و نباید به‌اشتباه به‌عنوان provenance فایل CSV/ZIP ثبت شود. URL تاریخی که در منابع پیرامونی به Ausgrid نسبت داده شده بود در واکشی مستقیم محتوای قابل‌استخراج نداشت؛ صفحهٔ فعلی «Research data sets» Ausgrid نیز Solar Home را نشان نمی‌دهد [2]. لذا تنها URL فعلیِ داده که در بررسی پاسخ داد، همان کپی ثالث [5] است؛ استفاده از آن بدون تأیید کتبی Ausgrid یا hash مرجعِ منبع اصلی برای مقاله توصیه نمی‌شود.

## شواهد قیمت AEMO NSW و دلیل رد

AEMO می‌گوید MMS، سامانهٔ عمده‌فروشی NEM است و دادهٔ عمومی از NEMWeb در دسترس است [11]. URL مستقیم آرشیو dispatch رسمی عبارت است از `https://www.nemweb.com.au/REPORTS/ARCHIVE/DispatchIS_Reports/`؛ فهرست آن واقعاً فایل‌های تاریخ‌دار `PUBLIC_DISPATCHIS_YYYYMMDD.zip` را نشان می‌دهد [10]. این مسیر برای RRP واقعی/spot مفید است، اما گیت ۷ اجازهٔ جایگزینی dispatch price را نمی‌دهد.

برای پیش‌بینی، URL رسمی AEMO `https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/pre-dispatch` است. این صفحه، فایل ۳۰دقیقه‌ای تا پایان روز بازار بعد و آرشیوهای هفتگی را معرفی می‌کند، ولی آن را forecast می‌نامد [6]. بنابراین این نامزد را نمی‌توان با تغییر نام forecast به «day-ahead price» یا با استفاده از قیمت dispatch نجات داد. چنین جایگزینی با گیت ۷ پروتکل ناسازگار است.

## دامنهٔ site-yearهای محتمل

حداقل **۳۰۰ site-year بالقوه برای ۲۰۱۰–۱۱** مستند است، زیرا یادداشت همان ۳۰۰ مشتری را دارای مجموعهٔ کامل actual در آن سال معرفی می‌کند [4]. همچنین سه سال پیوستهٔ PV برای ۳۰۰ خانه مستند است؛ از نظر PV به‌تنهایی تا **۹۰۰ customer-year** قابل تصور است [1] [4]. این ارقام تعداد site-year واجدشرایط نیستند: کیفیت بارِ زوج‌شده، حالت `NA`، gap، قرارداد DST و آستانهٔ ۸٬۰۰۰ ساعت برای هر site-year هنوز محاسبه نشده‌اند.

## توصیهٔ عملی بعدی

این نامزد در مقالهٔ چندسایتی PV–battery با تعریف فعلی گیت‌ها وارد نشود، زیرا گیت ۷ `fail` است. اگر تیم تحقیق بخواهد ارزش دادهٔ Ausgrid را جداگانه حفظ کند، فقط پس از اخذ/ثبت یک URL اصلی یا اجازهٔ کتبی Ausgrid باید مراحل زیر انجام شود:

1. ZIP اصلی هر سال را در `data/external_sites/raw/` بگیرد، SHA-256 هر فایل و نام/version را ثبت کند، و منشأ آن را از کپی ثالث جدا نگه دارد.
2. برای هر Customer/year، فقط ردیف‌های actual را ممیزی کند؛ `GG` را با `GC` و در صورت وجود `CL` با کلید Customer/date/interval جفت کند؛ سپس ساعت‌های معتبر، gap و duplicate را بشمارد.
3. یک نگاشت آزموده‌شدهٔ EST/EDT به timestamp یکتای UTC و قاعدهٔ تبدیل نیم‌ساعتی به ساعتی بنویسد و هر clipping یا range anomaly را افشا کند.
4. اگر استفاده از Ausgrid با قیمت لازم است، سؤال پژوهش/پروتکل باید رسماً از «day-ahead price» به سیگنال دیگری تغییر کند و پیش از استفاده، گیت ۷ بازنویسی و تصویب شود. تا آن زمان، نه `PreDispatchPrice.RRP` و نه `TradingPrice.RRP` جایگزین مجاز نیستند.

## References

[1]: https://near.csiro.au/assets/42966a8f-bc3c-4bde-91d6-91bc5826aa21 "CSIRO NEAR record for Ausgrid Solar Home Electricity Data"

[2]: https://www.ausgrid.com.au/about-us/about-ausgrid/research-data-sets "Ausgrid research data sets"

[3]: https://www.ausgrid.com.au/disclaimer "Ausgrid website disclaimer"

[4]: https://raw.githubusercontent.com/rockey-abhishek/Ausgrid-Dataset/main/Ausgrid%20solar%20home%20electricity%20data%20notes%20%28Aug%202014%29.pdf "Archived copy of Ausgrid Solar Home Electricity Data notes"

[5]: https://pierreh.eu/downloads/Ausgrid_solar_home_data.zip "Third-party self-hosted Ausgrid data archive"

[6]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/pre-dispatch "AEMO Pre-dispatch data"

[7]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/dispatch "AEMO Dispatch data"

[8]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/data-dashboard-nem "AEMO NEM data dashboard"

[9]: https://www.aemc.gov.au/energy-system/electricity/electricity-market/how-power-dispatched-across-system "AEMC explanation of NEM dispatch and spot prices"

[10]: https://www.nemweb.com.au/REPORTS/ARCHIVE/DispatchIS_Reports/ "NEMWeb DispatchIS archive"

[11]: https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data "AEMO Market Management System data"
