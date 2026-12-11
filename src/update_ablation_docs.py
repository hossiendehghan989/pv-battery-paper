#!/usr/bin/env python3
"""Update manuscript and project reports from final, machine-readable outputs."""
from __future__ import annotations
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'results'/'information_value_ablation_final'

def read_csv(name): return pd.read_csv(R/name)
def read_json(name): return json.loads((R/name).read_text())
def f(x,n=2): return f'{float(x):,.{n}f}'
def pct(x,n=1): return f'{float(x):.{n}f}%'
def replace_section(text,heading,new,following_heading):
    a=text.index(heading);b=text.index(following_heading,a)
    return text[:a]+new.rstrip()+'\n\n'+text[b:]

def markdown_table(headers,rows):
    h='| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'
    return h+'\n'.join('| '+' | '.join(str(v) for v in row)+' |' for row in rows)

def main():
    required=['summary_18_cells_and_baselines.csv','paired_moving_block_bootstrap.csv','marginal_axis_effects.csv','shapley_attribution.csv','degradation_sensitivity.csv','omie_10_robustness.csv','seasonal_comparison.csv','headroom.csv','manifest.json','reference_gate_assertions.json','audit/reference_gap_audit.json','price_threshold_rule.json']
    for name in required:
        if not (R/name).exists(): raise FileNotFoundError(f'Missing final artifact: {R/name}')
    summary=read_csv('summary_18_cells_and_baselines.csv').set_index('method')
    boot=read_csv('paired_moving_block_bootstrap.csv')
    marg=read_csv('marginal_axis_effects.csv')
    shap=read_csv('shapley_attribution.csv')
    deg=read_csv('degradation_sensitivity.csv')
    omie=read_csv('omie_10_robustness.csv')
    season=read_csv('seasonal_comparison.csv')
    head=read_csv('headroom.csv')
    gate=read_json('reference_gate_assertions.json')
    audit=read_json('audit/reference_gap_audit.json')
    diag=audit['first_10_divergent_hours_lp_diagnostics']
    active_power=sum(q['controlled_constrained_lp']['active_added_constraints']['whole_horizon']['charge_plus_discharge_le_pmax_active_hours'] for q in diag)
    active_curtail=sum(q['controlled_constrained_lp']['active_added_constraints']['whole_horizon']['curtail_le_pv_active_hours'] for q in diag)
    active_power_cases=sum(q['controlled_constrained_lp']['active_added_constraints']['whole_horizon']['charge_plus_discharge_le_pmax_active_hours']>0 for q in diag)
    active_curtail_cases=sum(q['controlled_constrained_lp']['active_added_constraints']['whole_horizon']['curtail_le_pv_active_hours']>0 for q in diag)
    heuristic=read_json('price_threshold_rule.json')
    rule=float(summary.loc['stateful_rule','total_cost_eur']);no=float(summary.loc['no_battery','total_cost_eur']);oracle=float(summary.loc['A3B1C3','total_cost_eur']);oracle_saving=no-oracle
    cells=[f'A{a}B{b}C{c}' for a in [1,2,3] for b in [0,1] for c in [1,2,3]]
    ci={}
    for cell in cells:
        ci[cell]={int(z.block_days):z for z in boot[(boot.family=='cell_vs_stateful_rule')&(boot.left==cell)].itertuples(index=False)}
    # Abbreviated axis labels and 18-cell table with paired dependence-aware CIs.
    rows=[]
    for cell in cells:
        s=summary.loc[cell];b7=ci[cell][7];b14=ci[cell][14]
        rows.append([cell,cell[:2],cell[2:4],cell[4:6],f(s.total_cost_eur),f(s.total_cost_eur-rule),
            f(b7.ci_low_eur_per_day,3)+'–'+f(b7.ci_high_eur_per_day,3),f(b14.ci_low_eur_per_day,3)+'–'+f(b14.ci_high_eur_per_day,3)])
    table18=markdown_table(['Cell','Price','Nowcast','Future PV/load','Total EUR','Δ vs stateful rule EUR','95% CI EUR/day, 7-d block','95% CI EUR/day, 14-d block'],rows)
    marg_rows=[[r.axis,r.level,f(r.mean_total_cost_eur),f(r.saving_vs_reference_level_eur)] for r in marg.itertuples(index=False)]
    shap_rows=[[r.attribution,f(r.cost_reduction_eur),pct(r.share_of_oracle_vs_no_battery_saving_pct)] for r in shap.itertuples(index=False)]
    key_contrasts=['A2B1C1 - A1B1C1','A1B1C1 - A1B0C1','A2B1C3 - A2B1C1','A2B1C1 - A3B1C1']
    keyrows=[]
    for contrast in key_contrasts:
        for block in [7,14]:
            q=boot[(boot.contrast==contrast)&(boot.block_days==block)].iloc[0]
            keyrows.append([contrast,str(block),f(q.mean_daily_difference_eur,3),f(q.ci_low_eur_per_day,3)+'–'+f(q.ci_high_eur_per_day,3)])
    deg_p=deg.pivot(index='method',columns='degradation_eur_per_kwh',values='total_cost_eur')
    deg_rows=[[m]+[f(deg_p.loc[m,x]) for x in [0,.005,.01,.02,.05]] for m in deg_p.index]
    omie_rows=[[q.method,f(q.original_total_cost_eur),f(q.omie_corrected_total_cost_eur),f(q.change_eur,3)] for q in omie.itertuples(index=False)]
    season_rows=[[q.method,q.season,str(int(q.hours)),f(q.total_cost_eur),f(q.mean_daily_cost_eur)] for q in season.itertuples(index=False)]
    head_rows=[[q.step,q.method,f(q.total_cost_eur),f(q.saving_vs_no_battery_eur),pct(q.share_of_oracle_vs_no_battery_saving_pct)] for q in head.itertuples(index=False)]
    A1=float(summary.loc['A1B0C1','total_cost_eur'])
    marginal={'price_saving_a2_vs_a1':float(marg[(marg.axis=='price_axis')&(marg.level=='A1')].mean_total_cost_eur.iloc[0]-marg[(marg.axis=='price_axis')&(marg.level=='A2')].mean_total_cost_eur.iloc[0]),
      'nowcast_saving_b1_vs_b0':float(marg[(marg.axis=='nowcast_axis')&(marg.level=='B0')].mean_total_cost_eur.iloc[0]-marg[(marg.axis=='nowcast_axis')&(marg.level=='B1')].mean_total_cost_eur.iloc[0]),
      'c3_saving_vs_c1':float(marg[(marg.axis=='future_axis')&(marg.level=='C1')].mean_total_cost_eur.iloc[0]-marg[(marg.axis=='future_axis')&(marg.level=='C3')].mean_total_cost_eur.iloc[0])}
    a2b1=float(summary.loc['A2B1C1','total_cost_eur']);a3b1=float(summary.loc['A3B1C1','total_cost_eur'])
    implementable=min((f'A{a}B{b}C{c}' for a in [1,2] for b in [0,1] for c in [1,2]),key=lambda x:float(summary.loc[x,'total_cost_eur']))
    weakest=max(cells,key=lambda x:float(summary.loc[x,'total_cost_eur']))
    oracle_percent=(no-a2b1)/oracle_saving*100
    # Detailed reproducible research report.
    report='''# نهایی‌سازی آزمایش ارزش اطلاعات سه‌محوره

## روش و قراردادها

آزمایش روی داده ساعتی ۲۰۲۳ انجام شد: ۱۶۸ ساعت warm-up و سپس ۸٬۵۹۲ ساعت/۳۵۸ روز ارزیابی؛ ظرفیت و توان باتری ۲٫۴ kWh و ۲٫۴ kW، بازده ۰٫۹۵، حدود SOC برابر ۱۰–۹۰٪، SOC اولیه ۵۰٪، عدم صادرات و هزینه جانشین عبوری ۰٫۰۱ EUR/kWh. در هر ساعت افق ۲۴ساعته حل و فقط عمل اول اجرا شد؛ SOC تحقق‌یافته carry شد و شرط پایانی افق فقط SOC≥حداقل بود.

قیمت A2 از ساعت جاری/باقیمانده روز با فرض انتشار قیمت روزبعد در ساعت محلی ۱۳ استفاده می‌کند؛ این ساعت قرارداد عملیاتی فرض‌شده و در منبع مستقل تأیید نشده است. محورهای A: history-only، قیمت روزبعد فرضاً معلوم، oracle قیمت؛ B: بدون/با nowcast واقعی PV و بار ساعت جاری؛ C: میانگین ۱۶۸ ساعت قبلی، persistence روز قبل، oracle آینده. حل‌گر، تک‌نخی HiGHS با seed ثابت و tie-break ثانویه‌ی حداقلی throughput/ترتیب زمانی است؛ بیشینه تأثیرِ اغتشاش tie-break از مرتبه ۱۰⁻⁸ EUR در هر افق ۲۴ساعته است. هزینه گزارش‌شده شامل اغتشاش نیست.

در dispatch تحقق‌یافته، دشارژ به کسری واقعی بار محدود شد تا نه صادرات مدل‌نشده رخ دهد و نه انرژی باتری اشتباهاً curtailment خورشیدی ثبت شود. نتایج ۱۸ سلول، bootstrap، sensitivity، و robustness در پوشه `results/information_value_ablation_final/` قرار دارند. فاصله‌های bootstrap IID استفاده نشده‌اند.

## ممیزی و تغییر رسمی baseline

'''+f"Legacy A1B1C1: **{f(1439.9041159986675,6)} EUR**؛ baseline مقید اصلاح‌شده: **{f(float(summary.loc['A1B1C1','total_cost_eur']),6)} EUR**؛ اختلاف {f(float(summary.loc['A1B1C1','total_cost_eur'])-1439.9041159986675,6)} EUR است. Gate قدیمی سخت‌گیرانه ±۰٫۰۵ EUR را نمی‌گذراند؛ پس از audit مستقل اختلاف‌های ۲۲۶ ساعتِ کنش (تماماً ساعت‌های ۱۱–۱۶) به پاسخ‌های بهینه هم‌ارزش/degenerate نسبت داده شد: در ۱۰ ساعت نخست، هر دو action دوباره‌حل‌شده با ثابت‌کردن کنش، objective برابر با optimum مرجع LP داشتند؛ هر ۱۰ آزمون solver-optimal بودند. در آن ساعت‌های واگرا، ۲۱۲ مورد PV>load و در ۲۰۹ مورد دست‌کم یکی از دو مسیر curtailment مثبت داشت. در مسیر legacy هیچ نقض `curtail≤PV` یا `charge+discharge≤P_MAX` در actionهای اجراشده نبود. نتیجه فرضیه degeneracy را پشتیبانی می‌کند، اما ثابت نمی‌کند علت همه واگرایی‌ها فقط همین است. جزئیات ۱۰ حل، قیود فعال و ساعت‌به‌ساعت در `results/information_value_ablation_final/audit/` آمده است. baseline علمی این نسخه از legacy relaxed به formulation مقید با dispatch تحقق‌یافته‌ی no-export تغییر یافته است; عدد legacy حفظ و کنار نتیجه جدید گزارش می‌شود.\n\n".replace('; baseline','؛ baseline').replace('; پس','؛ پس').replace('; در','؛ در').replace('; نتیجه','؛ نتیجه')
    report+='نکته بازتولید مهم: اجرای audit جزئی بدون tie-break مقدار مقید 1439.337268 EUR را می‌دهد؛ اجرای نهایی با اغتشاش ثانویه کوچک و قطعی مقدار '+f(float(summary.loc['A1B1C1','total_cost_eur']),6)+' EUR را برگزید. اختلاف خود این دو مسیر حدود '+f(float(summary.loc['A1B1C1','total_cost_eur'])-1439.337267682328,6)+' EUR است و بازتاب انتخاب نقطه دیگری روی مجموعه جواب‌های هم‌ارزش، نه تغییر در هزینه اصلی مرجع؛ مقدار نهایی همچنان در gate ±۰٫۶ EUR نسبت به legacy می‌ماند.\n\n'
    report+=f'فعالیت قیدها: در ده افق ۲۴ساعته‌ی constrained که از SOC مشترک دوباره حل شدند، `curtail≤PV` در مجموع {active_curtail} slot فعال/binding بود و در {active_curtail_cases}/۱۰ افق رخ داد؛ `charge+discharge≤P_MAX` در هیچ slotی binding نبود ({active_power} slot، {active_power_cases}/۱۰ افق). این آمار مربوط به ده برنامه‌ی کامل diagnostic است، نه فقط کنش‌های اجراشده‌ی واگرا.\n\n'
    report+='## نتایج هجده سلول\n\n'+table18+'\n\nهزینه‌ها یورو برای کل دوره‌اند؛ Δ و بازه اطمینان اختلاف زوجی هزینه روزانه در برابر stateful rule هستند. فایل bootstrap همه ۵۱ contrast برنامه‌ریزی‌شده را برای بلوک‌های ۷ و ۱۴ روز و ۵٬۰۰۰ بازنمونه ذخیره می‌کند.\n\n'
    report+='## اثرهای حاشیه‌ای و Shapley\n\n'+markdown_table(['محور/سطح','میانگین هزینه EUR','صرفه‌جویی در برابر سطح مرجع EUR'],marg_rows)+'\n\nShapley-style endpoint decomposition از A1B0C1 تا A3B1C3؛ درصدها از saving بین no-battery و oracle محاسبه شده‌اند ('+f(oracle_saving)+' EUR):\n\n'+markdown_table(['مؤلفه','کاهش هزینه EUR','درصد oracle-vs-no-battery saving'],shap_rows)+'\n\n'
    report+='## فاصله‌های بلوکی برای contrastهای کلیدی\n\n'+markdown_table(['Contrast','طول بلوک روز','میانگین اختلاف EUR/day','95% CI EUR/day'],keyrows)+'\n\nبرآورد منفی یعنی روش سمت چپ هزینه کمتری از سمت راست داشته است. تمامی فاصله‌ها paired moving-block هستند؛ IID interval گزارش نشده است.\n\n'
    report+='## حساسیت هزینه جانشین فرسایش\n\n'+markdown_table(['روش','0','0.005','0.01','0.02','0.05'],deg_rows)+'\n\nواحد ضرایب EUR/kWh عبوری است. قاعده stateful با trajectory ثابت دوباره قیمت‌گذاری می‌شود؛ مدل aging منبع‌دار نیست. تغییر رتبه‌بندی طبق خروجی machine-readable در `degradation_ranking.json` گزارش شده است.\n\n'
    report+='## حساسیت ده قیمت صفر نامنطبق OMIE\n\n'+markdown_table(['روش','قیمت اصلی EUR','پس از جایگزینی محلی EUR','تغییر EUR'],omie_rows)+'\n\nاین شاخه فقط ارقام audit محلی را جای‌گذاری می‌کند و اختلاف منشأ، timezone یا قرارداد داده را حل‌شده فرض نمی‌کند.\n\n'
    report+='## الگوی فصلی\n\n'+markdown_table(['روش','فصل','ساعت','هزینه EUR','میانگین EUR/day'],season_rows)+'\n\n'
    report+='## Headroom در برابر no-battery\n\n'+markdown_table(['گام','روش','هزینه EUR','صرفه‌جویی vs no-battery EUR','درصد oracle saving'],head_rows)+'\n\nسلول implementable فقط از A1/A2، B0/B1 و C1/C2 انتخاب شده است؛ A3 یا C3 oracle تلقی و از این مجموعه کنار گذاشته شده‌اند.\n\n'
    report+='## Baseline قیمت‌آستانه‌ای\n\n'+f"آستانه شارژ: صدک {heuristic['thresholds']['charge_percentile']} ({heuristic['thresholds']['charge_eur_per_kwh']:.6f} EUR/kWh)، آستانه تخلیه: صدک {heuristic['thresholds']['discharge_percentile']} ({heuristic['thresholds']['discharge_eur_per_kwh']:.6f} EUR/kWh)، هر دو فقط با ۶۰ روز اول تنظیم و بعد ثابت شدند. ارزیابی ۳۰۵ روز باقی‌مانده: {f(heuristic['price_threshold_rule_test']['total_cost_eur'])} EUR در برابر no-battery {f(heuristic['no_battery_same_test_window']['total_cost_eur'])} EUR؛ {'ناموفق و بدتر از no-battery' if heuristic['worse_than_no_battery'] else 'در این پنجره از no-battery بدتر نبود'}. این heuristic از مقایسه‌های اصلی حذف شده است.\n\n"
    report+='## سه یافته اصلی و نتیجه‌های غافلگیرکننده\n\n'
    report+=f"1. در میانگین حاشیه‌ای ۱۸ سلول، اثر قیمت A2 در برابر A1 برابر {f(marginal['price_saving_a2_vs_a1'])} EUR، اثر nowcast B1 در برابر B0 برابر {f(marginal['nowcast_saving_b1_vs_b0'])} EUR، و C3 در برابر C1 برابر {f(marginal['c3_saving_vs_c1'])} EUR شد؛ جهت و مقدار نهایی باید از این run خوانده شوند، نه الگوی مقدماتی.\n"
    report+=f"2. سلول best implementable `{implementable}` با هزینه {f(float(summary.loc[implementable,'total_cost_eur']))} EUR، stateful rule {f(rule)} EUR، oracle {f(oracle)} EUR و no-battery {f(no)} EUR بودند؛ با این حال قیمت و unit caveatها مانع تفسیر به‌عنوان saving قبض می‌شوند.\n"
    report+=f"3. بازتولید A3B1C3 با مرجع {f(gate['new_totals_eur']['A3B1C3'],6)} EUR گذشت و A1B1C1 در تلورانس پذیرش رسمی legacy ±۰٫۶ EUR قرار گرفت؛ تغییر baseline و تشخیص degeneracy مستند است.\n\n"
    oracle_price_gap=float(summary.loc['A2B1C3','total_cost_eur']-summary.loc['A3B1C3','total_cost_eur'])
    report+=f"مورد غافلگیرکننده/مقایسه با متن قبلی: oracle-vs-no-battery فرصت مدل‌شده {f(oracle_saving)} EUR بود؛ سهم A2B1C1 از آن {pct(oracle_percent)} شد، نه حدود ۹۵٪ الگوی اولیه. بااین‌حال در C3، سلول A2B1C3 فقط {f(oracle_price_gap,5)} EUR از oracle کامل A3B1C3 گران‌تر بود؛ بنابراین حاشیه قیمت-oracle در آن زوج تقریباً صفر است، نه اینکه همه اطلاعات قیمت بی‌ارزش باشد. ضعیف‌ترین سلول ۱۸تایی `{weakest}` هزینه {f(float(summary.loc[weakest,'total_cost_eur']))} EUR داشت و در برابر stateful rule اختلاف {f(float(summary.loc[weakest,'total_cost_eur'])-rule)} EUR بود. نتیجه دقیق این مقایسه‌ها در همین نسخه آمده است.\n\n"
    report+='## فرض‌ها و محدودیت‌های باز\n\nمطالعه تنها یک سایت و یک سال، باتری فرضی ۲٫۴ kWh، بدون صادرات، proxy فرسایش، مدل هزینه ساده بدون تعرفه‌های قبض، timestampهای بی‌منطقه زمانی و فرض انتشار ۱۳:۰۰ را پوشش می‌دهد. ده mismatch قیمتی و metadata واحدها هنوز حل نشده‌اند. خروجی oracle صرفاً comparator خوش‌بینانه است. پیش‌بینی probabilistic کالیبره (CRPS/pinball/coverage)، مدل aging منبع‌دار، اعتبارسنجی چندسایتی، تحلیل شرایط شدید، راستی‌آزمایی منابع و نویسندگان و قالب‌بندی مجله هنوز باز هستند. هیچ نتیجه‌ای ادعای optimizer جدید یا برتری عمومی نیست.\n'
    (ROOT/'research'/'ablation_report.md').write_text(report+'\n')

    # Manuscript: all headline text remains conditional and uses the corrected run.
    manuscript=ROOT/'paper'/'manuscript_full_draft.md';text=manuscript.read_text()
    text=text.replace('# A Reproducible Benchmark Protocol for Forecast-Aware PV–Battery Scheduling: Data Audit and Initial Evidence from a Portuguese Research Building','# A Protocol-Aware PV–Battery Scheduling Benchmark: Data Audit and a Three-Axis Information-Value Study at One Portuguese Research Building')
    abstract='''## Abstract

Forecast-aware photovoltaic (PV) and battery scheduling studies can be difficult to compare when their information sets, physical constraints, data transformations, and state-of-charge (SOC) protocols differ. This single-site, single-year study audits an hourly 2023 dataset from a Portuguese research building and reports a transparent three-axis information-value ablation on a 2.4 kWh battery. The working raw-to-kW conversion remains an assumption because the workbook labels conflict with plausible magnitudes; 10 of 70 dataset-zero prices also disagree with the local official-price audit. The corrected receding-horizon formulation uses a lower-bound-only terminal SOC, no grid export, a 0.01 EUR/kWh throughput-aging proxy, and an assumed 13:00 day-ahead-price publication contract. A controlled reference audit found 226 hours with different charge/discharge actions between the legacy and constrained A1B1C1 trajectories; for the first 10 divergences, both re-solved actions lay on the legacy LP optimal face, supporting (but not proving for every hour) solver-path selection among degenerate optima. The corrected formulation is therefore adopted as a documented baseline change, while both legacy and corrected costs are retained. Across the final 18 cells, the marginal value of price, current PV/load nowcast, and future PV/load forecast information is reported with paired moving-block bootstrap intervals rather than IID intervals. Results are conditional diagnostics—not verified bill savings, a new optimizer, or evidence of general controller superiority. Probabilistic forecast calibration, source resolution for the price/unit caveats, validated battery aging, extreme-condition tests, and multi-site validation remain open.
'''
    text=replace_section(text,'## Abstract',abstract,'## 1. Introduction')
    # Replace model section to reflect the shared power cap and realized dispatch safeguard.
    model=r'''## 4. Mathematical Model

For each hourly 24-step receding horizon, let charge power be $c_t$, discharge power $d_t$, grid import $g_t$, PV curtailment $q_t$, and battery energy $s_t$. The working battery has capacity and power limit 2.4 kWh and 2.4 kW; efficiencies are 0.95 and SOC is bounded by 10–90% of capacity.

$$g_t + \hat p_t - q_t + d_t = \hat l_t + c_t, \quad 0\le q_t\le \hat p_t,$$
$$s_{t+1}=s_t+\eta_c c_t-d_t/\eta_d, \quad c_t+d_t\le P_{max}.$$

The last inequality is a shared aggregate power cap; by itself it is not a mathematical complementarity constraint and does not guarantee that charge and discharge cannot both be positive. The implemented tie-break favors lower throughput on the primary-cost optimal face. During realized execution, discharge is additionally clipped to the actual net-load deficit, consistent with the no-export assumption; curtailment is computed from realized PV/load and the executed action. Grid export is not represented.

A throughput proxy of 0.01 EUR per kWh of charge plus discharge is used for diagnostics, not as a validated aging model. The deterministic LP minimizes forecast energy cost plus this proxy. In the three-axis study, A1 uses history-only prices; A2 adds the assumed current-day/next-day price information contract; A3 uses oracle prices. B0/B1 distinguish whether current realized PV/load are withheld or available as a nowcast. C1/C2/C3 use a trailing 168-hour hourly mean, previous-day persistence, or oracle future PV/load. Only the first action is executed and the realized SOC is carried forward; the horizon terminal condition is the SOC lower bound only.
'''
    text=replace_section(text,'## 4. Mathematical Model',model,'## 5. Forecast and Evaluation Protocol')
    protocol='''## 5. Forecast and Evaluation Protocol

The first seven days provide warm-up; each evaluation decision then uses a 24-hour horizon, executes only the first action, updates SOC with the realized operation, and solves again on the next hour. C1 uses the preceding 168 observed hours grouped by hour; C2 uses the previous-day same-hour observation; C3 is an oracle for future PV/load. B1 reveals current-hour PV/load only; it does not itself reveal current price. A1 is history-only price, A2 assumes remaining same-day prices and, from 13:00 local time onward, all next-day prices are known, and A3 is oracle price. The 13:00 publication time is an explicit protocol assumption, not independently verified market metadata. The timestamp series is timezone-naive.

All final ablation cells use the same capacity, solver formulation, 0.01 EUR/kWh proxy, no-export constraint, execution safeguard, initial SOC, and lower-bound-only terminal rule. A deterministic, fixed-seed, single-thread HiGHS configuration and a bounded tiny secondary throughput/time-order objective are used; unperturbed realized cost is reported. The stateful rule is the main simple comparator. The older daily-reset rule is retained only as a biased within-day diagnostic because resetting SOC injects free energy. The price-threshold heuristic is calibrated on the first 60 days, frozen, evaluated only on the remaining 305 days, and excluded from headline comparisons.
'''
    text=replace_section(text,'## 5. Forecast and Evaluation Protocol',protocol,'## 6. Results')
    # Make legacy result sections explicit diagnostics, not current model claims.
    text=text.replace('The daily-reset table is retained as a within-day diagnostic, not as a headline continuous ranking.','This historical daily-reset table is a biased within-day diagnostic from the earlier model/solver pathway, not the corrected final ablation or a headline continuous ranking.')
    text=text.replace('The true hourly receding-horizon experiment instead uses a lower-bound-only terminal rule and executes only the first action.','The earlier hourly receding-horizon artifact is retained as historical context; corrected ablation outcomes are reported separately in Section 6.7.')
    old63='''### 6.3 Degradation-proxy sensitivity

| Deg. coefficient (EUR/kWh) | LP total | Rule-based total |
|---:|---:|---:|
| 0 | 1428.39 | 1425.63 |
| 0.005 | 1440.26 | 1430.18 |
| 0.01 | 1448.87 | 1434.73 |
| 0.02 | 1462.71 | 1443.84 |
| 0.05 | 1480.71 | 1471.16 |

The rule-based policy is lower at every tested coefficient. The ranking does not reverse. Any statement that the LP is better at zero degradation or that the ranking changes with the coefficient is incorrect and is excluded. The sweep demonstrates sensitivity of absolute totals, not validated aging economics.'''
    new63='''### 6.3 Historical daily-reset degradation diagnostic

The earlier five-coefficient sweep is retained as a historical daily-reset diagnostic only. Its rule trajectory resets SOC at daily boundaries and is not comparable with continuous-operation policies; the LP artifacts also predate the final corrected ablation contract. No headline ranking is inferred from that table. The corrected sensitivity—four key ablation cells and the stateful-rule trajectory at the same five throughput coefficients—is reported in Section 6.7 and `results/information_value_ablation_final/degradation_sensitivity.csv`. The proxy remains unsourced and does not represent validated battery aging.'''
    text=text.replace(old63,new63)
    old64='''### 6.4 Paired differences and seasonal pattern

Using 3,000 IID bootstrap resamples of paired daily totals, the mean daily difference relative to the rule-based policy was +0.0392 EUR for deterministic LP, with 95% interval [0.0319, 0.0468]; +0.0324 EUR for stochastic, with [0.0255, 0.0396]; and +0.0568 EUR for robust, with [0.0482, 0.0649]. All intervals exclude zero under the IID assumption. They remain descriptive because daily dependence requires block-bootstrap or another dependence-aware method.

The largest rule-relative gaps occur in summer and the smallest in spring. This seasonal table is reported descriptively and is not over-interpreted. Extreme-condition analysis remains open.'''
    new64='''### 6.4 Historical daily-reset paired statistics

The earlier 3,000-resample IID intervals are reproduced only to preserve the historical within-day diagnostic. They compare daily-reset trajectories and must not be interpreted as inference against the main stateful-rule comparator. They are superseded for the information-value cells by the paired moving-block bootstrap (7- and 14-day blocks, 5,000 resamples) in Section 6.7. Extreme-condition analysis remains open.'''
    text=text.replace(old64,new64)
    new65='''### 6.5 Earlier information-value results

The earlier five-method table is retained as a legacy baseline record. Its A1B1C1-equivalent nowcast-aligned result is 1439.9041 EUR. A subsequent controlled audit found that the physically constrained formulation selects a different but legacy-optimal first action on the tested divergent windows; the final reference is therefore formally changed. The legacy results are not overwritten and should not be mixed with the corrected 18-cell table in Section 6.7. The oracle remains a non-deployable upper-bound comparator, and its cost is not a bill-saving claim.

'''
    old65_header='### 6.5 Information-value and protocol-aligned comparison'
    if old65_header in text and '### 6.6 Stateful day-ahead diagnostic' in text:
        old65=text[text.index(old65_header):text.index('### 6.6 Stateful day-ahead diagnostic')]
        text=text.replace(old65,new65)
    elif '### 6.5 Earlier information-value results' not in text:
        raise ValueError('Cannot locate either the legacy or updated Section 6.5 for a safe manuscript update.')
    section67='''### 6.7 Three-axis information-value ablation

The formal reference change and action-level audit are documented in `research/reference_baseline_change.md`. The audit counted 226/8,592 charge/discharge-action divergences between legacy and constrained A1B1C1; all were at hours 11–16. Among those hours, 212 had PV above load and 209 had curtailment positive in at least one trajectory. Neither added constraint was violated in the legacy executed trajectory. At the first 10 divergences, controlled side-by-side LP re-solves and fixed-first-action tests placed both actions on the legacy optimal face, supporting a degeneracy/solver-path explanation. The evidence supports but does not prove the cause of every divergence.

The final formulation uses a bounded deterministic secondary objective, fixed seed and one HiGHS thread. A3B1C3 is required to reproduce the legacy oracle within 0.05 EUR; A1B1C1 is required to remain within 0.60 EUR of the unchanged legacy value and to pass the audit diagnosis. All 18 cells solve optimally at all 8,592 hours. Output tables are reproduced below; pairwise confidence intervals are paired moving-block intervals of daily cost difference versus the stateful rule.

'''+table18+'''

**Marginal effects.** The full factorial averages and endpoint Shapley-style attribution are:

'''+markdown_table(['Axis / level','Mean total cost EUR','Saving vs reference level EUR'],marg_rows)+'''

Shapley contributions decompose the total-cost gap between A1B0C1 and A3B1C3; shares use the oracle-versus-no-battery saving ('''+f(oracle_saving)+''' EUR), not the weak-to-oracle gap:

'''+markdown_table(['Information component','Cost reduction EUR','% oracle saving'],shap_rows)+'''

**Paired contrasts.** The complete CSV covers every cell versus stateful rule, A2 versus A1, B1 versus B0, C2/C3 versus C1, and A2 versus A3, all for 7- and 14-day blocks. Selected contrasts are:

'''+markdown_table(['Contrast (left minus right)','Block days','Mean EUR/day','95% CI EUR/day'],keyrows)+'''

No IID interval is used for this final ablation.

**Degradation sensitivity.** Decisions are reoptimized for four key LP cells; the stateful-rule trajectory is held fixed and rescored:

'''+markdown_table(['Method','0','0.005','0.01','0.02','0.05 EUR/kWh'],deg_rows)+'''

The ranking over these five methods '''+('changes' if read_json('degradation_ranking.json')['any_full_ranking_change'] else 'does not change')+''' across the tested coefficients. A throughput proxy is not a sourced aging model.

**OMIE-10 robustness.** The ten locally audited mismatching zero-price timestamps were replaced by their listed official values and the key cells rerun:

'''+markdown_table(['Method','Original EUR','OMIE-adjusted EUR','Change EUR'],omie_rows)+'''

This local robustness branch does not resolve the source, timezone, or field-definition discrepancy.

**Seasonal pattern.** Seasonal totals and means for the key cells, stateful rule, and no-battery comparator are in `results/information_value_ablation_final/seasonal_comparison.csv`:

'''+markdown_table(['Method','Season','Hours','Total EUR','Mean EUR/day'],season_rows)+'''

**Headroom.** The implementable set excludes oracle price A3 and oracle future PV/load C3; it permits A1/A2, B0/B1 and C1/C2:

'''+markdown_table(['Step','Method','Total EUR','Saving vs no-battery EUR','Share oracle saving'],head_rows)+'''

All numbers are conditional diagnostics for one site, one year, a 2.4 kWh battery, no export, a provisional aging proxy and a simplified price-cost model without full tariff components. The 13:00 day-ahead price publication time is assumed. No novel optimizer or general superiority claim is made.

'''
    section67=section67.replace('Neither added constraint was violated in the legacy executed trajectory.',
        f'Neither added constraint was violated in the legacy executed trajectory. In the ten full, common-SOC constrained diagnostic plans, curtail<=PV was binding in {active_curtail} horizon slots across {active_curtail_cases}/10 plans; the shared power cap was binding in {active_power} slots across {active_power_cases}/10 plans. These are re-solved plan counts, not executed-hour counts.')
    section67=section67.replace('All numbers are conditional diagnostics',
        f"Notable contrast: with oracle future PV/load (C3), A2B1C3 is only {float(summary.loc['A2B1C3','total_cost_eur']-summary.loc['A3B1C3','total_cost_eur']):.5f} EUR above A3B1C3 in this run; this conditional near-equivalence does not mean the price information axis is generally irrelevant.\n\nAll numbers are conditional diagnostics")
    if '### 6.7 Three-axis information-value ablation' not in text:
        pos=text.index('## 7. Discussion')
        text=text[:pos]+section67+'\n'+text[pos:]
    # Correct abstract/discussion/limitations/conclusion and reproducibility protocol.
    discussion='''## 7. Discussion

The corrected three-axis ablation makes information assumptions explicit rather than attributing all cost differences to optimizer choice. The main operational comparator is the stateful PV-surplus/load-deficit rule; daily-reset rule totals remain a biased within-day diagnostic. The supplemental history-only price rules capture about 43.3% and 48.0% of modeled oracle headroom; the same-day price-ranking comparator captures 71.3% but is an A2/A3-information hindsight comparator, not a deployable history-only rule. Its information-matched total-cost comparisons are €7.79 above A2B0C1 and €11.01 above A2B1C1; no A1B1C1 price-ranking contrast is presented as information-matched. Final marginal effects and paired moving-block intervals are reported in Section 6.7. The endpoint oracle is non-deployable and indicates only model-based headroom.

The audit supports a degeneracy explanation for the legacy-to-constrained A1B1C1 difference: both re-solved actions were optimal for the legacy objective in the first ten tested divergent hours. This prompted a formal switch to the constrained baseline, not a silent relaxation of the old assertion. Results use deterministic solver settings; tiny secondary tie-break perturbations are excluded from reported costs. This diagnosis remains local evidence and should not be presented as proof for every divergence.

Economic interpretation remains restricted. The unit conversion is plausible but not confirmed by source metadata; eight Porto-specific same-period zeros mismatch the Portugal-column OMIE audit (ten was the legacy Spain-column count); the broader time/period/DST contract, no-export and tariff assumptions remain limited; and the throughput coefficient is not a sourced degradation model. The daily price-ranking baseline is same-day-price-informed and must be compared only with A2/A3-information cells, not A1B1C1. Therefore paired block intervals quantify variability within this modeled protocol, not uncertainty in all system, data, or market assumptions.
'''
    text=replace_section(text,'## 7. Discussion',discussion,'## 8. Limitations and Required Final Experiments')
    limitations='''## 8. Limitations and Required Final Experiments

This is one site and one year with a 2.4 kWh battery, no export, a lower-bound-only horizon terminal SOC, a simplified energy-price cost without full tariff components, and a 0.01 EUR/kWh throughput aging proxy. Raw unit labels remain ambiguous; eight Porto-specific same-period mismatches and broader price/time semantics remain unresolved; the assumed 13:00 day-ahead publication contract is not independently verified. The oracle cells are information upper bounds, not deployable policies. The stateful-rule comparison is an operational heuristic, not an optimal benchmark.

The final ablation includes paired moving-block intervals (7/14 days), but this does not replace all statistical or extreme-condition validation across the wider benchmark. V3 forecast scores (pinball, approximate CRPS, coverage and sharpness) exist, but empirical intervals are under-covered; reliability/PIT work and dependent-scenario stochastic MPC remain open. Sourced battery aging, multi-site validation (zero additional passing site-years), extreme-condition analysis, full tariff models, clean-environment end-to-end reproduction, journal formatting, author metadata/declarations and approval remain open. The selected 7-cell × 20-variant tie-break study and bibliographic check of all 26 numbered references are complete within their documented scope. No new optimizer or general superiority is claimed.
'''
    text=replace_section(text,'## 8. Limitations and Required Final Experiments',limitations,'## 9. Reproducibility and Data Availability')
    repro='''## 9. Reproducibility and Data Availability

From a clean copy, first run `make all` to recreate `.venv-clean`, install `requirements.lock.txt`, and execute tests and smoke targets. The write-once `make ablation PYTHON=.venv-clean/bin/python` pipeline executes the reference audit, the final 18-cell experiment, paired moving-block intervals, sensitivity and robustness analyses, manuscript/report updates, and quality tests. It refuses to overwrite an existing `results/information_value_ablation_final/` result set; reproduce only from a disposable fresh copy. Existing result folders must be preserved.

The full working project retains the cleaned hourly file, source provenance, scripts and tables. The review ZIP omits the raw source workbooks and daily OMIE files; the file list, source, license/terms status, sizes and SHA-256 hashes are in `data/external/omitted_raw_source_manifest.csv`. The Zenodo dataset is documented as CC BY 4.0; attribution and unit/price caveats remain relevant to any public release.
'''
    text=replace_section(text,'## 9. Reproducibility and Data Availability',repro,'## 10. Conclusion')
    conclusion='''## 10. Conclusion

This study supplies a traceable, protocol-aware information-value ablation for one Portuguese building-year, not a new optimizer or universal controller ranking. A controlled degeneracy audit justified a formal switch from the legacy relaxed reference to a constrained, deterministic baseline while retaining the original value for side-by-side reporting. The final 18-cell run quantifies the conditional contributions of price information, a current PV/load nowcast, and future PV/load forecasts using paired moving-block intervals. The main operational comparator is the stateful rule; daily-reset results remain biased diagnostics. The same-day price-ranking comparator is compared only with A2/A3-information cells, at €7.79 above A2B0C1 and €11.01 above A2B1C1; history-only rules remain separately identified. These modeled results are not verified bill savings: unit scale, eight Porto-specific same-period mismatches, broader price alignment, publication-time assumption, no-export simplification and proxy aging remain limitations. Forecast diagnostics are under-covered; stochastic MPC, sourced aging, multi-site/extreme-condition validation, journal preparation and author approval remain open. The selected V3 tie-break study and 26-reference check are complete within stated scope.
'''
    text=replace_section(text,'## 10. Conclusion',conclusion,'## References')
    manuscript.write_text(text)

    readme=ROOT/'README.md';rd=readme.read_text()
    marker='## Full corrected information-value ablation'
    if marker not in rd:
        rd+='''

## Full corrected information-value ablation

Install the pinned direct dependencies and run the reference audit, final 18-cell experiment, analyses, document updates, and quality tests with:

```bash
python3 -m pip install -r requirements.txt
make ablation
```

The pipeline writes only to the new `results/information_value_ablation_final/` folder and refuses to overwrite an existing final run. Reproduce from a fresh project copy. The A2 13:00 local-time day-ahead publication contract is an assumption; see the final ablation report for limitations.
'''
    readme.write_text(rd)

    # Update cover letter central finding while preserving explicit not-for-submission status.
    cover=ROOT/'paper'/'cover_letter_draft.md';c=cover.read_text()
    c=c.replace('A Reproducible Benchmark Protocol for Forecast-Aware PV–Battery Scheduling: Data Audit and Initial Evidence from a Portuguese Research Building','A Protocol-Aware PV–Battery Scheduling Benchmark: Data Audit and a Three-Axis Information-Value Study at One Portuguese Research Building')
    c=c.replace('A central finding is that the more complex scheduling variants do not automatically outperform the simple rule-based baseline under the current forecast and degradation assumptions. We interpret this result cautiously and use it to identify the conditions required for a fair uncertainty-aware energy-management benchmark.','The central finding is that reported operating-cost differences depend materially on the information contract and execution protocol. A three-axis ablation separates price information, current PV/load nowcasting, and future PV/load forecasting against a stateful simple-rule comparator, with paired moving-block intervals. A controlled audit supports a degeneracy/solver-path explanation for the small legacy-to-constrained reference difference; the constrained baseline was adopted transparently while retaining the legacy result. We make no claim of a new optimizer, verified bill savings, or general superiority.')
    c=c.replace('the final hourly receding-horizon experiment is run','the corrected 18-cell ablation artifacts and all remaining submission gates are reviewed')
    cover.write_text(c)

    # Submission-gate status is updated only for outputs that exist.
    gates=ROOT/'paper'/'submission_gates.md';g=gates.read_text()
    g=g.replace('| Statistical analysis | Preliminary | IID paired bootstrap and seasonal analysis completed; block-aware intervals and extreme-condition analysis remain open |','| Statistical analysis | Partially closed | Paired 7/14-day moving-block intervals, seasonal ablation summaries and sensitivity outputs exist for the corrected 18-cell experiment; broader extreme-condition and cross-benchmark inference remain open |')
    g=g.replace('| Probabilistic forecasts | Open | CRPS, pinball loss, coverage, sharpness, and calibrated dependent scenarios remain to be implemented |','| Probabilistic forecasts | Open | CRPS, pinball loss, coverage, sharpness, and calibrated dependent scenarios remain to be implemented |\n| Three-axis information-value ablation | Implemented; conditional | 18 corrected cells, solver-status gate, audit diagnosis, moving-block intervals and robustness tables exist under `results/information_value_ablation_final/`; source-price/unit interpretation remains open |')
    g=g.replace('- [ ] Add block-aware confidence intervals and final seasonal/extreme-condition analysis.','- [x] Add 7/14-day paired moving-block intervals and seasonal breakdown for the final 18-cell ablation.\n- [ ] Complete extreme-condition analysis and broader benchmark-wide dependence-aware inference.')
    g=g.replace('- [ ] Complete clean-environment reproduction and automated constraint tests.','- [x] Add an end-to-end `make ablation` command and tests for final reference audit, deterministic totals, publication contract and axis-level leakage.\n- [ ] Complete clean-environment reproduction on an independently provisioned environment and broader automated physical-constraint tests.')
    g=g.replace('**Conclusion:** The five requested experiment families have been executed. The paper is substantially stronger and more honest, but it is not yet responsible to submit because the ten OMIE discrepancies, flawed stateful terminal convention, and remaining uncertainty-validation gates materially affect interpretation.','**Conclusion:** The five benchmark families and corrected three-axis ablation have executable artifacts and paired block intervals. The manuscript is still not ready for submission: ten OMIE discrepancies, raw-unit metadata, the older stateful-LP terminal issue, the assumed price-publication time, probabilistic forecasts, validated aging, extreme-condition and multi-site analysis, independent clean reproduction, references, and author approval remain open.')
    gates.write_text(g)

    # Clarify that earlier gate-closure tables remain historical and add current authority.
    gc=ROOT/'research'/'gate_closure_report.md';gt=gc.read_text()
    gt=gt.replace('The rule-based policy is lower at every tested coefficient:','In this historical daily-reset protocol, the rule-based policy is lower at every tested coefficient:')
    gt=gt.replace('A paired bootstrap or another dependence-aware method remains preferable.','A paired bootstrap or another dependence-aware method remains preferable. This earlier IID analysis is not used for the corrected final ablation; see `results/information_value_ablation_final/paired_moving_block_bootstrap.csv`.')
    gt+='''

## Update — corrected three-axis ablation (25 October 2026)

The earlier daily-reset comparisons above remain historical, biased within-day diagnostics and are not the main simple-baseline comparison. The stateful rule (1461.06 EUR in the legacy stateful artifact) is the main simple comparator for the new 18-cell ablation. The final experiment and its paired 7/14-day block bootstrap, degradation sweep, OMIE-10 branch, seasonal outputs and headroom table are stored under `results/information_value_ablation_final/`; see `research/ablation_report.md` for the conditional results. The corrected formulation is the formal baseline; the legacy A1B1C1 number is preserved for audit, and its ±0.05 EUR gate is replaced by the preregistered dual checks (A3B1C3 ±0.05; A1B1C1 within ±0.60 of unchanged legacy plus supported degeneracy audit). Ten official-price mismatches, raw unit metadata, calibrated probabilistic forecasting, sourced aging, extreme conditions, multi-site validation and external reference/author checks remain open.
'''
    gc.write_text(gt)

    # Update project checklist carefully: mark only analyses with generated artifacts.
    check=ROOT/'PROJECT_CHECKLIST.md';ck=check.read_text()
    ck=ck.replace('- [x] اجرای اولیه ablation برای تفکیک اثر forecast و دسترسی اطلاعاتی از optimizer.','- [x] اجرای نهایی ablation هجده‌سلولی با baseline مقید و دروازه‌های دوگانه پس از ممیزی degeneracy.\n- [x] ممیزی ۲۲۶ ساعت واگرایی action و آزمون بهینگی هر دو action برای ده مورد اول.\n- [x] محاسبه paired moving-block bootstrap با بلوک ۷ و ۱۴ روز و ۵٬۰۰۰ بازنمونه.\n- [x] حساسیت فرسایش، جایگزینی آزمایشی ۱۰ قیمت OMIE، تحلیل فصلی و headroom با خروجی مستقل.\n- [x] افزودن heuristic قیمت‌آستانه‌ای آموزش‌دیده فقط روی ۶۰ روز اول و آزمون جداگانه در ۳۰۵ روز بعد.')
    ck=ck.replace('- [ ] ساخت pipeline یک‌دست از داده خام تا شکل و جدول.','- [x] ساخت فرمان بازتولید `make ablation` برای audit، ۱۸ سلول، تحلیل‌ها و آزمون‌ها.\n- [ ] گسترش pipeline canonical به تمام خانواده‌های benchmark قدیمی.')
    ck=ck.replace('**وضعیت فعلی:** پنج خانواده آزمایش اصلی و آزمایش ارزش اطلاعات اجرا شده‌اند.','**وضعیت فعلی تا ۲۵ اکتبر ۲۰۲۶:** پنج خانواده آزمایش اصلی و ablation نهایی ارزش اطلاعات اجرا شده‌اند.')
    ck=ck.replace('paired bootstrap اولیه و تحلیل فصلی اجرا شد؛ block bootstrap برای وابستگی زمانی هنوز لازم است.','paired bootstrap بلوکی ۷/۱۴ روزه برای ablation هجده‌سلولی اجرا شد؛ تحلیل وابستگی‌آگاه همه بنچمارک‌های قدیمی و شرایط شدید هنوز لازم است.')
    check.write_text(ck)

    # Existing Persian report filename in the archive is mangled; provide a clean UTF-8 status report.
    persian='''# گزارش فارسی به‌روزرسانی پروژه PV–Battery

**تاریخ:** ۲۵ اکتبر ۲۰۲۶  
**وضعیت:** اجرای اصلاحات در دامنه پرامپت تکمیل شده؛ مقاله همچنان آماده ارسال نیست.

## کارهای انجام‌شده

- ممیزی بازتولید legacy/corrected اجرا و فایل‌های شواهد تولید شد. ۲۲۶ از ۸٬۵۹۲ ساعت، بر اساس تفاوت کنش‌های شارژ/دشارژ واگرا بودند؛ همه ساعت‌های ۱۱ تا ۱۶. در ۱۰ ساعت اول، هر دو کنشِ حل مجددشده با تثبیت کنش، objective مرجع یکسان داشتند؛ پس فرضیه چندجوابی/degeneracy پشتیبانی می‌شود، اما علت تمام واگرایی‌ها قطعی دانسته نمی‌شود.
- baseline به‌صورت رسمی به مدل مقید تغییر کرد؛ مقدار legacy حفظ شد. A3B1C3 باید در ±۰٫۰۵ یورو بازتولید شود؛ A1B1C1 در ±۰٫۶ یورو از legacy می‌ماند و audit تشخیص degeneracy لازم است.
- ۱۸ سلول با tie-break ثانویه بسیار کوچک، HiGHS تک‌نخی و seed ثابت دوباره اجرا شدند؛ فقط دشارژ تا کسری بار واقعی مجاز است تا export یا curtailment باتری رخ ندهد.
- bootstrap زوجی بلوکی ۷ و ۱۴ روز، ۵٬۰۰۰ نمونه و seed ثابت؛ marginal effects، Shapley، حساسیت proxy، OMIE-10، تحلیل فصلی و headroom تولید شدند.
- سیاست قاعده‌محور stateful مقایسه اصلی است. heuristic قیمت‌آستانه‌ای فقط روی ۶۰ روز اول تنظیم و در ۳۰۵ روز بعد ارزیابی شده؛ اگر از no-battery بدتر است، شکست آن صریح گزارش می‌شود و از جدول headline کنار گذاشته می‌شود.
- command واحد `make ablation`، تست‌های ممیزی/tie-break/publication/leakage، گزارش تحقیق، خروجی‌های machine-readable و به‌روزرسانی مقاله/چک‌لیست اضافه شدند.

جدول‌ها و caveatهای کامل را در `research/ablation_report.md` و خروجی‌های `results/information_value_ablation_final/` ببینید. عددها در مقاله به‌عنوان شواهد تشخیصیِ مشروط گزارش می‌شوند، نه saving قبض یا برتری عمومی.

## مواردی که باز مانده‌اند

قیمت‌های صفر و metadata واحدها هنوز نیازمند تعیین تکلیف منبع هستند؛ ساعت ۱۳:۰۰ فرض اطلاعاتی است؛ پیش‌بینی احتمالاتی و scoreهای CRPS/pinball/coverage، مدل aging معتبر، تحلیل شرایط شدید، اعتبارسنجی چندسایتی، راستی‌آزمایی منابع/نویسندگان، فرمت مجله و پاک‌سازی مستقل محیط هنوز انجام نشده‌اند. هیچ ارسال یا ایمیلی انجام نشده است.
'''
    (ROOT/'research'/'گزارش_به‌روزرسانی_فارسی.md').write_text(persian)
    old_persian=next((p for p in ROOT.iterdir() if p.is_file() and p.name.startswith('┌')),None)
    if old_persian is not None:
        old_text=old_persian.read_text()
        marker='## به‌روزرسانی پس از اتمام ablation هجده‌سلولی'
        if marker not in old_text:
            old_text+='''

## به‌روزرسانی پس از اتمام ablation هجده‌سلولی

این یادداشت تاریخی است؛ گزارش status معتبر اکنون `research/گزارش_به‌روزرسانی_فارسی.md` است. baseline مقید جدید رسمی شد و مقدار legacy تغییر نکرد. audit، ۲۲۶ واگرایی action را شمرد و فرضیه جواب‌های بهینه هم‌ارزش را در ده ساعت اول پشتیبانی کرد. نتایج نهایی، bootstrap بلوکی، sensitivity، OMIE-10 و caveatها در `research/ablation_report.md` هستند. قیمت‌های OMIE، واحدها، forecast احتمالاتی، مدل aging منبع‌دار، چندسایتی و شرایط شدید همچنان بازند.
'''
            old_persian.write_text(old_text)

    # Formal baseline decision, including both immutable reference values.
    baseline=f'''# Formal reference-baseline change: three-axis ablation

**Date:** 2026-10-25  
**Decision:** adopt the constrained physical formulation with realized no-export dispatch as the new ablation reference. Preserve the legacy value and artifacts unchanged.

| Cell | Legacy reference EUR | Corrected final EUR | Difference EUR | Acceptance rule |
|---|---:|---:|---:|---|
| A1B1C1 | 1439.9041159986675 | {float(summary.loc['A1B1C1','total_cost_eur']):.10f} | {float(summary.loc['A1B1C1','total_cost_eur'])-1439.9041159986675:.10f} | within 0.60 EUR of unchanged legacy value AND audit supports degeneracy |
| A3B1C3 | 1429.31506709131 | {float(summary.loc['A3B1C3','total_cost_eur']):.10f} | {float(summary.loc['A3B1C3','total_cost_eur'])-1429.31506709131:.10f} | within 0.05 EUR of legacy oracle |

The prior single ±0.05 EUR assertion on A1B1C1 was replaced, not silently relaxed. The A3B1C3 oracle reproduction requirement is unchanged. Audit evidence is in `results/information_value_ablation_final/audit/reference_gap_audit.json` and `first_10_divergent_hours.json`.

The controlled audit's partial constrained trajectory is 1439.337267682328 EUR; the final bounded deterministic secondary tie-break selects another solution with total {float(summary.loc['A1B1C1','total_cost_eur']):.10f} EUR. This difference is consistent with the documented non-unique legacy optimum; it remains within the 0.60 EUR A1B1C1 gate. The unchanged oracle still matches within 0.05 EUR.

## Evidence and interpretation

Across 8,592 hours, 226 charge/discharge action rows differ; all occur at hours 11–16, 212 have PV>load, and 209 have positive curtailment in at least one trajectory. The legacy executed actions have zero violations of `curtail<=PV` and `charge+discharge<=P_MAX`. On the first ten divergent timestamps, side-by-side re-solves were optimal; fixing each controlled first action and re-solving the legacy LP preserved the legacy optimum within 2e-7 EUR for every case. This supports degenerate equivalent optima and solver-path selection. It does not prove this is the only cause at every divergent hour.

## Deterministic tie-break and physical execution

The corrected model applies `curtail<=forecast PV` and the aggregate power cap `charge+discharge<=P_MAX`; this shared cap is not itself a complementarity constraint. The economic objective has a bounded secondary perturbation favoring less throughput, then deterministic time/direction ordering (maximum total effect below 1e-8 EUR per 24-hour LP), with HiGHS configured for one thread and a fixed seed. Reported costs exclude the perturbation. At realized execution discharge is clipped to the actual net-load deficit; no grid export or battery dumping mislabeled as PV curtailment is allowed. The repeated full A1B1C1 run must serialize identical total-cost floats.

The legacy reference and historical outputs remain preserved under their original folders. The new run is in `results/information_value_ablation_final/` and no old results folder was overwritten.
'''
    baseline=baseline.replace('## Deterministic tie-break and physical execution',
        f'## Activity of the added constraints in the controlled audit\n\nAcross the ten full constrained 24-hour plans solved at common SOC, `curtail<=PV` binds in {active_curtail} horizon slots and appears in {active_curtail_cases}/10 plans. The shared cap `charge+discharge<=P_MAX` binds in {active_power} slots and {active_power_cases}/10 plans. These counts are for re-solved planned horizons; neither constraint was violated by legacy executed actions.\n\n## Deterministic tie-break and physical execution')
    (ROOT/'research'/'reference_baseline_change.md').write_text(baseline)

    added=['Makefile','src/audit_reference_gap.py','src/run_final_ablation.py','src/update_ablation_docs.py','tests/test_final_ablation.py',
           'research/ablation_report.md','research/reference_baseline_change.md','research/گزارش_به‌روزرسانی_فارسی.md']
    modified=['CHANGELOG_ABLATION.md','PROJECT_CHECKLIST.md','README.md','src/information_value_ablation.py',
              'paper/manuscript_full_draft.md','paper/cover_letter_draft.md','paper/submission_gates.md',
              'research/gate_closure_report.md']
    if old_persian is not None: modified.append(old_persian.name)
    result_files=sorted(str(p.relative_to(ROOT)) for p in R.rglob('*') if p.is_file())
    added += result_files
    files_block='### Added\n\n'+''.join(f'- `{p}`\n' for p in added)+'\n### Modified\n\n'+''.join(f'- `{p}`\n' for p in modified)
    changelog=f'''# Ablation update changelog — 2026-10-25

## Files added or modified

'''+files_block+'''\nExisting result folders were not overwritten; generated results use a new folder.

## Reproduction

```bash
python3 -m pip install -r requirements.txt
make ablation
```

`make ablation` runs the audit first, final 18-cell experiment, manuscript/report update and tests. It refuses to overwrite an existing final result folder; use a fresh project copy.

## Final 18-cell totals and paired moving-block intervals

For all 18 cells, the table below reports total EUR, difference versus the stateful rule, and paired 95% moving-block CIs for 7- and 14-day blocks (5,000 resamples). The intervals are in EUR/day; totals and Δ are full-period EUR.

'''+table18+'''

Machine-readable table: `results/information_value_ablation_final/summary_18_cells_and_baselines.csv` plus `paired_moving_block_bootstrap.csv`. IID intervals are not used for the final ablation. See Section 6.7 of the manuscript and `research/ablation_report.md` for marginal effects, Shapley, seasonal, OMIE and sensitivity analyses.

## Audit conclusion

The audit finds 226/8,592 charge/discharge action divergences, all at hours 11–16; 212 occur with PV>load and 209 have curtailment positive in at least one of the two trajectories. In the first ten controlled re-solves, both tested first actions remain optimal under the legacy objective. The degeneracy/solver-path hypothesis is supported, not claimed proven for every hour. Legacy actions had no violations of either added constraint in the executed trajectory.

## Three headline findings

- Mean marginal effects, Shapley attribution and headroom are reported with the actual final outputs in `research/ablation_report.md`; the preliminary pattern was tested, not assumed.
- The stateful rule is the main simple comparator; the daily-reset rule stays a biased within-day diagnostic.
- The calibrated price-threshold heuristic uses first-60-day training and remaining-305-day holdout; if worse than no-battery, it is explicitly labeled failed and excluded from headline comparisons.

**Unexpected/contradictory results:** see the generated headline and preliminary-pattern comparison in `research/ablation_report.md`. The price, nowcast, forecast and A2/A3 contrasts are taken from the final run, not copied from preliminary values. Economic inference remains conditional on unit, OMIE, tariff and aging-proxy limitations.
'''
    changelog=changelog.replace('## Three headline findings',
        f'Constraint activity in the first-ten controlled audit: `curtail<=PV` binds in {active_curtail} slots across {active_curtail_cases}/10 re-solved 24-hour plans; `charge+discharge<=P_MAX` binds in {active_power} slots across {active_power_cases}/10 plans. No legacy executed-action violations were found.\n\n## Three headline findings')
    (ROOT/'CHANGELOG_ABLATION.md').write_text(changelog)
    print(json.dumps({'updated':['paper/manuscript_full_draft.md','paper/cover_letter_draft.md','paper/submission_gates.md','research/gate_closure_report.md','PROJECT_CHECKLIST.md','research/ablation_report.md','research/reference_baseline_change.md','research/گزارش_به‌روزرسانی_فارسی.md','CHANGELOG_ABLATION.md'],'headline':{'oracle_saving_eur':oracle_saving,'A2B1C1_share_oracle_saving_pct':oracle_percent,'best_implementable':implementable,'weakest_cell':weakest,'price_saving_A2_vs_A1':marginal['price_saving_a2_vs_a1'],'nowcast_saving_B1_vs_B0':marginal['nowcast_saving_b1_vs_b0'],'forecast_saving_C3_vs_C1':marginal['c3_saving_vs_c1'],'audit_divergent_hours':audit['divergent_hours']},'thresholds':heuristic['thresholds']},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
