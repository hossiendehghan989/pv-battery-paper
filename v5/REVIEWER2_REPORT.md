# گزارش مستقل Reviewer 2 — PV–Battery v5

**نقش:** داور دوم مستقل، سخت‌گیر اما منصفانه  
**دامنهٔ ممیزی:** فقط شاخهٔ `v5/` و، صرفاً برای فهم مرز baseline، فایل‌های تاریخیِ فقط‌خواندنی که v5 به آن‌ها ارجاع داده است.  
**تاریخ بازبینی:** ۲۶ اکتبر ۲۰۲۶  
**حکم:** **توصیه به عدم ارسال (recommend no submission) به *Applied Energy* در وضعیت فعلی.**

## 1. جمع‌بندی اجرایی

v5 یک **بستهٔ پروتکل، غربال داده، و هستهٔ نرم‌افزاری اولیه** است؛ مقالهٔ تجربی چندسایتیِ آمادهٔ ارسال نیست. این تمایز را خود بسته، برخلاف بسیاری از بسته‌های بیش‌ادعا، عمدتاً صادقانه حفظ کرده است. مهم‌ترین واقعیت ممیزی‌شده آن است که cohort تحلیلی خارجی تهی است: در خوانش مستقل CSV، ۴۹ ارزیابی برای ۷ نامزد وجود دارد، هر ۴۹ مقدار `eligible_candidate=false` و `eligible=false` دارند، و هیچ فایل خارجی در `data/clean/` نیست. بنابراین هیچ برآورد چندسایتی، آزمون held-out، مدل پیش‌بینی خارجی، مقایسهٔ کنترل‌کننده، یا رابطهٔ forecast–decision در v5 اجرا نشده است.

در نتیجه، نوآوری انتخاب‌شده—این‌که کیفیت پیش‌بینی چه زمانی به ارزش عملیاتی باتری تبدیل می‌شود—هنوز یک **پرسش خوب و پیش‌ثبت‌شده** است، نه contribution اثبات‌شده. سه آزمون واحد هستهٔ MPC و بازخوانی artefactهای تاریخی، جای آزمایش تأییدی روی حداقل سه site-year خارجی واجد هفت گیت را نمی‌گیرند. ارسال با headline یا framing مقالهٔ Applied Energy، حتی با زبان محتاط، با شواهد فعلی ناسازگار خواهد بود.

با این حال، رأی من «رد روش علمی» نیست. تصمیم توقف درست، قابل دفاع و ارزشمند است: v5 از تبدیل قیمت dispatch، pre-dispatch forecast، تعرفهٔ retail، proxy price یا قیمت اشتراکی به «قیمت day-ahead رسمی و آزاد» خودداری کرده است. این صداقت، همراه با قرارداد ورودی، تفکیک صریح Porto از cohort خارجی، و تکمیل‌نشدن عمدی manuscript، مبنای مناسبی برای یک **فاز بعدی واقعی** فراهم می‌کند؛ نه برای submission اکنون.

## 2. مبنای بازبینی و کنترل‌های مستقل انجام‌شده

مستندات خواسته‌شده شامل `README.md`، `CONTRIBUTION.md`، `DECISIONS.md`، `PREREGISTRATION.md`، `ACCEPTANCE_AUDIT.md`، `STOP_RULE_DECISION.md`، `DATA_AVAILABILITY.md`، `PROMPT_REVIEW.md`، گزارش baseline، ماتریس Markdown/CSV، قرارداد site-year، روش و کد MPC، Makefile، worklog، provenance و data card Porto را خواندم. گزارش‌های هفت نامزد خارجی نیز خوانده شد. برای تعیین مرز ادعاها، پروتکل تاریخی STEP 3، claims lock تاریخی و دفتر اعتبارسنجی منابع تاریخی نیز فقط‌خواندنی بررسی شد.

کنترل‌های زیر در این بازبینی انجام شد؛ این‌ها را نباید به نتیجهٔ تجربی PV–battery تعبیر کرد.

