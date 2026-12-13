#!/usr/bin/env python3
"""Post-hoc 2023 mainland BTN simple-CUR tariff-reference sensitivity.

This script reprices the frozen v3 modeled grid-import paths without model
re-optimization. It does not reconstruct a customer bill or validate an installed
system. The input energy-unit interpretation remains unresolved.

Run from the repository root:
    python3 src/revision_retail_tariff_sensitivity_v1.py --preflight-only
    python3 src/revision_retail_tariff_sensitivity_v1.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASELINE_DIR = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3"
BASELINE_MANIFEST = BASELINE_DIR / "manifest.json"
BASELINE_HOURLY = BASELINE_DIR / "receding_horizon_hourly.csv"
BASELINE_SUMMARY = BASELINE_DIR / "receding_horizon_summary.csv"
OUT = ROOT / "results" / "revision" / "retail_tariff_sensitivity_v1"
SCHEMA_VERSION = "retail_tariff_sensitivity_v1"

# Pin the specific committed frozen baseline. The baseline manifest in turn
# carries the original model-input provenance and frozen-output hashes.
EXPECTED_BASELINE_MANIFEST_SHA256 = "15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3"
EXPECTED_BASELINE_OUTPUTS = {
    "receding_horizon_hourly.csv": {
        "sha256": "08c78e87f69704b7eecdda7df8a28705849728a54c7cc04289e8d2d5b269bca5",
        "bytes": 3_754_865,
    },
    "receding_horizon_summary.csv": {
        "sha256": "e7d77df8adee7b6569bf4982600e4b4ffaee66c04c05b3fe0ce5890416ef23a9",
        "bytes": 2_570,
    },
}
EXPECTED_HOURS = 8_568
EXPECTED_DAYS = 357
EXPECTED_START = "2023-01-08 00:00:00"
EXPECTED_END = "2023-12-30 23:00:00"
THROUGHPUT_PROXY_EUR_PER_KWH = 0.01
NUMERIC_TOLERANCE = 1e-5
PHYSICAL_TOLERANCE = 1e-7

POLICIES = (
    "no_battery",
    "target_hour_persistence_det",
    "origin_persistence_det",
    "seven_day_mean_det",
    "hour_season_empirical_q50_det",
    "boosted_q50_det",
    "adaptive_q50_det",
    "adaptive_scenario",
    "clairvoyant_det",
)

# ERSE final-customer transitional tariff (TVCF), mainland BTN simple option,
# standard tariff (not social), contracted power <=20.7 kVA. Energy prices are
# EUR/kWh; contracted-power terms are EUR/day. Period end dates are inclusive.
RATE_PERIODS = (
    {
        "period_id": "2023-01-01_to_2023-03-31",
        "valid_from": "2023-01-01",
        "valid_through": "2023-03-31",
        "small_power_rate_eur_per_kwh": 0.1578,
        "standard_rate_eur_per_kwh": 0.1624,
        "directive": "ERSE Directive 3/2023, Article 26(b)-(c)",
        "source_url": "https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf",
    },
    {
        "period_id": "2023-04-01_to_2023-06-30",
        "valid_from": "2023-04-01",
        "valid_through": "2023-06-30",
        "small_power_rate_eur_per_kwh": 0.1521,
        "standard_rate_eur_per_kwh": 0.1567,
        "directive": "ERSE Directive 9/2023, Article 3(b)-(c)",
        "source_url": "https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf",
    },
    {
        "period_id": "2023-07-01_to_2023-12-31",
        "valid_from": "2023-07-01",
        "valid_through": "2023-12-31",
        "small_power_rate_eur_per_kwh": 0.1521,
        "standard_rate_eur_per_kwh": 0.1567,
        "directive": "ERSE Directive 14/2023, Article 18(b)-(c)",
        "source_url": "https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf",
    },
)

# The daily contracted-power terms are published in Directive 3/2023 Article
# 26(b)-(c) and are repeated in the subsequent final-customer schedules.
POWER_TIERS = (
    {"contracted_power_kva": 1.15, "daily_term_eur": 0.0803, "energy_band": "up_to_2p3_kva"},
    {"contracted_power_kva": 2.30, "daily_term_eur": 0.1335, "energy_band": "up_to_2p3_kva"},
    {"contracted_power_kva": 3.45, "daily_term_eur": 0.1688, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 4.60, "daily_term_eur": 0.2197, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 5.75, "daily_term_eur": 0.2703, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 6.90, "daily_term_eur": 0.3210, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 10.35, "daily_term_eur": 0.4729, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 13.80, "daily_term_eur": 0.6249, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 17.25, "daily_term_eur": 0.7768, "energy_band": "above_2p3_to_20p7_kva"},
    {"contracted_power_kva": 20.70, "daily_term_eur": 0.9288, "energy_band": "above_2p3_to_20p7_kva"},
)

SOURCE_URLS = {
    "directive_3_2023": "https://www.erse.pt/media/iahipekm/diretiva-3_2023.pdf",
    "directive_9_2023": "https://www.erse.pt/media/k20dojzt/diretiva-9_2023-atualiza-tarifa-energia.pdf",
    "directive_14_2023": "https://www.erse.pt/media/2qmmhe3m/diretiva-14_2023.pdf",
    "consumer_guide_2023": "https://www.erse.pt/media/vm1nb3cd/tarifas-e-pre%C3%A7os-2023_final.pdf",
    "self_consumption_faq_2023": "https://www.erse.pt/media/xdsfztcz/faq-do-regime-de-autoconsumo_v20230531.pdf",
    "decree_law_15_2022_article_288": "https://diariodarepublica.pt/dr/legislacao-consolidada/decreto-lei/2022-177634029#artigo-288",
    "regulation_815_2023": "https://diariodarepublica.pt/dr/detalhe/regulamento/815-2023-216251911",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_output_path_unused(path: Path) -> None:
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"refusing to overwrite existing versioned output path: {path}")


def tariff_rate_schedule() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for period in RATE_PERIODS:
        for tier in POWER_TIERS:
            small_power = tier["energy_band"] == "up_to_2p3_kva"
            rows.append({
                "period_id": period["period_id"],
                "valid_from": period["valid_from"],
                "valid_through_inclusive": period["valid_through"],
                "contracted_power_kva": float(tier["contracted_power_kva"]),
                "energy_band": tier["energy_band"],
                "simple_energy_rate_eur_per_kwh": float(
                    period["small_power_rate_eur_per_kwh"] if small_power
                    else period["standard_rate_eur_per_kwh"]
                ),
                "contracted_power_term_eur_per_day": float(tier["daily_term_eur"]),
                "energy_rate_source": period["directive"],
                "energy_rate_source_url": period["source_url"],
                "contracted_power_source": "ERSE Directive 3/2023, Article 26(b)-(c); terms repeated in later schedules",
                "contracted_power_source_url": SOURCE_URLS["directive_3_2023"],
            })
    return pd.DataFrame(rows)


def validate_hourly_panel(
    hourly: pd.DataFrame,
    *,
    expected_frozen_panel: bool = False,
    policies: tuple[str, ...] | list[str] | None = None,
) -> pd.Series:
    if hourly.empty or "timestamp" not in hourly or "t" not in hourly:
        raise ValueError("hourly data must contain timestamp and t columns")
    timestamps = pd.to_datetime(hourly["timestamp"], errors="raise")
    if timestamps.isna().any() or timestamps.duplicated().any() or not timestamps.is_monotonic_increasing:
        raise ValueError("hourly timestamps must be unique, increasing and non-null")
    if not (timestamps.diff().dropna() == pd.Timedelta(hours=1)).all():
        raise ValueError("hourly timestamps must be continuous at one-hour intervals")
    day_counts = timestamps.dt.normalize().value_counts().sort_index()
    if not (day_counts == 24).all():
        raise ValueError("each included panel day must contain exactly 24 hourly rows")
    if timestamps.iloc[0].hour != 0 or timestamps.iloc[-1].hour != 23:
        raise ValueError("panel must start at 00:00 and end at 23:00 on complete days")

    if expected_frozen_panel:
        if len(hourly) != EXPECTED_HOURS or len(day_counts) != EXPECTED_DAYS:
            raise ValueError("hourly rows/days differ from the pinned frozen v3 panel")
        if str(timestamps.iloc[0]) != EXPECTED_START or str(timestamps.iloc[-1]) != EXPECTED_END:
            raise ValueError("timestamps differ from the pinned frozen v3 panel")
        expected_t = np.arange(168, 168 + EXPECTED_HOURS, dtype=int)
        if not np.array_equal(pd.to_numeric(hourly["t"], errors="raise").to_numpy(dtype=int), expected_t):
            raise ValueError("t indices differ from the pinned frozen v3 panel")

    for policy in policies or ():
        for suffix in ("g", "c", "d"):
            column = f"{policy}_{suffix}"
            if column not in hourly:
                raise ValueError(f"missing frozen v3 policy column: {column}")
            values = pd.to_numeric(hourly[column], errors="raise").to_numpy(dtype=float)
            # Match v3's declared physical validation tolerance. Keep values
            # unchanged so the published charge + discharge throughput still
            # reconciles exactly; materially negative values remain invalid.
            if not np.isfinite(values).all() or (values < -PHYSICAL_TOLERANCE).any():
                raise ValueError(f"{column} must contain finite nonnegative values")
    return timestamps


def verify_baseline() -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame, dict[str, str]]:
    if sha256(BASELINE_MANIFEST) != EXPECTED_BASELINE_MANIFEST_SHA256:
        raise RuntimeError("frozen v3 manifest is missing or differs from the pinned baseline")
    manifest = json.loads(BASELINE_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("version") != "receding_horizon_full_horizon_v3":
        raise RuntimeError("unexpected frozen v3 manifest version")
    if manifest.get("policies") != list(POLICIES):
        raise RuntimeError("frozen v3 policy list differs from the expected nine policies")
    if manifest.get("panel", {}).get("hours") != EXPECTED_HOURS or manifest.get("panel", {}).get("complete_days") != EXPECTED_DAYS:
        raise RuntimeError("frozen v3 panel dimensions differ from the pinned sensitivity scope")

    for name, expected in EXPECTED_BASELINE_OUTPUTS.items():
        path = BASELINE_DIR / name
        recorded = manifest.get("outputs", {}).get(name, {})
        if not path.is_file() or sha256(path) != expected["sha256"] or path.stat().st_size != expected["bytes"]:
            raise RuntimeError(f"frozen v3 output hash/size mismatch: {name}")
        if recorded.get("sha256") != expected["sha256"] or int(recorded.get("bytes", -1)) != expected["bytes"]:
            raise RuntimeError(f"frozen v3 manifest output entry mismatch: {name}")

    hourly = pd.read_csv(BASELINE_HOURLY, float_precision="round_trip")
    summary = pd.read_csv(BASELINE_SUMMARY, float_precision="round_trip")
    if list(summary["policy"].astype(str)) != list(POLICIES):
        raise RuntimeError("frozen v3 summary policy order or membership changed")
    timestamps = validate_hourly_panel(hourly, expected_frozen_panel=True, policies=POLICIES)
    if str(timestamps.iloc[0]) != manifest["panel"]["start_timestamp"] or str(timestamps.iloc[-1]) != manifest["panel"]["end_timestamp"]:
        raise RuntimeError("frozen v3 manifest and hourly timestamp endpoints disagree")

    summary_by_policy = summary.set_index("policy")
    for policy in POLICIES:
        imports = pd.to_numeric(hourly[f"{policy}_g"], errors="raise").to_numpy(dtype=float)
        charge = pd.to_numeric(hourly[f"{policy}_c"], errors="raise").to_numpy(dtype=float)
        discharge = pd.to_numeric(hourly[f"{policy}_d"], errors="raise").to_numpy(dtype=float)
        throughput = float(np.sum(charge + discharge))
        import_total = float(imports.sum())
        if abs(import_total - float(summary_by_policy.loc[policy, "grid_import_kwh"])) > NUMERIC_TOLERANCE:
            raise RuntimeError(f"frozen v3 hourly/summary imports disagree for {policy}")
        if abs(throughput - float(summary_by_policy.loc[policy, "throughput_kwh"])) > NUMERIC_TOLERANCE:
            raise RuntimeError(f"frozen v3 hourly/summary throughput disagrees for {policy}")
        expected_proxy = THROUGHPUT_PROXY_EUR_PER_KWH * throughput
        if abs(expected_proxy - float(summary_by_policy.loc[policy, "throughput_proxy_eur"])) > NUMERIC_TOLERANCE:
            raise RuntimeError(f"frozen v3 throughput proxy does not reproduce for {policy}")
        energy_cost = float(np.sum(pd.to_numeric(hourly["price"], errors="raise").to_numpy(float) * imports))
        if abs(energy_cost - float(summary_by_policy.loc[policy, "energy_cost_eur"])) > NUMERIC_TOLERANCE:
            raise RuntimeError(f"frozen v3 wholesale-proxy cost does not reproduce for {policy}")
    return manifest, hourly, summary, {
        "baseline_manifest": sha256(BASELINE_MANIFEST),
        "baseline_hourly": sha256(BASELINE_HOURLY),
        "baseline_summary": sha256(BASELINE_SUMMARY),
    }


def calculate_sensitivity(
    hourly: pd.DataFrame,
    v3_summary: pd.DataFrame,
    *,
    rates: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    rates = tariff_rate_schedule() if rates is None else rates.copy()
    policies = list(v3_summary["policy"].astype(str))
    if len(policies) != len(set(policies)):
        raise ValueError("v3 summary must contain each policy only once")
    timestamps = validate_hourly_panel(hourly, policies=policies)
    dates = timestamps.dt.normalize()
    period_masks: dict[str, np.ndarray] = {}
    period_days: dict[str, int] = {}
    period_hours: dict[str, int] = {}
    coverage = np.zeros(len(hourly), dtype=int)
    for period in RATE_PERIODS:
        mask = ((dates >= pd.Timestamp(period["valid_from"])) &
                (dates <= pd.Timestamp(period["valid_through"]))).to_numpy()
        coverage += mask.astype(int)
        period_masks[period["period_id"]] = mask
        period_days[period["period_id"]] = int(dates[mask].nunique())
        period_hours[period["period_id"]] = int(mask.sum())
    if not np.all(coverage == 1):
        raise ValueError("tariff periods must cover every hourly row exactly once")
    if sum(period_days.values()) != dates.nunique() or sum(period_hours.values()) != len(hourly):
        raise AssertionError("period day/hour counts do not reconcile to the frozen panel")

    summary_by_policy = v3_summary.set_index("policy")
    summary_rows: list[dict[str, Any]] = []
    period_rows: list[dict[str, Any]] = []
    for tier in POWER_TIERS:
        tier_kva = float(tier["contracted_power_kva"])
        tier_rate_rows = rates[rates["contracted_power_kva"] == tier_kva]
        if len(tier_rate_rows) != len(RATE_PERIODS):
            raise ValueError(f"tariff schedule is incomplete for contracted power {tier_kva:g} kVA")
        for policy in policies:
            imports = pd.to_numeric(hourly[f"{policy}_g"], errors="raise").to_numpy(dtype=float)
            charge = pd.to_numeric(hourly[f"{policy}_c"], errors="raise").to_numpy(dtype=float)
            discharge = pd.to_numeric(hourly[f"{policy}_d"], errors="raise").to_numpy(dtype=float)
            throughput_kwh = float(np.sum(charge + discharge))
            throughput_proxy = THROUGHPUT_PROXY_EUR_PER_KWH * throughput_kwh
            saved = summary_by_policy.loc[policy]
            if abs(throughput_kwh - float(saved["throughput_kwh"])) > NUMERIC_TOLERANCE:
                raise ValueError(f"hourly and summary throughput differ for {policy}")
            if abs(throughput_proxy - float(saved["throughput_proxy_eur"])) > NUMERIC_TOLERANCE:
                raise ValueError(f"hourly and summary throughput proxy differ for {policy}")

            policy_period_rows: list[dict[str, Any]] = []
            for period in RATE_PERIODS:
                period_id = period["period_id"]
                mask = period_masks[period_id]
                days = period_days[period_id]
                if days == 0:
                    continue
                rate_row = tier_rate_rows.loc[tier_rate_rows["period_id"] == period_id].iloc[0]
                import_kwh_assumed = float(imports[mask].sum())
                energy_rate = float(rate_row["simple_energy_rate_eur_per_kwh"])
                energy_charge = import_kwh_assumed * energy_rate
                daily_term = float(rate_row["contracted_power_term_eur_per_day"])
                power_charge = days * daily_term
                row = {
                    "policy": policy,
                    "contracted_power_kva": tier_kva,
                    "energy_band": str(tier["energy_band"]),
                    "period_id": period_id,
                    "valid_from": period["valid_from"],
                    "valid_through_inclusive": period["valid_through"],
                    "panel_days": days,
                    "panel_hours": period_hours[period_id],
                    "simple_energy_rate_eur_per_kwh": energy_rate,
                    "modeled_grid_import_kwh_assumed": import_kwh_assumed,
                    "pre_tax_energy_charge_eur_assuming_kwh": energy_charge,
                    "contracted_power_term_eur_per_day": daily_term,
                    "contracted_power_charge_eur_panel": power_charge,
                    "pre_tax_reference_cost_eur_assuming_kwh": energy_charge + power_charge,
                }
                period_rows.append(row)
                policy_period_rows.append(row)

            energy_total = float(sum(row["pre_tax_energy_charge_eur_assuming_kwh"] for row in policy_period_rows))
            power_total = float(sum(row["contracted_power_charge_eur_panel"] for row in policy_period_rows))
            import_total = float(sum(row["modeled_grid_import_kwh_assumed"] for row in policy_period_rows))
            summary_rows.append({
                "policy": policy,
                "contracted_power_kva": tier_kva,
                "energy_band": str(tier["energy_band"]),
                "panel_days": int(sum(row["panel_days"] for row in policy_period_rows)),
                "modeled_grid_import_kwh_assumed": import_total,
                "pre_tax_energy_charge_eur_assuming_kwh": energy_total,
                "contracted_power_term_eur_per_day": float(tier["daily_term_eur"]),
                "contracted_power_charge_eur_panel": power_total,
                "pre_tax_reference_cost_eur_assuming_kwh": energy_total + power_total,
                "throughput_kwh_assumed": throughput_kwh,
                "throughput_proxy_eur_separate": throughput_proxy,
            })

    summary_frame = pd.DataFrame(summary_rows)
    period_frame = pd.DataFrame(period_rows)
    expected_summary_rows = len(POWER_TIERS) * len(policies)
    expected_period_rows = sum(days > 0 for days in period_days.values()) * expected_summary_rows
    if len(summary_frame) != expected_summary_rows or len(period_frame) != expected_period_rows:
        raise AssertionError("unexpected sensitivity summary/period row counts")
    if not np.isfinite(summary_frame.select_dtypes(include=[np.number]).to_numpy(float)).all():
        raise AssertionError("sensitivity summary contains non-finite values")

    panel_periods = [
        {
            "period_id": period["period_id"],
            "valid_from": period["valid_from"],
            "valid_through_inclusive": period["valid_through"],
            "panel_days": period_days[period["period_id"]],
            "panel_hours": period_hours[period["period_id"]],
        }
        for period in RATE_PERIODS
    ]
    return summary_frame, period_frame, {
        "panel_hours": len(hourly),
        "panel_days": int(dates.nunique()),
        "start_timestamp": str(timestamps.iloc[0]),
        "end_timestamp": str(timestamps.iloc[-1]),
        "panel_periods": panel_periods,
    }


def _design_markdown(
    summary: pd.DataFrame,
    period_totals: pd.DataFrame,
    rate_table: pd.DataFrame,
    panel: dict[str, Any],
) -> str:
    lines = [
        "# ERSE 2023 mainland BTN simple-tariff reference sensitivity v1",
        "",
        "## Result in one sentence",
        "",
        "This post-hoc calculation reprices the nine frozen v3 modeled grid-import paths under ten published mainland BTN contracted-power tiers; it is a pre-tax tariff-reference sensitivity, not an actual customer bill, bill forecast, bill-saving result, or installed-system validation.",
        "",
        "## Scope and calculation",
        "",
        f"- Frozen v3 panel: {panel['panel_hours']:,} hourly rows and {panel['panel_days']} complete panel-days, {panel['start_timestamp']} through {panel['end_timestamp']}; it omits 1–7 January and 31 December, so no full-year total is estimated.",
        "- Period-specific simple energy rate × each policy's frozen hourly v3 grid-import value, plus the published daily contracted-power term × the number of covered panel-days. The CSV values are treated as kWh for arithmetic; the PV/load interval and physical-unit interpretation remains unresolved.",
        "- The nine policies are repriced after the fact. Forecasts, dispatch, battery state, and model outputs are not re-optimized or changed. No export credit is applied; the inherited v3 paths prevent battery export and curtail PV surplus.",
        "- ERSE's transitional final-customer tariff rate is used as published; no separate network-access term is added. VAT, IEC, CAV, DGEG fees, social discounts, supplier-specific market-offer terms and other customer-specific adjustments are excluded. The throughput proxy is shown separately and is not included in the tariff-reference total.",
        "- The tariff is a selected counterfactual for mainland BTN simple pricing (standard, non-social CUR transitional schedule), not evidence that the study building had this customer class, CUR supplier, contracted power or contract. No result establishes bill savings. Existing no-battery comparisons also retain the v3 terminal-inventory limitation.",
        "",
        "## Official schedule applied",
        "",
        "| Effective period | BTN ≤2.3 kVA simple rate (€/kWh) | BTN >2.3–20.7 kVA simple rate (€/kWh) | Source |",
        "|---|---:|---:|---|",
    ]
    for period in RATE_PERIODS:
        lines.append(
            f"| {period['valid_from']}–{period['valid_through']} | {period['small_power_rate_eur_per_kwh']:.4f} | {period['standard_rate_eur_per_kwh']:.4f} | [{period['directive']}]({period['source_url']}) |"
        )
    lines += [
        "",
        "The contracted-power tiers and their EUR/day terms are in `tariff_rates.csv`; all tier/period energy rates are recorded there as well.",
        "",
        "## Panel period coverage",
        "",
        "| Tariff effective period | Included panel days | Included hours |",
        "|---|---:|---:|",
    ]
    for period in panel["panel_periods"]:
        lines.append(f"| {period['valid_from']}–{period['valid_through_inclusive']} | {period['panel_days']} | {period['panel_hours']} |")
    lines += [
        "",
        "## Pre-tax reference-cost envelope across the ten power tiers",
        "",
        "The lower and upper totals below are the minimum and maximum across the published 1.15–20.7 kVA tiers; they are a sweep envelope, not a recommended customer tier. Full policy × tier values are in `summary.csv`; per-period imports and charges are in `period_totals.csv`.",
        "",
        "| Frozen v3 policy | Modeled imports (kWh assumed) | Reference total min (€) | Tier at min (kVA) | Reference total max (€) | Tier at max (kVA) | Throughput proxy (€; separate) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in POLICIES:
        subset = summary[summary["policy"] == policy].sort_values("contracted_power_kva")
        first = subset.iloc[0]
        low = subset.loc[subset["pre_tax_reference_cost_eur_assuming_kwh"].idxmin()]
        high = subset.loc[subset["pre_tax_reference_cost_eur_assuming_kwh"].idxmax()]
        lines.append(
            f"| {policy} | {first['modeled_grid_import_kwh_assumed']:.2f} | {low['pre_tax_reference_cost_eur_assuming_kwh']:.2f} | {low['contracted_power_kva']:.2f} | {high['pre_tax_reference_cost_eur_assuming_kwh']:.2f} | {high['contracted_power_kva']:.2f} | {first['throughput_proxy_eur_separate']:.2f} |"
        )
    lines += [
        "",
        "## Sources and interpretation",
        "",
        f"- [ERSE Directive 3/2023]({SOURCE_URLS['directive_3_2023']}) establishes the initial 2023 final-customer schedule effective 1 January, including contracted-power terms.",
        f"- [ERSE Directive 9/2023]({SOURCE_URLS['directive_9_2023']}) updates the transitional final-customer energy prices effective 1 April.",
        f"- [ERSE Directive 14/2023]({SOURCE_URLS['directive_14_2023']}) sets the exceptional schedule effective 1 July; the standard BTN simple rates in the final-customer table are unchanged from the April values.",
        f"- ERSE's [2023 consumer guide]({SOURCE_URLS['consumer_guide_2023']}) distinguishes tariff components and taxes; its household example does not identify this study site's contract.",
        f"- ERSE's [self-consumption FAQ]({SOURCE_URLS['self_consumption_faq_2023']}), [Decree-Law 15/2022 Article 288]({SOURCE_URLS['decree_law_15_2022_article_288']}) and [Regulation 815/2023]({SOURCE_URLS['regulation_815_2023']}) govern conditional surplus-sale routes. This sensitivity assigns no export remuneration and makes no claim about the site's actual export route.",
        "",
        "### Limits that remain open",
        "",
        "The actual-bill gate remains open: no 2023 customer contract/invoice, applicable tariff selection, contracted power, tax status, meter import/export, or surplus-sale settlement is in the repository. PV/load units and interval semantics remain unresolved. This analysis does not validate the physical battery, controller, or tariff applicability and does not support a retail-bill or bill-savings claim.",
        "",
    ]
    return "\n".join(lines)


def _file_metadata(path: Path, rows: int | None = None) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "sha256": sha256(path),
        "bytes": int(path.stat().st_size),
    }
    if rows is not None:
        metadata["rows"] = int(rows)
    return metadata


def write_outputs(
    summary: pd.DataFrame,
    period_totals: pd.DataFrame,
    rate_table: pd.DataFrame,
    panel: dict[str, Any],
    baseline_manifest: dict[str, Any],
    baseline_hashes: dict[str, str],
    *,
    output_dir: Path = OUT,
) -> dict[str, Any]:
    output_dir = Path(output_dir).resolve()
    assert_output_path_unused(output_dir)
    if output_dir.parent != OUT.parent.resolve():
        raise ValueError("published sensitivity outputs must remain in results/revision")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".retail_tariff_sensitivity_v1_stage_", dir=output_dir.parent))
    names = ("summary.csv", "period_totals.csv", "tariff_rates.csv", "design.md", "manifest.json")
    try:
        summary_path = stage / names[0]
        period_path = stage / names[1]
        rates_path = stage / names[2]
        design_path = stage / names[3]
        manifest_path = stage / names[4]
        summary.to_csv(summary_path, index=False, float_format="%.17g")
        period_totals.to_csv(period_path, index=False, float_format="%.17g")
        rate_table.to_csv(rates_path, index=False, float_format="%.17g")
        design_path.write_text(_design_markdown(summary, period_totals, rate_table, panel), encoding="utf-8")

        summary_readback = pd.read_csv(summary_path, float_precision="round_trip")
        period_readback = pd.read_csv(period_path, float_precision="round_trip")
        rates_readback = pd.read_csv(rates_path, float_precision="round_trip")
        if len(summary_readback) != len(summary) or len(period_readback) != len(period_totals) or len(rates_readback) != len(rate_table):
            raise AssertionError("output CSV readback row count mismatch")
        for column in summary.select_dtypes(include=[np.number]).columns:
            np.testing.assert_allclose(summary_readback[column], summary[column], rtol=0.0, atol=1e-10)
        if summary_readback["policy"].tolist() != summary["policy"].tolist():
            raise AssertionError("output summary policy order changed on readback")

        output_metadata = {
            names[0]: _file_metadata(summary_path, len(summary_readback)),
            names[1]: _file_metadata(period_path, len(period_readback)),
            names[2]: _file_metadata(rates_path, len(rates_readback)),
            names[3]: _file_metadata(design_path),
        }
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "scope": "Post-hoc repricing of frozen v3 modeled grid-import paths; no dispatch or forecast re-optimization.",
            "counterfactual_only": True,
            "not_an_actual_bill_or_bill_savings_claim": True,
            "baseline": {
                "version": baseline_manifest["version"],
                "manifest_path": BASELINE_MANIFEST.relative_to(ROOT).as_posix(),
                "manifest_sha256": baseline_hashes["baseline_manifest"],
                "hourly_path": BASELINE_HOURLY.relative_to(ROOT).as_posix(),
                "hourly_sha256": baseline_hashes["baseline_hourly"],
                "summary_path": BASELINE_SUMMARY.relative_to(ROOT).as_posix(),
                "summary_sha256": baseline_hashes["baseline_summary"],
                "input_sha256_recorded_in_baseline_manifest": baseline_manifest["input_sha256"],
                "policies": list(POLICIES),
            },
            "panel": panel,
            "tariff_scenario": {
                "market": "Portugal mainland",
                "customer_class": "counterfactual standard BTN, contracted power 1.15–20.7 kVA",
                "supplier_route": "published CUR transitional final-customer tariff reference; not an observed contract",
                "tariff_option": "simple",
                "social_tariff": False,
                "energy_rate_semantics": "published transitional final-customer rate, EUR/kWh, pre-tax; network component is not added a second time",
                "contracted_power_term_semantics": "published EUR/day term applied only to covered frozen-panel days",
                "rates": RATE_PERIODS,
                "contracted_power_tiers": POWER_TIERS,
                "source_urls": SOURCE_URLS,
            },
            "calculation": {
                "formula": "sum(frozen hourly modeled import value × applicable simple energy rate) + contracted-power EUR/day × covered panel days",
                "input_import_unit_assumption": "frozen v3 modeled import values treated as kWh for arithmetic; physical PV/load units and interval meaning are not independently confirmed",
                "model_reoptimized": False,
                "export_credit_eur": 0.0,
                "taxes_and_fees_included": False,
                "excluded_tax_and_fee_items": ["VAT", "IEC", "CAV", "DGEG fee", "social discounts", "supplier-specific offers/add-ons", "customer-specific charges"],
                "throughput_proxy_eur_per_kwh": THROUGHPUT_PROXY_EUR_PER_KWH,
                "throughput_proxy_reported_separately_not_in_tariff_total": True,
                "full_365_day_annualization": False,
            },
            "validation": {
                "frozen_v3_manifest_and_output_hashes_passed": True,
                "frozen_v3_panel_rows": EXPECTED_HOURS,
                "complete_panel_days": EXPECTED_DAYS,
                "all_panel_days_have_24_hourly_rows": True,
                "tariff_periods_cover_each_panel_row_exactly_once": True,
                "hourly_and_v3_summary_imports_reconcile": True,
                "hourly_and_v3_summary_throughput_reconcile": True,
                "v3_throughput_proxy_recomputed": True,
                "output_csv_readback_passed": True,
            },
            "outputs": output_metadata,
            "limits": [
                "not the study building's verified tariff, contract, invoice, or actual bill",
                "no evidence of site eligibility for CUR or BTN tariff",
                "no bill savings or export-settlement inference",
                "only the frozen 8,568-hour / 357-day v3 panel; omitted dates are not imputed",
                "conditional on unresolved PV/load physical units and interval semantics",
                "frozen policy paths are not re-optimized under the tariff",
                "no battery installation or operational validity claim",
                "no-battery terminal inventory remains non-neutral to battery policies",
            ],
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

        # Stage all outputs and claim the unique versioned directory exclusively.
        output_dir.mkdir()
        for name in names:
            os.replace(stage / name, output_dir / name)
        for name, metadata in output_metadata.items():
            final_path = output_dir / name
            if sha256(final_path) != metadata["sha256"] or final_path.stat().st_size != metadata["bytes"]:
                raise AssertionError(f"published output hash/size mismatch: {name}")
        manifest["manifest_sha256"] = sha256(output_dir / "manifest.json")
        return manifest
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def run(*, output_dir: Path = OUT, write: bool = True) -> dict[str, Any]:
    assert_output_path_unused(output_dir) if write else None
    manifest, hourly, summary, baseline_hashes = verify_baseline()
    rate_table = tariff_rate_schedule()
    sensitivity_summary, period_totals, panel = calculate_sensitivity(hourly, summary, rates=rate_table)
    if panel["panel_hours"] != EXPECTED_HOURS or panel["panel_days"] != EXPECTED_DAYS:
        raise AssertionError("sensitivity panel differs from the frozen v3 dimensions")
    expected_period_days = [83, 91, 183]
    actual_period_days = [item["panel_days"] for item in panel["panel_periods"]]
    if actual_period_days != expected_period_days:
        raise AssertionError(f"unexpected covered panel days by tariff period: {actual_period_days}")
    if not write:
        return {
            "summary": sensitivity_summary,
            "period_totals": period_totals,
            "rate_table": rate_table,
            "panel": panel,
            "baseline_manifest": manifest,
            "baseline_hashes": baseline_hashes,
        }
    result_manifest = write_outputs(
        sensitivity_summary,
        period_totals,
        rate_table,
        panel,
        manifest,
        baseline_hashes,
        output_dir=output_dir,
    )
    return {
        "summary": sensitivity_summary,
        "period_totals": period_totals,
        "rate_table": rate_table,
        "panel": panel,
        "manifest": result_manifest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true", help="validate frozen inputs and report the plan without writing outputs")
    args = parser.parse_args(argv)
    result = run(write=not args.preflight_only)
    if args.preflight_only:
        print(json.dumps({
            "output_namespace": OUT.relative_to(ROOT).as_posix(),
            "panel": result["panel"],
            "power_tiers": len(POWER_TIERS),
            "policies": len(POLICIES),
            "summary_rows": len(result["summary"]),
            "period_rows": len(result["period_totals"]),
            "output_written": False,
        }, indent=2, sort_keys=True))
        return 0
    print(json.dumps({
        "output_dir": OUT.relative_to(ROOT).as_posix(),
        "panel": result["panel"],
        "summary_rows": len(result["summary"]),
        "period_rows": len(result["period_totals"]),
        "manifest_sha256": result["manifest"].get("manifest_sha256"),
        "outputs": result["manifest"]["outputs"],
        "actual_bill_gate": "open",
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
