این نامزد برای ورود به مقالهٔ PV–battery چندسایتی **ineligible** است. در این ارزیابی، `/2017` مطابق نام نامزد به معنای **site-year تقویمی ۲۰۱۷** گرفته شده است؛ این را نباید با نسخهٔ دادهٔ OPSD یعنی `2017-11-10` اشتباه گرفت. اگر منظور از «۲۰۱۷» فقط نسخهٔ انتشار بوده است، نامزد هنوز site-year معینی ندارد و باید با یک سال تقویمی واقعی دوباره تعریف و از ابتدا ممیزی شود.

## تصمیم هفت‌گیت

| گیت پروتکل | status | شواهد آزموده‌شده و نتیجه |
|---|---|---|
| ۱. فایل خام عمومی با URL/version/hash | `not_attempted` | OPSD یک **آرشیو ورودی اصلی** با نام `original_data.zip` و اندازهٔ ۲۷۴ MB را در مسیر نسخه‌ای `2017-11-10/original_data/` فهرست کرده است، اما برای پرهیز از دانلود سنگین آن را نگرفتم؛ بنابراین نه محتویات مربوط به residential6 و نه SHA-256 آن برای فایل خام تأیید نشده است [1]. فایل ساعتیِ منتشرشده (پردازش‌شده، نه فایل خام) قابل دانلود است: `https://data.open-power-system-data.org/household_data/2017-11-10/household_data_60min_singleindex.csv`. HEAD آن HTTP 200، اندازهٔ 7,412,686 byte و نسخهٔ package `2017-11-10` را نشان داد؛ SHA-256 محاسبه‌شده از همان URL: `a9b702fb15687e536580db146f79b6dfaad1c7469be7a29724abbfeaff23858f`. خود OPSD این خروجی را حاصل resample/merge و اصلاحِ برخی gapهای کوچک معرفی می‌کند، پس جای فایل خام را برای این گیت نمی‌گیرد [2] [3]. |
| ۲. مجوز بازاستفادهٔ صریح | `pass` | `datapackage.json` نسخهٔ `2017-11-10` برای **همان data package** مجوز `CC-BY-4.0` را تصریح می‌کند [2]. CC BY 4.0 اجازهٔ share و adapt، از جمله برای استفادهٔ تجاری، را با الزام attribution می‌دهد [4]. citation پیشنهادی OPSD: «Open Power System Data. 2017. Data Package Household Data. Version 2017-11-10.» [3] |
| ۳. PV و بار ناخالصِ زوج‌شده در همان site/time | `fail` | برای `DE_KN_residential6` در schema فقط `pv`، `grid_import` و `grid_export` (به‌اضافهٔ چند مصرف‌کنندهٔ منفرد) وجود دارد؛ ستون `consumption` یا load ناخالص وجود ندارد [2] [3]. مستندات خود پردازشگر صریحاً می‌گویند `consumption` «مصرف کل» است و با `grid_import` فرق دارد، به‌ویژه اگر PV و کنتور bidirectional نصب باشد [5]. بنابراین grid import را نمی‌توان به‌جای بار ناخالص گذاشت و از `pv + import - export` نیز بدون topology/تأیید اندازه‌گیری نباید load ساخت. |
| ۴. حداقل ۸٬۰۰۰ ساعت معتبر پس از ممیزی | `fail` | یک بررسی حداقلی روی فایل 60-min نسخهٔ ثابت انجام شد، نه ممیزی gap/interpolation: کل package در سال تقویمی ۲۰۱۷ فقط **۹۴۸** timestamp ساعتی UTC دارد (از 2017-01-01 تا 2017-02-09؛ کل فایل 15,985 ردیف، بازهٔ 2015-04-15T11:00Z تا 2017-02-09T11:00Z). تعداد ساعت معتبر هر سایت حداکثر همین ۹۴۸ است و در نتیجه ذاتاً کمتر از ۸٬۰۰۰ است. این شکست مستقل از وضعیت missingness یا marker `interpolated_values` است. OPSD نیز تفاوت شروع سری‌ها و وجود outage و interpolation را مستند کرده است [2] [3]. |
| ۵. واحد، علامت و تبدیل روشن | `fail` | برای PV واحد و کمیت روشن است: `DE_KN_residential6_pv` = «Total Photovoltaic energy generation»، در kWh. `grid_import` و `grid_export` نیز انرژی واردشده/صادرشده در kWh‌اند [2] [3]. با این حال، چون **بار ناخالصِ لازم در گیت ۳ وجود ندارد**، واحد/علامت/تبدیل آن را نمی‌توان تعریف یا ممیزی کرد. هیچ تبدیل یا قراردادی برای ساختن آن از سه جریان منتشرشده پذیرفته نشده است. |
| ۶. timezone/DST/timestamp و aggregation روشن | `pass` | metadata، `utc_timestamp` را شروع بازه در UTC و `cet_cest_timestamp` را شروع بازه در Central European Summer Time با offset `%z` تعریف می‌کند [2]. notebook نسخهٔ ۲۰۱۷ صریحاً index را UTC می‌گیرد، ستون محلی را با `tz_convert('Europe/Brussels')` می‌سازد، و فایل 60-min را با `resample('60min').last()` تولید می‌کند؛ markerهای interpolation نیز با `Grouper(freq='60min', closed='left', label='left')` تجمیع می‌شوند [6]. در نتیجه timestamp-label و DST و روش aggregation برای بازتولید ثبت شده‌اند. |
| ۷. قیمت day-ahead رسمی، آزاد، هم‌بازار و هم‌سال | `fail` | هم‌خوانی بازاریِ تاریخی روشن است: EPEX در ۲۰۱۸ هنوز volume سال ۲۰۱۷ را برای `Day-Ahead DE-AT-LU` گزارش می‌کند و می‌گوید zone مشترک در ۱ اکتبر ۲۰۱۸ به `DE-LU` و `AT` شکافت [7]. اما منبع رسمی EPEX/EEX برای **historical Day-Ahead Auction** در بازارهای AT/DE، دسترسی را subscription سالانه و contract/contact-required معرفی می‌کند [8]. انتشارهای رایگان EPEX فقط میانگین‌های ماهانه/سالانه‌اند، نه سری ساعت‌به‌ساعت قابل بازتولید. بنابراین مسیر قیمت رسمی شناسایی‌شده، شرط «آزاد» و سری موردنیاز گیت را برآورده نمی‌کند. پلتفرم ENTSO-E محل انتشار اطلاعات بازار است، اما در این preflight یک URL/مجوز/سری آزادِ همان zone و year که جایگزین مسیر EPEX شود، آزموده و تأیید نشد [9]. |