1. CSV ماتریس با parser استاندارد خوانده شد: ۱۵ ستون در header و در هر یک از ۴۹ ردیف، ۷ نامزد یکتا، و دقیقاً یک ردیف برای هر گیت ۱ تا ۷ در هر نامزد وجود دارد. توزیع وضعیت‌ها `pass=15`، `not_attempted=21` و `fail=13` است. شمارش failها به تفکیک گیت، ۲ برای گیت ۱، ۲ برای گیت ۳، ۲ برای گیت ۴، ۱ برای گیت ۵ و ۶ برای گیت ۷ است. این با `screening_summary.json` و ادعای cohort صفر سازگار است.
2. هش هفت artefact فهرست‌شده در `provenance/v5_key_artifacts_sha256.txt` و هش جداگانهٔ `PREREGISTRATION.md` با محتوای موجود مطابقت داشتند. این کنترل فقط تمامیت فعلیِ آن فایل‌های محدود را نشان می‌دهد، نه تقدم زمانی پیش‌ثبت یا تمامیت کل بسته.
3. تست‌های `code/test_dispatch_mpc.py` با Python محیط v5، با bytecode و pytest cache غیرفعال، اجرا شد و **۳ تست در ۰٫۹۷ ثانیه pass شد**. این اجرای محدود، آزمون واحدِ هستهٔ مصنوعی است؛ benchmark، بازتولید کامل baseline یا آزمون clean end-to-end نیست.
4. URLهای خارجیِ ثبت‌شده در reportهای نامزدها در این بازبینی دوباره واکشی یا DOI-resolution نشدند. بنابراین، در این گزارش، آن URLها و نتایج دسترسی فقط به‌عنوان شواهدی که v5 ثبت کرده‌اند ارزیابی می‌شوند، نه به‌عنوان راستی‌آزمایی تازهٔ من از وب.

## 3. حکم در برابر معیارهای لازم

| گیت/الزام | وضعیت واقعی v5 | قضاوت داور |
|---|---|---|
| حداقل ۳ site-year خارجی که هر هفت گیت را گذرانده‌اند | **صفر.** هر هفت نامزد دست‌کم یک `fail` دارند؛ هیچ دادهٔ خارجی وارد cohort نشده است. | **Fail قطعی.** مهم‌ترین مانع submission است. |
| پیش‌ثبت پیش از آزمایش تأییدی | متن و SHA-256 پیش‌ثبت وجود دارند و مطابق worklog پیش از آزمایش تأییدی ادعا شده‌اند؛ آزمایش تأییدی هم رخ نداده است. | **Partial.** قفل محلی، timestamp مستقل/commit/tag یا registry تغییرناپذیر ندارد و طرح در بخش‌هایی عملیاتیِ کامل نیست. |
| پیش‌بینی علّی از نظر information set، همراه جداسازی daylight/zero PV | فقط design و محدودیت‌های درست دربارهٔ reanalysis/forecast issue-time وجود دارد؛ هیچ pipeline یا خروجی خارجی اجرا نشده است. | **Fail به‌عنوان evidence؛ framework only.** |
| کنترل receding-horizon stochastic با first action مشترک، deterministic، robust، rule و perfect foresight | بخشی از MILP stochastic/deterministic و comparator محافظه‌کار موجود است؛ rule، no-battery، perfect-foresight workflow، simulator کامل و export cases پیاده‌سازی/اجرا نشده‌اند. | **Partial و ناکافی.** نام «budgeted robust» با پیاده‌سازی هم‌ارز نیست. |
| آمار وابستگی‌آگاه | DM/HAC، moving-block bootstrap، Holm و meta-analysis در پیش‌ثبت نوشته شده‌اند؛ کد، داده و نتایج وجود ندارد و ابهام‌های inferential باقی است. | **Plan only.** |
| DOI-verified references | manuscript و bibliography v5 وجود ندارد؛ DOI-ledger قابل‌ماشین‌خوان/رزولوشن‌شده برای مراجع مقاله وجود ندارد. دفتر V3 تاریخی با ۲۶ مرجع، artefact ورودی است و جای ledger v5 یا مقالهٔ جدید را نمی‌گیرد. | **Fail.** |
| ردیابی اعداد و بازتولید clean | baseline به‌صورت read-only تا حدی بازخوانی شده و قفل وابستگی وجود دارد؛ اما مسیر end-to-end v5 و cohort/نتیجه وجود ندارد و فرمان‌های پیش‌فرض فایل می‌نویسند و به والد وابسته‌اند. | **Partial و ناکافی برای مقاله.** |

## 4. نقد contribution و نوآوری

### 4.1 پرسش پژوهش مناسب است، contribution هنوز حاصل نشده است

`CONTRIBUTION.md` به‌درستی اذعان می‌کند که conformal forecasting، stochastic MPC و forecast-to-decision پیشینه دارند و novelty باید از design چندسایتیِ preregistered و گزارش اثرهای مثبت/صفر/منفی بیرون آید. این framing واقع‌بینانه است. همچنین پرهیز از نامیدن pricing سناریویی به «قبض واقعی» و از نامیدن coverage تجمیعی به «کالیبراسیون» صحیح است.

