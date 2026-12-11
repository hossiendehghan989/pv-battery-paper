# ارزیابی نامزد: UK Power Networks PV data با بار زوج‌شده و قیمت day-ahead بریتانیا

**شناسهٔ ارزیابی:** `UKPN-PV-2013-2014`  
**نامزد:** آرشیو «PV Data» پروژهٔ *Validation of Photovoltaic (PV) Connection Assessment Tool* از UK Power Networks، منتشرشده در London Datastore.  
**زمان دسترسی به URLهای این گزارش:** ۲۶ اکتبر ۲۰۲۶، حدود 19:12 تا 19:19 UTC (22:42 تا 22:49 به‌وقت +03:30).  
**نتیجهٔ مقدماتی:** **ineligible**. این نتیجه قطعیِ ورود نیست؛ برعکس، به‌دلیل شکست گیت ۴ و گیت ۷، نامزد در وضعیت فعلی نباید وارد مقالهٔ چندسایتی PV–battery شود.

انتشارکننده، مؤلف فایل را UK Power Networks معرفی می‌کند و می‌گوید دادهٔ پروژه از پست‌های فشار ضعیف و محل‌های خانگیِ دارای PV آمده است. گزارش فنیِ خود UKPN نیز پایش ۲۰ پست و ۱۰ نصب PV مشتری را تأیید می‌کند. [1] [2]

## جدول هفت‌گیت

