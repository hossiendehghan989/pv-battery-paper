# ارزیابی مستقل Pecan Street Dataport برای مقالهٔ PV–battery چندسایتی

**حکم مقدماتی: `ineligible`**. این حکم به معنی آن نیست که Pecan Street دادهٔ باکیفیت یا دادهٔ یک‌ساله ندارد. علت آن شکست قطعی گیت ۱ در مسیر قابل‌استناد عمومی است: دسترسی به Dataport کامل نیازمند ایجاد حساب، ارائهٔ مدرک دانشگاهی و تأیید Pecan Street است؛ نمونه‌کد رسمی نیز صراحتاً «A DataPort account» و، برای اتصال مستقیم، credential می‌خواهد. بنابراین URL مستقیم یک فایل خام عمومی همراه version و hash برای یک site-year ارائه یا ثبت نشده است. [1] [2]

همهٔ URLهای زیر در **۲۶ اکتبر ۲۰۲۶، ۲۲:۳۳ تا ۲۲:۳۵ (+03:30)** خوانده شدند. دادهٔ خام دانلود نشد؛ بررسی فقط روی صفحات رسمی، قرارداد رسمی و کد رسمی بود. وضعیت‌ها دقیقاً از `pass`، `fail` و `not_attempted` استفاده می‌کنند؛ `not_attempted` هرگز به معنای عبور نیست.

## آنچه منبع اولیه واقعاً تأیید می‌کند

Pecan Street در ۲۰۱۸ اعلام کرد یک مجموعهٔ «یک سال» با تفکیک یک‌ثانیه‌ای برای ۴۰ خانه منتشر کرده که شامل مصرف برق کل خانه و تولید خورشیدی است، و اندازه‌گیری‌ها واقعی‌اند نه شبیه‌سازی یا disaggregation. همان اطلاعیه تصریح می‌کند استفادهٔ رایگان فقط برای پژوهشگران دانشگاهیِ غیرتجاری از طریق Dataport است و استفادهٔ تجاری باید مجوز بگیرد. [3]

در مقابل، صفحهٔ عمومی ۲۰۲۵ تنها یک نمونهٔ Kaggle از **۱۰ خانه، سه روز متوالی در اوت، با تفکیک یک دقیقه** را توصیف می‌کند. حتی اگر این نمونهٔ سه‌روزه در دسترس باشد، برای هیچ خانه‌ای site-year نیست و از آستانهٔ ۸٬۰۰۰ ساعت بسیار دور است. [4] صفحهٔ دسترسی دانشگاهی نیز ایجاد حساب، ارائهٔ شناسه/مدرک، بازبینی حداکثر سه‌روزه و سپس دسترسی تحت مجوز University Free را لازم می‌داند؛ دسترسی گسترده‌تر به محتوای کامل با مجوز پولی است. [1]

## جدول هفت‌گیت