اما فرض اصلی evidence-led هنوز آزموده نشده است. نه CRPS یا interval score خارجی، نه reliability روزانه در daylight، نه cost/regret، و نه association بین کیفیت و ارزش تصمیم در v5 تولید نشده‌اند. لذا عنوان انتخابی صرفاً prospective است. «Zero-aware, regime-stratified adaptive CQR» نیز هنوز contribution قابل داوری نیست: نه specification کامل الگوریتم، نه implementation، نه مقایسهٔ held-out و نه evidence عدم‌زیان به decision value عرضه شده است.

### 4.2 آستانهٔ «سه site-year» با ادعای «multi-site» کافی و دقیق تعریف نشده است

پروتکل معیار ورود را site-year می‌گذارد، ولی thesis و H1 از «multi-site» و «three or more sites» سخن می‌گویند. سه site-year لزوماً سه سایت فیزیکیِ مستقل نیستند؛ می‌توانند سال‌های یک سایت یا observationهای هم‌بسته از یک منبع باشند. پیش از activation باید صریحاً مشخص شود آیا حداقل سه **سایت فیزیکی مستقل** لازم است، چگونه site-yearهای تکراری در meta-analysis رفتار می‌کنند، و آیا هم‌بستگی درون-source مانع استقلال sampling unit می‌شود. در غیر این صورت، ادعای multi-site با آستانهٔ eligibility دقیقاً منطبق نیست.

### 4.3 تصمیم توقف، نه نتیجهٔ علمی headline

`STOP_RULE_DECISION.md` به‌درستی فعال‌نشدن مطالعه را اعلام می‌کند. عبارت «negative research result» باید با احتیاط به کار رود: نتیجهٔ منفیِ قابل دفاع فعلی، **شکست screen هفت نامزد تحت گیت‌های بسیار سخت‌گیرانه** است؛ نه یک یافتهٔ منفی دربارهٔ ارزش پیش‌بینی، باتری، stochastic MPC یا بازارها. این تمایز باید در هر ارائهٔ بعدی باقی بماند.

## 5. داده، eligibility و قابلیت اعتبار خارجی

### 5.1 عدم وجود دادهٔ تحلیلی، مانع ماهوی است

`DATA_AVAILABILITY.md` و بررسی مستقیم پوشه نشان می‌دهد هیچ فایل خارجیِ تمیز به `data/clean/` وارد نشده است. Porto نیز طبق data card، به دلیل unit/interval و timezone/OMIE semantics حل‌نشده و نیز خارجی نبودن، درست از شواهد تأییدی خارج شده است. بنابراین، امکان ممیزی واقعی موارد زیر در v5 نیست: pairing خام PV–load، gap/duplicate، DST، clipping، conversion به انرژی، قرارداد price delivery period، یا شمارش ≥۸٬۰۰۰ ساعت معتبر.

غربال هفت نامزد به جای cohort، فقط candidate/source-level evidence است. این تفاوت مهم است؛ برای مثال حتی نامزدی که یک archive یک‌ساله را گزارش می‌کند، تا وقتی site-specific raw audit انجام نشود site-year eligible نیست. بسته عموماً این تمایز را حفظ کرده است و این قوت محسوب می‌شود.

### 5.2 evidence screen مفصل است، اما semantics برخی passها نیاز به سخت‌سازی دارد

ماتریس و reportهای نامزدها blockerها را با دقت قابل‌توجه ثبت می‌کنند، به‌ویژه ممنوعیت جایگزینی قیمت‌های ناسازگار. با این حال، تعریف `pass` در gate 1 باید روشن‌تر شود. پروتکل «raw file با URL/version/hash قابل ثبت» می‌خواهد، ولی در گزارش‌های Low Carbon London و UKPN خود متن تصریح می‌کند SHA-256 فایل کامل محاسبه نشده و ETag فقط HTTP validator است، نه hash رمزنگاری‌شده. اعطای `pass` در screening شاید برای «قابلیت بالقوهٔ audit» مفید باشد، اما با literal gate سخت‌گیرانه یکی نیست. راه‌حل: یا آن را `not_attempted` کنید، یا دو سطح رسمی «screening pass» و «raw-audit pass» بسازید و صریحاً بگویید فقط دومی در eligibility نقش دارد.

همچنین pass گیت مجوز Ausgrid بر پایهٔ language توصیفی یک data note است، در حالی که خود گزارش مجوز استاندارد و حق بازنشر کپی ثالث را نامشخص می‌خواند. چون Ausgrid از گیت قیمت رد شده، این ناسازگاری اکنون eligibility را تغییر نمی‌دهد، اما در cohort آینده نباید «مثال کاربرد پژوهشی» به‌تنهایی هم‌ارز مجوز صریح reuse/derivative/redistribution تلقی شود.

### 5.3 عدم تغییر گیت قیمت، رفتار صحیح است

