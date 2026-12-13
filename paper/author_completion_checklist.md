# Author completion checklist

این چک‌لیست وضعیت manuscript بازنگری‌شده را از «قابل‌بررسی داخلی» تا «قابل‌ارسال» جدا می‌کند. هیچ موردی به‌صورت حدسی تکمیل نشده است.

## Scientific scope and claims

- [x] عنوان و چکیده به benchmark/data audit محدود شده‌اند.
- [x] سه RQ روشن دربارهٔ provenance، forecast و transfer درج شده‌اند.
- [x] متن صریحاً می‌گوید controller جدید، global optimum، verified bill saving، external validation و completed stochastic MPC ادعا نمی‌شوند.
- [x] PV-positive/exact-zero coverage و high-outcome under-coverage گزارش شده‌اند.
- [x] قید lower-bound-only terminal SOC، no-export execution و محدودیت complementarity توضیح داده شده‌اند. حساسیت نسخه‌دار جداگانهٔ ۲۴ساعته با قید $S_H=S_0$ اجرا شد: 68,544 طرح LP و 231,336 بررسی سناریو، با حداکثر residual برابر 0 kWh. چون فقط اقدام اول اجرا و SOC واقعی در حل ساعت بعد منتقل می‌شود، ۷ مسیر از ۸ مسیر باتری همچنان با 0.24 kWh پایان می‌یابند؛ SOC ثابت no-battery فقط placeholder دفتری است. بنابراین neutrality فیزیکی/اقتصادی، مقایسهٔ هم‌موجودی با no-battery و ادعای bill همچنان بازند؛ گزارش: `results/revision/terminal_inventory_audit_v2/audit.md`.
- [ ] تصمیم نهایی نویسندگان دربارهٔ نگه‌داشتن Appendix B تاریخی و سطح جزئیات V3 تأیید شود.

## Data and provenance

- [x] Zenodo DOI، Data in Brief و CC BY 4.0 ارجاع شده‌اند.
- [x] working raw/1000 interpretation با هشدار unresolved kW/kWh آمده است.
- [x] نگاشت قیمت OMIE با ledger ماشین‌خوان حل شد (۸٬۷۶۰/۸٬۷۶۰، برچسب UTC+1 ثابت؛ 2026-12-12). ساعت برچسب PV/load هنوز نیازمند تأیید منبع است.
- [ ] تأیید رسمی نویسندگان منبع دربارهٔ unit، scale، average power یا interval energy دریافت شود.
- [x] OMIE ledger ماشین‌خوان برای کل ۲۰۲۳ ساخته و audit شد (`data/external/omie_2023_price_ledger.csv`).
- [ ] قرارداد رسمی tariff، export settlement، tax و network charge تهیه شود.

## Methods and results

- [x] معادلات objective، energy balance، SOC، bounds و execution clipping درج شده‌اند.
- [x] اعداد pooled selected-horizon و PV atom از export بازحساب‌شده درج شده‌اند.
- [x] ۱۸-cell trajectories فقط به‌عنوان delivered read-only audit مرزبندی شده‌اند.
- [x] CRPS به inverse-CDF grid 0.05–0.95 با fixed tails محدود شده است.
- [x] CQR/ACI به‌عنوان روش‌های پایه و نه تضمین نظری این implementation معرفی شده‌اند.
- [ ] در صورت مطالبهٔ داور، full benchmark scores، widths، bootstrap و ۲۴ horizon از CSVهای موجود به appendix افزوده شود؛ متن اصلی نباید از pooled diagnostics نتیجهٔ conditional بگیرد.
- [x] بازه‌های زمانیِ تمام ۲۴ افق از آرایه‌های STEP 2b با هش دقیق بازتولید شدند: ۵٬۰۰۰ بازنمونهٔ بلوکیِ روزهای کامل، طول ۷/۱۴ روز، فاصله‌های نقطه‌ای و max-|t| برای ۲۱۶ انحراف پوشش و ۷۲ تفاوت CRPS جفت‌شدهٔ adaptive CQR منهای boosted quantile. همهٔ برآوردهای نقطه‌ای پوشش در ±۳ واحد درصدند؛ همهٔ فاصله‌های هم‌زمان پوشش صفر را شامل می‌کنند. در CRPS، ۱۸/۷۲ فاصلهٔ هم‌زمانِ ۷روزه صفر را حذف می‌کنند، اما هر ۷۲ فاصلهٔ ۱۴روزه صفر را شامل می‌کند؛ نتیجه به طول بلوک حساس است. این تحلیل مشروط به پیش‌بینی‌های فریز‌شدهٔ ۲۰۲۳ است و عدم‌قطعیت آموزش/انتخاب مدل یا تعمیم به سال/سایت دیگر را پوشش نمی‌دهد.
- [x] اثبات تبادل در Appendix C برای همهٔ optimumهای LP پیوستهٔ قطعی و LP بیست‌سناریویی، تحت فرض‌های صریح، تکمیل شد؛ گوشهٔ saturated-curtailment/واردات صفر، برخورد آینده با $S_{\max}$، و اقدام مشترک مرحلهٔ اول با recourse مستقل پوشش داده شده‌اند. شرط قیمت برای پارامترهای پیکربندی‌شده، $\pi>-0.195128$ €/kWh است. قیمت سری پاک‌شده حداقل صفر و ۷۰ ساعت صفر دارد؛ anchors پیش‌بینی قیمت تا $-0.123718895$ می‌رسند اما بالاتر از cutoff هستند و قبل از LP به صفر clip می‌شوند. ممیزی بازتولیدپذیر تمام ۸٬۵۶۹ مبدأ و ۲۰ سناریو را پوشش می‌دهد. نمونهٔ $-1$ €/kWh خارج از دامنه است؛ عدم هم‌زمانی مسیرهای تحویل‌شده همچنان audit تجربی جداگانه است.

