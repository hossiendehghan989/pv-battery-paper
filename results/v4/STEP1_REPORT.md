# گزارش Step 1 — پاک‌سازی متن و بسته‌بندی (2026-10-26)

**QA:** ZIP استخراج‌شده بدون raw data: 23/23 تست پاس، smoke اصلی 18 سلول و smoke V3 پاس؛ گزارش در `results/v4/step1_command_verification.log`.

**اسناد اصلاح‌شده:** README، manuscript/Appendix A، cover letter، submission gates، checklist، changelogها و خلاصه‌های V2/V3. daily price-ranking اکنون فقط با A2/A3 سنجیده می‌شود: €7.79 بالاتر از A2B0C1 و €11.01 بالاتر از A2B1C1؛ مقایسه €3.62 با A1B1C1 اطلاعات‌هم‌تراز نبود.

**وضعیت V3:** 140 tie-break job، 24 ترکیب price-sensitivity و 26 مرجع تکمیل‌اند. Forecastها under-covered هستند؛ stochastic MPC، aging منبع‌دار و site-year عبوری نداریم.

**فایل‌های افزوده:** `data/external/` شامل manifest، SHA-256، مجوز/شرایط، فرهنگ ستون و sample بیست‌خطی؛ `results/v4/` شامل لاگ QA و manifest checkpointها؛ `research/omitted_files_manifest.md` فهرست rawهای حذف‌شده را دارد.

364 فایل خام (دو workbook و 362 OMIE، 3,344,600 بایت) در ZIP نیستند. 140 JSON checkpoint با CSV تجمیعی و manifest هش جایگزین شدند؛ جدول forecast بزرگ‌تر از 1MB به `.csv.gz` تبدیل شد. تست parser به fixture مصنوعی وابسته است، نه raw data.

آزمون‌ها در کپی موقت و در ZIP استخراج‌شده اجرا شدند. اجرای کامل `make all` برای گیت مرحله 6 نگه داشته شد؛ نتایج قدیمی بازنویسی نشدند.

**گیت‌های باز:** مقیاس خام، provenance/زمان‌بندی OMIE، کالیبراسیون و stochastic MPC، ≥3 site-year معتبر، aging منبع‌دار، شرایط شدید، تعرفه کامل، قالب مجله و تأیید نویسندگان.

**ZIP:** حدود 16.2MB؛ زیر سقف 25MB. هیچ ارسال، ایمیل یا انتشاری انجام نشده است.

**Next: STEP 2.**
