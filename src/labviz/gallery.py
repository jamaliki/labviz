"""Render the reference gallery: every chart type × every mode, for one or all palettes.

    python -m labviz.gallery --out gallery                  # default palette
    python -m labviz.gallery --palette "Cobalt Citrus"
    python -m labviz.gallery --all-palettes --formats png svg

The spec page (Labviz Design System.dc.html) draws browser previews of the same charts; this script
writes the matplotlib output to compare them with.
"""
import argparse
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

import labviz
from labviz.theme import MM, SCALES

R = np.random.default_rng(3)
MUTANTS = ["Wild type", "S195A", "H57A", "D102N"]


def line(ax):
    fig = ax.figure
    t = np.arange(25)
    for k, nm in enumerate(MUTANTS):
        y = 20 + k * 6 + np.cumsum(0.9 - k * 0.25 + (R.random(25) - 0.5) * 3)
        ax.plot(t, y, label=nm)
    ax.set(xlabel="Time (min)", ylabel="Product (µM)", title="Mutants slow turnover")
    mode = labviz.theme_mode()
    if mode == "archive":
        labviz.refline(ax, x=12, label="Induction")
        labviz.callout(ax)
    elif mode == "economist":
        labviz.subtitle(ax, "Product formed, µM, over 24 minutes")
        labviz.key_row(ax)
        labviz.source(fig, "Source: group data, run 3")
    else:
        if mode == "midcentury":
            labviz.print_shadow(ax)
        labviz.label_lines(ax)


def scatter(ax):
    for k, (nm, cx, cy) in enumerate([("Apo", 2, 3), ("Substrate", 4.5, 5.2), ("Inhibitor", 3.2, 7)]):
        ax.scatter(cx + R.normal(0, 0.55, 40), cy + R.normal(0, 0.55, 40), label=nm, alpha=0.85)
    labviz.legend_boxed(ax)
    ax.set(xlabel="PC1 (42 %)", ylabel="PC2 (17 %)", title="Three conformational states")


def bars(ax):
    cats = ["pH 6", "pH 7", "pH 8", "pH 9"]
    x = np.arange(len(cats))
    vals = [[42, 61, 55, 30], [30, 48, 52, 24], [18, 26, 33, 20]]
    w = 0.26
    for k, (nm, v) in enumerate(zip(MUTANTS[:3], vals)):
        ax.bar(x + (k - 1) * w, v, w, label=nm)
    ax.set_xticks(x, cats)
    if labviz.theme_mode() == "print":
        labviz.hatch_bars(ax)
    elif labviz.theme_mode() in ("paper", "slides", "dark"):
        labviz.round_bars(ax)
    labviz.despine(ax, left=True)
    labviz.legend_boxed(ax)
    ax.set(ylabel="Activity (%)", title="Optimum shifts with pH")


def violins(ax):
    data = [R.normal(mu, sd, 120) for mu, sd in [(50, 6), (38, 5), (42, 9), (30, 4)]]
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    parts = ax.violinplot(data, showextrema=False, widths=0.85)
    for body, c in zip(parts["bodies"], colors):
        body.set_facecolor(c); body.set_alpha(0.55); body.set_edgecolor("none")
    ax.boxplot(data, widths=0.12, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor=plt.rcParams["figure.facecolor"], linewidth=plt.rcParams["axes.linewidth"]),
               medianprops=dict(color=plt.rcParams["text.color"], linewidth=plt.rcParams["lines.linewidth"]),
               whiskerprops=dict(linewidth=plt.rcParams["axes.linewidth"]), capprops=dict(linewidth=0))
    ax.set_xticks(range(1, 5), MUTANTS)
    ax.set(ylabel="Melting temperature (°C)", title="Stability of the variants")