| گیت | وضعیت | شواهد و داوری محافظه‌کارانه |
|---|---|---|
| ۱. فایل خام عمومیِ قابل دانلود با URL/version/hash | **fail** | مسیر رسمی [University access](https://dataport.pecanstreet.org/academic) حساب‌محور و نیازمند تأیید هویت/وابستگی دانشگاهی است؛ [نمونه‌کد رسمی](https://github.com/Pecan-Street/DataPort-Examples) نیز حساب و credential را لازم می‌داند. [1] [2] هیچ URL مستقیم یک فایل خام site-year، نسخه/manifest آن و hash آن در منابع خوانده‌شده ارائه نشد. صرفِ داشتن قرارداد یا امکان درخواست حساب، «فایل خام عمومی و قابل دانلود» نیست. |
| ۲. مجوز صریح بازاستفاده | **pass** | برای مسیر University Free، [قرارداد رسمی](https://www.pecanstreet.org/wp-content/uploads/2020/01/2020-0101-Dataport-Data-License-Agreement-UniFree.pdf) صریح است: مجوز non-exclusive، non-assignable و non-transferable برای «Licensed Confidential Information» اعطا می‌کند و «Use» را شامل دسترسی، نمایش و ساخت آثار مشتق تعریف می‌کند. [5] اما این مجوز **باز/عمومی نیست**: داده محرمانه است، انتقال/توزیع و کپی قابل‌دسترسی بیرونی ممنوع است و استفاده به پژوهش دانشگاهیِ غیرِ funded و غیرتجاری محدود می‌شود. این `pass` فقط به معنای صراحت حقوق بازاستفادهٔ مشروط است، نه اجازهٔ انتشار فایل خام یا رفع گیت ۱. |
| ۳. PV و بار **ناخالص** زوج‌شده در همان site/time | **not_attempted** | اطلاعیهٔ ۲۰۱۸ «whole home electricity use» و «solar generation» را برای ۴۰ خانه نام می‌برد. [3] با این حال، منبع خوانده‌شده schema/field-level تعریف نمی‌کند که whole-home دقیقاً **بار ناخالص** است، نه net/grid import؛ همچنین pairing رکوردیِ همان `dataid` و همان timestamp را نشان نمی‌دهد. پس این دو اصطلاح برابر فرض نشده‌اند. |
| ۴. حداقل ۸٬۰۰۰ ساعت معتبر پس از ممیزی | **not_attempted** | منبع ۲۰۱۸ یک سال داده را گزارش می‌کند، اما به فایل خامِ قابل ممیزی، missingness، gap، aggregation یا شمارش ساعت معتبر دسترسی عمومی داده نشد. [3] منبع عمومی ۲۰۲۵ فقط سه روز متوالی را توصیف می‌کند و بنابراین خودش site-year واجدشرایط نیست. [4] هیچ ممیزی انجام نشده و پرکردن/درون‌یابی فرض نشده است. |
| ۵. واحد، علامت و تبدیل روشن | **not_attempted** | [کد CSV رسمی](https://raw.githubusercontent.com/Pecan-Street/DataPort-Examples/master/examples/flat_file/read_csv.py) ستون‌های `grid` و `local_15min` را می‌خواند و در یک مثال، `grid` را برای تبدیل kW به kWh به‌کار می‌برد. [6] ولی این مثال schema کامل PV و load ناخالص، sign convention، clipping و تبدیل قابل‌استناد برای site-yearِ مدنظر را عرضه نمی‌کند. بنابراین از نام ستون یا کامنت کد، علامت و رابطهٔ PV–load استنتاج نشده است. |
| ۶. timezone/DST/timestamp و aggregation روشن | **not_attempted** | همان کد رسمی نام `local_15min` را نشان می‌دهد، index را ابتدا UTC parse و سپس به `US/Central` تبدیل می‌کند. [6] این یک روشِ مثال است، نه سندی دربارهٔ timestamp-label منبع، treatment ساعت تکراری/حذف‌شدهٔ DST، و روش aggregation دادهٔ یک‌ثانیه‌ای به ساعت برای site-yearِ مشخص. بدون Data Dictionary و فایل واقعی، گیت قابل عبور نیست. |
| ۷. قیمت day-ahead رسمی و آزاد در همان بازار/ناحیه و سال | **not_attempted** | ERCOT منبع رسمی SPPهای DAM است: [Market Prices](https://www.ercot.com/mktinfo/prices) می‌گوید SPPهای DAM برای hub و load zoneها به تفکیک سال گردآوری شده‌اند؛ محصول [NP4-190](https://www.ercot.com/mp/data-products/data-product-details?id=NP4-190-CD) «Public» است و zip/csv/xml را فهرست می‌کند؛ [نمایش مستقیم DAM SPP](https://www.ercot.com/content/cdr/html/dam_spp) ستون‌های `Oper Day` و `Hour Ending` دارد. [7] [8] [9] با این حال، برای هیچ site-year خامِ قابل‌دسترسیِ Pecan Street، settlement point/load zone و سال قطعی قابل بازیابی نیست. نمونهٔ عمومی Austin را در بستر ERCOT/4CP توصیف می‌کنند، ولی zone قیمت هر خانه را مشخص نمی‌کنند و فقط سه روز است. [4] پس «همان بازار/ناحیه و سال» ثابت نشده است. |

## URLهای دسترسی و نسخه/hash

- مسیر دسترسی کامل، نه دانلود عمومی: [Dataport University access](https://dataport.pecanstreet.org/academic). این صفحه شرایط account application و review را بیان می‌کند. [1]
- مسیر قرارداد مربوط به همان access: [University Free Data License Agreement PDF](https://www.pecanstreet.org/wp-content/uploads/2020/01/2020-0101-Dataport-Data-License-Agreement-UniFree.pdf). فایل قرارداد در HTTP header خوانده‌شده `Last-Modified: 2025-04-07` و `ETag: "67f440ed-2bfe9"` داشت؛ این ETag مربوط به **قرارداد** است و نباید به‌اشتباه hash/version دادهٔ خام تلقی شود. [5]
- راهنمای رسمی نمونه‌کد/نام فایل: [DataPort-Examples](https://github.com/Pecan-Street/DataPort-Examples). این مخزن به «Austin 15-min (22.4 MB)» برای حساب دانشگاهی اشاره می‌کند، نه یک URL عمومیِ versioned و hashدار برای raw site-year. [2]
- منبع قیمت، مشروط به رفع mapping مکانی/زمانی: [ERCOT DAM Settlement Point Prices](https://www.ercot.com/mp/data-products/data-product-details?id=NP4-190-CD). [8]

در نتیجه، **هیچ `raw_download_url`، نسخهٔ فایل خام یا hash فایل خام ثبت نمی‌شود**. پرکردن این فیلدها با URL پورتال، ETag قرارداد یا URL نمونه‌کد، نقض گیت ۱ خواهد بود.

## site-yearهای به‌طور معقول مطرح، اما غیرقابل‌تأیید برای ورود

اطلاعیهٔ رسمی ۲۰۱۸ وجود دادهٔ یک‌ساله برای ۴۰ خانه را مطرح می‌کند؛ این فقط نشان می‌دهد site-yearهای بالقوه در Dataportِ محدودشده ممکن است وجود داشته باشند. [3] تعداد **site-year عمومیِ مستقل و قابل ممیزی که بتوان برای این مقاله ثبت کرد: صفر**. نمونهٔ عمومی توصیف‌شده در ۲۰۲۵ از ۱۰ خانه و سه روز تشکیل شده است، نه site-year. [4]

## توصیهٔ عملی بعدی

این نامزد را در رجیستری مقاله به‌عنوان site-year واجدشرایط وارد نکنید و هیچ مدل PV–battery، inference تجمیعی یا جایگزینی داده بر مبنای آن اجرا نکنید. اگر پروتکل هفت‌گیت بدون تغییر باقی می‌ماند، مجوز خصوصی یا حساب دانشگاهی به‌تنهایی گیت ۱ را درمان نمی‌کند؛ باید **یک فایل خام واقعاً عمومی** با URL مستقیم، version/manifest و hash منتشر شود.

تنها پس از آن، یک ممیزی جداگانه باید برای هر `dataid` و سال انجام شود: اثبات تعریف load ناخالص در برابر net/grid، pairing PV–load، واحد و sign، timestamp-label/DST و aggregation، و شمارش ساعت معتبر. سپس mapping مستند همان سایت به ERCOT hub/load zone و سال داده لازم است؛ فقط در آن نقطه می‌توان سری رسمی DAM SPP ERCOT را با قرارداد زمانی `Oper Day`/`Hour Ending` به آن پیوند داد. تا آن زمان، به‌جای تلاش برای دور زدن کنترل دسترسی یا انتشار دادهٔ محرمانه، نامزد دیگری با فایل خام عمومی و مجوز باز را جست‌وجو کنید.

**نویسنده: Manus AI**

## References

[1]: https://dataport.pecanstreet.org/academic "Pecan Street Dataport University access"
[2]: https://github.com/Pecan-Street/DataPort-Examples "Pecan Street DataPort Examples"
[3]: https://www.pecanstreet.org/2018/03/press-release-pecan-street-releases-powerful-residential-electricity-dataset-with-potential-to-revolutionize-electricity-management/ "Pecan Street 2018 electricity dataset release"
[4]: https://www.pecanstreet.org/2025/07/public-data/ "Pecan Street free residential energy data"
[5]: https://www.pecanstreet.org/wp-content/uploads/2020/01/2020-0101-Dataport-Data-License-Agreement-UniFree.pdf "Dataport University Free Data License Agreement"
[6]: https://raw.githubusercontent.com/Pecan-Street/DataPort-Examples/master/examples/flat_file/read_csv.py "Pecan Street CSV reading example"
[7]: https://www.ercot.com/mktinfo/prices "ERCOT Market Prices"
[8]: https://www.ercot.com/mp/data-products/data-product-details?id=NP4-190-CD "ERCOT NP4-190 DAM Settlement Point Prices"
[9]: https://www.ercot.com/content/cdr/html/dam_spp "ERCOT DAM Settlement Point Prices Display"
