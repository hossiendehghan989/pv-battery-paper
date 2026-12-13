#!/usr/bin/env python3
"""Finalize the evidence-backed STEP 3b external-site gate review.

This program intentionally does not run forecasting or battery optimization unless
one or more site-years pass every gate. It validates the actual OPSD raw-data
findings, builds compact review artifacts, and records why STEP 4 cannot start.
"""
from __future__ import annotations

import csv
import hashlib
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/external_sites/candidate_registry.csv"
OUT = ROOT / "results/step3b"
EVIDENCE = OUT / "evidence"
RAW_HOUSEHOLD = ROOT / "data/external_sites/raw/opsd_household_de/household_data_60min_singleindex.csv"
RAW_PRICE = ROOT / "data/external_sites/raw/opsd_time_series/time_series_60min_singleindex.csv"
EXPECTED_HOUSEHOLD_SHA = "15956440b27465686eae2abf5895cbc3dab80f934a891bcb2f4f944428e97d60"
EXPECTED_PRICE_SHA = "6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8"

import sys
sys.path.insert(0, str(ROOT / "src"))
import step3_external_site_years as gates  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def junit_summary() -> dict:
    """Summarize the latest full test XML if it has been produced."""
    path = OUT / "full_tests.xml"
    if not path.is_file():
        return {"available": False, "path": str(path.relative_to(ROOT))}
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    fields = ("tests", "failures", "errors", "skipped")
    summary = {field: sum(int(suite.attrib.get(field, 0)) for suite in suites) for field in fields}
    summary.update({"available": True, "path": str(path.relative_to(ROOT)), "sha256": sha256(path)})
    return summary


def find_coverage_item(coverage: dict, site: str, year: int) -> dict:
    for item in coverage["site_years"]:
        if item["site"] == site and item["year_utc"] == year:
            return item
    raise ValueError(f"Missing coverage record for {site}/{year}")