def heatmap(fig, ax):
    i, j = np.meshgrid(np.arange(8), np.arange(12), indexing="ij")
    M = 0.5 + 0.5 * np.sin(i / 2 + j / 3) + R.normal(0, 0.08, i.shape)
    im = labviz.heatmap(M, ax, vmin=0, vmax=1)
    ax.set_xticks(np.arange(0, 12, 2) + 0.5, [f"{p}" for p in range(190, 202, 2)])
    ax.set_yticklabels(["S", "H", "D", "G", "A", "L", "W", "F"])
    fig.colorbar(im, ax=ax, label="Contact frequency", shrink=0.9, pad=0.02)
    ax.set(xlabel="Residue", title="Contacts along the loop")


def ci(ax):
    x = np.logspace(0, 3, 60)
    y = 100 / (1 + (50 / x) ** 1.2)
    band = 6 + 3 * np.exp(-((np.log10(x) - 1.7) ** 2))
    c = plt.rcParams["axes.prop_cycle"].by_key()["color"][0]
    ax.fill_between(x, y - band, y + band, color=c, alpha=0.18, linewidth=0)
    ax.plot(x, y, color=c)
    xd = np.array([1, 3, 10, 30, 100, 300, 1000])
    yd = 100 / (1 + (50 / xd) ** 1.2) + R.normal(0, 3, 7)
    ax.errorbar(xd, yd, yerr=[5, 6, 7, 8, 6, 5, 4], fmt="o", color=plt.rcParams["text.color"], markersize=plt.rcParams["lines.markersize"] * 0.9, linewidth=plt.rcParams["axes.linewidth"])
    ax.set_xscale("log")
    if labviz.theme_mode() == "archive":
        labviz.refline(ax, x=50, y=50, label="IC$_{50}$ 50 nM")
    ax.set(xlabel="Inhibitor (nM)", ylabel="Inhibition (%)", title=r"IC$_{50} \approx$ 50 nM", ylim=(0, 110))


def lollipop(ax):
    names = ["CALB", "CvFAP", "TEV", "PETase", "OleT", "GFP"]
    vals = np.sort(R.uniform(5, 95, len(names)))[::-1]
    c = plt.rcParams["axes.prop_cycle"].by_key()["color"][0]
    y = np.arange(len(names))[::-1]
    ax.hlines(y, 0, vals, color=c, linewidth=plt.rcParams["lines.linewidth"])
    ax.plot(vals, y, "o", color=c)
    for v, yy in zip(vals, y):
        ax.annotate(f"{v:.0f}", (v, yy), xytext=(7, 0), textcoords="offset points", va="center", fontsize=plt.rcParams["xtick.labelsize"])
    ax.set_yticks(y, names)
    if labviz.theme_mode() == "economist":  # category names belong next to their stems, not on the right
        ax.yaxis.tick_left()
        for t in ax.get_yticklabels():
            t.set_va("center")
    ax.grid(False)
    labviz.despine(ax, left=True)
    ax.set(xlabel="Expression yield (mg L⁻¹)", title="Yields, sorted", xlim=(0, 110), ylim=(-0.7, len(names) - 0.3))


def facets(fig, axes):
    t = np.linspace(0, 1, 40)
    for k, ax in enumerate(axes.flat):
        for s in range(2):
            ax.plot(t, (1 - np.exp(-t * (2 + k) * (1 + s))) * (80 - 10 * s) + R.normal(0, 1.5, 40), label=["WT", "S195A"][s])
        # panel name inside the top-left corner, where the curves are still low: saves a title row per panel
        ax.text(0.03, 0.97, f"{20 + 5 * k} °C", transform=ax.transAxes, ha="left", va="top",
                fontweight="bold", fontsize=plt.rcParams["axes.labelsize"])
    # At slide scale the 18 pt panel names take a third of each short panel: leave room above the data.
    top = 140 if SCALES[labviz.theme_mode()]["font"] > 10 else 110
    axes[0, 0].set(xlim=(0, 1), ylim=(0, top), xticks=[0, 0.5, 1], xticklabels=["0", "0.5", "1"], yticks=[0, 50, 100])
    fig.supxlabel("Time (h)", fontsize=plt.rcParams["axes.labelsize"])
    fig.supylabel("Yield (%)", fontsize=plt.rcParams["axes.labelsize"])
    fig.suptitle("Kinetics by temperature", ha="left", x=0.02, fontweight=plt.rcParams["axes.titleweight"],
                 fontsize=plt.rcParams["axes.titlesize"])
    # one key for all six panels, to the right of the top row
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside right upper", frameon=False)