| گیت | وضعیت | شواهد و تصمیم قابل بازبینی |
|---|---|---|
| ۱. فایل خام عمومی، قابل دانلود، URL/version/hash | **pass** | صفحهٔ انتشار یک resource با عنوان `PV Data` و حجم 783.50 MB دارد و به ZIP خام پیوند می‌دهد: [URL مستقیم ZIP](https://data.london.gov.uk/download/2nlqm/81fb6b31-f6b2-4e12-b054-090319faec7b/PV%20Data.zip). صفحه «Last Update: 7 April 2022» و شناسهٔ resource `81fb6b31-f6b2-4e12-b054-090319faec7b` را ثبت می‌کند. [1] در آزمون HTTP در زمان دسترسی، پاسخ 200، `Content-Type: application/zip`، طول `821,564,466` بایت، `Last-Modified: 2025-10-21T18:50:31.000Z` و `ETag: "1b39360871f371e19c8d07a73321e4aa-157"` بود. ETag به‌عنوان fingerprint قابل ثبت شده است؛ SHA-256 مستقل محاسبه نشده، زیرا دانلود کامل ۷۸۳ مگابایتی انجام نشد. ناسازگاری تاریخ صفحه و `Last-Modified` نیز باید در provenance بماند. |
| ۲. مجوز صریح بازاستفاده | **pass** | همان صفحه برای مجموعه مجوز **Creative Commons Attribution** و پیوند دقیق CC BY 4.0 را اعلام می‌کند. [1] CC BY 4.0 صراحتاً copy/redistribute و adapt را برای هر هدف، از جمله تجاری، مجاز می‌داند؛ attribution لازم است. [3] |
| ۳. PV و بار ناخالصِ زوج‌شده در سایت/زمان مشترک | **pass** | گزارش UKPN می‌گوید تجهیزات در ۱۰ نصب PV مشتری نصب شد و برای ۶ محل در خود خانه پایش شد. [2] در شکل تجهیز، هم حسگر «PV generation (feed-in)» و هم حسگر «net import/export» روی همان محل مشتری آمده است. جدول ۴ نیز مشخص می‌کند `net import/export` در ۱۰ از ۱۰ محل و `Generation (feed-in)` در ۶ از ۱۰ محل اندازه‌گیری شده و برای انرژی، «Customer power consumption = net import/export + generation» ثبت شده است. [2] بنابراین دست‌کم شش محل خانگی، سیگنال PV و اجزای لازم برای مصرف/بار ناخالص را در یک محل دارند. این pass به وجود سیگنال‌های زوج‌شده محدود است، نه صحت تبدیل عددی‌شان؛ آن مورد در گیت ۵ باز می‌ماند. |
| ۴. حداقل ۸٬۰۰۰ ساعت معتبر در یک site-year پس از ممیزی | **fail** | UKPN بازهٔ trial را ۲۷ ژوئیهٔ ۲۰۱۳ تا ۱۹ نوامبر ۲۰۱۴ (۴۸۰ روز) می‌گوید؛ آخرین مانیتور خانه در ۹ نوامبر ۲۰۱۳ نصب شد و میانگین دادهٔ معتبر هر مانیتور خانه ۴۱۱ روز است. [2] در قرارداد **site-year تقویمی** پروتکل، حداکثر بازهٔ ممکن در ۲۰۱۳ فقط ۱۵۸ روز = ۳٬۷۹۲ ساعت و در ۲۰۱۴ فقط ۳۲۳ روز = ۷٬۷۵۲ ساعت است؛ هر دو کمتر از ۸٬۰۰۰ ساعت‌اند، حتی پیش از کسر gap و دادهٔ نامعتبر. پس هیچ site-year تقویمی از این نامزد نمی‌تواند گیت را بگذراند. اگر پروژه «site-year» را به‌جای سال تقویمی یک پنجرهٔ rolling ۳۶۵روزه تعریف کند، این استدلال زمانی به‌تنهایی کافی نیست؛ در آن حالت باید یک ممیزی خام جدید انجام شود و وضعیت حاضر تغییر نمی‌کند. |
| ۵. واحد، علامت و تبدیل روشن | **not_attempted** | گزارش فنی برای V، A، kW، kvar، kVA و kWh واحد می‌دهد و انرژی را «1hr totals» معرفی می‌کند؛ همچنین فرمول مصرف مشتری را می‌آورد. [2] ولی در منابع عمومی بررسی‌شده، data dictionary فایل ZIP، نام و نوع ستون‌های واقعی، این‌که import یا export کدام علامت را دارد، clipping/quality flag و تبدیل کامل مقدار خام به بار ناخالص منتشر نشده است. بدون بازکردن و ممیزی schema همان resource، pass مجاز نیست. |
| ۶. timezone/DST/timestamp و aggregation روشن | **not_attempted** | صفحهٔ داده از ثبت ۱۰دقیقه‌ای، ثبت ۱دقیقه‌ای در تابستان ۲۰۱۴، و aggregation مقادیر ۱۰دقیقه‌ای پیش از ۱۰ ژوئن ۲۰۱۴ به minimum/maximum ساعتی خبر می‌دهد. [1] گزارش UKPN نیز تغییر موقت interval به ۱ دقیقه در ۱۸ ژوئن تا ۷ سپتامبر ۲۰۱۴ و aggregation قبلی به hourly minima/maxima را ثبت می‌کند. [2] اما هیچ‌یک timezone، رفتار DST، timestamp-label (start/end) یا قاعدهٔ تبدیلِ سطرهای ۱ و ۱۰ دقیقه‌ای به ساعت را مشخص نمی‌کند. بررسی raw timestampها انجام نشده است؛ بنابراین pass داده نمی‌شود. |
| ۷. قیمت رسمی، آزاد، day-ahead در همان بازار/ناحیه و سال | **fail** | منبع رسمی Nord Pool نشان می‌دهد `N2EX Day Ahead Auction Prices` ساعتی و GBP/MWh برای ۲۰۱۳–۲۰۲۲ وجود دارد؛ بنابراین قرارداد و سالِ مرتبط قابل شناسایی است. [4] ولی Nord Pool دسترسی Data Portal را اشتراکی اعلام می‌کند (SOLO: €1200 در سال) و برای دادهٔ day-ahead/API نیز هزینه و، برای «price only»، فقط ۸ روز تاریخچه ذکر می‌کند. [5] [6] مسیر رایگان جایگزین Elexon هم واجد قرارداد نیست: سند رسمی MIDS در ۲۰۱۴ Market Index را میانگین وزنی معاملات کوتاه‌مدت تعریف و در جدول وزن‌دهی، `Day Ahead Auction` را در همهٔ timebandها صفر قرار می‌دهد؛ پس MIP را نمی‌توان به‌جای auction day-ahead گذاشت. [7] API رسمی Elexon برای یک روز نمونهٔ ۲۰۱۴ نیز پاسخ `data: []` داد. [8] در نتیجه، برای سال‌های دادهٔ نامزد، یک سری **رسمی، آزاد، قابل‌بازتولید و مشخصاً day-ahead** تأیید نشد؛ سری پولی Nord Pool گیت را برآورده نمی‌کند. |

## تفسیر شواهد فنی

این مجموعه برای بررسی‌های شبکهٔ LV و مطالعهٔ PV از نظر وجود دادهٔ خانگیِ PV همراه با جریان net import/export ارزشمند است. گزارش فنی نشان می‌دهد که تنها شش محل مشتری، generation (feed-in) را در خود محل داشته‌اند؛ بنابراین هیچ ادعایی دربارهٔ ده محل کامل یا دربارهٔ همهٔ ۲۰ پست به‌عنوان siteهای PV–load زوج‌شده در این ارزیابی نشده است. [2]

مهم‌ترین مانع داده‌ای، زمان است. میانگین ۴۱۱ روز «دادهٔ معتبر» برای مانیتور خانه به‌معنای پوشش یک سال تقویمی کامل نیست. از آنجا که trial پیش از پایان نوامبر ۲۰۱۴ تمام شده، حتی سناریوی غیرواقعیِ بدون هیچ شکاف، حداکثر ۷٬۷۵۲ ساعت در ۲۰۱۴ می‌دهد. این کمتر از آستانهٔ پروتکل است و به ممیزی gap وابسته نیست.

مهم‌ترین مانع بازار نیز مجوز/دسترسی است. Nord Pool، به‌عنوان منبع auction N2EX، محصول تاریخی ۲۰۱۳–۲۰۲۲ را فهرست می‌کند، اما همان دسترسی را با حق دسترسی سالانه عرضه می‌کند. [4] [5] استفاده از Market Index Elexon نه یک جایگزین day-ahead مجاز است و نه دادهٔ تاریخی آزمون‌شده را برگرداند. [7] [8]

## توصیهٔ عملی بعدی

این نامزد را با برچسب **ردشده برای STEP 3** در registry نگه دارید، اما آن را برای ارزیابی عددی، کنترل باتری، یا pooled inference دانلود و وارد نکنید. شمار site-yearهای قابل اتکای فعلی **۰** است؛ به‌ویژه هیچ site-year تقویمی نمی‌تواند گیت ۴ را بگذراند و گیت ۷ نیز شکست خورده است.

اگر دامنهٔ پژوهش در آینده به پنجرهٔ rolling-year تغییر کرد **و** یک منبع رسمی با مجوز باز برای قیمت auction day-ahead سال‌های ۲۰۱۳–۲۰۱۴ پیدا یا صریحاً مجاز شد، ارزیابی باید از نو انجام شود: ZIP کامل را با SHA-256 دانلود و ثبت کنید؛ فقط شش محل دارای generation را جدا کنید؛ sign convention و معادلهٔ `gross_load = net_import_export + PV_generation` را با ستون‌های واقعی audit کنید؛ timestamp/timezone/DST را بازسازی کنید؛ سپس ساعت‌های معتبر را با gap/aggregation audit نمایید. هیچ‌یک از این اقدامات شکست فعلی گیت‌های ۴ و ۷ را در پروتکل حاضر رفع نمی‌کند.

## منابع

[1]: https://data.london.gov.uk/dataset/photovoltaic-pv-solar-panel-energy-generation-data-2nlqm "London Datastore UKPN PV dataset page"

[2]: https://www.ofgem.gov.uk/ofgem-publications/93938/pvtoolcdrfinal-pdf "UKPN PV Connection Assessment Tool Closedown Report version 1.1"

[3]: https://creativecommons.org/licenses/by/4.0/ "Creative Commons Attribution 4.0 International"

[4]: https://www.nordpoolgroup.com/4aabd6/globalassets/download-center/power-data-services/historical-market-data---data-portal.pdf "Nord Pool historical market data Data Portal"

[5]: https://www.nordpoolgroup.com/en/services/power-market-data-services/dataportalregistration/ "Nord Pool Data Portal access and subscription fees"

[6]: https://www.nordpoolgroup.com/en/services/power-market-data-services/day-ahead-market-data/ "Nord Pool Day-Ahead Auctions market data offering"

[7]: https://assets.elexon.co.uk/wp-content/uploads/sites/11/2014/08/28164154/MIDS-review-2014-consultation.pdf "Elexon Data Review for the Market Index Definition Statement 2014"

[8]: https://data.elexon.co.uk/bmrs/api/v1/balancing/pricing/market-index?from=2014-06-01T00%3A00Z&to=2014-06-02T00%3A00Z&dataProviders=N2EXMIDP&format=json "Elexon MID API query for 1 June 2014"
