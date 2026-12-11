# ارزیابی نامزد: NIST NZERTF با PV/بار و قیمت day-ahead PJM

**نتیجهٔ مقدماتی: `ineligible`**

NZERTF یک مجموعه‌دادهٔ بسیار مستند از یک خانهٔ آزمایشگاهی در Gaithersburg, Maryland است. ارزیابی حاضر site-year اصلی را **Year 2: 2015-02-01 تا 2016-01-31** قرار داده است؛ رکورد رسمی همچنین **Year 1: 2013-07-01 تا 2014-06-30** را نشان می‌دهد.[1] [2] این یک preflight طبق پروتکل است، نه ممیزی کامل داده، مدل‌سازی PV–battery، یا داوری دربارهٔ کفایت علمی خود ساختمان.

**زمان دسترسی به URLهای این گزارش:** 2026-10-26، حدود 22:36 تا 22:41 ‎+03:30. صفحه‌ها با web search پیدا و سپس از URLهای رسمی/اولیه خوانده شدند. از دانلود کامل فایل‌های خام چندمگابایتی خودداری شد؛ فقط metadata کم‌حجم، سطرهای آغازین، و HTTP headerهای فایل‌ها خوانده شد.

## دامنه و فایل‌های مستقیم

- landing page و نسخهٔ رسمی Year 2: [DOI 10.18434/T46W2X، Version 1.0](https://doi.org/10.18434/T46W2X). خود DOI مجموعه را public و بازهٔ آن را 2015-02-01 تا 2016-01-31 معرفی می‌کند.[1]
- فایل ساعتی PV: [PV-hour.csv](https://s3.amazonaws.com/nist-netzero/2015-data-files/PV-hour.csv).
- فایل ساعتی مدارهای برق: [Elec-hour.csv](https://s3.amazonaws.com/nist-netzero/2015-data-files/Elec-hour.csv).
- فایل ساعتی زیرسامانهٔ load: [Load-hour.csv](https://s3.amazonaws.com/nist-netzero/2015-data-files/Load-hour.csv).
- metadata ساعتی: [Metadata-hour.csv](https://s3.amazonaws.com/nist-netzero/2015-data-files/Metadata-hour.csv) و [Data Dictionary v1.0](https://s3.amazonaws.com/nist-netzero/NZERTF-Data-Dictionary.docx).
- manifest یکپارچگی منتشرشده توسط NIST: [hashes.csv](https://pages.nist.gov/netzero/data/hashes.csv).[3]

صفحهٔ رسمی NIST صراحتاً می‌گوید داده‌ها minute-level جمع‌آوری و هم در سطح دقیقه و هم hourly aggregate در CSV منتشر شده‌اند؛ PV، Load و Elec زیرسامانه‌های جدا هستند. همچنین می‌گوید فایل Metadata شامل location، unit و روش aggregation است.[4]

## جدول هفت‌گیت

| گیت | status | شواهد و ارزیابی |
|---|---|---|
| 1. فایل خام عمومی، قابل دانلود، با URL/version/hash | **fail** | URLهای خام ساعتی بالا بدون ورود قابل دریافت‌اند و DOI، Version 1.0 را برای Year 2 ثبت می‌کند.[1] manifest رسمی نیز برای همان URLها SHA-256 و MD5 منتشر کرده است.[3] اما HTTP `Range` با `Accept-Encoding: identity` برای شیء زندهٔ همان URL اندازه‌های متفاوتی برگرداند: PV `4,963,784` byte در برابر `4,358,240` در manifest؛ Elec `12,743,335` در برابر `9,543,259`؛ Load `7,257,546` در برابر `4,828,681`؛ و Metadata `65,632` در برابر `69,048`. پاسخ‌ها `Content-Encoding: None` داشتند. پس digestهای منتشرشده نمی‌توانند hash فایل‌های زندهٔ فعلی با آن اندازه‌ها باشند و URL خام به یک artefact نسخه‌بندی‌شده با hash منطبق متصل نیست. بدون manifest اصلاح‌شده یا فایل versionedِ منطبق از NIST، شرط URL/version/hash برای فایل مورد استفاده رد می‌شود. |
| 2. مجوز صریح بازاستفاده و attribution | **pass** | رکورد رسمی data.gov برای Year 2 و Year 1 هر دو `license = https://www.nist.gov/open/license` دارند.[1] [2] مجوز NIST حق غیرانحصاری، غیرقابل‌لغو، بدون royalty و جهانی برای نشر، ساخت مشتق و توزیع داده را می‌دهد و attribution به NIST و اعلام تغییر را می‌خواهد.[5] |
| 3. PV و بار ناخالص زوج‌شده در یک سایت/زمان | **pass** | رکورد Year 2، یک NZERTF واحد با PV روی بام و «electricity consumption by all devices» را برای یک سال معرفی می‌کند.[1] Data Dictionary در بخش ENERGY USE، `Fuel=Electricity`، `Complete Fuel=TRUE`، `End Use Type=Whole Building` و `Complete End Use=TRUE` را ثبت می‌کند و ظرفیت PV را 10.24 kW می‌نویسد.[6] در نمونهٔ مستقیم هر سه فایل `PV-hour`، `Elec-hour` و `Load-hour`، ستون `Timestamp` و اولین زمان یکسان `2015-02-01 00:00:00-05:00` است. PV از مدارهای مصرف جداست، نه net load تنها. این pass فقط وجود سیگنال‌های هم‌مکان/هم‌زمان را تأیید می‌کند؛ پیش از تحلیل باید فهرست نهایی مدارهای مصرف و حذف دو ستون PV از بردار مصرف، بدون دوباره‌شماری، در ممیزی ثبت شود. |
| 4. حداقل 8,000 ساعت معتبر پس از ممیزی | **not_attempted** | ممیزی کامل hour-level اجرا نشد و هیچ شمارش «ساعت معتبر پس از gap/aggregation audit» گزارش نشده است. NIST خود هشدار می‌دهد دادهٔ گمشده با `NA` نمایش داده می‌شود، reset روزانه می‌تواند چند دقیقه gap بسازد و حسگرها گاهی zero خطادار دارند؛ برای Year 2 نیز یک gap حدود سه‌روزه گزارش شده است.[4] بنابراین طول nominal یک‌سال جایگزین آزمون 8,000 ساعت نیست. |
| 5. واحد، علامت و تبدیل روشن | **not_attempted** | شواهد قابل‌استفاده وجود دارد: Data Dictionary انرژی را «accumulated energy consumption or delivery» و توان را «instantaneous power consumption or delivery» تعریف می‌کند.[6] Metadata ساعتی برای PV، انرژی AC خروجی inverter را `Wh` با `Hour value` و توان تولیدی را `W` با `Average` تعریف می‌کند؛ صفحهٔ NIST نیز می‌گوید دما average، cumulative energy آخرین reading ساعت، و insolation sum می‌شود.[4] با این حال، برای سری **بار ناخالص نهایی** هیچ transform و sign convention صریح و بررسی‌شده‌ای برای فهرست مدارها، دوباره‌شماری احتمالی، یا clipping ثبت نشده است. در نبود آن، pass داده نمی‌شود. |
| 6. timezone/DST/timestamp و aggregation روشن | **not_attempted** | Data Dictionary `Reading Time Zone Code = EST, EDT` و `Interval Type = Minutely` را ثبت می‌کند.[6] نمونهٔ فایل ساعتی نیز offsetهای ISO-8601 مانند `-05:00` و `-04:00` را نشان می‌دهد؛ روش aggregation به‌طور کلی در صفحهٔ NIST شرح داده شده است.[4] با این همه، منبع بررسی‌شده صراحتاً نمی‌گوید label ستون `Timestamp` ابتدای interval است یا انتهای آن، و ممیزی رفتار ساعت حذف‌شده/تکراری DST و تبدیل نهایی به قرارداد زمانی PJM انجام نشده است. پروتکل این چهار جزء را باهم می‌خواهد؛ بنابراین status pass نیست. |
| 7. قیمت day-ahead رسمی، آزاد، هم‌بازار/ناحیه و هم‌سال | **fail** | PJM Data Miner feed رسمی `Day-Ahead Hourly LMPs` را عرضه می‌کند و فیلدهای `Datetime Beginning UTC`، `Datetime Beginning EPT`، `Transmission Zone` و اجزای `Total LMP Day Ahead` را نشان می‌دهد.[7] بنابراین feed از نظر نوع قیمت، day-ahead و رسمی است. اما PJM می‌گوید API key رایگان پس از ثبت‌نام و تأیید لازم است و در Terms می‌گوید اطلاعات Data Miner «for internal use only» است و بازنشر داده یا مشتق آن بدون `PJM-issued Redistribution License` «strictly prohibited» است.[8] این شرط با «آزاد» و بازاستفاده/بازنشر بازتولیدپذیرِ لازم در پروتکل سازگار نیست. افزون بر آن، منبع NIST تنها مختصات Gaithersburg را می‌دهد و منبع منطقه‌ای PJM فقط می‌گوید PEPCO Transmission Zone در DC و MD است؛ هیچ منبع رسمی بررسی‌شده، point اتصال NZERTF یا pricing node/zone آن را تعیین نمی‌کند.[1] [9] بنابراین تطبیق هم‌ناحیه و قیمت Year 2 نیز اثبات نشده است. |

## نکات فنی قابل ثبت، بدون استنتاج اضافه

برای Year 2، manifest رسمی مقادیر زیر را منتشر کرده است، اما به دلیل اختلاف اندازهٔ شیء زنده با manifest، این‌ها **نباید** به‌عنوان hash تأییدشدهٔ دانلود امروز ثبت شوند: `PV-hour.csv` با SHA-256 `e46212fb250d7102849f2ed627b1a86a804790bf9c956fbf458998274b3bc4a3` و `Elec-hour.csv` با SHA-256 `d1b4493795b5bec764a30e7bd22c7030904f991e968b587fcc99dc93a7341856`.[3]

برای انتخاب سیگنال PV، metadata ساعتی دو کانال `PV_PVSystem1ACEnergyOSEACPV1OS` و `PV_PVSystem2ACEnergyOSEACPV2OS` را «Cumulative AC energy generation out of inverter» با واحد Wh، و توان inverterها را W تعریف می‌کند. این‌ها تولید AC را توصیف می‌کنند. از سوی دیگر، Data Dictionary وجود چندین مدار مصرف جداگانه را نشان می‌دهد و حتی برای dryer می‌گوید هر leg به‌تنهایی total نیست.[6] این دلیل عملیِ ضرورت ممیزی نگاشت مدارها پیش از ساخت gross-load است؛ در این گزارش هیچ جمع یا تبدیل عددی انجام نشده است.

## توصیهٔ عملی بعدی

این نامزد را اکنون وارد مقالهٔ چندسایتی یا فهرست site-yearهای eligible نکنید. رد گیت ۱ و ۷ مستقل از ممیزی پوشش است.

اگر تیم بخواهد مسیر را باز کند، ترتیب کم‌هزینه و بازتولیدپذیر چنین است:

1. از NIST یک release versioned یا manifest اصلاح‌شده بگیرید که byte-size و SHA-256 آن دقیقاً با URLهای Year 2 منطبق باشد؛ سپس فقط فایل‌های نهایی را در `data/external_sites/raw/` دریافت و hash را دوباره محاسبه کنید.
2. برای قیمت، یک منبع رسمیِ day-ahead پیدا کنید که **مجوز بازنشر/مشتق صریح** داشته باشد، قیمت تاریخی همان سال را بدهد و به pricing node یا transmission zone واقعی NZERTF نگاشت مستند داشته باشد. صرف قرارگرفتن در Maryland یا انتخاب PEPCO از روی نقشه، کافی نیست.
3. فقط پس از رفع دو blocker، ممیزی کامل را انجام دهید: تعریف non-overlapping از gross electric load، واحد و sign convention عملیاتی، شمارش ساعت‌های معتبر پس از حذف/تجمیع، و قرارداد زمانِ interval-begin/end همراه با تبدیل DST و هم‌ترازی UTC/EPT.

**مبنای تصمیم:** این نتیجه قابلیت داده‌های NIST را انکار نمی‌کند. نتیجه صرفاً می‌گوید که طبق هفت گیتِ الزامی پروژه، شواهد موجود اجازهٔ عبور این نامزد با قیمت day-ahead PJM را نمی‌دهد.

## References

[1]: https://catalog.data.gov/dataset/net-zero-energy-residential-test-facility-instrumented-data-year-2 "NIST NZERTF instrumented data Year 2 catalog record"

[2]: https://catalog.data.gov/dataset/net-zero-energy-residential-test-facility-instrumented-data-year-1-a3e3b "NIST NZERTF instrumented data Year 1 catalog record"

[3]: https://pages.nist.gov/netzero/data/hashes.csv "NIST NZERTF published hash manifest"

[4]: https://pages.nist.gov/netzero/data.html "NIST NZERTF data page"

[5]: https://www.nist.gov/open/license "NIST data license"

[6]: https://s3.amazonaws.com/nist-netzero/NZERTF-Data-Dictionary.docx "NIST NZERTF Data Dictionary version 1.0"

[7]: https://dataminer2.pjm.com/feed/da_hrl_lmps/definition "PJM Day-Ahead Hourly LMPs feed definition"

[8]: https://apiportal.pjm.com/ "PJM API Portal acceptable terms of use"

[9]: https://emergencyprocedures.pjm.com/ep/pages/regions.jsf "PJM regions and transmission zones"