def rings(fig, ax):
    """Concentric ring segments on a polar axes: one ring per run, arc length = value."""
    slide_scale = SCALES[labviz.theme_mode()]["font"] > 10
    fig.delaxes(ax)
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    runs = [("37 °C", 0.82), ("30 °C", 0.61), ("25 °C", 0.44), ("20 °C", 0.27)]
    for k, (nm, v) in enumerate(runs):
        r = 5 - k  # radii 5..2: the empty centre leaves room for the labels
        ax.bar(0, 0.6, width=v * 2 * np.pi, bottom=r - 0.3, align="edge", color=colors[k % len(colors)],
               label=f"{nm}  {v:.0%}")
        if not slide_scale:
            # Label at the ring's start (12 o'clock), just left of the axis: that stretch of each track is
            # empty unless the value exceeds 90 %.
            ax.annotate(f"{nm}  {v:.0%}", xy=(0, r), xytext=(-5, 0), textcoords="offset points", ha="right",
                        va="center", fontsize=plt.rcParams["legend.fontsize"], color=colors[k % len(colors)])
    if slide_scale:  # 18 pt labels are taller than the ring spacing: use a key beside the chart
        ax.legend(loc="center left", bbox_to_anchor=(1.1, 0.5), frameon=False, handlelength=1)
    ax.set_rlim(0, 5.6)
    ax.set_rticks([])
    ax.set_thetagrids([0, 90, 180, 270], ["0 %", "25 %", "50 %", "75 %"])
    ax.grid(True, axis="x", color=plt.rcParams["grid.color"], lw=plt.rcParams["axes.linewidth"], ls=(0, (4, 3)))
    ax.spines["polar"].set_visible(False)  # the outer circle would cross the labels
    ax.set_title("Conversion at 24 h")


CHARTS = ["line", "scatter", "bars", "violins", "heatmap", "ci", "lollipop", "facets", "rings"]


def render(palette, mode, out, formats):
    """Draw every chart of one mode on the same canvas, so type and strokes match across the set:
    89 × 62 mm for the journal modes, a 16:9 half slide (6.4 × 3.6 in) for the slide-scale modes."""
    with labviz.theme(palette, mode), plt.rc_context({"savefig.bbox": "standard"}):
        # "standard" keeps the whole canvas; a tight crop would make every chart a different size
        slide_scale = SCALES[mode]["font"] > 10
        size = dict(width="halfslide") if slide_scale else dict(width="single", height=62 * MM)
        for name in CHARTS:
            if name == "facets":
                fig, axes = labviz.figure(**size, nrows=2, ncols=3, sharex=True, sharey=True)
                fig.get_layout_engine().set(w_pad=4 / 72)  # keep tick labels of neighbouring panels apart
                facets(fig, axes)
            else:
                fig, ax = labviz.figure(**size)
                if name in ("heatmap", "rings"):
                    globals()[name](fig, ax)
                else:
                    globals()[name](ax)
            slug = palette.lower().replace(" ", "-")
            if mode == "swiss":
                labviz.module_grid(fig)
            labviz.save(fig, out / f"{slug}__{mode}__{name}", formats=formats, dpi=200)
            plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="gallery", type=Path)
    p.add_argument("--palette", default=labviz.DEFAULT)
    p.add_argument("--all-palettes", action="store_true")
    p.add_argument("--modes", nargs="+", default=list(labviz.MODES))
    p.add_argument("--formats", nargs="+", default=["png"])
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    palettes = list(labviz.PALETTES) if a.all_palettes else [a.palette]
    for pal in palettes:
        for mode in a.modes:
            render(pal, mode, a.out, tuple(a.formats))
            print(f"{pal} / {mode}")


if __name__ == "__main__":
    main()