رد AEMO dispatch و Pre-dispatch، تعرفهٔ LCL، Elexon Market Index، منبع اشتراکی Nord Pool/EPEX/PJM و proxyها تحت تعریف فعلی گیت ۷، از نظر integrity کاملاً مناسب است. با این حال، سخت‌گیری گیت ۷ در عمل عمدهٔ نامزدها را متوقف کرده است. اگر سؤال پژوهشی آینده واقعاً به wholesale day-ahead آزاد وابسته نیست، تغییر آن فقط با **پروتکل جدید، پیش از جست‌وجو/انتخاب cohort جدید و با estimand تازه** مجاز است؛ retrofitting هیچ‌یک از نامزدهای فعلی قابل قبول نیست.

## 6. پیش‌ثبت، پیش‌بینی و جداسازی daylight/zero

### 6.1 پیش‌ثبت محلی است، اما هنوز fully executable نیست

هش `PREREGISTRATION.md` با فایل فعلی سازگار است؛ این یک کنترل تمامیت مفید است. ولی SHA-256 در همان working directory، بدون trusted timestamp، release tag، repository commit غیرقابل‌تغییر، یا registration مستقل، به تنهایی تقدم زمانی را برای داور خارجی اثبات نمی‌کند. در وضعیت فعلی که هیچ experiment confirmatory انجام نشده، این نقص هنوز bias نتیجه ایجاد نکرده است؛ ولی پیش از اولین fit خارجی باید نسخهٔ کامل، زمان‌دار و publicly archived یا third-party deposited شود و هر amendment به آن پیوند بخورد.

چند جزء اثرگذار بر degree of freedom هنوز دقیق نیستند: grid و budget hyperparameterها، تعریف کامل adaptive CQR، انتخاب/آموزش مدل عصبی («only if environment is reproducibly available»)، source و availability دقیق weather forecast، طول residual block و conditioning، الگوریتم reduction بیست سناریو، uncertainty budget comparator، ارزش دو remuneration case، و رویهٔ failed solve/time limit. این‌ها باید پیش از activation، با default، seed، exception handling و criterion انتخاب دقیق شوند—not only named.

### 6.2 causal information set و daylight/zero هنوز operationalized نشده‌اند

قید بسیار درست v5 این است که reanalysis/مشاهدهٔ هوا فقط lagged باشد، مگر forecast issue-time معتبر ثبت شود. ولی کدی برای ساخت origin-by-origin feature table، evidence ledger برای issue time، یا assertion جلوگیری از use آینده وجود ندارد. بنابراین «causal» در حال حاضر intention است، نه خاصیت ممیزی‌شدهٔ forecast.

همچنین H1 از «daylight/positive-irradiance» و regime مبتنی بر solar elevation و clear-sky-index سخن می‌گوید، اما input contract location/latitude/longitude، irradiance input، threshold daylight، treatment dawn/dusk، یا definition دقیق PV exact-zero versus observed/missing/clipped را مقرر نمی‌کند. هرکدام بر coverage و interval score اثر دارد. پیش‌ثبت باید این طبقات را برحسب اطلاعات در مبدأ و rule قابل‌اجرا تعریف کند؛ سپس نتایج هر کدام را جدا، با denominator و confidence interval، گزارش دهد. Coverage تجمیعی ۳۶گانهٔ baseline این الزام را رفع نمی‌کند.

## 7. کنترل و MPC

### 7.1 آنچه واقعاً کار می‌کند

`dispatch_mpc.py` یک هستهٔ قابل‌استفاده برای مسئلهٔ no-export دارد: کمیت‌ها به interval energy تعریف شده‌اند، توان در solver با `dt_hours` به limit انرژی تبدیل می‌شود، متغیر باینری mode از charge/discharge هم‌زمان در **حل MILP** جلوگیری می‌کند، و قیود equality، charge و discharge گام اول را میان سناریوها یکسان می‌کند. هر سه مورد در تست‌های مصنوعی به‌صورت محدود آزمایش شده‌اند. این implementation با ادعای محدود `MPC_METHOD.md` سازگار است و نباید کوچک شمرده شود.

### 7.2 مجموعهٔ comparator پیش‌ثبت‌شده وجود ندارد

با وجود آنکه پیش‌ثبت deterministic/stochastic/budgeted robust/rule/no-battery/perfect foresight و سناریوهای export را می‌خواهد، v5 فقط wrapperهای deterministic، stochastic و یک path محافظه‌کار دارد. هیچ driver برای rolling/receding-horizon experiment، generator سناریوی residual-block joint، controller rule، no-battery accounting، oracle/perfect-foresight simulation، comparison table، audit failed solves، یا export settlement پیاده‌سازی و test نشده است.