## External validation and future work

- [x] صفر site-year واجد شرایط و دلیل اصلی OPSD در متن درج شده است.
- [x] هیچ external controller، pooled inference یا bootstrap خارجی ادعا نشده است.
- [ ] حداقل سه site-year با gross load، PV، unit/time/aggregation و same-market price واجد شرایط فراهم شود.
- [ ] aging model منبع‌دار و validation تجربی تهیه شود؛ 0.01 EUR/kWh تا آن زمان proxy بماند.
- [x] آزمایش receding-horizon پیش‌بینی‌محور v3 در بخش ۵.۴ با forecastهای full-horizon هم‌تراز h=1–24، بدون interpolation/refitting، روی ۸٬۵۶۸ ساعت و ۹ سیاست اجرا و audit شد. اختلاف scenario با adaptive q50 برابر −€0.48 و با target-hour persistence برابر +€2.00 است؛ فاصله‌های هم‌زمان ۷/۱۴روزه هر دو صفر را شامل می‌شوند. هزینه scenario از seven-day mean و hour-season q50 به‌ترتیب €6.96 و €4.47 بیشتر است و فاصله‌های هم‌زمان در هر دو طول بلوک بالای صفرند. این نتایج مشروط به مسیرهای forecast فریز‌شده، یک site-year، قیمت wholesale proxy و پارامترهای باتریِ فرضی‌اند؛ عدم‌قطعیت آموزش/انتخاب/تولید forecast و وابستگی مشترک سناریوها پوشش داده نمی‌شود. نتایج interpolation-based و حساسیت λ قبلی تاریخی‌اند و جایگزین حساسیت v3 نیستند؛ ارزیابی dependent-scenario معتبرتر همچنان کار آینده است.
- [x] حساسیت پارامترهای باتری در full-horizon v3 برای ۹ حالت جایگزین تکمیل شد: هر حالت ۶۸٬۵۴۴ LP plan؛ خروجی‌ها ۹۰ ردیف هزینه و ۳۶۰ paired contrast با bootstrap غیرحلقوی ۷/۱۴روزه و ۵٬۰۰۰ تکرار دارند و هش‌ها و بررسی‌های قید/هزینه پاس شدند. این‌ها فقط stress scenarios مشروط به یک site-year هستند و مشخصات نصب‌شده را تعیین نمی‌کنند. λ=0.01 ثابت مانده؛ حساسیت λ، aging validation، وابستگی سناریوها و external/temporal/OOD validation همچنان باز است. خروجی‌ها: `results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v3/`.
- [ ] **Second temporal holdout (open):** the committed 2023 rolling-origin evaluation already scores all 8,592 targets per horizon from 2023-01-08 00:00 through 2023-12-31 23:00 (h=1–24); those targets are reused in STEP 2b/2c scoring, subgroup diagnostics, and temporal-block bootstraps. The 168-hour warm-up and weekly fit/calibration splits are parts of that same evaluation, not an untouched second test. The first-60/remaining-305-day split is a battery-policy comparison, not forecast validation. A new, previously unused period from the same site is needed; verify paired PV/gross load, units, missingness, timestamps/timezone/DST, hourly aggregation, and aligned price, then freeze preprocessing, model and hyperparameters, calibration/update rules, endpoints, and metrics before test labels are accessed. For a frozen-model test, preserve weights trained only on development data; otherwise predeclare any online updates to use only already-observed past holdout data. This is distinct from the three-site-year external-validation gate and does not satisfy it.
- [ ] **Extreme/OOD holdout (open):** the existing warm-up-P90 high-outcome groups are defined by realized targets and are descriptive, not forecast-time OOD labels. Define OOD using covariates available at each forecast origin against a training-only reference, freeze the rule before testing, and evaluate it on an untouched temporal block; do not relabel already scored 2023 targets as an independent OOD test.

