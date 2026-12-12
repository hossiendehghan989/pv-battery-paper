# Author completion checklist

این چک‌لیست وضعیت manuscript بازنگری‌شده را از «قابل‌بررسی داخلی» تا «قابل‌ارسال» جدا می‌کند. هیچ موردی به‌صورت حدسی تکمیل نشده است.

## Scientific scope and claims

- [x] عنوان و چکیده به benchmark/data audit محدود شده‌اند.
- [x] سه RQ روشن دربارهٔ provenance، forecast و transfer درج شده‌اند.
- [x] متن صریحاً می‌گوید controller جدید، global optimum، verified bill saving، external validation و completed stochastic MPC ادعا نمی‌شوند.
- [x] PV-positive/exact-zero coverage و high-outcome under-coverage گزارش شده‌اند.
- [x] قید lower-bound-only terminal SOC، no-export execution و محدودیت complementarity توضیح داده شده‌اند.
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
- [x] complementarity برای پارامترهای گزارش‌شده اثبات شد (بخش ۴ مقاله)؛ MILP فقط برای extensionهای خارج از شرایط اثبات لازم است.

## External validation and future work

- [x] صفر site-year واجد شرایط و دلیل اصلی OPSD در متن درج شده است.
- [x] هیچ external controller، pooled inference یا bootstrap خارجی ادعا نشده است.
- [ ] حداقل سه site-year با gross load، PV، unit/time/aggregation و same-market price واجد شرایط فراهم شود.
- [ ] aging model منبع‌دار و validation تجربی تهیه شود؛ 0.01 EUR/kWh تا آن زمان proxy بماند.
- [x] آزمایش receding-horizon پیش‌بینی‌محور با سیاست سناریویی اجرا شد (بخش ۵.۴)؛ dependent-scenario کامل‌تر همچنان کار آینده است.
- [ ] extreme/OOD و temporal holdout دوم انجام شود.

## Author and publication metadata

- [ ] نام همهٔ نویسندگان و ترتیب آن‌ها تأیید شود.
- [ ] وابستگی، نشانی و corresponding author تکمیل شود.
- [ ] funding statement تأیید شود (جمله استاندارد «بدون گرنت مشخص» در `paper/declarations.md` آماده است).
- [ ] conflict-of-interest statement تأیید و ابزار declarations الزویر در سابمیت تکمیل شود (فایل .docx خروجی آپلود می‌شود).
- [x] توجیه ethics (نامرتبط: داده ساختمانی منتشرشده، بدون سوژه انسانی/داده شخصی) آماده شد؛ تأیید نویسنده لازم است.
- [x] بیانیه data availability آماده شد (`paper/declarations.md` و بخش Declarations مقاله)؛ شرایط بازتوزیع raw files در آن تصریح شده.
- [ ] تصمیم دربارهٔ سپرده‌گذاری snapshot نسخه‌دار ریپو با DOI جدا (Option C الزویر) گرفته شود.
- [x] قالب Applied Energy: چکیده ۲۴۶ کلمه (≤۲۵۰)، ۷ کلیدواژه، ۵ هایلایت ≤۸۵ نویسه + فایل جدا `paper/highlights.md`، ارجاع‌ها شماره‌دار به ترتیب ظهور و سبک الزویر، معادله‌ها شماره‌دار، کپشن جدول‌ها مستقل.
- [ ] graphical abstract نویسنده‌ساز (تشویق‌شده؛ 531×1328 پیکسل، خوانا در 5×13 cm؛ ساخت با AI مجاز نیست) و شکل‌های جدا با وضوح ≥300 dpi آماده شود.
- [ ] فایل editable نهایی (.docx تک‌ستونه یا .tex) از manuscript ساخته شود.
- [ ] PDF نهایی از manuscript تأیید و با نویسندگان sign-off شود.
- [ ] فقط پس از تکمیل موارد لازم، وضعیت submission تغییر کند؛ این بسته هنوز submission-ready اعلام نمی‌شود.
## Submission package (Applied Energy, 2026-12-12)

- [x] کاورلتر برای Applied Energy بازنویسی شد (`paper/cover_letter_draft.md`) — تأیید نویسنده و اطلاعات تماس لازم است.
- [x] فایل declarations آماده شد (`paper/declarations.md`): data availability، ساختار CRediT، competing interest، funding، ethics، بیانیه افشای AI الزویر.
- [ ] فهرست کامل ابزارهای AI استفاده‌شده در همه مراحل تأیید شود تا بیانیه افشا دقیق باشد.
- [ ] نقش‌های CRediT به نویسندگان نام‌دار اختصاص یابد.
- [ ] تاریخ دسترسی مرجع وب GECAD و فهرست کامل نویسندگان مرجع OPSD تکمیل شود.
- [ ] راهنمای نویسندگان Applied Energy در زمان سابمیت دوباره با نسخه زنده تطبیق داده شود.
