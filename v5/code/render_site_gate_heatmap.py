#!/usr/bin/env python3
"""Render the v5 external-site eligibility evidence as PDF and PNG."""
from __future__ import annotations

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

V5 = Path(__file__).resolve().parents[1]
INPUT = V5 / "external_research" / "site_gate_final_matrix.csv"
OUT = V5 / "figures"
SHORT = {
    "ausgrid_solar_home_aemo_nsw": "Ausgrid\n+ AEMO NSW",
    "02_opsd_entsoe": "OPSD\nresidential6",
    "EST_TalTech_ResidentialPVLoad_2023__NordPool_EE": "TalTech EE\n2023",
    "04_low_carbon_london": "Low Carbon\nLondon",
    "05_pecan_street": "Pecan\nStreet",
    "06_nist_nzertf": "NIST\nNZERTF",
    "UKPN-PV-2013-2014": "UKPN\nPV",
}
VALUE = {"not_attempted": 0, "pass": 1, "fail": 2}


def main() -> None:
    d = pd.read_csv(INPUT)
    order = list(d.candidate_id.drop_duplicates())
    matrix = d.assign(value=d.gate_status.map(VALUE)).pivot(index="candidate_id", columns="gate_no", values="value").reindex(order)
    OUT.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 5.8), layout="constrained")
    image = ax.imshow(matrix.to_numpy(), cmap=ListedColormap(["#B8B8B8", "#009E73", "#D55E00"]), vmin=0, vmax=2, aspect="auto")
    ax.set_xticks(range(7), [f"G{i}" for i in range(1, 8)])
    ax.set_yticks(range(len(order)), [SHORT[x] for x in order])
    ax.set_xlabel("Eligibility criterion")
    ax.set_ylabel("Candidate source")
    ax.set_title("External site-year screening under the frozen 7-gate protocol\nNo candidate is eligible; 49 documented gate assessments")
    labels = {0: "NA", 1: "P", 2: "F"}
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = int(matrix.iloc[i, j])
            ax.text(j, i, labels[val], ha="center", va="center", fontsize=10, fontweight="bold", color="white" if val in (1, 2) else "black")
    for edge in range(-1, 8):
        ax.axvline(edge + 0.5, color="white", linewidth=1)
    for edge in range(-1, len(order)):
        ax.axhline(edge + 0.5, color="white", linewidth=1)
    ax.set_xlim(-0.5, 6.5)
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.legend(handles=[Patch(facecolor="#009E73", label="P = pass"), Patch(facecolor="#D55E00", label="F = fail"), Patch(facecolor="#B8B8B8", label="NA = not attempted")], loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    fig.text(0.01, 0.005, "G1 raw file/version/hash; G2 licence; G3 paired gross PV/load; G4 ≥8,000 valid hours;\nG5 units/signs; G6 time/DST/aggregation; G7 official open same-market day-ahead price.", fontsize=8)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"site_eligibility_matrix.{ext}", dpi=300 if ext == "png" else None, bbox_inches="tight")


if __name__ == "__main__":
    main()
