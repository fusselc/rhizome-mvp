"""Optional report figure. The study and all numerical summaries are standard-library only."""

from pathlib import Path
from statistics import mean

from matplotlib.figure import Figure

from .summarize import cases, coverage, load


def draw(rows):
    order = ("cheap", "popular", "adaptive", "plan", "prefix", "frontier", "masked")
    columns = (("claims", "Queries decided", "#097466"), ("laws", "Laws classified", "#425987"))
    ink = "#192e40"
    figure = Figure(figsize=(10, 4.6), facecolor="white")
    figure.subplots_adjust(left=0.135, right=0.98, bottom=0.18, top=0.81, wspace=0.1)
    figure.text(0.025, 0.92, "Coverage under limited inference", fontsize=17, weight="bold", color=ink)
    for i, (kind, label, color) in enumerate(columns, 1):
        ax = figure.add_subplot(1, 2, i)
        ax.set_title(label, loc="left", color=color, weight="bold", fontsize=12, pad=10)
        ax.set_xlim(0, 85)
        ax.set_ylim(len(order) - 0.5, -0.5)
        ax.set_xticks(range(0, 81, 20), [f"{v}%" for v in range(0, 81, 20)])
        ax.set_yticks(range(len(order)), [n.title() if i == 1 else "" for n in order])
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dfe6ea")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelcolor=ink, pad=7)
        for y, name in enumerate(order):
            value = float(mean(coverage(rows[k][name], kind) for k in cases()))
            ax.barh(y, value, height=0.55, color=color)
            ax.text(value + 1.4, y, f"{value:.1f}%", va="center", fontsize=10, color=ink)
    figure.text(0.025, 0.035, "Mean correct percentage across 150 paired public development conditions. "
                "Unresolved items earn zero.", color=ink, fontsize=10)
    return figure


if __name__ == "__main__":
    results = Path(__file__).with_name("results")
    draw(load(results)).savefig(results / "coverage.png", dpi=160)
