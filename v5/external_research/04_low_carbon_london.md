# ارزیابی نامزد خارجی ۰۴ — Low Carbon London: PV/بار و قیمت رسمی UK

**نتیجهٔ مقدماتی: ineligible.** این وضعیت به معنی رد نامزد برای مقالهٔ PV–battery چندسایتی است، نه داوری دربارهٔ ارزش داده برای مطالعات بار. آرشیو عمومی رسمی LCL یک سری «مصرف انرژی» خانوار است؛ شواهد اولیه‌ای برای یک جفتِ هم‌سایت و هم‌زمانِ **تولید PV و بار ناخالص** در آن انتشار وجود ندارد. افزون بر آن، تعرفه‌های اعلام‌شده یک آزمایش dToU خرده‌فروشی‌اند، نه قیمت رسمی بازار روز-بعد. بازار مرتبطِ UK در ۲۰۱۳ N2EX بوده، اما دسترسی به آرشیو رسمیِ ساعتی آن در Data Portal با اشتراک/هزینه عرضه می‌شود؛ بنابراین شرط «رایگان» گیت ۷ احراز نمی‌شود. [1] [5] [6] [7]

زمان دسترسی به منابع وب و آزمون سرآیند فایل: **۲۰۲۶-۱۰-۲۶، ۱۹:۰۱ تا ۱۹:۰۲ UTC** (برابر با **۲۲:۳۱ تا ۲۲:۳۲ +03:30**). در این ارزیابی دانلود کامل ۸۰۱٬۶۷۴٬۹۴۹‌بایتی فایل انجام نشد. یک پیشوند محدود فقط برای کنترل فرمت دریافت و بلافاصله حذف شد؛ به دلیل فشرده‌سازی Deflate64، سرستون CSV از آن استخراج نشد. پس هیچ ویژگی پنهانی از فایل خام فرض نشده است.

## فایل رسمی و شناسهٔ نسخه

رکورد رسمی London Datastore سه منبع را فهرست می‌کند: `LCL-FullData.zip`، همان داده در ZIP بخش‌بندی‌شده، و `Tariffs.xlsx`. توضیح منبع می‌گوید فایل CSV شامل خوانش مصرف انرژی، شناسه یکتای خانوار، تاریخ و زمان است؛ ۵٬۵۶۷ خانوار را از نوامبر ۲۰۱۱ تا فوریهٔ ۲۰۱۴ پوشش می‌دهد و مقدار انرژی را بر حسب kWh در هر نیم‌ساعت معرفی می‌کند. [1]

