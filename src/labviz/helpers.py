"""Small helpers that encode the rules: panel labels, direct labels, saving."""
import string
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from .annotations import annotate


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


def label_lines(ax=None, pad=4, fontsize=None, weight="semibold", samples=False, **text_kw):
    """Write each line's label at its right-hand end in its own colour, instead of a legend.

    Labels are nudged apart vertically when they would collide. Lines whose label starts with "_" are skipped.
    samples=True (Bertin print mode) draws a short sample of the line's texture before each name and sets the
    name in ink. In the historical modes the label weight follows the mode (regular for rams/print, caps for bauhaus).
    """
    mode = _mode()
    if mode in ("rams", "print", "economist"):
        weight = "normal"
    if mode == "print":
        samples = True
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
    if not ends:
        return []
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
        name = l.get_label().upper() if mode == "bauhaus" else l.get_label()
        label_pad = pad
        if mode == "economist":
            # Reserve the rendered right tick-label column, including long values.
            tick_right = max((t.get_window_extent().x1 for t in ax.get_yticklabels()
                              if t.get_visible()), default=ax.bbox.x1)
            endpoint = ax.transData.transform((x, ydata))[0]
            label_pad = max(pad, (tick_right - endpoint) * 72 / fig.dpi + pad)
        if samples:
            from matplotlib.transforms import offset_copy
            ax.annotate("", xy=(x, ydata), xytext=(pad + 14, 0), textcoords="offset points", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", lw=l.get_linewidth(), ls=l.get_linestyle(), color=l.get_color(), shrinkA=0, shrinkB=0))
            if l.get_marker() not in ("", "None", None):
                tr = offset_copy(ax.transData, fig=ax.figure, x=pad + 7, y=0, units="points")
                ax.plot([x], [ydata], marker=l.get_marker(), ms=l.get_markersize(), mfc=l.get_markerfacecolor(), mec=l.get_markeredgecolor(),
                        mew=l.get_markeredgewidth() or 0.8, ls="", color=l.get_color(), transform=tr, clip_on=False, label="_sample")
        out.append(annotate(name, xy=(x, ydata), ax=ax, xytext=(label_pad + (18 if samples else 0), 0), textcoords="offset points",
                               ha="left", va="center", color=mpl.rcParams["text.color"] if samples else l.get_color(), fontsize=fs, fontweight=weight,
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


def legend_boxed(ax=None, loc="best", headroom=True, **kw):
    """Legend inside the axes, in a rounded hairline box, placed where it covers the least data (matplotlib's loc="best").

    If every corner would still cover data and headroom=True, the y-limit is raised until the legend clears it.
    Use when direct labels are not possible (bars, scatter). Pass loc="upper right" etc. to pin it.
    """
    ax = ax or plt.gca()
    leg = ax.legend(loc=loc, frameon=True, fancybox=True, borderpad=0.7, **kw)
    fr = leg.get_frame()
    fr.set_facecolor(mpl.rcParams["figure.facecolor"])
    fr.set_edgecolor(mpl.rcParams["grid.color"])
    fr.set_linewidth(mpl.rcParams["axes.linewidth"])
    fr.set_alpha(1)
    fr.set_boxstyle("square,pad=0.5" if _archive() else "round,pad=0.5,rounding_size=0.6")
    if _archive():
        fr.set_edgecolor(mpl.rcParams["axes.edgecolor"])
    if headroom:
        for _ in range(6):
            ax.figure.canvas.draw()
            lb = leg.get_window_extent()
            hit = False
            for a in list(ax.patches) + list(ax.lines) + list(ax.collections):
                try:
                    bb = a.get_window_extent()
                except Exception:
                    continue
                if bb.width and bb.height and lb.overlaps(bb):
                    hit = True
                    break
            if not hit:
                break
            lo, hi = ax.get_ylim()
            ax.set_ylim(lo, lo + (hi - lo) * 1.15)
    return leg


def _archive():
    from .theme import CURRENT
    return CURRENT["mode"] == "archive"


def caps(fig=None):
    """Set every title, axis label, tick label and legend entry in the figure in capitals (archive mode).
    Math text ($...$) is left alone."""
    fig = fig or plt.gcf()
    up = lambda s: s if "$" in s else s.upper().replace("Μ", "µ")  # keep micro sign; str.upper() turns it into capital Mu
    for t in fig.texts:
        t.set_text(up(t.get_text()))
    for ax in fig.axes:
        ax.set_title(up(ax.get_title()))
        ax.set_xlabel(up(ax.get_xlabel()))
        ax.set_ylabel(up(ax.get_ylabel()))
        for axis in (ax.xaxis, ax.yaxis):
            labels = [t.get_text() for t in axis.get_ticklabels()]
            if any(labels) and not isinstance(axis.get_major_formatter(), mpl.ticker.ScalarFormatter):
                axis.set_ticks(axis.get_ticklocs(), [up(l) for l in labels])
        for t in ax.texts:
            t.set_text(up(t.get_text()))
        if ax.get_legend():
            for t in ax.get_legend().get_texts():
                t.set_text(up(t.get_text()))
    return fig


def callout(ax=None, pad=6, gap=10, fontsize=None, **text_kw):
    """Archive-style labels: a dot at each line's last point, a straight hairline leader to the right margin, the
    name in capitals. Labels are spread vertically so they never collide. Replaces the legend.
    Lines whose label starts with "_" are skipped. Works on scatter collections' labels too if they have one.
    """
    ax = ax or plt.gca()
    fig = ax.figure
    fig.canvas.draw()
    fs = fontsize or mpl.rcParams["legend.fontsize"]
    hair = mpl.rcParams["axes.linewidth"]
    ink = mpl.rcParams["text.color"]
    items = []
    for l in ax.get_lines():
        if l.get_label().startswith("_"):
            continue
        x, y = np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float)
        ok = np.isfinite(x) & np.isfinite(y)
        if ok.any():
            i = np.flatnonzero(ok)[-1]
            items.append((l.get_label(), x[i], y[i], l.get_color()))
    for c in ax.collections:
        lab = c.get_label()
        if lab.startswith("_") or not len(c.get_offsets()):
            continue
        off = np.asarray(c.get_offsets())
        i = int(np.argmax(off[:, 0]))
        fc = c.get_facecolor()
        items.append((lab, off[i, 0], off[i, 1], fc[0] if len(fc) else ink))
    if not items:
        return []
    disp = np.array([ax.transData.transform((x, y))[1] for _, x, y, _ in items])
    order = np.argsort(disp)
    ys = disp[order].copy()
    minsep = fs * 1.4 * fig.dpi / 72
    for k in range(1, len(ys)):
        ys[k] = max(ys[k], ys[k - 1] + minsep)
    x_right = ax.get_xlim()[1]
    out = []
    for k, i in enumerate(order):
        lab, x, y, col = items[i]
        y_lab = ax.transData.inverted().transform((0, ys[k]))[1]
        ax.plot([x], [y], "o", ms=3, color=col, clip_on=False, zorder=5, label="_callout")
        out.append(ax.annotate(lab.upper() if _archive() else lab, xy=(x_right, y_lab), xytext=(gap + pad, 0),
                               textcoords="offset points", ha="left", va="center", fontsize=fs, color=ink,
                               annotation_clip=False, **text_kw))
        # straight leader from the point to the label
        ax.plot([x, x_right], [y, y_lab], color=ink, lw=hair, clip_on=False, zorder=4, label="_leader", solid_capstyle="butt")
    if ax.get_legend():
        ax.get_legend().remove()
    return out


def refline(ax=None, x=None, y=None, label=None, **kw):
    """Dashed hairline construction line at x and/or y, with an optional small capital label at its start."""
    ax = ax or plt.gca()
    hair = mpl.rcParams["axes.linewidth"]
    ink = mpl.rcParams["text.color"]
    muted = "#6e6a62" if _archive() else mpl.rcParams["axes.edgecolor"]
    fs = mpl.rcParams["xtick.labelsize"] * 0.9
    out = []
    if x is not None:
        out.append(ax.axvline(x, color=ink, lw=hair, ls=(0, (4, 3)), zorder=1.5, **kw))
        if label:
            out.append(ax.annotate(label.upper() if _archive() else label, xy=(x, 1), xycoords=("data", "axes fraction"),
                                   xytext=(3, -3), textcoords="offset points", ha="left", va="top", fontsize=fs, color=muted))
    if y is not None:
        out.append(ax.axhline(y, color=ink, lw=hair, ls=(0, (4, 3)), zorder=1.5, **kw))
        if label and x is None:
            out.append(ax.annotate(label.upper() if _archive() else label, xy=(0, y), xycoords=("axes fraction", "data"),
                                   xytext=(4, 3), textcoords="offset points", ha="left", va="bottom", fontsize=fs, color=muted))
    return out


def _mode():
    from .theme import CURRENT
    return CURRENT["mode"]


def subtitle(ax=None, text="", **kw):
    """Grey subtitle under the title (units live here in economist / swiss / rams). Returns the Text."""
    ax = ax or plt.gca()
    fs = mpl.rcParams["xtick.labelsize"]
    ax.set_title(ax.get_title(), pad=mpl.rcParams["axes.titlepad"] + fs * 1.6)
    return ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(0, fs * 0.9), textcoords="offset points",
                       ha="left", va="bottom", fontsize=fs, color=mpl.rcParams["axes.edgecolor"] if _mode() == "print" else _muted(), **kw)


def _muted():
    from .theme import COLOURS, CURRENT
    return COLOURS[CURRENT["mode"]]["muted"]


def key_row(ax=None, items=None, y=None):
    """Economist key: a row of swatch + name under the subtitle, in drawing order. Replaces the legend."""
    ax = ax or plt.gca()
    y = 1 if y is None else y
    handles, labels = ax.get_legend_handles_labels()
    if items is None:
        items = [(l, h.get_color() if hasattr(h, "get_color") else h.get_facecolor()) for h, l in zip(handles, labels) if not l.startswith("_")]
    fs = mpl.rcParams["legend.fontsize"]
    ax.set_title(ax.get_title(), pad=mpl.rcParams["axes.titlepad"] + fs * 1.6)
    x = 0.0
    fig = ax.figure
    fig.canvas.draw()
    axw = ax.get_window_extent().width
    out = []
    for name, col in items:
        sw = ax.annotate("", xy=(x, y), xycoords="axes fraction", xytext=(12, 0), textcoords="offset points",
                         arrowprops=dict(arrowstyle="-", lw=3, color=col, shrinkA=0, shrinkB=0), annotation_clip=False)
        t = ax.annotate(name, xy=(x, y), xycoords="axes fraction", xytext=(16, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=fs, annotation_clip=False)
        fig.canvas.draw()
        x += (t.get_window_extent().width + 16 + fs * 1.2) / axw
        out.append(t)
    if ax.get_legend():
        ax.get_legend().remove()
    return out


def source(fig=None, text="Source: group data", **kw):
    """Small grey source line at the bottom-left of the figure (economist)."""
    fig = fig or plt.gcf()
    return fig.text(0.01, 0.005, text, ha="left", va="bottom", fontsize=mpl.rcParams["xtick.labelsize"] * 0.85, color=_muted(), **kw)


def right_labels(ax=None):
    """Economist axis: y tick labels on the right, sitting just above their gridline, no y spine or ticks.
    use(mode="economist") calls this for you through figure(); call it yourself for axes made another way."""
    ax = ax or plt.gca()
    ax.yaxis.tick_right()
    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=-2)
    for t in ax.get_yticklabels():
        t.set_va("bottom")
        t.set_ha("right")
    return ax


def hatch_bars(ax=None, hatches=(None, "////", "\\\\\\\\", "....")):
    """Bertin print mode: bar containers get solid, 45°, 135°, dotted textures in order. Also usable on any patches."""
    ax = ax or plt.gca()
    mpl.rcParams["hatch.linewidth"] = 0.6
    for k, cont in enumerate(ax.containers):
        hatch = hatches[k % len(hatches)]
        for bar in cont:
            bar.set_edgecolor(mpl.rcParams["text.color"])
            bar.set_linewidth(0.6)
            if hatch:
                bar.set_facecolor(mpl.rcParams["figure.facecolor"])
                bar.set_hatch(hatch)
            else:
                bar.set_facecolor(mpl.rcParams["text.color"])
    return ax


def module_grid(fig=None, step_pt=8, alpha=0.06):
    """Swiss: the 8 pt module drawn under the whole figure at 6 % black. Exported with the figure."""
    fig = fig or plt.gcf()
    w, hgt = fig.get_size_inches() * 72
    ax = fig.add_axes([0, 0, 1, 1], zorder=-10)
    ax.set_axis_off()
    ax.set_xlim(0, w); ax.set_ylim(0, hgt)
    xs = np.arange(0, w + step_pt, step_pt); ys = np.arange(0, hgt + step_pt, step_pt)
    ax.vlines(xs, 0, hgt, color="black", alpha=alpha, lw=0.4)
    ax.hlines(ys, 0, w, color="black", alpha=alpha, lw=0.4)
    return ax


def stipple_band(ax, x, lo, hi, color=None, density=0.9):
    """Mid-century: uncertainty as a dotted (stippled) band in the key colour instead of a translucent fill."""
    ax = ax or plt.gca()
    color = color or mpl.rcParams["axes.prop_cycle"].by_key()["color"][0]
    mpl.rcParams["hatch.linewidth"] = density
    mpl.rcParams["hatch.color"] = color
    return ax.fill_between(x, lo, hi, facecolor="none", edgecolor=color, hatch="....", linewidth=0)


def print_shadow(ax=None, dx=1.2, dy=-0.8, alpha=0.35):
    """Mid-century: a faint offset copy under each line, like misregistered plates. dx, dy in points."""
    from matplotlib.transforms import offset_copy
    ax = ax or plt.gca()
    out = []
    for l in list(ax.get_lines()):
        if l.get_label().startswith("_"):
            continue
        tr = offset_copy(ax.transData, fig=ax.figure, x=dx, y=dy, units="points")
        sh, = ax.plot(l.get_xdata(), l.get_ydata(), color=l.get_color(), lw=l.get_linewidth(), alpha=alpha, transform=tr,
                      zorder=l.get_zorder() - 0.1, label="_shadow")
        out.append(sh)
    return out


def save(fig, path, formats=("pdf", "svg"), **kwargs):
    """Write fig as PDF (Type 42 fonts, editable) and SVG (text kept as text). Returns the paths written.

    `path` is used without extension: save(fig, "figures/fig1a") → fig1a.pdf, fig1a.svg.
    In archive mode all titles, labels and tick labels are set in capitals first (labviz.caps).
    Never rescale after export; size the figure with labviz.figure() instead.
    """
    from .theme import CURRENT
    if CURRENT["mode"] == "archive":
        caps(fig)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for f in formats:
        p = path.with_suffix(f".{f}")
        fig.savefig(p, format=f, **kwargs)
        out.append(p)
    return out