## شواهد فنی تعیین‌کننده

نسخهٔ مورد استفاده `2017-11-10` است، نه «دادهٔ سال ۲۰۱۷». صفحه و metadata رسمی OPSD، رزولوشن‌های 1، 3، 15 و 60 دقیقه را فهرست می‌کنند و توضیح می‌دهند که زمان‌سری‌ها از اندازه‌گیری‌های تجمعی دستگاه‌ها آمده‌اند، سپس در بازه‌های منظم resample شده‌اند؛ gapهای کوچک نیز با interpolation خطی اصلاح شده‌اند [2] [3]. فهرست فیلدهای residential6 در دریافت واقعی فایل 60-min این‌ها بود:

`DE_KN_residential6_circulation_pump`, `DE_KN_residential6_dishwasher`, `DE_KN_residential6_freezer`, `DE_KN_residential6_grid_export`, `DE_KN_residential6_grid_import`, `DE_KN_residential6_pv`, `DE_KN_residential6_washing_machine`.

نبود `DE_KN_residential6_consumption` یک خصوصیت مشاهده‌شدهٔ schema است، نه فرضی دربارهٔ رفتار ساکنان یا آرایش کنتور. از همین رو، حتی اگر site-year دیگری از نظر پوشش ممکن می‌بود، این نامزد با تعریف سخت‌گیرانهٔ «PV + gross load» همچنان عبور نمی‌کرد مگر آنکه منبع اولیهٔ جداگانه، ساختار کنتور و سری مصرف کل را صریحاً مستند کند.