مهم‌تر، `solve_budgeted_robust_mpc` تنها یک path شامل `lower_pv`, `upper_load`, `upper_price` را به deterministic solver می‌دهد. هیچ uncertainty set بودجه‌ای، budget parameter، adversarial allocation یا distributionally robust formulation در کار نیست. `MPC_METHOD.md` صادقانه این را می‌گوید، اما با عبارت «budgeted robust MPC» در پیش‌ثبت ناسازگار است. پیش از آزمون، یا comparator واقعی و مستند پیاده‌سازی شود یا preregistration به‌طور زمان‌دار اصلاح و نام/estimand comparator تغییر کند.

### 7.3 خطای semantic مهم برای intervalهای غیرساعتی

قرارداد داده `interval_hours` دلخواهِ مثبت را مجاز می‌داند و solver نیز limit را `power_kw × dt_hours` می‌گیرد. اما `execute_first_action` هیچ `dt_hours` ورودی ندارد و در clip کردن charge و discharge از `spec.power_kw` مستقیماً به‌عنوان kWh استفاده می‌کند. بنابراین برای هر resolution غیر از یک ساعت، execution با برنامه‌ریزی ناسازگار و از نظر واحد نادرست است. این صرفاً cosmetic نیست: SOC، feasible action و cost در حلقهٔ receding horizon می‌تواند تغییر کند. باید `interval_hours` به execution اضافه، همهٔ limitها با `power_kw × interval_hours` اعمال، و برای ۱۵/۳۰/۶۰ دقیقه تست regression افزوده شود.

همان تابع اجرای action نیز در ورودیِ عمومی خود complementarity را enforce نمی‌کند؛ اگر caller هر دو درخواست charge و discharge مثبت بدهد، هر دو می‌توانند در حسابداری دخیل شوند. solver فعلی action مکمل تولید می‌کند، اما interface باید validate/reject کند یا دوباره به mode محدود شود تا invariant به caller واگذار نشود. کنترل range و finite بودن actual PV/load/price و SOC پس از execution نیز باید صریح و test شود.

### 7.4 مدل اقتصادی و physical claims هنوز سناریویی‌اند

no-export، throughput proxy و terminal SOC assumptions به‌درستی با احتیاط معرفی شده‌اند. ولی export casesِ پیش‌ثبت در کد نیستند؛ aging model اعتبارسنجی نشده؛ و هزینهٔ scenario، bill یا savings نیست. هر استفاده از هزینهٔ تاریخی Porto یا solver objective به عنوان نتیجهٔ اقتصادیِ تعمیم‌پذیر باید ممنوع بماند تا قرارداد tariff/settlement و دادهٔ site مربوطه تکمیل شود.

## 8. آمار، وابستگی و استنباط

نوشتن DM با Newey–West، paired daily block bootstrap، sensitivity block و Holm، نسبت به آمار iidِ ساده پیشرفت مفهومی است. با این حال، تا اجرای واقعی، بخش استنباط هنوز proposal است و در صورت اجرای بی‌تغییر چند ضعف دارد:

1. **واحد و وابستگی DM روشن نیست.** متن از daily CRPS و horizonهای ساعتی سخن می‌گوید، اما lag `h−1` را می‌نویسد. باید معلوم شود loss در فرکانس ساعت است یا روز، forecastهای افق‌دار هم‌پوشان‌اند یا نه، kernel/bandwidth HAC چیست و برای سری روزانه چرا lag ساعتی مناسب است.
2. **bootstrap نیاز به design کامل دارد.** block lengthهای ۷ و ۱۴ روز نام برده شده‌اند، ولی rule انتخاب block، circular/stationary versus moving block، handling انتهای سری، minimum test days، failed/invalid day، و resampling مشترک میان methodها/forecast variables مشخص نیست. paired resampling در سطح روز باید تمام controllerها و forecast methods همان روز را مشترک نگه دارد.
3. **سه site-year برای regression/correlation pooled بسیار شکننده است.** correlation میان method × site × scenario cell با daily observations، اگر hierarchy درست رعایت نشود، pseudo-replication می‌سازد. site fixed effect با تعداد سایت اندک، و block CI بدون resampling/clustering سایت، uncertainty between-site را حل نمی‌کند. association باید explicitly descriptive بماند، برآوردها site-level یا hierarchical/meta-analytic ارائه شوند، و inference با تعداد واقعی سایت—not rows—محدود شود.
4. **multiple testing بسیار وسیع‌تر از تعریف فعلی است.** variable، horizon، interval level، daylight regime، forecast method، controller contrast، tariff، capacity، C-rate، efficiency، terminal rule و export case families را می‌سازند. عبارت «per tariff × capacity × site group» تعریف family کامل و primary contrast را نمی‌بندد. یک estimand اصلی کوچک، جدول کامل family، و hierarchy confirmation/exploration لازم است.
5. **regret و VSS باید operationalized شوند.** perfect-foresight finite-horizon comparator ممکن است terminal artifact داشته باشد؛ باید روشن شود oracle در هر origin چگونه re-solves می‌کند، terminal rule و constraints آن دقیقاً برابر policyهای دیگر است، cumulative realized cost چگونه محاسبه می‌شود، و آیا regret فقط non-negative under identical feasible sets است.

