"""Small helpers that encode the rules: panel labels, direct labels, saving."""
import string
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt


def annotate(text, xy, ax=None, *, background=None, background_alpha=0.92,
             padding=0.2, zorder=10, **text_kw):
    """Annotate above ordinary data artists, on a rounded translucent background.

    The background defaults to the actual axes face colour. ``background_alpha``
    affects only the box (1 masks underlying data; 0 is fully transparent).
    ``padding`` is a fraction of the font size. ``zorder=10`` puts the annotation
    above normal lines, markers and legends, not arbitrary higher-zorder artists.
    Pass ``bbox=None`` to remove the box or a bbox dict to replace its style.
    Other keyword arguments are forwarded to ``Axes.annotate``, including
    ``xycoords``, ``xytext``, ``textcoords``, and ``arrowprops``.
    """
    ax = ax or plt.gca()
    if not np.isfinite(padding) or padding < 0:
        raise ValueError("padding must be finite and non-negative")
    if not 0 <= background_alpha <= 1:
        raise ValueError("background_alpha must be between 0 and 1")
    text_kw.setdefault("bbox", {
        "boxstyle": f"round,pad={padding}",
        "facecolor": ax.get_facecolor() if background is None else background,
        "edgecolor": "none", "alpha": background_alpha,
    })
    return ax.annotate(text, xy=xy, zorder=zorder, **text_kw)


def panel_labels(fig=None, axes=None, labels=None, dx=None, dy=None, **text_kw):
    """Bold lower-case a, b, c … outside the top-left corner of each axes (Nature style).

    dx/dy are offsets in points from the axes corner; the default clears a y-axis label.
    """
    fig = fig or plt.gcf()
    axes = list(axes) if axes is not None else [a for a in fig.axes if a.get_label() != "<colorbar>"]
    labels = labels or string.ascii_lowercase
    size = text_kw.pop("fontsize", mpl.rcParams["axes.labelsize"])
    dx = -size * 3.6 if dx is None else dx
    dy = size * 0.4 if dy is None else dy
    out = []
    for ax, lab in zip(axes, labels):
        out.append(ax.annotate(lab, xy=(0, 1), xycoords="axes fraction", xytext=(dx, dy), textcoords="offset points",
                               ha="left", va="bottom", fontweight="bold", fontsize=size, annotation_clip=False, **text_kw))
    return out


def label_lines(ax=None, pad=4, fontsize=None, weight="semibold", **text_kw):
    """Write each line's label at its right-hand end in its own colour, instead of a legend.

    Labels are nudged apart vertically when they would collide. Lines whose label starts with "_" are skipped.
    Uses :func:`annotate` backgrounds and layering; pass ``bbox=None`` for bare text.
    """
    ax = ax or plt.gca()
    lines = [l for l in ax.get_lines() if not l.get_label().startswith("_")]
    if not lines:
        return []
    fig = ax.figure
    fig.canvas.draw()
    fs = fontsize or mpl.rcParams["legend.fontsize"]
    ends = []
    for l in lines:
        x, y = np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float)
        ok = np.isfinite(x) & np.isfinite(y)
        if not ok.any():
            continue
        i = np.flatnonzero(ok)[-1]
        ends.append((l, x[i], y[i]))
    disp = np.array([ax.transData.transform((x, y))[1] for _, x, y in ends])
    order = np.argsort(disp)
    minsep = fs * 1.15 * fig.dpi / 72
    ys = disp[order].copy()
    for k in range(1, len(ys)):
        ys[k] = max(ys[k], ys[k - 1] + minsep)
    out = []
    for k, i in enumerate(order):
        l, x, y = ends[i]
        ydata = ax.transData.inverted().transform((0, ys[k]))[1]
        out.append(annotate(l.get_label(), xy=(x, ydata), ax=ax, xytext=(pad, 0), textcoords="offset points",
                               ha="left", va="center", color=l.get_color(), fontsize=fs, fontweight=weight,
                               annotation_clip=False, **text_kw))
    if ax.get_legend():
        ax.get_legend().remove()
    return out


