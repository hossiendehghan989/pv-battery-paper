#!/usr/bin/env python3
"""Create the versioned Figure 4 from validated full-horizon v3 outputs.

Run from the repository root:
    python3 src/revision_full_horizon_v3_figure.py

Writes only `figures/revision/fig4_receding_horizon_v3.png` and `.pdf` and
fails closed if either destination already exists. The earlier Figure 4 files
and the other manuscript figures are left untouched.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3"
OUT = ROOT / "figures" / "revision"

BLUE, ORANGE, GREEN, PINK, SKY, VERM, GREY = (
    "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#666666",
)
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
CONTRASTS = (
    ("adaptive_scenario", "adaptive_q50_det", "Scenario − adaptive q50"),
    ("adaptive_scenario", "target_hour_persistence_det", "Scenario − target persistence"),
    ("adaptive_scenario", "origin_persistence_det", "Scenario − origin persistence"),
    ("adaptive_scenario", "seven_day_mean_det", "Scenario − 7-day mean"),
    ("adaptive_scenario", "hour_season_empirical_q50_det", "Scenario − hour-season q50"),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_validated_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    manifest = json.loads((RESULTS / "manifest.json").read_text(encoding="utf-8"))
    for name in ("receding_horizon_summary.csv", "receding_horizon_bootstrap.csv"):
        expected = manifest["outputs"][name]
        path = RESULTS / name
        if path.stat().st_size != expected["bytes"] or sha256(path) != expected["sha256"]:
            raise ValueError(f"result file does not match the experiment manifest: {path}")
    summary = pd.read_csv(RESULTS / "receding_horizon_summary.csv")
    bootstrap = pd.read_csv(RESULTS / "receding_horizon_bootstrap.csv")
    if summary.policy.tolist() != list(POLICIES):
        raise ValueError("policy summary rows differ from the versioned experiment design")
    if len(bootstrap) != 22 or set(bootstrap.block_days) != {7, 14}:
        raise ValueError("bootstrap table differs from the 11-contrast, two-block design")
    if not np.isfinite(summary.select_dtypes(include=[np.number]).to_numpy()).all():
        raise ValueError("summary contains non-finite numeric values")
    if not np.isfinite(bootstrap.select_dtypes(include=[np.number]).to_numpy()).all():
        raise ValueError("bootstrap table contains non-finite numeric values")
    for policy_a, policy_b, _ in CONTRASTS:
        for block_days in (7, 14):
            match = bootstrap[
                (bootstrap.policy_a == policy_a)
                & (bootstrap.policy_b == policy_b)
                & (bootstrap.block_days == block_days)
            ]
            if len(match) != 1:
                raise ValueError(f"missing or duplicate contrast: {policy_a} vs {policy_b}")
    return summary.set_index("policy"), bootstrap


def build_figure(summary: pd.DataFrame, bootstrap: pd.DataFrame) -> plt.Figure:
    plt.rcParams.update({
        "font.size": 8.5,
        "axes.titlesize": 9.5,
        "axes.labelsize": 8.5,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.2,
        "legend.fontsize": 7.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
        "pdf.use14corefonts": False,
    })

    policy_order = list(POLICIES)
    policy_labels = [
        "No battery",
        "Target persistence",
        "Origin persistence",
        "7-day mean",
        "Hour-season q50",
        "Boosted q50",
        "Adaptive q50",
        "Adaptive scenario",
        "Clairvoyant",
    ]
    colors = [GREY, GREEN, SKY, PINK, VERM, ORANGE, ORANGE, BLUE, "#8C564B"]
    y = np.arange(len(policy_order))

    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(8.6, 4.35),
        gridspec_kw={"width_ratios": [1.12, 1.0]},
    )
    totals = summary.loc[policy_order, "modeled_total_cost_eur"].to_numpy(float)
    ax1.hlines(y, 1420, totals, color=colors, lw=2.5, alpha=0.9)
    ax1.scatter(totals, y, c=colors, s=35, edgecolors="black", linewidths=0.45, zorder=3)
    for yi, total in zip(y, totals):
        ax1.annotate(
            f"€{total:,.2f}",
            (total, yi),
            textcoords="offset points",
            xytext=(4, -3),
            fontsize=7.0,
        )
    ax1.set_yticks(y, policy_labels)
    ax1.invert_yaxis()
    ax1.set_xlim(1420, 1492)
    ax1.set_xlabel("Modeled proxy total over 8,568 h (€)")
    ax1.set_title("(a) Realized policy totals")
    ax1.grid(axis="x", alpha=0.24)

    contrast_colors = [BLUE, GREEN, SKY, PINK, VERM]
    block_offsets = {7: -0.12, 14: 0.12}
    block_markers = {7: "s", 14: "o"}
    for i, ((policy_a, policy_b, _), color) in enumerate(zip(CONTRASTS, contrast_colors)):
        for block_days in (7, 14):
            row = bootstrap[
                (bootstrap.policy_a == policy_a)
                & (bootstrap.policy_b == policy_b)
                & (bootstrap.block_days == block_days)
            ].iloc[0]
            point = float(row.point_total_difference_eur)
            lower = float(row.max_t_simultaneous_95_lower_eur)
            upper = float(row.max_t_simultaneous_95_upper_eur)
            ax2.errorbar(
                point,
                i + block_offsets[block_days],
                xerr=[[point - lower], [upper - point]],
                fmt=block_markers[block_days],
                color=color,
                ecolor=color,
                capsize=2.5,
                markersize=4.2,
                markeredgecolor="black",
                markeredgewidth=0.4,
                linewidth=1.2,
                zorder=3,
            )
    ax2.axvline(0, color="black", ls="--", lw=0.9)
    ax2.set_yticks(np.arange(len(CONTRASTS)), [label for _, _, label in CONTRASTS])
    ax2.invert_yaxis()
    ax2.set_xlim(-42, 15)
    ax2.set_xlabel("Scenario minus comparator, total cost (€)")
    ax2.set_title("(b) Simultaneous 95% intervals")
    ax2.grid(axis="x", alpha=0.24)
    fig.suptitle(
        "Full-horizon forecast-to-control replay · one site-year · λ = €0.01/kWh",
        fontsize=10,
        y=1.015,
    )
    fig.text(
        0.5,
        -0.005,
        "Squares: 7-day blocks; circles: 14-day blocks. Negative contrasts favor the scenario; max-|t| family = 11 contrasts per block length.",
        ha="center",
        fontsize=7.2,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 0.98), w_pad=1.7)
    return fig


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    destinations = [OUT / "fig4_receding_horizon_v3.png", OUT / "fig4_receding_horizon_v3.pdf"]
    existing = [path for path in destinations if path.exists() or path.is_symlink()]
    if existing:
        raise FileExistsError(f"refusing to overwrite versioned figure outputs: {existing}")
    summary, bootstrap = load_validated_tables()
    figure = build_figure(summary, bootstrap)
    try:
        figure.savefig(destinations[0], format="png", dpi=300, bbox_inches="tight")
        figure.savefig(destinations[1], format="pdf", bbox_inches="tight")
    finally:
        plt.close(figure)
    for path in destinations:
        print(json.dumps({"path": str(path), "bytes": path.stat().st_size, "sha256": sha256(path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