## 9. بازتولید، provenance و ردیابی عدد

### 9.1 نقاط مثبت

بازاجرا شدن historical test suite و checker read-only برای forecast export و ۱۸ trajectory، در scope خود مفید است. `BASELINE_REPRODUCTION.md` به‌درستی می‌گوید این کار refit، controller re-optimization، حل semantics یا external validation نیست. Hash manifest ورودی‌های تاریخی و pin شدن وابستگی‌ها نیز ارزش audit دارند.

### 9.2 محدودیت‌ها و ناسازگاری‌ها

1. README v5 را «self-contained» می‌نامد، ولی همان README می‌گوید `verify_baseline.py` به folders تاریخی والد نیاز دارد. این self-contained reproducibility نیست؛ حداکثر یک branch وابسته به parent archive است. باید either archive/build recipe کامل و licensed را عرضه کنید یا README ادعا را اصلاح و paths/versions/expected hashes والد را دقیق کنید.
2. دستورهای پیش‌فرض `make test` و `make audit`، `baseline/baseline_metrics.json` و برای `test-mpc` فایل JUnit را می‌نویسند. در نتیجه، rerun مسیر پیشنهادی working tree را تغییر می‌دهد. برای clean verification باید یک mode read-only داشته باشید، یا output را با explicit `--out` در temporary directory بسازید و expected checksums/results را جدا مقایسه کنید.
3. `verify_baseline.py` در `check_trajectories` residualها، overlap و capacity proxy را محاسبه می‌کند، اما برای residual ≤ `TOL`، عدم overlap و limit ظرفیت assertion ندارد. ثابت `TOL=1e-8` عملاً فقط در JSON خروجی درج می‌شود. بنابراین checker بعضی مقادیر را **report** می‌کند، اما آن invariants را enforce نمی‌کند. آن را «independent descriptive recomputation» بنامید یا assertions و failure tests اضافه کنید.
4. `baseline_metrics.json` tolerance کلی را `1e-08` ثبت می‌کند، در حالی که checker برای equality ورودی‌ها `atol=1e-12` استفاده می‌کند و گزارش baseline نیز اعداد residual دیگری می‌آورد. تمایز toleranceهای input equality، physical feasibility و reporting باید نام‌گذاری شود تا trace عددی ابهام نداشته باشد.
5. manifest کلیدی v5 فقط هفت فایل را hash می‌کند؛ ماتریس CSV، screening summary، data contract، Makefile، lockfile، baseline checker، reportهای evidence، figures و logهای نتیجه در آن نیستند. برای artifact package قابل review، manifest نسخه‌دارِ کامل با hash و command provenance لازم است.
6. `BASELINE_REPRODUCTION.md` عبارت «baseline_metrics.json ... produced after the present report» دارد، در حالی که همان document نتایج آن را شرح می‌دهد. منظور زمانی نامعلوم است و باید با تاریخ/command/UTC روشن شود. همچنین `ACCEPTANCE_AUDIT.md` هنوز screen را «pending evidence screen» و در حال گردآوری می‌گوید، در حالی که `STOP_RULE_DECISION.md` و `DATA_AVAILABILITY.md` screen تمام‌شده و stop را اعلام می‌کنند. این وضعیت documentation drift کوچک، اما قابل اجتناب است.
7. `CITATION.cff` placeholder برای `repository-code` دارد. manuscript، release، tagged revision، license inventory کامل، DOI ledger و reproducible installation command وجود ندارد. lockfile به‌تنهایی برای clean rerun کافی نیست، به‌خصوص وقتی raw data/licence/provenance cohort هنوز نداریم.

## 10. مراجع و ارائه

الزام DOI-verified در این مرحله برآورده نشده است. در v5 چند DOI مربوط به dataset دیده می‌شود، اما هیچ bibliography مقاله، فایل BibTeX/CSL، machine-readable DOI verification ledger، تاریخ resolution، metadata source، یا claim-to-reference map v5 وجود ندارد. دفتر V3 تاریخی نشان می‌دهد که پیش‌تر ۲۶ مرجع بررسی شده‌اند، اما هم خارج از v5 است و هم با ادعای مقالهٔ جدید و contribution جدید هم‌ارز نیست. پیش از submission، فقط مراجع لازم—not a target count—باید در یک ledger versioned و DOI-resolved با audit trail ثبت شوند.