## Author and publication metadata

- [ ] نام همهٔ نویسندگان و ترتیب آن‌ها تأیید شود.
- [ ] وابستگی، نشانی و corresponding author تکمیل شود.
- [ ] funding statement تأیید شود (جمله استاندارد «بدون گرنت مشخص» در `paper/declarations.md` آماده است).
- [ ] conflict-of-interest statement تأیید و ابزار declarations الزویر در سابمیت تکمیل شود (فایل .docx خروجی آپلود می‌شود).
- [x] توجیه ethics (نامرتبط: داده ساختمانی منتشرشده، بدون سوژه انسانی/داده شخصی) آماده شد؛ تأیید نویسنده لازم است.
- [x] بیانیه data availability آماده شد (`paper/declarations.md` و بخش Declarations مقاله)؛ شرایط بازتوزیع raw files در آن تصریح شده.
- [ ] تصمیم دربارهٔ سپرده‌گذاری snapshot نسخه‌دار ریپو با DOI جدا (Option C الزویر) گرفته شود.
- [x] قالب Applied Energy: چکیده با شمارش محافظه‌کارانه زیر ۲۵۰ واژه؛ ۷ کلیدواژه، ۵ هایلایت ≤۸۵ نویسه + فایل جدا `paper/highlights.md`، ارجاع‌ها شماره‌دار به ترتیب ظهور و سبک الزویر، معادله‌ها شماره‌دار، کپشن جدول‌ها مستقل.
- [x] قالب مستقل شکل‌های ۱–۳ و شکل فعلی ۴ با PDF برداری تأیید شد: فایل‌های `fig1_family_comparison.pdf` تا `fig3_information_cells.pdf` و `fig4_receding_horizon_v3.pdf` در `figures/revision/` تک‌صفحه‌اند، فونت‌های subsetted CID TrueType را embed می‌کنند و تصویر raster ندارند؛ بازبینی 2026-12-13 با `pdfinfo`، `pdffonts` و `pdfimages -list` انجام شد. فایل‌های تاریخی شکل ۴ حفظ شده‌اند. شواهد و معیار مجله در `paper/submission_gates.md` ثبت شده‌اند.
- [ ] Graphical abstract تشویق‌شده، نه الزامی؛ اگر تهیه شود، حداقل 1328 پیکسل عرض و افقی باشد و از سیاست GenAI الزویر پیروی کند (استفاده از ابزارهای تصویرسازی مولد عمومی برای آن توصیه نمی‌شود).
- [x] فایل editable `.docx` و PDF از Markdown با pipeline مستند بازسازی و کنترل شده‌اند: 146 گرهٔ ریاضی منبع (145 شیء Office Math و رابطهٔ `>0` به‌صورت متن editable)، 4 شکل، 5 جدول و 38 صفحهٔ Letter؛ متن قابل‌مشاهده، عنوان/فراداده، کپشن‌ها و رندر همهٔ صفحات کنترل شدند.
- [ ] PDF نهایی از manuscript تأیید و با نویسندگان sign-off شود.
- [ ] فقط پس از تکمیل موارد لازم، وضعیت submission تغییر کند؛ این بسته هنوز submission-ready اعلام نمی‌شود.
## Submission package (Applied Energy, 2026-12-12)

- [x] کاورلتر برای Applied Energy بازنویسی شد (`paper/cover_letter_draft.md`) — تأیید نویسنده و اطلاعات تماس لازم است.
- [x] فایل declarations آماده شد (`paper/declarations.md`): data availability، ساختار CRediT، competing interest، funding، ethics، بیانیه افشای AI الزویر.
- [ ] فهرست کامل ابزارهای AI استفاده‌شده در همه مراحل تأیید شود تا بیانیه افشا دقیق باشد.
- [ ] نقش‌های CRediT به نویسندگان نام‌دار اختصاص یابد.
- [ ] تاریخ دسترسی مرجع وب GECAD و فهرست کامل نویسندگان مرجع OPSD تکمیل شود.
- [ ] راهنمای نویسندگان Applied Energy در زمان سابمیت دوباره با نسخه زنده تطبیق داده شود.
