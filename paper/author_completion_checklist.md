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
- [x] timestamp-naive، ۷۰ صفر قیمت، ۶۲/۸ و عدم حل DST/period گزارش شده است.
- [ ] تأیید رسمی نویسندگان منبع دربارهٔ unit، scale، average power یا interval energy دریافت شود.
- [ ] OMIE ledger ماشین‌خوان برای کل ۲۰۲۳ ساخته و audit شود.
- [ ] قرارداد رسمی tariff، export settlement، tax و network charge تهیه شود.

## Methods and results

- [x] معادلات objective، energy balance، SOC، bounds و execution clipping درج شده‌اند.
- [x] اعداد pooled selected-horizon و PV atom از export بازحساب‌شده درج شده‌اند.
- [x] ۱۸-cell trajectories فقط به‌عنوان delivered read-only audit مرزبندی شده‌اند.
- [x] CRPS به inverse-CDF grid 0.05–0.95 با fixed tails محدود شده است.
- [x] CQR/ACI به‌عنوان روش‌های پایه و نه تضمین نظری این implementation معرفی شده‌اند.
- [ ] در صورت مطالبهٔ داور، full benchmark scores، widths، bootstrap و ۲۴ horizon از CSVهای موجود به appendix افزوده شود؛ متن اصلی نباید از pooled diagnostics نتیجهٔ conditional بگیرد.
- [ ] اگر complementarity property لازم است، MILP/complementarity اضافه و کل نتایج rerun شود.

## External validation and future work

- [x] صفر site-year واجد شرایط و دلیل اصلی OPSD در متن درج شده است.
- [x] هیچ external controller، pooled inference یا bootstrap خارجی ادعا نشده است.
- [ ] حداقل سه site-year با gross load، PV، unit/time/aggregation و same-market price واجد شرایط فراهم شود.
- [ ] aging model منبع‌دار و validation تجربی تهیه شود؛ 0.01 EUR/kWh تا آن زمان proxy بماند.
- [ ] dependent-scenario stochastic MPC با forecastهای احتمالاتی اجرا و audit شود.
- [ ] extreme/OOD و temporal holdout دوم انجام شود.

## Author and publication metadata

- [ ] نام همهٔ نویسندگان و ترتیب آن‌ها تأیید شود.
- [ ] وابستگی، نشانی و corresponding author تکمیل شود.
- [ ] funding statement تأیید یا به‌صورت دقیق «none declared» توسط نویسندگان تصویب شود.
- [ ] conflict-of-interest statement تأیید شود.
- [ ] ethics/data governance statement در صورت نیاز مجله تکمیل شود.
- [ ] data/code availability و شرایط بازتوزیع raw files تأیید شود.
- [ ] سبک مجله، طول چکیده، قالب ارجاع و شکل‌ها تنظیم شود.
- [ ] PDF نهایی از manuscript تأیید و با نویسندگان sign-off شود.
- [ ] فقط پس از تکمیل موارد لازم، وضعیت submission تغییر کند؛ این بسته هنوز submission-ready اعلام نمی‌شود.