از منظر presentation، تنها figure واضح موجود، heatmap eligibility است و محصول آن با اسکریپت موجود قابل تولید است. این برای یک protocol/decision package مناسب است، اما article-ready نیست: manuscript، results tables، figures forecast/control، supplements، author/funder/COI/ethics approvals و final data/code statements وجود ندارند؛ `author_todo.md` نیز به‌درستی این نبودها را تأیید می‌کند. هیچ مقدار دادن به تعداد مرجع یا شکل نباید جای evidence را بگیرد.

## 11. تفکیک صریح: evidence انجام‌شده در برابر برنامه

### Evidence انجام‌شده و قابل‌انتساب

- غربال ساختاریافتهٔ هفت candidate با stop rule و نتیجهٔ cohort صفر.
- قرارداد اولیهٔ site-year و data card که Porto را از evidence تأییدی خارج می‌کند.
- متن پیش‌ثبت و hash محلیِ هم‌خوان آن.
- بازاجرا/بازخوانی محدود baseline تاریخی، در مرز read-only اعلام‌شده.
- هستهٔ MILP مصنوعی با binary complementarity و common continuous first action؛ سه unit test موجود و در این بازبینی اجرا شدند.
- گرمای نقشهٔ eligibility که از matrix تولید می‌شود.

### برنامه یا ادعای آماده‌سازی، نه evidence مقاله

- سه یا بیشتر site-year خارجی eligible و raw-audited.
- forecastهای causal PV/load/price و feature/issue-time ledger.
- zero-aware adaptive CQR اجراشده و daylight/exact-zero diagnostics held-out.
- stochastic scenario generation، receding-horizon simulation و مجموعهٔ کامل controller comparators.
- export remuneration، battery aging، retail bill/settlement validation.
- DM/HAC، dependent bootstrap، multiplicity-adjusted tests، meta-analysis و quality–value analysis.
- DOI-verified article bibliography، manuscript و submission artifacts.
- clean end-to-end reproducibility مستقل از parent historical project.

## 12. اقدام‌های لازم، اولویت‌بندی‌شده

### P0 — اقدام فوری پیش از هر submission

1. **به *Applied Energy* ارسال نکنید.** هیچ headline، abstract، cover letter یا graphical abstract نباید existence of a multi-site empirical study یا external validation را القا کند.
2. status `not activated` را در همهٔ entry points هماهنگ کنید. به‌ویژه `ACCEPTANCE_AUDIT.md` باید با stop decision هم‌زمان شود، یا timestamp دقیق تفاوت نسخه‌ها را توضیح دهد.
3. نتایج historical Porto، baseline checker و unit tests را از هر contribution/evidence خارجی جدا نگه دارید. آن‌ها فقط software/provenance evidence هستند.

### P1 — cohort و data contract پیش از مدل‌سازی

1. یک **price-first screen جدید** اجرا کنید که پیش از دانلود حجیم، برای هر site-year جدید paired gross PV/load، یک calendar-year بالقوه، و official/open/reusable day-ahead price همان zone/year را با evidence ثابت کند.
2. برای هر site-year پذیرفته‌شده، URL/version، تاریخ دریافت، SHA-256 فایل واقعی، licence برای raw/derived/code، schema و raw-to-clean script را ثبت کنید. ETag یا MD5 فقط در نقش و محدودیت واقعی خود برچسب بخورد.
3. explicitاً حداقل سه سایت فیزیکی مستقل (نه صرفاً سه site-year) را مقرر کنید یا framing «multi-site» را تغییر دهید. سپس raw audit را برای pairing، topology، valid-hours، gap/duplicate/imputation، units/sign/clipping و timezone/DST/interval label کامل کنید.

### P2 — پیش‌ثبت قابل‌اجرا و تغییرناپذیر

1. پیش‌ثبت v6 را **پیش از مشاهدهٔ cohort تحلیلی/fit** در archive مستقل یا release immutable با timestamp/commit منتشر کنید؛ hash، DOI/release URL و amendment log را نگه دارید.
2. implementation-level details را ببندید: thresholdهای zero/daylight، location/solar geometry، weather forecast issuance rule، model grid و selection، calibration update، scenario residual blocks/reduction، robust uncertainty budget، export rates، terminal/oracle convention، solve tolerance/time-limit و failed-solve policy.
3. familyهای primary/secondary/exploratory و unit دقیق resampling را پیشاپیش مشخص کنید.

### P3 — ساخت و آزمون pipeline پیش‌بینی و کنترل