در خصوص بازار، وجود zone تاریخی DE-AT-LU به‌تنهایی کافی نیست. شرط پروتکل هم‌زمان **سری رسمی، آزاد، هم‌ناحیه و هم‌سال** را می‌خواهد. EPEX هم market alignment را تأیید می‌کند و هم نشان می‌دهد که دادهٔ تاریخی تفصیلی محصول اشتراکی است [7] [8]. بنابراین میانگین‌های منتشرشدهٔ عمومی نباید به سری day-ahead ساعتی تبدیل یا جایگزین شوند.

## اقدام عملی بعدی

این ردیف را در رجیستری با `preliminary_status=ineligible` نگه دارید و به STEP 3b، مدل PV–battery یا pooled inference وارد نکنید. این تصمیم بر سه شکست مستقل است: (الف) نبود بار ناخالصِ منتشرشده در residential6، (ب) ناممکن‌بودن آستانهٔ ۸٬۰۰۰ ساعت برای سال تقویمی ۲۰۱۷، و (ج) نبود مسیر آزموده‌شدهٔ رایگان برای سری قیمت رسمی EPEX تاریخی.

اگر بازبینی مفید باشد، ابتدا نام candidate را روشن کنید: `DE_KN_residential6/2017-11-10` فقط یک **نسخهٔ package** است، نه site-year. سپس، بدون پرکردن/شبیه‌سازی، باید همهٔ موارد زیر جداگانه اثبات شود: فایل خام residential6 به‌همراه SHA-256 آن؛ یک meter/topology اولیه که gross consumption را صریحاً منتشر می‌کند؛ یک سال تقویمی دیگر با دست‌کم ۸٬۰۰۰ ساعت پس از ممیزی marker/gap؛ و یک سری قیمت رسمی واقعاً آزاد برای همان zone و همان سال. تا آن زمان استفاده از grid import به‌عنوان load، بازسازی مصرف از export/PV، یا استفاده از میانگین‌های EPEX ممنوع است.

**زمان دسترسی و روش محدود:** ۲۶ اکتبر ۲۰۲۶، حدود ۲۲:۱۹ تا ۲۲:۲۲ به وقت +03:30. همهٔ URLهای زیر با web search و سپس خواندن مستقیم صفحه/فایل رسمی واکشی شدند؛ تنها دانلود داده، CSV ساعتی ۷ MB برای SHA-256، سرستون‌ها و شمارش برچسب‌های ۲۰۱۷ بود. آرشیو ۲۷۴ MB ورودی اصلی دانلود نشد.

## References

[1]: https://data.open-power-system-data.org/household_data/2017-11-10/original_data/ "OPSD original input data directory for household package 2017-11-10"
[2]: https://data.open-power-system-data.org/household_data/2017-11-10/datapackage.json "OPSD household data 2017-11-10 datapackage metadata"
[3]: https://data.open-power-system-data.org/household_data/2017-11-10/ "OPSD household data version 2017-11-10"
[4]: https://creativecommons.org/licenses/by/4.0/ "Creative Commons Attribution 4.0 International"
[5]: https://raw.githubusercontent.com/isc-konstanz/household_data/2017-11-10/main.ipynb "OPSD household data main documentation notebook version 2017-11-10"
[6]: https://raw.githubusercontent.com/isc-konstanz/household_data/2017-11-10/processing.ipynb "OPSD household data processing notebook version 2017-11-10"
[7]: https://www.epexspot.com/sites/default/files/download_center_files/190110_EPEX%20SPOT_2018_Annual%20Press%20Release_final.pdf "EPEX SPOT annual market review 2018"
[8]: https://webshop.eex-group.com/epex-spot-public-market-data "EPEX SPOT public market data product catalogue"
[9]: https://www.entsoe.eu/data/transparency-platform/ "ENTSO-E electricity market transparency platform"