def checked_evidence() -> dict:
    if sha256(RAW_HOUSEHOLD) != EXPECTED_HOUSEHOLD_SHA:
        raise ValueError("OPSD household raw checksum does not match the recorded STEP 3b value")
    if sha256(RAW_PRICE) != EXPECTED_PRICE_SHA:
        raise ValueError("OPSD time-series raw checksum does not match its published datapackage value")
    coverage = load_json(EVIDENCE / "opsd_household_pair_coverage_by_year.json")
    residential6 = find_coverage_item(coverage, "DE_KN_residential6", 2017)
    if residential6["valid_unflagged_nonnegative_paired_hours"] != 8760:
        raise ValueError(f"Unexpected residential6/2017 valid count: {residential6}")
    if coverage["utc_duplicate_rows"] or coverage["utc_hourly_gap_count"] or coverage["utc_vs_cet_cest_instant_mismatches"]:
        raise ValueError("OPSD timestamp contract failed the raw-file audit")
    price_availability = load_json(EVIDENCE / "opsd_DE_LU_price_availability_by_year.json")
    price_2017 = next(row for row in price_availability if row["year_utc"] == 2017)
    if price_2017["rows"] != 8760 or price_2017["finite_price"] != 0 or price_2017["blank_price"] != 8760:
        raise ValueError(f"Unexpected DE_LU 2017 price availability: {price_2017}")
    attempts = [json.loads(line) for line in (EVIDENCE / "price_source_attempts.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    if not any(row.get("label") == "entsoe_api_no_token_test" and row.get("status") == 401 for row in attempts):
        raise ValueError("Missing documented ENTSO-E 401 access attempt")
    if not any(row.get("series_id") == "4169" and row.get("status") == 200 for row in attempts):
        raise ValueError("Missing documented SMARD 4169 success")
    return {
        "household_raw_sha256_verified": EXPECTED_HOUSEHOLD_SHA,
        "price_raw_sha256_verified": EXPECTED_PRICE_SHA,
        "residential6_2017": residential6,
        "price_2017": price_2017,
        "price_attempt_count": len(attempts),
        "price_attempt_log": str((EVIDENCE / "price_source_attempts.jsonl").relative_to(ROOT)),
    }


def matrix(rows: list[dict[str, str]], assessed: list[dict[str, str]]) -> None:
    fields = list(rows[0]) + ["all_gates_pass", "unmet_gates", "eligible_site_years"]
    with (OUT / "external_site_year_gate_matrix.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(assessed)


def report(rows: list[dict[str, str]], assessed: list[dict[str, str]], evidence: dict, tests: dict) -> str:
    table = gates.markdown_table(assessed)
    return f"""# REVIEW PACKAGE — STEP 3b: اعتبارسنجی واقعی external site-year

**نتیجهٔ علمی STEP 3b: ۰ site-year خارجی از هدف حداقل ۳ site-year همهٔ هفت گیت را گذراند.** بنابراین هیچ ۱۸-cell ablation، کنترل‌گر stateful، rolling-percentile یا two-parameter baseline، bootstrap سایت، inference خوشه‌ای pooled یا آزمون tie-break اجرا نشده است. این امتناع از مدل‌سازی یک نتیجهٔ عمدیِ گیت است، نه یک داده یا قیمت جایگزین.

## OPSD Household Data: اجرای واقعی روی فایل‌های خام

فایل رسمی `household_data_60min_singleindex.csv` از release `2020-04-15` با HTTP 200 دریافت شد: 15,654,559 بایت و SHA-256 برابر `{evidence['household_raw_sha256_verified']}`. فایل رسمی `time_series_60min_singleindex.csv` از release `2020-10-06` نیز با HTTP 200 دریافت و با checksum منتشرشده تطبیق داده شد: 130,339,665 بایت و SHA-256 برابر `{evidence['price_raw_sha256_verified']}`. هر دو فایل فقط زیر `data/external_sites/raw/` هستند و در ZIP یا Git وارد نشده‌اند. لاگ URL، status، bytes، hash و خطاهای کوشش قیمت در `{evidence['price_attempt_log']}` ثبت شده است.

در household file، `DE_KN_residential6` در سال UTC 2017 انتخاب شد. پس از حذف هر ردیفی که یکی از `grid_import`، `grid_export` یا `pv` آن گمشده، نامتناهی، منفی یا در ستون `interpolated` پرچم‌دار بود، **8,760/8,760** ساعت باقی ماند. هیچ UTC تکراری یا gap ساعتی در فایل کامل وجود نداشت و هر `cet_cest_timestamp` با تبدیل offset-aware دقیقاً همان instant ستون `utc_timestamp` بود. تغییرهای CET/CEST در فایل خام مشاهده شد، اما کل join و grid ساعتی با UTC انجام شد؛ بنابراین هیچ index ساده‌شدهٔ CET، DST را دوبار یا حذف نکرد.

OPSD این فیلدها را energy در kWh برای دورهٔ شروع‌شونده در timestamp معرفی می‌کند، نه kW لحظه‌ای. **grid import، load ناخالص نیست.** برای residential6 تنها معنای قابل‌دفاع این است: `gross load = grid_import + PV − grid_export`. ممیزی خام، هیچ gross-load منفی برای این site-year پیدا نکرد. در یک دورهٔ یک‌ساعته، kWh دوره و average kW از نظر عددی هم‌مقدارند، ولی این گزارش این هم‌ارزی را فقط برای قرارداد کنترل ساعتی بیان می‌کند و واحد خام را به‌اشتباه kW نمی‌نامد. [1] [2]

## گیت قیمت OPSD: آزمون شد و رد شد

متادیتای OPSD ستون `DE_LU_price_day_ahead` را «day-ahead spot price for DE-LU (bidding zone) in EUR» با source `ENTSO-E Transparency` تعریف می‌کند. قرارداد رسمی ENTSO-E برای A44، currency را EUR و `price_Measure_Unit` را MWh تعریف می‌کند؛ پس اگر سری موجود بود، تبدیل شفاف هزینه `EUR/MWh ÷ 1000 = EUR/kWh` بود، نه یک تبدیل ضمنی. [3] [4]

اما در فایل واقعیِ checksum-verified OPSD، برای سال 2017 دقیقاً `{evidence['price_2017']['finite_price']}` قیمت متناهی و `{evidence['price_2017']['blank_price']}` مقدار خالی از `{evidence['price_2017']['rows']}` ساعت وجود دارد. بنابراین even though household side is complete, قیمت ساعتی قابل‌استفاده‌ای برای همان site-year وجود ندارد. تاریخچهٔ رسمی SMARD نیز صراحتاً می‌گوید zone مشترک Germany–Austria–Luxembourg تا اکتبر 2018 برقرار بود؛ index عمومی تأییدشدهٔ SMARD 4169 از همان اکتبر 2018 شروع می‌شود و 2017 را نمی‌دهد. آزمون مستقیم ENTSO-E A44 بدون security token با HTTP 401 و پیام `Authentication failed.` پایان یافت. فایل OPSD time-series نیز attribution دارد ولی در `datapackage.json` آن `licenses` object ندارد؛ این گزارش raw price را بازنشر نمی‌کند. [5] [6]

پس گیت ۷ OPSD `fail` است: هیچ سری رسمی، آزاد و بازتولیدپذیرِ دارای مقادیر ساعتی برای همان site-year در این اجرا به‌دست نیامد. استفاده از قیمت SMARD 2018/2019، OMIE، retail tariff یا price ساختگی نقض پروتکل بود.

## ماتریس گیت‌های STEP 3b

`not_attempted` به‌معنای «دلیل صریح ثبت شده و گیت pass نیست» است؛ دیگر هیچ status با عنوان `unverified` در رجیستری نیست.

{table}

## تصمیم هر نامزد

- **PTProsumer Madeira:** raw access، CC BY، coverage گزارش‌شده و UTC/Watt مستند است، اما signal مصرف، net-load/grid draw است نه gross household load. افزون بر آن، Madeira سامانه‌ای ایزوله است و OMIE/MIBEL mainland قیمت هم‌بازار آن نیست؛ گیت paired-load و price هر دو fail هستند. [7] [8]
- **OPSD Household Data:** این تنها نامزدی بود که با فایل‌های واقعی دانلود و پاک‌سازی شد. residential6/2017 از نظر data-side شش گیت را گذراند، ولی 8,760 price blank گیت قیمت را fail کرد.
- **NREL RSF 2011:** دسترسی، CC BY و PV/load measured مستند است؛ Golden Colorado مسیر official organized day-ahead clearing-price هم‌بازار ندارد. coverage و time `not_attempted` هستند، چون CSV کامل بعد از این شکست ساختاری دانلود نشد.
- **Ausgrid:** mirror عمومی، CC BY و paired signals مستند است، ولی NEM pre-dispatch forecast است نه price clearing روز-بعد. سه گیت داده‌ای `not_attempted` با دلیل هستند، زیرا archive بعد از شکست ساختاری قیمت دانلود نشد.
- **UKPN:** Ofgem documents net import/export at 10 of 10 customer-premises sites, generation at 6 of 10, and defines customer consumption as their sum; this supports potential gross-load derivation but does not verify archive-level site/time pairing. The 2013–14 London period is geographically and temporally separate from Porto 2023, but method-compatible hourly inputs and an official same-year GB day-ahead series remain unverified. NESO describes its current price portal as five-year rolling. Pairing, coverage, units, time, and same-year price are therefore `not_attempted`; the candidate remains ineligible. [9] [10]
- **Pecan Street:** sample عمومی سه‌روزه paired UTC kW و ERCOT DAM دارد، ولی حداکثر 720 home-hour است و license آن `Unknown` است؛ coverage و reuse fail هستند.
- **Estonia 2023:** access، CC BY، paired kW و Nord Pool price path مستند است. archive 2.6 GB برای شمارش valid-hour و audit زمان دانلود نشد، پس آن دو گیت صریحاً `not_attempted` هستند.

## خروجی‌هایی که عمداً اجرا نشدند

| خروجی درخواست‌شده | وضعیت | دلیل دقیق |
| --- | --- | --- |
| 18-cell ablation برای هر site-year pass | اجرا نشد | eligible site-year = 0 |
| stateful / rolling-percentile / two-parameter baselines | اجرا نشد | بدون price gate pass، هزینه‌سازی غیرمجاز است |
| block bootstrap per site | اجرا نشد | هیچ trajectory واجد شرایطی وجود ندارد |
| pooled clustered inference | اجرا نشد | صفر cluster واجد شرایط؛ حتی با یک site هم inference خوشه‌ای قابل‌برآورد نبود |
| ≥5 tie-break variants در key cells | اجرا نشد | هیچ key cell مجاز برای solve وجود ندارد |

## STEP 4

STEP 4 شروع نشد و `results/step4/STEP4_BLOCKED.md` علت را ثبت می‌کند: در مخزن تعریف عملیاتی جداگانه‌ای برای STEP 4 وجود ندارد و gate prerequisite حداقل سه site-year واجد شرایط نیز برقرار نیست. ساختن STEP 4 یا ساختن نتیجهٔ کنترل/اقتصادی در این وضعیت، خارج از مجوز و ناقض پروتکل بود.

## QA

آخرین اجرای suite کامل در `{tests['path']}` ثبت شده است: `{tests.get('tests', 'not available')}` test، `{tests.get('failures', 'not available')}` failure، `{tests.get('errors', 'not available')}` error و `{tests.get('skipped', 'not available')}` skip. hash فایل JUnit: `{tests.get('sha256', 'not available')}`.

## بازتولید و مرز بسته‌بندی

```bash
.venv-step3b/bin/python src/step3b_prepare_opsd.py --prepare
.venv-step3b/bin/python src/step3b_finalize.py
.venv-step3b/bin/python -m pytest -q tests
```

فرمان نخست در وضعیت صحیح کنونی باید با خطای controlledِ «8,760 missing price timestamps» متوقف شود؛ این failure evidence است، نه دستور برای fill. فرمان دوم hash، coverage و logs را بازاعتبارسنجی می‌کند و گزارش/ماتریس را می‌نویسد. دادهٔ raw در `data/external_sites/raw/`، محیط مجازی و فایل‌های موقت توسط packager حذف می‌شوند.

**References**

[1]: https://data.open-power-system-data.org/household_data/2020-04-15/README.md "OPSD Household Data README"
[2]: https://data.open-power-system-data.org/household_data/2020-04-15/datapackage.json "OPSD Household Data package metadata"
[3]: https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json "OPSD Time Series package metadata"
[4]: https://www.entsoe.eu/fileadmin/user_upload/_library/resources/Transparency/MoP%20Ref08%20-%20EMFIP-4-transmission-market-document-V3R0-2014-01-24.pdf "ENTSO-E Transmission Process Implementation Guide"
[5]: https://www.smard.de/page/en/wiki-article/5884/5976/wholesale-prices "SMARD Wholesale Prices"
[6]: https://transparency.entsoe.eu/content/static_content/Static%20content/web%20api/Guide.html "ENTSO-E Transparency Platform API access page"
[7]: https://osf.io/9xs3a/overview "PTProsumer OSF project"
[8]: https://clean-energy-islands.ec.europa.eu/system/files/2023-12/CE4EUI_100%25%20RES_EEM-Madeira-final.pdf "Madeira isolated electricity system briefing"
[9]: https://www.ofgem.gov.uk/ofgem-publications/93938/pvtoolcdrfinal-pdf "Ofgem UKPN PV monitoring project final report, Table 4"
[10]: https://www.neso.energy/data-portal/day-ahead-power-exchange-prices-nordpool "NESO Day-Ahead Power Exchange prices (Nord Pool)"
"""


def finalize() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = checked_evidence()
    tests = junit_summary()
    rows = gates.read_registry(REGISTRY)
    if any(row[gate] == "unverified" for row in rows for gate in gates.REQUIRED_GATES):
        raise ValueError("STEP 3b registry may not retain an unverified gate")
    assessed = gates.assess(rows)
    eligible = sum(int(row["eligible_site_years"]) for row in assessed)
    if eligible != 0:
        raise ValueError("This finalizer is the zero-eligible-site STEP 3b branch; eligible analysis must be run separately")
    matrix(rows, assessed)
    review = report(rows, assessed, evidence, tests)
    (OUT / "REVIEW_PACKAGE_step3b.md").write_text(review, encoding="utf-8")
    (OUT / "STEP3B_GATE_REPORT.md").write_text(review, encoding="utf-8")
    step4 = ROOT / "results/step4"
    step4.mkdir(parents=True, exist_ok=True)
    (step4 / "STEP4_BLOCKED.md").write_text(
        "# STEP 4 — blocked\n\n"
        "STEP 3b has zero eligible external site-years (target: at least three), so no external forecast, controller, economic or pooled-inference result exists to carry forward. The repository also has no defined STEP 4 protocol or implementation. No STEP 4 work was invented.\n",
        encoding="utf-8",
    )
    manifest = {
        "step": "3b",
        "scope": "Actual external-data and price-gate work; no external optimization because eligible site-years=0",
        "registry": str(REGISTRY.relative_to(ROOT)),
        "registry_sha256": sha256(REGISTRY),
        "candidate_count": len(assessed),
        "eligible_external_site_years": eligible,
        "minimum_target_external_site_years": 3,
        "all_candidates_not_eligible": True,
        "no_unverified_statuses": True,
        "required_gates": list(gates.REQUIRED_GATES),
        "opsd_actual_data_audit": evidence,
        "test_evidence": tests,
        "requested_analysis_status": {
            "full_18_cell_ablation": "not_run: zero eligible site-years",
            "stateful_and_price_aware_baselines": "not_run: zero eligible site-years",
            "per_site_block_bootstrap": "not_run: zero eligible site-years",
            "pooled_clustered_inference": "not_estimable: zero eligible sites; minimum target is three",
            "tie_break_checks": "not_run: zero eligible site-years",
        },
        "step4": "blocked: gate prerequisite not met and no defined Step 4 protocol in repository",
        "raw_data_policy": "All downloaded third-party raw measurement and price files reside under data/external_sites/raw and are excluded from ZIP and Git.",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidate_count": len(assessed), "eligible_external_site_years": eligible, "review": str((OUT / 'REVIEW_PACKAGE_step3b.md').relative_to(ROOT))}, indent=2))
    return manifest


def main() -> int:
    finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
