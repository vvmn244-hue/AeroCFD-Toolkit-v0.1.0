"""Rebuild the README figure with python -m examples.plot (requires Matplotlib)."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt

from aerocfd import area_ratio, coefficients, mach_from_area, naca4, summarize

INK, BLUE, ORANGE, GRID = "#132D44", "#007D83", "#C64F24", "#DCE6ED"


def main() -> None:
    plt.rcParams.update({"text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                         "ytick.color": INK, "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": GRID})
    fig = plt.figure(figsize=(11, 5.7), facecolor="white")
    top = fig.add_axes([0.08, 0.625, 0.84, 0.25])
    left = fig.add_axes([0.08, 0.13, 0.38, 0.32])
    right = fig.add_axes([0.58, 0.13, 0.38, 0.32])
    x, y = zip(*naca4("2412", panels=200))
    top.fill(x, y, color="#D8F1EE", edgecolor=BLUE, linewidth=2)
    top.plot([0, 1], [0, 0], color=INK, ls="--", lw=1)
    top.set_aspect("equal", adjustable="datalim")
    top.set_xlim(-0.02, 1.02)
    top.axis("off")
    fig.text(0.055, 0.91, "NACA 2412", fontsize=18, weight="bold")
    fig.text(0.945, 0.91, "Unit chord   /   400 panels   /   Closed trailing edge",
             ha="right", color=BLUE)
    for ax in (left, right):
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
    left.set_title("Two Mach numbers for one area ratio", loc="left", pad=12, weight="bold")
    for start, end, color in [(15, 100, BLUE), (100, 301, ORANGE)]:
        m = [i/100 for i in range(start, end+1)]
        left.plot(m, [area_ratio(v) for v in m], lw=2.5, color=color)
    left.axhline(1.6875, color=INK, ls="--", lw=1)
    left.scatter([mach_from_area(1.6875, "subsonic"), 2], [1.6875]*2, color=[BLUE, ORANGE], zorder=5)
    left.set(xlabel="Mach number", ylabel="A / A*", xlim=(0, 3.05), ylim=(0.8, 4.5))
    path = Path(__file__).with_name("forces.csv")
    ref = dict(rho=1.25, speed=20, area=0.04)
    stats = summarize(path, start=0.5, **ref)
    with path.open() as stream:
        samples = [(float(row["time_s"]), coefficients(float(row["fx_n"]),
                    float(row["fy_n"]), **ref).cl) for row in csv.DictReader(stream)]
    right.set_title("Synthetic lift history", loc="left", pad=12, weight="bold")
    right.axvspan(0, 0.5, color="#FBE8DA")
    right.text(0.245, 0.12, "Start-up", ha="center", color=ORANGE)
    right.plot(*zip(*samples), color=BLUE, marker="o", markersize=4, lw=2)
    right.hlines(stats.cl_mean, 0.5, 1.5, color=INK, ls="--", lw=1)
    right.text(1.0, 0.35, f"Mean = {stats.cl_mean:.2f}", ha="center")
    right.set(xlabel="Time (s)", ylabel="Lift coefficient", xlim=(0, 1.5), ylim=(-0.03, 0.66))
    fig.savefig("docs/overview.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    main()
