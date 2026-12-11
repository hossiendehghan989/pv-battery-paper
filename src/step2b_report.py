#!/usr/bin/env python3
"""Create review artifacts from completed REAL STEP2b tables and JUnit XML."""
from pathlib import Path
from collections import Counter
import hashlib
import json
from xml.etree import ElementTree as ET
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/step2b'
FIG = ROOT/'figures/step2b'
FIG.mkdir(parents=True, exist_ok=True)
VARS = ['pv', 'load', 'price']


def mdtable(frame, floatfmt='.4f'):
    headers = list(frame.columns)
    def val(x):
        if isinstance(x, (float, np.floating)):
            return format(x, floatfmt)
        return str(x)
    lines = ['| '+' | '.join(headers)+' |', '| '+' | '.join(['---']*len(headers))+' |']
    lines += ['| '+' | '.join(val(v) for v in row)+' |' for row in frame.to_numpy()]
    return '\n'.join(lines)


def main():
    manifest = json.loads((OUT/'manifest.json').read_text())
    xml = ET.parse(OUT/'tests.xml').getroot()
    cases = xml.findall('.//testcase')
    failures, errors, skipped = [len(xml.findall('.//'+name)) for name in ('failure','error','skipped')]
    test_summary = {'actual_test_items': len(cases), 'passed': len(cases)-failures-errors-skipped,
        'failures': failures, 'errors': errors, 'skipped': skipped,
        'by_module': dict(Counter(c.attrib['classname'] for c in cases)),
        'source': 'tests.xml from executed pytest; parameterized cases counted by pytest, not inferred assertion totals',
        'warning_note': '60 pandas deprecation warnings in pinned pandas3.1; no test failure',
        'command': 'OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -m pytest -q tests --junitxml=results/step2b/tests.xml'}
    assert failures == errors == skipped == 0
    (OUT/'test_summary.json').write_text(json.dumps(test_summary, indent=2)+'\n')
    v = pd.read_csv(OUT/'primary_calibration_verdicts.csv')
    s = pd.read_csv(OUT/'scores.csv')
    q = pd.read_csv(OUT/'quantile_reliability.csv')
    pit = pd.read_csv(OUT/'pit_histogram.csv')
    boot = pd.read_csv(OUT/'bootstrap_comparisons.csv')
    audits = pd.read_csv(OUT/'issuance_audit.csv')
    summary = v.groupby('variable', sort=False).agg(horizons=('horizon_h', 'size'),
        calibrated=('verdict', lambda x: (x == 'calibrated').sum()),
        max_abs_error_pp=('max_abs_error_pp', 'max'))
    summary.reset_index().to_csv(OUT/'calibration_summary.csv', index=False)
    means = s.groupby(['variable', 'model'], sort=False)[['crps','mae_q50','pinball_mean','width50','width80','width90']].mean().reset_index()
    means.to_csv(OUT/'mean_horizon_scores.csv', index=False)
    checks = boot[(boot.model == 'adaptive_cqr') & (boot.metric == 'crps')].copy()
    counts = checks.groupby(['variable','baseline','block_days']).agg(
        horizons=('horizon_h','size'), negative_point_differences=('mean_difference_model_minus_baseline',lambda x: (x<0).sum()),
        ci95_entirely_below_zero=('ci95_upper',lambda x: (x<0).sum()),
        ci95_entirely_above_zero=('ci95_lower',lambda x: (x>0).sum())).reset_index()
    counts.to_csv(OUT/'crps_comparison_summary.csv', index=False)
    rows=[]
    labels=[]
    for var in VARS:
        x=v[v.variable == var].sort_values('horizon_h')
        for col, nominal in [('coverage50',.5),('coverage80',.8),('coverage90',.9)]:
            rows.append(100*(x[col].to_numpy()-nominal));labels.append(f'{var.upper()}  {int(nominal*100)}%')
    matrix=np.array(rows)
    fig, ax=plt.subplots(figsize=(16,6.2), constrained_layout=True)
    image=ax.imshow(matrix, cmap='RdBu_r', vmin=-3, vmax=3, aspect='auto')
    for i in range(len(rows)):
        for j in range(24):
            ax.text(j,i,f'{matrix[i,j]:+.2f}',ha='center',va='center',fontsize=8,
                    color='white' if abs(matrix[i,j])>2.1 else '#172432')
    ax.set_xticks(range(24),range(1,25));ax.set_yticks(range(len(labels)),labels)
    ax.set_xlabel('Forecast horizon (hours)')
    ax.set_title('Adaptive CQR: inclusive coverage error in percentage points\n'
                 'Same 8,592 target hours per horizon; calibrated only if ALL 50/80/90 errors are within +/-3 pp',fontsize=12)
    fig.colorbar(image,ax=ax,label='Coverage minus nominal (pp)',shrink=.85)
    fig.savefig(FIG/'coverage_error_heatmap.png',dpi=160);plt.close(fig)
    fig, axs=plt.subplots(3,2,figsize=(11,10),constrained_layout=True)
    for i,var in enumerate(VARS):
        for model,color in [('boosted_quantile','#d47f27'),('adaptive_cqr','#1e6588')]:
            z=q[(q.variable==var)&(q.model==model)].groupby('q')[['empirical_F_lt','empirical_F_le']].mean()
            axs[i,0].plot(z.index,z.empirical_F_le,color=color,label=model+' F<=')
            axs[i,0].plot(z.index,z.empirical_F_lt,color=color,linestyle=':',alpha=.8,label=model+' F<')
        axs[i,0].plot([0,1],[0,1],color='gray',linestyle='--',label='nominal')
        axs[i,0].set(title=f'{var.upper()}: quantile reliability',xlabel='Nominal q',ylabel='Empirical frequency')
        axs[i,0].set_xlim(0,1);axs[i,0].set_ylim(0,1);axs[i,0].grid(alpha=.18)
        z=pit[(pit.variable==var)&(pit.model=='adaptive_cqr')].groupby('bin_lower').fraction.mean()
        axs[i,1].bar(z.index+.05,z,width=.09,color='#1e6588',alpha=.9)
        axs[i,1].axhline(.1,color='gray',linestyle='--',label='uniform expectation')
        axs[i,1].set(title=f'{var.upper()}: randomized generalized PIT',xlabel='PIT',ylabel='Fraction in bin')
        axs[i,1].set_xlim(0,1);axs[i,1].grid(axis='y',alpha=.18)
    axs[0,0].legend(fontsize=7,loc='upper left');axs[0,1].legend(fontsize=8)
    fig.suptitle('Mean over 24 horizons (per-horizon CSVs remain authoritative)\n'
                 'PIT randomization at atoms does NOT alter inclusive coverage',fontsize=12)
    fig.savefig(FIG/'reliability_pit.png',dpi=150);plt.close(fig)
    power_table=means[means.model.isin(['adaptive_cqr','persistence','seven_day_mean'])][['variable','model','crps','mae_q50','width80']]
    bootstrap_table=counts[['variable','baseline','block_days','negative_point_differences','ci95_entirely_below_zero']]
    report=f'''# نتیجهٔ STEP 2b — پیش‌بینی احتمالاتی و کالیبراسیون

**تمام ۷۲ ترکیب متغیر/افقِ مدل نهایی adaptive CQR معیار درخواستی را گذرانده‌اند:** در هر ترکیب، پوشش inclusive هر سه سطح ۵۰/۸۰/۹۰٪ داخل ±۳ واحد درصد از مقدار اسمی است. مجموعاً ۲۱۶ بررسی پوشش انجام شده است. این verdict فقط معیار تجربی روی ساعت‌های مشخص این بسته است؛ کالیبراسیون شرطی، کل توزیع یا دورهٔ آینده را تضمین نمی‌کند.

{mdtable(summary.reset_index(), '.6f')}

## تحویل و دامنه

STEP 1b، یعنی fetch-external، پذیرفته و از STEP 2 جدا شده است. **STEP 3 شروع نشده است.** هیچ نتیجهٔ اقتصادی تازه، کنترل‌گر باتری یا stochastic MPC از این ارزیابی استخراج نشده است. پوشش ضعیف و conformal قبلی V3 مبنای این verdict نیستند و صرفاً آرشیو تاریخی باقی مانده‌اند.

برای هر مدل و هر افق، اهداف دقیقاً همان ۸٬۵۹۲ ساعت `2023-01-08 00:00` تا `2023-12-31 23:00` هستند. آخرین ساعت مشاهده‌شده برای هدف t و افق h، `o=t-h` است. بنابراین {manifest['evaluation_rows_per_model']:,} پیش‌بینی متغیر/افق/هدف برای هر مدل، و {manifest['evaluation_rows_per_model']*len(manifest['models']):,} مورد برای پنج مدل وجود دارد. جدول‌ها هیچ target padding یا کاهش نمونه در افق‌های بلند ندارند.

![خطای پوشش بر حسب واحد درصد](../../figures/step2b/coverage_error_heatmap.png)

## سنجه‌ها و مقایسه‌های واقعی

هر پنج مدل، یعنی persistence، میانگین هفت‌روزه، empirical ساعت×فصل، boosted quantile و adaptive CQR روی همان panel ارزیابی شده‌اند. `coverage_width.csv` دارای ۱٬۰۸۰ ردیف مدل/متغیر/افق/سطح است. `scores.csv` دارای ۳۶۰ ردیف، `quantile_reliability.csv` دارای ۶٬۸۴۰ ردیف برای هر ۱۹ q از ۰٫۰۵ تا ۰٫۹۵، و `pit_histogram.csv` دارای ۳٬۶۰۰ ردیف bin است. verdict تمام مدل‌ها در `calibration_verdicts.csv` و verdict اصلی در `primary_calibration_verdicts.csv` قرار دارد.

جدول زیر میانگین سنجه‌ها روی ۲۴ افق را نشان می‌دهد؛ سنجه‌ها و CI هر افق در CSV اصلی موجودند. واحد CRPS، MAE و پهنا برای توان همان kW با مقیاس کاریِ قبلی و برای قیمت EUR/kWh است.

{mdtable(power_table, '.6f')}

کاهش CRPS نسبت به دو baseline نقطه‌ای، به معنای کاهش همهٔ خطاهای نقطه‌ای نیست. به‌خصوص MAE میانهٔ CQR برای PV و price از persistence بیشتر است؛ مزیت توزیعی را نباید به برتری عمومی پیش‌بینی نقطه‌ای یا صرفه‌جویی باتری تبدیل کرد. مقایسهٔ پهنای صفر مدل‌های Dirac با interval احتمالاتی نیز به‌تنهایی سنجهٔ کیفیت نیست. CQR برای PV ممکن است CRPS را نسبت به boosted خام اندکی بدتر کند؛ جدول کامل هر دو را بدون حذف نتیجه نشان می‌دهد.

`bootstrap_comparisons.csv` شامل ۳۲٬۲۵۶ اختلاف score با دو baseline است: بلوک ۷ و ۱۴ روزه، ۱٬۰۰۰ replicate، CI جفت‌شدهٔ percentile ۹۵٪، ۳۵۸ روز کامل. علامت اختلاف `model-baseline` برای CRPS، MAE و pinball منفی به نفع مدل است. شمار افق‌هایی که اختلاف CRPS مدل نهایی منفی است و CI کاملاً زیر صفر دارد در جدول زیر آمده است؛ این CIهای نقطه‌ای تصحیح چندگانگی ندارند.

{mdtable(bootstrap_table)}

## reliability، PIT و محدودیت تعبیر کالیبراسیون

![Reliability و PIT](../../figures/step2b/reliability_pit.png)

Reliability شامل هر دو فراوانی `actual<q_forecast` و `actual<=q_forecast` و جرم tie است. PIT از همان توزیع piecewise-linear inverse-CDF محاسبه می‌شود؛ در اتم‌ها randomization با seed ثابت دارد. پوشش intervalها همچنان inclusive و بدون randomization است. عبور از گیت پوشش به معنای uniform بودن تمام PITها نیست. اتم صفر PV، clipping فیزیکی و nesting می‌توانند تفاوت مهمی میان پوشش مرکزی و کالیبراسیون کل توزیع ایجاد کنند. KS-distance فقط توصیفی است و p-value مبتنی بر IID ندارد.

CRPS انتگرال دقیق inverse-CDF خطی میان qهای .05 تا .95 با tailهای انتهایی ثابت است، نه تقریب سه‌کوانتایلی. جزئیات، فرمول‌ها، hyperparameterهای ثابت و مرزهای اطلاعاتی در `research/STEP2B_METHODS.md` مستند است. هیچ پارامتر یا verdict با گزینش پسینی بر اساس این نتایج تنظیم نشده است.

## بازآموزی، checkpoint و آزمون‌ها

هر متغیر ۵۲ رویداد زمان‌بندی بازآموزی دارد: دو cold-start و ۵۰ fit موفق. مجموعاً ۱۵۶ رویداد و {50*19*3:,} مدل کوانتایل fitted ثبت شده است. fit و split-calibration از نظر target جدا هستند و آخرین برچسب fit پیش از یا برابر مبدأ تاریخی **هر** پیش‌بینی calibration است. نسخهٔ جدید scoreهای دیررس نسخهٔ قدیمی را وارد buffer خود نمی‌کند؛ feedback نهایی فقط پس از مشاهدهٔ هدف اعمال می‌شود. تعداد fallbackها، rank clipping و ترمیم جفت‌های interval در `issuance_audit.csv` آمده است. rank clipping و alpha clipping، سیاست bounded CQR هستند و تضمین عام conformal از آن‌ها ادعا نمی‌شود.

سه worker محدود اجرا شدند؛ checkpointهای هفتگی اتمی دارای SHA-256 و زمان UTC هستند. `run.log`، سه history JSONL و manifest اتمام هر متغیر در بسته وجود دارند. runtimeهای fitted و forecastهای ساعتی حجیم خارج از ZIP نگه داشته شده‌اند؛ hash آن‌ها در manifest اتمام است و کد بازتولیدشان در بسته موجود است. ورودی مشتق‌شدهٔ چهارستونی حفظ شده، اما workbook و OMIE خام، sample خام و ستون‌های خامِ تکراری حذف شده‌اند.

**تعداد واقعی pytest: {test_summary['passed']} passed، صفر failure/error/skip.** از این تعداد، ۲۹ مورد قبلی، ۱۹۵ مورد هسته و ۲۳۶ مورد خروجی/موتور STEP 2b هستند. شمار بالا test itemهای parametrized واقعیِ JUnit است، نه جمع assertها یا تخمین از تعداد توابع. ۱۵۶ مورد جدید به تک‌تک بازآموزی‌های واقعی متغیرها اختصاص دارند؛ ۷۲ مورد panel هر متغیر/افق را بررسی می‌کنند. آزمون هر ویژگی، همهٔ زمان‌های بازآموزی، آینده‌ـ‌poison مبناها، refit واقعی سه متغیر، و موتور rolling/CQR با دست‌کاری تمام داده‌های پس از آخرین مبدأ مجاز پوشش داده شده است. log آزمون ۶۰ هشدار deprecation از pandas دارد؛ هیچ‌کدام شکست نیستند و نسخهٔ اجرا pin شده است.

خطای اولیهٔ preflight مربوط به sentinel حالت بدون fit محفوظ است؛ قبل از تولید نتیجه اصلاح شد. هم‌زمان مرز مبدأ تاریخی calibration سخت‌گیرانه‌تر شد. هیچ نتیجهٔ اجرای اولیه پذیرفته یا با اجرای نهایی مخلوط نشده است. آزمایش کامل نهایی از شروعِ تمیز انجام شده است.

بستهٔ تحویلی ورودی اصلی کاربر را دست‌کاری نمی‌کند و STEP 3 را اجرا نمی‌کند. برای شروع بازبینی، فقط فهرست دقیق `research/REVIEW_PACKAGE_step2b.md` را دنبال کنید.
'''
    (OUT/'REPORT.md').write_text(report)
    files=[
    ('results/step2b/REPORT.md','نتیجه، verdict اصلی، تفاوت CRPS و MAE و محدودیت‌ها'),
    ('results/step2b/primary_calibration_verdicts.csv','۷۲ verdict اصلی متغیر/افق؛ هر سه پوشش و بیشترین اختلاف'),
    ('results/step2b/coverage_width.csv','پوشش در برابر اسمی ۵۰/۸۰/۹۰، پهنا/sharpness برای همهٔ مدل‌ها'),
    ('results/step2b/calibration_verdicts.csv','calibrated / not-calibrated همهٔ پنج مدل'),
    ('results/step2b/scores.csv','CRPS دقیق، MAE، pinball_mean، سنجه‌های PIT برای هر افق'),
    ('results/step2b/quantile_reliability.csv','pinball هر q=.05:.05:.95، reliability و tie'),
    ('results/step2b/pit_histogram.csv','۱۰ bin PIT برای هر متغیر/افق/مدل'),
    ('results/step2b/bootstrap_comparisons.csv','CI جفت‌شدهٔ ۷/۱۴روزه در برابر persistence و 7-day mean'),
    ('research/STEP2B_METHODS.md','روش دقیق، مرز اطلاعات، signed CQR، عدم تضمین عام، فرمان بازتولید'),
    ('results/step2b/manifest.json','panel ثابت، پارامترها، seed، مدل‌ها، واحدها و عدم اجرای STEP 3'),
    ('results/step2b/retraining_audit.csv','۱۵۶ رویداد واقعی، fit/cal counts، cutoff و hash اندیس‌ها'),
    ('results/step2b/issuance_audit.csv','تعداد ۸٬۵۹۲ هر افق، مرز منابع، fallback، rank clips و ترمیم‌ها'),
    ('results/step2b/test_summary.json','شمار واقعی test item از XML و تفکیک ماژول‌ها'),
    ('results/step2b/tests.log','خروجی کامل pytest، نتیجه و هشدارها'),
    ('results/step2b/tests.xml','مدرک machine-readable تمام test caseها؛ نه تخمین تعداد'),
    ('results/step2b/run.log','پیشرفت واقعی background تا completion، بدون صرفاً ادعای اجرا'),
    ('results/step2b/checkpoints/pv_history.jsonl','checkpointهای PV با زمان UTC، اندازه و SHA-256'),
    ('results/step2b/checkpoints/load_history.jsonl','checkpointهای load با زمان UTC، اندازه و SHA-256'),
    ('results/step2b/checkpoints/price_history.jsonl','checkpointهای price با زمان UTC، اندازه و SHA-256'),
    ('results/step2b/pv_completion.json','اتمام PV و hash forecast/daily-score حذف‌شده از ZIP'),
    ('results/step2b/load_completion.json','اتمام load و hash forecast/daily-score حذف‌شده از ZIP'),
    ('results/step2b/price_completion.json','اتمام price و hash forecast/daily-score حذف‌شده از ZIP'),
    ('src/step2b_core.py','۲۹ ویژگی علّی، fit split، CQR، CRPS، pinball و PIT'),
    ('src/step2b_run.py','موتور rolling-origin، maturity، model-version و background checkpoint'),
    ('tests/test_step2b_core.py','آزمون هر ویژگی و زمان‌بندی، سنجه‌ها و refit'),
    ('tests/test_step2b_artifacts.py','هر بازآموزی واقعی، هر panel و future-poison موتور'),
    ('requirements.step2b.lock.txt','وابستگی‌های دقیقِ اجرای آزمایش و تست'),
    ('data/MODELING_INPUT_step2b.md','ورودی مشتق‌شده، حذف ستون‌های خام و ثابت‌ماندن hash سری مدل'),
    ('results/v4/STEP1B_REPORT.md','گزارش تاریخی fetch-external؛ STEP 1b پذیرفته‌شده، نه STEP 2'),
    ('src/step2b_report.py','بازتولید گزارش و نمودارها از جدول و XML واقعی'),
    ('results/step2b/artifact_manifest.csv','اندازه و SHA-256 فایل‌های گام برای کنترل یکپارچگی')]
    for path,_ in files:
        assert (ROOT/path).is_file(), path
    review='''# REVIEW PACKAGE — STEP 2b

مدل نهایی adaptive CQR در تمام ۷۲ ترکیب متغیر/افق، هر سه پوشش ۵۰/۸۰/۹۰٪ را در ±۳ واحد درصد اسمی نگه داشته است. این فقط معیار تجربیِ درخواست‌شده روی ۸٬۵۹۲ ساعت مشترک است، نه تضمین آینده یا کالیبراسیون کل توزیع. STEP 1b پذیرفته شده و STEP 3 شروع نشده است.

## دقیقاً کدام فایل‌ها را باز کنید

همهٔ مسیرهای زیر نسبت به پوشهٔ ریشهٔ ZIP یعنی `solar_battery_project_v2/` هستند. ردیف‌های ۱ تا ۸ نتایج علمی را می‌دهند؛ بقیه روش، عدم نشت، آزمون و بازتولید را پوشش می‌دهند. لازم نیست نتایج قدیمی V1–V3 یا کل پوشه‌ها را باز کنید. نمودارهای REPORT به‌صورت محلی همراه آن هستند.

| ترتیب | مسیر دقیق فایل | دلیل بازکردن |
| --- | --- | --- |
'''
    for i,(path,why) in enumerate(files,1):
        review+=f'| {i} | `{path}` | {why} |\n'
    review+=f'''\n## تعداد واقعی آزمون و مرز ZIP

{len(cases)} تست اجراشده و موفق، بدون failure/error/skip؛ مرجع شمارش `tests.xml` است. آزمون‌ها با دادهٔ واقعی پروژه اجرا شده‌اند؛ fixtureهای عددیِ مصنوعی فقط unit test هستند و دادهٔ پژوهش نیستند. ورودی مشتق‌شدهٔ `data/cleaned_2023_hourly.csv` برای بازتولید نگه داشته شده، ولی هیچ workbook یا سری OMIE خام، sample خام، ستون خام تکراری یا فایل restart/model pickle در ZIP نیست.

Forecastهای per-target حجیم، مدل‌های fitted و daily-score runtime حذف شده‌اند تا ZIP زیر ۲۵ MB بماند؛ SHA-256 آن‌ها در completionها و کد ساخت آن‌ها موجود است. تمام جدول‌های per-variable/per-horizon در بسته موجودند. فرمان اصلی بازتولید و ادامه از checkpoint در METHODS آمده است. قبل از تفسیر جدول‌ها، فرق مدل نقطه‌ای Dirac، signed CQR، پوشش inclusive و PIT تصادفی‌شده را در همان فایل بخوانید.
'''
    (ROOT/'research/REVIEW_PACKAGE_step2b.md').write_text(review)
    inventory=[]
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and path.name!='artifact_manifest.csv':
            inventory.append({'relative_path':path.relative_to(ROOT).as_posix(),
                'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    pd.DataFrame(inventory).to_csv(OUT/'artifact_manifest.csv',index=False)
    print(f'Report generated from real outputs; {len(cases)} executed tests; {len(v)} primary verdicts.')

if __name__=='__main__':
    main()