1. origin-by-origin forecast pipeline با feature availability assertions و immutable issuance audit بسازید. latitude/longitude و irradiance/clear-sky inputs را به contract یا data card بیفزایید.
2. PV zero atom را از daylight positive production، missing، clipping و nighttime جدا کنید؛ score/coverage/denominator را برای هر stratum و horizon گزارش کنید.
3. یک receding-horizon evaluator بسازید که فقط first action را اجرا، SOC realized را carry کند و deterministic/stochastic/robust/rule/no-battery/perfect-foresight را با assumptions واقعاً مشترک مقایسه کند.
4. `execute_first_action` را interval-aware کنید، complementarity و input validation را در interface enforce کنید، و تست‌های ۱۵، ۳۰ و ۶۰ دقیقه، negative/zero price، export/no-export، terminal SOC، solver failure و conservation را اضافه کنید.
5. budgeted robust MPC واقعی پیاده‌سازی و validate کنید، یا نام و protocol آن را صریحاً به conservative worst-path comparator تغییر دهید.

### P4 — آمار و گزارش نتایج

1. DM/HAC را برای frequency، overlap، bandwidth و loss unit دقیق پیاده‌سازی کنید؛ bootstrap را paired، site-aware و reproducible طراحی کنید.
2. inference association را با تعداد سایت واقعی سازگار کنید؛ daily rows را independent sites نپندارید. site-level effects، between-site heterogeneity و uncertainty مناسب را گزارش کنید.
3. تمام effect sizeها، CIها، sample/valid-day counts، missing/failure counts، runtimes، feasibility residuals، throughput/cycles و تمام نتایج null/negative را trace کنید.

### P5 — reproducibility، استناد و ارائهٔ submission-ready

1. مسیر clean clone/install/run را از parent archive مستقل کنید، یا dependency خارجی را به‌طور دقیق و reproducibly declare کنید. test verification نباید artefact tracked را بی‌اجازه بازنویسی کند.
2. assertions checker و full manifest همه artefactهای v5، commands، environments و outputs را اضافه کنید؛ release tag و repository URL واقعی قرار دهید.
3. bibliography محدود و مرتبط، DOI-resolution ledger، claim-to-source map، data/code licence matrix و final author/COI/funding/AI-use approvals را پیش از نگارش submission آماده کنید.
4. فقط پس از evidence کامل، manuscript را با figures و tablesی که مستقیماً از versioned outputs ساخته می‌شوند تدوین کنید.

## 13. نقاط قوت قابل حفظ

- **صداقت علمی ممتاز در توقف:** v5 داده/قیمت جایگزین نامعتبر را برای پر کردن cohort وارد نکرده و صریحاً از submission path عقب‌نشینی کرده است.
- **مرزبندی ادعاها:** Porto، pricing سناریویی، aging، retail bill و external validation معمولاً درست محدود شده‌اند.
- **پروتکل eligibility مفید:** هفت گیت، statusهای `pass/fail/not_attempted` و مستندسازی blockerها بهتر از انتخاب داده بر اساس دسترسی است.
- **هستهٔ MPC با دو safeguard واقعی:** binary mode در solver و common first continuous action در stochastic formulation، با unit test محدود، موجود است.
- **provenance baseline:** هش ورودی‌های تاریخی و بازخوانی read-only، artifactهای قدیمی را با نتایج جدید اشتباه نمی‌گیرد.
- **پذیرش نتیجهٔ صفر:** نبود cohort به‌عنوان موفقیت علمی یا claim external validation جا زده نشده است.

## 14. نتیجهٔ نهایی

**توصیه به عدم ارسال** حکم درست برای v5 است، نه به خاطر نقص نثر یا کمبود شکل، بلکه به دلیل فقدان کامل evidence تجربی لازم برای contribution ادعایی. اگر بسته به‌عنوان protocol-plus-screening/software foundation ارائه شود، صادق و مفید است. اگر به‌عنوان مقالهٔ Applied Energy با ادعای forecast-to-decision چندسایتی ارائه شود، رد شدن آن تقریباً اجتناب‌ناپذیر است: گیت بنیادی داده صفر است، آزمایش تأییدی رخ نداده، کنترل و آمار کامل اجرا نشده‌اند و بازتولید و DOI trace مقاله وجود ندارد.

مسیر قابل دفاع، حفظ stop rule، تأمین cohort واجد شرایط بدون relaxation پس‌نگر، ثبت پیش‌ثبت اجرایی و تغییرناپذیر، سپس اجرای کامل و audit‌پذیر pipeline است. تا آن زمان، strongest claim مجاز همان است که v5 به‌درستی پذیرفته: **غربال فعلی امکان فعال‌سازی مطالعهٔ چندسایتی را فراهم نکرده است.**