def despine(ax=None, left=False, bottom=False):
    """Remove further spines, e.g. despine(ax, left=True) for bar charts where the grid carries the values."""
    ax = ax or plt.gca()
    for side, axis, off in (("left", ax.yaxis, left), ("bottom", ax.xaxis, bottom)):
        if off:
            ax.spines[side].set_visible(False)
            axis.set_tick_params(length=0)


def round_bars(ax=None, radius=None):
    """Give bars slightly rounded corners (all bar containers on the axes). radius in points; default from the mode."""
    from matplotlib.patches import FancyBboxPatch
    ax = ax or plt.gca()
    r = radius if radius is not None else mpl.rcParams["lines.linewidth"] * 1.4
    r_data = r / 72 * ax.figure.dpi  # display px, converted per bar below
    new = []
    for cont in list(ax.containers):
        for bar in cont:
            if not isinstance(bar, mpl.patches.Rectangle):
                continue
            w, h = bar.get_width(), bar.get_height()
            x, y = bar.get_xy()
            inv = ax.transData.inverted()
            rx = abs(inv.transform((r_data, 0))[0] - inv.transform((0, 0))[0])
            rx = min(rx, abs(w) / 2, abs(h) / 2 if h else rx)
            p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={rx}",
                               mutation_aspect=abs(h / w) if w else 1, facecolor=bar.get_facecolor(),
                               edgecolor="none", linewidth=0, zorder=bar.get_zorder(), label=bar.get_label())
            bar.remove()
            ax.add_patch(p)
            new.append(p)
    return new


def heatmap(M, ax=None, cmap=None, gap=0.08, radius=0.12, vmin=None, vmax=None, **kw):
    """Matrix as rounded cells with a hairline gap, coloured by the current sequential map. Returns a ScalarMappable for fig.colorbar.

    gap and radius are fractions of a cell. Use ax.imshow for large matrices (> ~40 × 40).
    """
    from matplotlib.patches import FancyBboxPatch
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    ax = ax or plt.gca()
    M = np.asarray(M, float)
    norm = Normalize(np.nanmin(M) if vmin is None else vmin, np.nanmax(M) if vmax is None else vmax)
    cmap = plt.get_cmap(cmap or mpl.rcParams["image.cmap"])
    nr, nc = M.shape
    for i in range(nr):
        for j in range(nc):
            ax.add_patch(FancyBboxPatch((j + gap / 2, nr - 1 - i + gap / 2), 1 - gap, 1 - gap,
                                        boxstyle=f"round,pad=0,rounding_size={radius}",
                                        facecolor=cmap(norm(M[i, j])), edgecolor="none", linewidth=0, **kw))
    ax.set(xlim=(0, nc), ylim=(0, nr), aspect="equal")
    ax.set_xticks(np.arange(nc) + 0.5)
    ax.set_yticks(np.arange(nr)[::-1] + 0.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    return ScalarMappable(norm=norm, cmap=cmap)


def legend_boxed(ax=None, loc="best", **kw):
    """Legend inside the axes, in a rounded hairline box, placed where it covers the least data (matplotlib's loc="best").

    Use when direct labels are not possible (bars, scatter). Pass loc="upper right" etc. to pin it.
    """
    ax = ax or plt.gca()
    leg = ax.legend(loc=loc, frameon=True, fancybox=True, borderpad=0.7, **kw)
    fr = leg.get_frame()
    fr.set_facecolor(mpl.rcParams["axes.facecolor"])
    fr.set_edgecolor(mpl.rcParams["grid.color"])
    fr.set_linewidth(mpl.rcParams["axes.linewidth"])
    fr.set_alpha(1)
    fr.set_boxstyle("round,pad=0.5,rounding_size=0.6")
    return leg


def save(fig, path, formats=("pdf", "svg"), **kwargs):
    """Write fig as PDF (Type 42 fonts, editable) and SVG (text kept as text). Returns the paths written.

    `path` is used without extension: save(fig, "figures/fig1a") → fig1a.pdf, fig1a.svg.
    Never rescale after export; size the figure with labviz.figure() instead.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for f in formats:
        p = path.with_suffix(f".{f}")
        fig.savefig(p, format=f, **kwargs)
        out.append(p)
    return out
