#!/usr/bin/env python3
"""Validate and report STEP 3 external-site-year gates without running any model.

A candidate becomes eligible only when every required gate is explicitly ``pass``.
This program never downloads raw data, never imputes missing signals, and never runs
forecasting, optimization, or pooled inference.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_GATES = (
    "raw_access",
    "license_reuse",
    "paired_pv_load",
    "coverage_8000_valid_hourly",
    "units_semantics",
    "timestamp_aggregation",
    "same_market_official_day_ahead_price",
)
ALLOWED = {"pass", "fail", "not_attempted"}
REQUIRED_COLUMNS = (
    "candidate_id",
    "candidate_description",
    "region",
    "candidate_site_years",
    *REQUIRED_GATES,
    "source_url",
    "evidence_file",
    "decision_reason",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_registry(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or not set(REQUIRED_COLUMNS).issubset(rows[0]):
        missing = sorted(set(REQUIRED_COLUMNS) - set(rows[0] if rows else []))
        raise ValueError(f"registry missing required columns: {', '.join(missing)}")
    seen = set()
    for line, row in enumerate(rows, start=2):
        candidate = row["candidate_id"].strip()
        if not candidate or candidate in seen:
            raise ValueError(f"invalid or duplicate candidate_id at registry line {line}")
        seen.add(candidate)
        try:
            site_years = int(row["candidate_site_years"])
        except ValueError as exc:
            raise ValueError(f"candidate_site_years must be an integer at line {line}") from exc
        if site_years < 0:
            raise ValueError(f"candidate_site_years must be non-negative at line {line}")
        for gate in REQUIRED_GATES:
            if row[gate].strip() not in ALLOWED:
                raise ValueError(f"invalid {gate!r} status at line {line}: {row[gate]!r}")
        if (any(row[gate].strip() == "not_attempted" for gate in REQUIRED_GATES)
                and "not attempted" not in row["decision_reason"].lower()):
            raise ValueError(
                f"not_attempted gate at line {line} requires an explicit 'Not attempted:' reason in decision_reason"
            )
        if not row["source_url"].startswith("https://"):
            raise ValueError(f"source_url must use HTTPS at line {line}")
        if not row["evidence_file"].strip() or not row["decision_reason"].strip():
            raise ValueError(f"evidence_file and decision_reason are required at line {line}")
    return rows


def assess(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    assessed = []
    for row in rows:
        failing = [g for g in REQUIRED_GATES if row[g] != "pass"]
        item = dict(row)
        item["all_gates_pass"] = str(not failing).lower()
        item["unmet_gates"] = ";".join(failing)
        item["eligible_site_years"] = row["candidate_site_years"] if not failing else "0"
        assessed.append(item)
    return assessed


def markdown_table(rows: list[dict[str, str]]) -> str:
    columns = ["candidate_id", "region", "raw_access", "license_reuse", "paired_pv_load",
               "coverage_8000_valid_hourly", "units_semantics", "timestamp_aggregation",
               "same_market_official_day_ahead_price", "all_gates_pass", "eligible_site_years"]
    headers = ["candidate", "region", "raw", "license", "PV+load", "≥8000h", "units", "time", "same-market price", "all pass", "eligible"]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(row[c] for c in columns) + " |")
    return "\n".join(lines)


def run(registry: Path, output: Path) -> dict:
    rows = read_registry(registry)
    assessed = assess(rows)
    eligible = sum(int(row["eligible_site_years"]) for row in assessed)
    output.mkdir(parents=True, exist_ok=True)
    matrix = output / "external_site_year_gate_matrix.csv"
    fields = list(rows[0]) + ["all_gates_pass", "unmet_gates", "eligible_site_years"]
    with matrix.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(assessed)
    report = output / "STEP3_GATE_REPORT.md"
    report.write_text(f"""# گزارش STEP 3 — غربال site-year خارجی

**نتیجهٔ preflight: {eligible} site-year خارجی eligible از هدف حداقل ۳ است.** بنابراین گیت external-site هنوز باز است و هیچ پیش‌بینی، کنترل‌گر باتری، بازبهینه‌سازی، نتیجهٔ اقتصادی یا pooled inference در STEP 3 اجرا نشده است.

این اجرا فقط رجیستری نامزدها را طبق `research/STEP3_EXTERNAL_SITE_YEARS_PROTOCOL.md` اعتبارسنجی کرد. هر نامزد فقط وقتی eligible است که هر هفت گیت raw access، license/reuse، PV/load زوج‌شده، حداقل ۸٬۰۰۰ ساعت معتبر، واحدها، قرارداد زمان/aggregation و قیمت روز-بعد رسمیِ همان بازار صریحاً `pass` باشند. `fail` و `not_attempted` هر دو مانع‌اند؛ دادهٔ جانشین، شبیه‌سازی یا قیمت بازار دیگر استفاده نشده است.

{markdown_table(assessed)}

## تصمیم هر نامزد

""" + "\n".join(
        f"- **{r['candidate_id']}** — گیت‌های برآورده‌نشده: `{r['unmet_gates']}`. {r['decision_reason']} Evidence: `{r['evidence_file']}`."
        for r in assessed
    ) + "\n\n## مرز بسته‌بندی\n\nفقط رجیستری، evidence متنی، کد و خروجی‌های کوچک این preflight در ZIP می‌آیند. هر دادهٔ خام نامزد باید زیر `data/external_sites/raw/` بماند و توسط packager و Git حذف می‌شود. این گزارش، یک شکست شفاف گیت است؛ آن را اعتبارسنجی چندسایتی یا عبور STEP 3 تفسیر نکنید.\n", encoding="utf-8")
    manifest = {
        "scope": "STEP 3 external-site-year gate preflight only; no forecasting, controller, optimization, economic result, or pooled inference",
        "registry": str(registry.relative_to(ROOT)),
        "registry_sha256": sha256(registry),
        "candidate_count": len(assessed),
        "eligible_external_site_years": eligible,
        "minimum_target_external_site_years": 3,
        "all_candidates_not_eligible": eligible == 0,
        "required_gates": list(REQUIRED_GATES),
        "raw_data_policy": "data/external_sites/raw is excluded from ZIP and Git; no raw candidate data were acquired in this preflight",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data/external_sites/candidate_registry.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results/step3")
    args = parser.parse_args()
    manifest = run(args.registry, args.output)
    print(f"STEP3 preflight complete: candidates={manifest['candidate_count']}; eligible_site_years={manifest['eligible_external_site_years']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
