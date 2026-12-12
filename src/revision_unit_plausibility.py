#!/usr/bin/env python3
"""Unit-contract plausibility quantities for the Porto PV/load series.

Recomputes, from data/cleaned_2023_hourly.csv only, the physical-scale
quantities used in revision/unit_contract_evidence.md and manuscript
Sec. 2.2. The cleaned file already stores pv_kw/load_kw = raw/1000, so
raw values are recovered by multiplying by 1000. Nothing here confirms
the source unit; it bounds what each candidate interpretation implies.

Run from the repository root:
    python3 src/revision_unit_plausibility.py
Writes results/revision/unit_plausibility.csv.
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "cleaned_2023_hourly.csv"
OUT = ROOT / "results" / "revision" / "unit_plausibility.csv"

PV_PEAK_KW = 7.5        # GECAD building PV peak (manuscript ref. [26])
BATTERY_KWH = 2.4       # one BESS unit (Data in Brief, Sec. 3.2)
OFFICES = 9             # building N offices N101-N109 (SCADA descriptions)


def main() -> None:
    rows = list(csv.DictReader(SRC.open()))
    pv = [float(r["pv_kw"]) for r in rows]      # raw/1000 working scale
    load = [float(r["load_kw"]) for r in rows]
    n = len(rows)
    assert n == 8760, n

    def stats(x):
        return sum(x), sum(x) / n, max(x), max(x) / (sum(x) / n)

    pv_sum, pv_mean, pv_max, pv_pmr = stats(pv)
    ld_sum, ld_mean, ld_max, ld_pmr = stats(load)

    # PV label-hour centroid by season (clock-semantics diagnostic only)
    def centroid(months):
        num = den = 0.0
        peak = defaultdict(float)
        for r in rows:
            if int(r["date"][5:7]) in months:
                v = float(r["pv_kw"])
                h = int(r["date"][11:13])
                num += h * v
                den += v
                peak[h] += v
        return num / den, max(peak, key=peak.get)

    win_c, win_peak = centroid({12, 1, 2})
    sum_c, sum_peak = centroid({6, 7, 8})

    out = [
        ("n_hours", n, "rows"),
        ("pv_raw_max", pv_max * 1000, "raw units"),
        ("load_raw_max", ld_max * 1000, "raw units"),
        ("pv_annual_energy_raw_div_1000", pv_sum, "kWh if raw=W avg or Wh/interval"),
        ("load_annual_energy_raw_div_1000", ld_sum, "kWh if raw=W avg or Wh/interval"),
        ("pv_mean_raw_div_1000", pv_mean, "kW (avg-power reading)"),
        ("load_mean_raw_div_1000", ld_mean, "kW (avg-power reading)"),
        ("pv_peak_mean_ratio", pv_pmr, "dimensionless, scale-invariant"),
        ("load_peak_mean_ratio", ld_pmr, "dimensionless, scale-invariant"),
        ("pv_max_over_7p5kw_peak", pv_max / PV_PEAK_KW, "raw/1000 reading"),
        ("pv_capacity_factor_vs_7p5kwp", pv_sum / (PV_PEAK_KW * n), "raw/1000 reading"),
        ("pv_specific_yield_vs_7p5kwp", pv_sum / PV_PEAK_KW, "kWh/kWp, raw/1000 reading"),
        ("pv_positive_hours", sum(v > 0 for v in pv), "hours"),
        ("pv_zero_hours", sum(v == 0 for v in pv), "hours"),
        ("load_daily_mean_energy", ld_sum / 365, "kWh/day, raw/1000 reading"),
        ("battery_hours_of_mean_load", BATTERY_KWH / ld_mean, "h, raw/1000 reading"),
        ("battery_pct_of_mean_daily_load", 100 * BATTERY_KWH / (ld_sum / 365), "%"),
        ("load_mean_per_office_9", ld_mean / OFFICES, "kW/office, raw/1000 reading"),
        ("load_peak_per_office_9", ld_max / OFFICES, "kW/office, raw/1000 reading"),
        ("pv_over_load_annual", pv_sum / ld_sum, "dimensionless, common-scale invariant"),
        ("surplus_hours_pv_gt_load", sum(a > b for a, b in zip(pv, load)), "hours"),
        ("literal_kw_pv_max_over_7p5kw_peak", pv_max * 1000 / PV_PEAK_KW, "literal-kW reading"),
        ("literal_kw_pv_capacity_factor_vs_7p5kwp", pv_sum * 1000 / (PV_PEAK_KW * n), "literal-kW reading"),
        ("pv_label_hour_centroid_winter_djf", win_c, "label hour"),
        ("pv_label_hour_peak_winter_djf", win_peak, "label hour"),
        ("pv_label_hour_centroid_summer_jja", sum_c, "label hour"),
        ("pv_label_hour_peak_summer_jja", sum_peak, "label hour"),
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["quantity", "value", "note"])
        for name, value, note in out:
            w.writerow([name, f"{value:.6g}" if isinstance(value, float) else value, note])
    for name, value, note in out:
        print(f"{name}: {value}  ({note})")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