**URL مستقیم فایل خام:** [LCL-FullData.zip](https://data.london.gov.uk/download/vqm0d/3527bf39-d93e-4071-8451-df2ade1ea4f2/LCL-FullData.zip). در زمان دسترسی، پاسخ HTTP برای همین URL این فرادادهٔ ثبت‌پذیر را داد: `Content-Length: 801674949`، `Last-Modified: 2025-10-21T18:46:36.000Z` و `ETag: "07d8165b18b7212c210c5fbbf5c41504-153"`. این ETag یک **شناسه/validator HTTP** است؛ آن را SHA-256 نمی‌نامم. صفحهٔ رکورد نیز «Last update: 7 April 2022» نشان می‌دهد. این دو تاریخ را نباید بدون توضیح به یک «نسخه» تقلیل داد. برای هر دریافت آینده باید SHA-256 فایل کامل محاسبه و همراه همین URL، ETag و تاریخ ثبت شود. [1] [2]

## جدول هفت‌گیت

| گیت | وضعیت | شواهد و استدلال قابل بازبینی |
|---|---|---|
| ۱. فایل خام عمومی، URL/version/hash | **pass** | ZIP خام عمومی با URL مستقیم بالا در رکورد رسمی آمده است و نسخه/ردیاب ثبت‌پذیر دارد: تاریخ به‌روزرسانی رکورد، `Last-Modified` و `ETag` مشاهده‌شده در HTTP. [1] [2] توجه: SHA-256 محلی هنوز محاسبه نشده و باید در manifest دریافت آینده افزوده شود؛ ETag را به‌اشتباه SHA-256 تلقی نکنید. |
| ۲. مجوز صریح بازاستفاده | **pass** | همان رکورد رسمی برای این dataset مجوز **Creative Commons Attribution 4.0** را صریحاً نمایش می‌دهد. متن CC BY 4.0 اجازهٔ share و adapt، از جمله تجاری، را با شرط attribution می‌دهد. [1] [3] |
| ۳. PV و بار ناخالص زوج‌شده در همان سایت/زمان | **fail** | انتشار عمومی LCL فقط «energy consumption»، شناسهٔ خانوار و تاریخ/زمان را معرفی می‌کند و فهرست سه منبع آن فایل PV جداگانه یا اندازه‌گیری بار ناخالصِ زوج‌شده را نشان نمی‌دهد. [1] گزارش رسمی Ofgem می‌گوید در **پروژه**، ۱۵ محل DG پایش شدند که فقط دو محل PV بودند؛ این با وجود سری PV در ZIP عمومیِ household smart-meter یکسان نیست و هیچ نگاشت site/timestamp برای جفت PV–gross-load نمی‌دهد. [4] پس ادعای جفت‌شدگی لازم پشتیبانی نمی‌شود. |
| ۴. حداقل ۸٬۰۰۰ ساعت معتبر در یک site-year پس از ممیزی | **not_attempted** | Ofgem از یک دستاورد پروژه، «۱۶٬۳۰۰ مصرف‌کننده با یک سال کامل ۲۰۱۳ و خوانش نیم‌ساعتی» یاد می‌کند، اما انتشار عمومیِ بررسی‌شده ۵٬۵۶۷ خانوار است. [1] [4] این دو شمارش را معادل نگرفتم. شمارش رکوردهای هر شناسه، missing/duplicate، کیفیت، و تعریف «معتبر» بر فایل خام انجام نشده است؛ مهم‌تر آن‌که site-year PV–بار برای ممیزی موجود نیست. |
| ۵. واحد، علامت و تبدیل روشن | **not_attempted** | رکورد رسمی کمیت را «energy consumption, in kWh (per half hour)» می‌نامد؛ بنابراین واحد و نیم‌ساعتی‌بودن معلوم است. [1] ولی در منبع بررسی‌شده sign convention، تمایز import/net/gross load، clipping و دستور تبدیل بازتولیدپذیر برای یک جفت PV–بار تعریف نشده است. با نبود گیت ۳، معنای موردنیاز برای مدل PV–battery قابل تثبیت نیست. |
| ۶. timezone/DST/timestamp و aggregation روشن | **not_attempted** | منبع رسمی فقط «date and time» و فاصلهٔ نیم‌ساعته را بیان می‌کند. [1] در آن منبع timezone، سیاست DST، timestamp-label (ابتدا/انتها)، و روش aggregation به ساعت مشخص نشده است. گزارش Ofgem نیز وجود گزارش کیفیت جداگانهٔ C5 را یاد می‌کند، اما این ارزیابی به سند در دسترس و منطبق با ZIP عمومی که این موارد را تثبیت کند، دست نیافت. [4] بنابراین نباید زمان را UTC یا Europe/London فرض کرد. |
| ۷. قیمت day-ahead رسمی و آزاد، همان بازار/ناحیه/سال | **fail** | `Tariffs.xlsx` در انتشار LCL، زمان‌بندی قیمت‌های dToU برای حدود ۱٬۱۰۰ مشترک در ۲۰۱۳ است؛ صفحهٔ رسمی آن را تعرفهٔ High/Low/Normal ارسال‌شده به مشترک توصیف می‌کند، نه قیمت wholesale day-ahead. [1] N2EX بازار UK با auction روز-بعد در ۲۰۱۳ بوده است. [7] فهرست رسمی Nord Pool آرشیو **N2EX Day Ahead Auction Prices، hourly، GBP/MWh، 2013–2022** را تأیید می‌کند؛ ولی صفحهٔ دسترسی Data Portal برای همین خدمت اشتراک سالانه و «Data Fee» اعلام می‌کند. [5] [6] بنابراین قیمت رسمیِ تاریخی وجود دارد، اما منبع رسمیِ **آزاد** و بازتولیدپذیر برای سال LCL در این بررسی تأیید نشد. Market Index Price رایگان Elexon نیز جایگزین مجاز نیست: Elexon آن را دادهٔ short-term از MIDPها و مؤلفهٔ محاسبهٔ System Buy/Sell Price معرفی می‌کند، نه فایل رسمی day-ahead N2EX. [8] |

## نکته دربارهٔ PV در خود پروژه

گزارش خاتمهٔ Ofgem نشان می‌دهد LCL فقط یک آزمایش smart-meter نبوده و کارهای دیگری، از جمله پایش DG، داشته است. در پایش DG، ۱۳ سایت CHP و دو سایت PV ذکر شده‌اند و ابزار ANM در محل DG به ابزار اندازه‌گیری یا کنترلر DG متصل بوده است. [4] این شاهد فقط وجود فعالیت PV در پروژه را نشان می‌دهد؛ **نه** انتشار عمومی، مجوز، دقت زمانی، یا پیوند آن دو سری PV به `LCLid`های فایل خانوار. از این رو نمی‌توان با وصل‌کردن «PVهای پروژه» به «مصرف خانوارهای ZIP» یک site-year ساخت.

## قیمت: منبع درست و منبع نامعتبر

برای ۲۰۱۳، N2EX نامزد منطقیِ بازار GB است: Nord Pool آن را حراج روز-بعدِ بازار برق UK معرفی کرده و از حجم روز-بعد در ۲۰۱۳ گزارش داده است. [7] با این حال، صفحهٔ Data Portal می‌گوید که کاربران برای دسترسی به دادهٔ تفصیلی، از جمله گزارش‌های قابل دانلود و historical datasets، اشتراک می‌گیرند؛ قیمت SOLO از €1,200 در سال شروع می‌شود و برای دادهٔ هر feed «Data Fee» سالانه وضع می‌شود. [6] بنابراین ثبت آن به‌عنوان «رایگان» نادرست است، حتی اگر دادهٔ موردنظر در فهرست تاریخچه موجود باشد. [5]

تعرفهٔ dToU LCL نیز نباید جایگزین شود. این تعرفه در سطح مشتریِ آزمایش و با سه نرخ از پیش‌تعریف‌شده بود؛ ورود آن به ستون day-ahead wholesale نقض گیت ۷ خواهد بود. [1] به همان دلیل، Market Index Priceهای APX/N2EX در Elexon هم نباید بی‌برچسب جای N2EX day-ahead auction بنشینند. [8]

## توصیهٔ عملی بعدی

این نامزد را با وضعیت **ineligible** در رجیستری مقالهٔ PV–battery چندسایتی ثبت کنید و هیچ site-yearی از آن را وارد STEP 3b یا تحلیل pooled نکنید. LCL ممکن است در یک تحلیل مستقلِ «مصرف/پاسخ به تعرفه» مفید باشد، اما نه به‌عنوان یک سایت PV–battery.

اگر هدف صرفاً راستی‌آزمایی امکان احیای نامزد است، فقط یک مسیر می‌تواند گیت ۳ را باز کند: از UK Power Networks یک فایل خام عمومی با مجوز روشن بخواهید که (الف) توان/انرژی PV، (ب) بار **ناخالص** همان محل، (پ) site ID مشترک و timestamp مشترک، و (ت) data dictionary شامل sign، timezone، DST و aggregation را ارائه کند. سپس، و فقط سپس، SHA-256 فایل کامل، ممیزی coverage حداقل ۸٬۰۰۰ ساعت معتبر، و تطبیق با یک سری واقعاً آزادِ رسمی N2EX GB برای همان سال انجام شود. تعرفهٔ LCL، PV مدل‌سازی‌شده، دادهٔ PV یک سایت دیگر، یا Market Index Price جایگزین قابل قبول نیست.

## منابع

[1]: https://data.london.gov.uk/dataset/smartmeter-energy-consumption-data-in-london-households-vqm0d "London Datastore SmartMeter Energy Consumption Data in London Households"

[2]: https://data.london.gov.uk/download/vqm0d/3527bf39-d93e-4071-8451-df2ade1ea4f2/LCL-FullData.zip "LCL FullData raw ZIP direct download"

[3]: https://creativecommons.org/licenses/by/4.0/ "Creative Commons Attribution 4.0 International"

[4]: https://www.ofgem.gov.uk/sites/default/files/docs/2015/04/lcl_close_down_report_0.pdf "Low Carbon London Project Closedown Report"

[5]: https://www.nordpoolgroup.com/4aabd6/globalassets/download-center/power-data-services/historical-market-data---data-portal.pdf "Nord Pool historical market data Data Portal list"

[6]: https://www.nordpoolgroup.com/en/services/power-market-data-services/dataportalregistration/ "Nord Pool Data Portal access and subscriptions"

[7]: https://www.nordpoolgroup.com/en/message-center-container/newsroom/exchange-message-list/2014/Q1/No-22014---2013-another-record-year-for-Nord-Pool-Spot-/ "Nord Pool 2013 N2EX UK day-ahead auction"

[8]: https://bmrs.elexon.co.uk/market-index-prices "Elexon Market Index Prices"

*Author: Manus AI*
