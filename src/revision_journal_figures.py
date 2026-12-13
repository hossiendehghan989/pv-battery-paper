"""Journal figures from frozen revision results only.

Run from the repository root. By default this preserves the historical 300 dpi
PNG output; use ``--formats pdf`` to write vector PDFs only, with embedded
TrueType fonts, without rewriting the PNGs. Every plotted value is read from
results/revision/; no refitting or new data are used.
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "revision"
OUT = ROOT / "figures" / "revision"
OUT.mkdir(parents=True, exist_ok=True)

# Okabe-Ito colorblind-safe palette
BLUE, ORANGE, GREEN, PINK, SKY, VERM, GREY = (
    "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#666666",
)
plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "pdf.use14corefonts": False,
})


def save(fig, name, formats=("png",)):
    fig.tight_layout()
    stem = Path(name).stem
    for fmt in formats:
        path = OUT / f"{stem}.{fmt}"
        kwargs = {"bbox_inches": "tight", "dpi": 300}
        fig.savefig(path, format=fmt, **kwargs)
        print("wrote", path)
    plt.close(fig)


def fig1_family(formats=("png",)):
    fam = pd.read_csv(RES / "forecast_family_comparison_origin_updated.csv")
    fam = fam[fam.horizon_h == 24]
    order = ["adaptive_cqr", "boosted_quantile", "hour_season_empirical",
             "origin_90d_empirical", "target_hour_7day_mean", "target_hour_persistence"]
    labels = ["Adaptive", "Boosted", "Hour-season", "Origin 90-day", "7-day mean", "Persistence"]
    colors = [BLUE, ORANGE, GREEN, SKY, PINK, GREY]
    fig, axes = plt.subplots(1, 3, figsize=(8.4, 3.2), sharey=True)
    for ax, var, title in zip(axes, ["pv", "load", "price"], ["PV", "Load", "Price"]):
        d = fam[fam.variable == var].set_index("model").loc[order]
        ax.bar(range(len(order)), d.crps_skill_vs_target_hour_persistence_pct, color=colors)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(range(len(order)), labels, rotation=34, ha="right")
        ax.set_ylim(-30, 36)
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.25)
        for x, (_, r) in enumerate(d.iterrows()):
            skill = float(r.crps_skill_vs_target_hour_persistence_pct)
            if skill < -30:
                ax.annotate(f"{skill:.0f}%*", (x, -29.5),
                            textcoords="offset points", xytext=(0, 10),
                            ha="center", fontsize=7.5,
                            arrowprops={"arrowstyle": "-|>", "lw": 0.7})
            elif r.width90 > 0:
                ax.annotate(f"{r.coverage90:.2f}", (x, r.crps_skill_vs_target_hour_persistence_pct),
                            textcoords="offset points", xytext=(0, 3 if r.crps_skill_vs_target_hour_persistence_pct >= 0 else -11),
                            ha="center", fontsize=7.5)
    axes[0].set_ylabel("CRPS skill vs persistence at h = 24 h (%)")
    fig.suptitle("Coverage labels near distributional bars; * PV origin 90-day skill clipped at −30%", y=1.02)
    save(fig, "fig1_family_comparison", formats)


def fig2_conditional(formats=("png",)):
    agg = pd.read_csv(RES / "forecast_aggregate_recalculation.csv")
    zero = pd.read_csv(RES / "forecast_pv_zero_atom_coverage.csv")
    sub = pd.read_csv(RES / "forecast_subgroup_coverage.csv")
    rows = []
    pooled = agg[(agg.variable == "pv")].export_coverage90
    rows.append(("PV pooled (n=8,592)", pooled.min(), pooled.max(), BLUE, "o"))
    for label, name, color in [("PV positive (n=4,645)", "PV_positive_actual", VERM),
                               ("PV exact-zero (n=3,947)", "PV_zero_exact_atom", GREEN)]:
        d = zero[(zero.nominal == 0.9) & (zero.condition_label == name)].coverage
        rows.append((label, d.min(), d.max(), color, "s"))
    for var, label, color in [("pv", "High PV (n=2,276)", ORANGE),
                              ("load", "High load (n=483)", PINK),
                              ("price", "High price (n=371)", SKY)]:
        d = sub[(sub.variable == var) & (sub.nominal == 0.9)
                & (sub.condition_family == "high_actual_outcome")].coverage
        rows.append((label, d.min(), d.max(), color, "^"))
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    for i, (label, lo, hi, color, marker) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=color, lw=3, solid_capstyle="round")
        ax.plot([(lo + hi) / 2], [i], marker=marker, color=color, ms=7, mec="black", mew=0.6)
        ax.annotate(f"{lo:.3f}–{hi:.3f}", (hi, i), textcoords="offset points",
                    xytext=(6, -3), fontsize=8)
    ax.axvline(0.90, color="black", ls="--", lw=1, label="Nominal 90%")
    ax.axvspan(0.87, 0.93, color=GREY, alpha=0.12, label="±3 pp project rule")
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0.45, 1.03)
    ax.set_xlabel("Inclusive empirical coverage of nominal 90% intervals (range over h = 1, 6, 12, 24 h)")
    ax.grid(axis="x", alpha=0.25)
    ax.legend(loc="lower left", framealpha=0.95)
    save(fig, "fig2_conditional_coverage", formats)


def fig3_information(formats=("png",)):
    phys = pd.read_csv(RES / "physical_operating_outcomes.csv")
    phys = phys[phys.scenario == "all_evaluation_hours"].set_index("method")
    cells = [m for m in phys.index if m[0] == "A"]
    a_color = {"A1": BLUE, "A2": GREEN, "A3": VERM}
    c_marker = {"C1": "o", "C2": "s", "C3": "^"}
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for i, m in enumerate(cells):
        ax.plot(phys.loc[m, "modeled_total_cost_eur"], i, marker=c_marker[m[4:6]],
                color=a_color[m[:2]], ms=8, mec="black", mew=0.6)
    ax.axvline(phys.loc["no_battery", "modeled_total_cost_eur"], color=GREY, ls="--",
               label="No battery")
    ax.axvline(phys.loc["stateful_rule", "modeled_total_cost_eur"], color=PINK, ls=":",
               label="Stateful rule")
    ax.set_yticks(range(len(cells)), cells)
    ax.invert_yaxis()
    ax.set_xlabel("Modeled total proxy cost over 8,592 h (€; market-price proxy + λ = 0.01 €/kWh, not a bill)")
    ax.grid(axis="x", alpha=0.25)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, mec="black", label=k)
               for k, c in a_color.items()]
    handles += [plt.Line2D([], [], marker=m, ls="", color="white", mec="black", label=k)
                for k, m in c_marker.items()]
    leg1 = ax.legend(handles=handles, title="Colour: price axis A · marker: future PV/load axis C",
                     loc="lower right", framealpha=0.95)
    ax.add_artist(leg1)
    ax.legend(loc="center right", framealpha=0.95)
    save(fig, "fig3_information_cells", formats)


def fig4_receding(formats=("png",)):
    summ = pd.read_csv(RES / "receding_horizon_summary.csv").set_index("policy")
    boot = pd.read_csv(RES / "receding_horizon_bootstrap.csv")
    order = ["no_battery", "adaptive_q50_det", "adaptive_scenario",
             "persistence_det", "clairvoyant_det"]
    labels = ["No battery", "Adaptive q50", "Adaptive scenario", "Persistence", "Clairvoyant"]
    colors = [GREY, ORANGE, BLUE, GREEN, VERM]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.0),
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    totals = summ.loc[order, "modeled_total_cost_eur"]
    ax1.hlines(range(5), 1420, totals, color=colors, lw=3)
    ax1.scatter(totals, range(5), c=colors, s=70, edgecolors="black", linewidths=0.6, zorder=3)
    for i, v in enumerate(totals):
        ax1.annotate(f"€{v:,.2f}", (v, i), textcoords="offset points", xytext=(4, -3), fontsize=8)
    ax1.set_yticks(range(5), labels)
    ax1.invert_yaxis()
    ax1.set_xlim(1420, 1520)
    ax1.set_xlabel("Realized modeled proxy total, 8,569 h (€)")
    ax1.grid(axis="x", alpha=0.25)
    ax1.set_title("(a) Policy totals")
    contrasts = [
        ("Scenario − q50", "adaptive_scenario", "adaptive_q50_det"),
        ("Scenario − persistence", "adaptive_scenario", "persistence_det"),
        ("q50 − persistence", "adaptive_q50_det", "persistence_det"),
    ]
    for i, (label, a, b) in enumerate(contrasts):
        r = boot[(boot.policy_a == a) & (boot.policy_b == b)].iloc[0]
        ax2.errorbar(r.total_diff_eur, i,
                     xerr=[[r.total_diff_eur - r.ci95_lo_eur], [r.ci95_hi_eur - r.total_diff_eur]],
                     fmt="o", color=BLUE, ecolor=BLUE, capsize=4, mec="black", mew=0.6)
        ax2.annotate(f"€{r.total_diff_eur:+.2f}", (r.ci95_hi_eur, i),
                     textcoords="offset points", xytext=(5, -3), fontsize=8)
    ax2.axvline(0, color="black", ls="--", lw=1)
    ax2.set_yticks(range(3), [c[0] for c in contrasts])
    ax2.invert_yaxis()
    ax2.set_xlabel("Paired difference (€; 95% block-bootstrap CI)")
    ax2.grid(axis="x", alpha=0.25)
    ax2.set_title("(b) Paired contrasts")
    save(fig, "fig4_receding_horizon", formats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--formats", nargs="+", choices=("png", "pdf"), default=("png",),
        help="output formats; use '--formats pdf' to create vector PDFs only",
    )
    formats = tuple(parser.parse_args().formats)
    fig1_family(formats)
    fig2_conditional(formats)
    fig3_information(formats)
    fig4_receding(formats)
