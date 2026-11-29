"""Optional scientific figure from real EXP-001 summary data.

Requires matplotlib only for this figure; the core and experiment do not.
Usage: python scripts/plot_results.py results/EXP-001-2026-11-29
"""

import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main(directory):
    directory = Path(directory)
    summary = json.loads((directory / "summary.json").read_text())
    groups = ["search", "skill", "confidence", "tdsi"]
    labels = ["Search only", "Skill library", "Global trust", "TDSI dependencies"]
    colors = ["#9aa4b2", "#7393b3", "#386b91", "#15806c"]
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 160})
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), constrained_layout=True)
    for ax, metric, scale, label, title in (
        (axes[0], "task_success", 100, "Held-out exact-task success (%)", "Capability"),
        (axes[1], "total_work", .001, "Learning + evaluation work (thousands)", "Measured cost proxy"),
    ):
        means = [summary["groups"][g][metric]["mean"] * scale for g in groups]
        sd = [summary["groups"][g][metric]["sd"] * scale for g in groups]
        bars = ax.bar(range(4), means, yerr=sd, capsize=4, color=colors,
                      edgecolor="white", linewidth=.8)
        ax.set_xticks(range(4), labels, rotation=18, ha="right")
        ax.set_ylabel(label)
        ax.set_title(title, loc="left", fontweight="bold", pad=12)
        ax.grid(axis="y", color="#e4e7eb", zorder=0)
        ax.set_axisbelow(True)
        for bar, mean, spread in zip(bars, means, sd):
            ax.text(bar.get_x() + bar.get_width()/2, mean + spread + max(means)*.025,
                    f"{mean:.1f}", ha="center", fontsize=9)
        ax.set_ylim(0, max(m+s for m,s in zip(means,sd))*1.15)
    fig.suptitle("EXP-001: finite program-composition pilot\n20 paired seeds; bars = means, whiskers = sample SD", fontsize=13)
    fig.savefig(directory / "comparison.png", dpi=180)
    fig.savefig(directory / "comparison.svg")
    plt.close(fig)
    print(directory / "comparison.png")


if __name__ == "__main__":
    main(sys.argv[1])
