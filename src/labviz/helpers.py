"""Small helpers that encode the rules: panel labels, direct labels, saving."""
import re
import string
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from .annotations import annotate


def panel_labels(fig=None, axes=None, labels=None, dx=None, dy=None, **text_kw):
    """Bold lower-case a, b, c … at the top-left of each axes (Nature style).

    By default each label sits left of the y tick labels and axis label, with its top level with the top
    of the title, so it never overlaps them. Call it after setting titles and labels. dx/dy override the
    position as offsets in points from the axes' top-left corner.
    """
    fig = fig or plt.gcf()
    axes = list(axes) if axes is not None else [a for a in fig.axes if a.get_label() != "<colorbar>"]
    labels = labels or string.ascii_lowercase
    size = text_kw.pop("fontsize", mpl.rcParams["axes.labelsize"])
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    pt = 72 / fig.dpi
    out = []
    for ax, lab in zip(axes, labels):
        tight = ax.get_tightbbox(renderer)
        x = (tight.x0 - ax.bbox.x0) * pt - size * 0.8 if dx is None else dx
        y = (tight.y1 - ax.bbox.y1) * pt if dy is None else dy
        out.append(ax.annotate(lab, xy=(0, 1), xycoords="axes fraction", xytext=(x, y), textcoords="offset points",
                               ha="right" if dx is None else "left", va="top", fontweight="bold", fontsize=size,
                               annotation_clip=False, **text_kw))
    _space_markers(fig)
    _replace_legends(fig)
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
    half = fs * 0.6 * fig.dpi / 72
    ys = _spread(disp[order], minsep, ax.bbox.y0 + half, ax.bbox.y1 - half)
    out = []
    for k, i in enumerate(order):
        l, x, y = ends[i]
        ydata = ax.transData.inverted().transform((0, ys[k]))[1]
        name = l.get_label().upper() if mode == "bauhaus" else l.get_label()
        label_pad = pad
        if not samples and l.get_marker() not in ("", "None", None, " "):
            label_pad += l.get_markersize() / 2  # clear the end marker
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


def _spread(targets, minsep, lo=-np.inf, hi=np.inf):
    """Positions for labels with sorted targets: at least minsep apart, inside [lo, hi] when they fit,
    and as close to their targets as possible. Labels that would overlap are merged into a group,
    and each group is centred on the mean of its targets."""
    groups = []  # [start, members]
    for t in targets:
        groups.append([t, [t]])
        while True:
            g = groups[-1]
            n = len(g[1])
            g[0] = np.mean([m - k * minsep for k, m in enumerate(g[1])])
            g[0] = max(min(g[0], hi - (n - 1) * minsep), lo)
            if len(groups) > 1 and groups[-2][0] + len(groups[-2][1]) * minsep > g[0]:
                prev = groups.pop(-2)
                g[1] = prev[1] + g[1]
                continue
            break
    return np.array([start + k * minsep for start, members in groups for k in range(len(members))])


def despine(ax=None, left=False, bottom=False):
    """Remove further spines, e.g. despine(ax, left=True) for bar charts where the grid carries the values."""
    ax = ax or plt.gca()
    for side, axis, off in (("left", ax.yaxis, left), ("bottom", ax.xaxis, bottom)):
        if off:
            ax.spines[side].set_visible(False)
            axis.set_tick_params(length=0)


class _RoundedBar(mpl.patches.Patch):
    """A bar whose far end (away from the baseline) has rounded corners of a fixed size in points.

    The outline is built in display space at draw time, so the corners stay circular whatever the
    axis limits, scale or export dpi."""

    def __init__(self, bar, radius, vertical):
        super().__init__()
        self.update_from(bar)
        self.set_zorder(bar.get_zorder())
        self.set_label(bar.get_label())
        self._rect = (*bar.get_xy(), bar.get_width(), bar.get_height())
        self._radius = radius
        self._vertical = vertical

    def get_transform(self):
        return mpl.transforms.IdentityTransform()

    def get_path(self):
        from matplotlib.path import Path
        x, y, w, h = self._rect
        (ax0, ay0), (ax1, ay1) = self.axes.transData.transform([(x, y), (x + w, y + h)])
        if not self._vertical:  # work as if vertical: swap the roles of x and y, then swap back
            ax0, ay0, ax1, ay1 = ay0, ax0, ay1, ax1
        lo, hi = sorted((ax0, ax1))
        base, end = ay0, ay1
        d = 1 if end >= base else -1
        r = min(self._radius * self.figure.dpi / 72, (hi - lo) / 2, abs(end - base))
        k = 0.5523 * r  # cubic Bézier approximation of a quarter circle
        pts = [(lo, base), (lo, end - d * r), (lo, end - d * r + d * k), (lo + r - k, end), (lo + r, end),
               (hi - r, end), (hi - r + k, end), (hi, end - d * r + d * k), (hi, end - d * r), (hi, base), (lo, base)]
        codes = [Path.MOVETO, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
                 Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CLOSEPOLY]
        if not self._vertical:
            pts = [(py, px) for px, py in pts]
        return Path(pts, codes)


def round_bars(ax=None, radius=None):
    """Round the outer corners of every bar on the axes; the baseline end stays square.

    radius is in points; the default follows the mode's line width (1.75 pt on paper, 4.2 pt on slides).
    It shrinks for bars narrower or shorter than two radii. Works for bar() and barh(), negative values
    and log axes. Returns the new patches.
    """
    ax = ax or plt.gca()
    r = radius if radius is not None else mpl.rcParams["lines.linewidth"] * 1.4
    new = []
    for cont in list(ax.containers):
        vertical = getattr(cont, "orientation", "vertical") != "horizontal"
        for bar in cont:
            if not isinstance(bar, mpl.patches.Rectangle) or bar.axes is None:
                continue
            p = _RoundedBar(bar, r, vertical)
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
    ax.yaxis.set_ticks_position("left")  # row labels stay beside their rows, also in economist mode
    for t in ax.get_yticklabels():
        t.set_va("center_baseline")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    return ScalarMappable(norm=norm, cmap=cmap)


_LEGEND_SPOTS = ["upper right", "upper left", "lower right", "lower left",
                 "center right", "center left", "upper center", "lower center"]


def _inside(xy, box):
    return len(xy) > 0 and bool(((xy[:, 0] >= box.x0) & (xy[:, 0] <= box.x1) & (xy[:, 1] >= box.y0) & (xy[:, 1] <= box.y1)).any())


def _covers_data(ax, box):
    """True if box (display coordinates) covers a data point, a line, a bar or a filled band."""
    box = box.padded(ax.figure.dpi / 72 * 2)
    grid = np.array([(x, y) for x in np.linspace(box.x0, box.x1, 7) for y in np.linspace(box.y0, box.y1, 5)])
    for l in ax.lines:
        if not l.get_visible() or len(l.get_xdata()) == 0:
            continue
        xy = l.get_transform().transform(np.column_stack([l.get_xdata(), l.get_ydata()]).astype(float))
        xy = xy[np.isfinite(xy).all(axis=1)]
        if len(xy) > 1 and l.get_linestyle() not in ("None", "", " "):
            # add points every 3 px along each segment so a line crossing the box is caught
            steps = np.maximum(1, (np.hypot(*np.diff(xy, axis=0).T) / 3).astype(int))
            xy = np.vstack([np.linspace(a, b, n, endpoint=False) for a, b, n in zip(xy[:-1], xy[1:], steps)] + [xy[-1:]])
        if _inside(xy, box):
            return True
    for c in ax.collections:
        if not c.get_visible():
            continue
        offsets = c.get_offsets()
        if isinstance(c, mpl.collections.PathCollection) and len(offsets):  # scatter
            if _inside(c.get_offset_transform().transform(offsets), box):
                return True
            continue
        for path in c.get_paths():  # bands, violins, line collections
            path = path.transformed(c.get_transform())
            if path.intersects_bbox(box) or path.contains_points(grid).any():
                return True
    return any(p.get_visible() and p.get_window_extent().overlaps(box) for p in ax.patches)


def _raise_top(ax, factor):
    """Extend the y-limit upward by factor of the current span, in the axis's own scale (linear or log)."""
    scale = ax.yaxis.get_transform()
    lo, hi = scale.transform(ax.get_ylim())
    ax.set_ylim(ax.get_ylim()[0], scale.inverted().transform(lo + (hi - lo) * factor))


def legend_boxed(ax=None, loc="best", headroom=True, **kw):
    """Legend inside the axes in a hairline box, placed where it covers no data.

    With loc="best" the corners and edge centres are tried in turn, checking the legend box against
    every point, line, bar and filled band. If none is clear and headroom=True, the upper y-limit is
    raised in 4 % steps until the legend fits above the data in the less crowded upper corner. If that
    would take more than a 20 % raise, the legend goes outside the axes on the right instead. A pinned
    upper location gets the same treatment; a pinned lower location is left where it is.
    Call it after plotting and after setting limits. panel_labels() and save() place it again, because
    they can change the layout. Pass loc="upper right" etc. to pin it.
    """
    ax = ax or plt.gca()
    _texture_scatter(ax)
    leg = ax.legend(loc="upper right" if loc == "best" else loc, frameon=True, fancybox=True, borderpad=0.7, **kw)
    fr = leg.get_frame()
    fr.set_facecolor(mpl.rcParams["figure.facecolor"])
    fr.set_edgecolor(mpl.rcParams["grid.color"])
    fr.set_linewidth(mpl.rcParams["axes.linewidth"])
    fr.set_alpha(1)
    # pad=0 keeps the frame on the legend's own box (borderpad gives the inner space), so the frame
    # never extends past the axes edge.
    fr.set_boxstyle("square,pad=0" if _archive() else "round,pad=0,rounding_size=0.6")
    if _archive():
        fr.set_edgecolor(mpl.rcParams["axes.edgecolor"])
    leg._labviz = dict(loc=loc, headroom=headroom, ylim=ax.get_ylim())
    ax.figure.canvas.draw()
    return _place_legend(ax, leg)


def _space_markers(fig, spacing=None):
    """Space the markers on dense lines (more than 12 points with a connecting line) by distance, so a
    fitted curve gets evenly spaced marks instead of a string of beads. Point-only plots keep every marker."""
    from .theme import MARK_SPACING
    for ax in fig.axes:
        for l in ax.get_lines():
            if (l.get_marker() not in ("", "None", None, " ") and l.get_linestyle() not in ("None", "", " ")
                    and len(l.get_xdata()) > 12 and l.get_markevery() is None):
                l.set_markevery(spacing or MARK_SPACING)


# Print mode tells scatter series apart by marker, since every series is ink: filled circle, hollow
# circle, filled triangle, hollow square.
_PRINT_SCATTER = [("o", True), ("o", False), ("^", True), ("s", False)]


def _texture_scatter(ax):
    """In print mode, give each labelled scatter series its own marker. ax.scatter() ignores the markers in
    the style cycle, so this runs from legend_boxed() (before the legend copies the markers) and save()."""
    if _mode() != "print":
        return
    from matplotlib.markers import MarkerStyle
    ink, paper = mpl.rcParams["text.color"], mpl.rcParams["figure.facecolor"]
    series = [c for c in ax.collections if isinstance(c, mpl.collections.PathCollection)
              and len(c.get_offsets()) and not c.get_label().startswith("_")]
    for c, (marker, filled) in zip(series, _PRINT_SCATTER * len(series)):
        style = MarkerStyle(marker)
        c.set_paths([style.get_path().transformed(style.get_transform())])
        c.set_edgecolor(ink)
        c.set_linewidth(0.6)
        c.set_facecolor(ink if filled else paper)


def _replace_legends(fig):
    """Place boxed legends again after something changed the layout (panel labels, a colorbar)."""
    fig.canvas.draw()
    for ax in fig.axes:
        leg = ax.get_legend()
        if leg is not None and hasattr(leg, "_labviz"):
            ax.set_ylim(leg._labviz["ylim"])
            _place_legend(ax, leg)


def _place_legend(ax, leg):
    loc, headroom = leg._labviz["loc"], leg._labviz["headroom"]
    renderer = ax.figure.canvas.get_renderer()
    covered = lambda: _covers_data(ax, leg.get_window_extent(renderer))
    leg.set_bbox_to_anchor(None)
    leg.set_frame_on(True)
    if loc == "best":
        for spot in _LEGEND_SPOTS:
            leg.set_loc(spot)
            if not covered():
                return leg
    if not headroom or not covered():
        return leg
    if loc == "best":
        # No clear spot: use the upper corner that needs the smaller raise.
        lim, steps = ax.get_ylim(), {}
        for spot in ("upper right", "upper left"):
            leg.set_loc(spot)
            n = 0
            while covered() and n < 40:
                _raise_top(ax, 1.04)
                n += 1
            steps[spot] = n
            ax.set_ylim(lim)
        if min(steps.values()) > 5:
            return _legend_outside(ax, leg)
        leg.set_loc(min(steps, key=steps.get))
    elif "upper" not in loc:
        return leg  # raising the top cannot clear a legend pinned lower down; keep the user's choice
    lim = ax.get_ylim()
    for _ in range(5):  # at most a 20 % raise
        if not covered():
            return leg
        _raise_top(ax, 1.04)
    if covered():
        ax.set_ylim(lim)
        return _legend_outside(ax, leg)
    return leg


def _legend_outside(ax, leg):
    """Clearing the data would need more than a 20 % raise and squash the plot: put the legend outside,
    to the right of the axes. The layout engine makes room for it."""
    leg.set_loc("center left")
    leg.set_bbox_to_anchor((1.02, 0.5), transform=ax.transAxes)
    leg.set_frame_on(False)
    return leg


def _archive():
    from .theme import CURRENT
    return CURRENT["mode"] == "archive"


_KEEP_CASE = re.compile(r"(\$[^$]*\$|\([^)]*\)|(?<=\d) ?[µA-Za-z]+|\bpH\b)")


def _upper(text):
    """Capitals for labels, leaving units alone: math ($...$), text in parentheses and a word right after
    a number, and "pH", keep their case. "Inhibitor (nM)" becomes "INHIBITOR (nM)" and "50 nM" stays, because NM
    would be a different unit."""
    out, last = [], 0
    for m in _KEEP_CASE.finditer(text):
        out += [text[last:m.start()].upper(), m.group()]
        last = m.end()
    return ("".join(out) + text[last:].upper()).replace("Μ", "µ")  # str.upper() turns the micro sign into capital Mu


def caps(fig=None):
    """Set every title, axis label, tick label and legend entry in the figure in capitals (archive mode).
    Units keep their case; see _upper()."""
    fig = fig or plt.gcf()
    up = _upper
    for t in fig.texts:
        t.set_text(up(t.get_text()))
    for ax in fig.axes:
        for loc in ("left", "center", "right"):  # get_title() alone reads only the centre title
            if ax.get_title(loc=loc):
                ax.set_title(up(ax.get_title(loc=loc)), loc=loc)
        ax.set_xlabel(up(ax.get_xlabel()))
        ax.set_ylabel(up(ax.get_ylabel()))
        for axis, lim, set_lim in ((ax.xaxis, ax.get_xlim(), ax.set_xlim), (ax.yaxis, ax.get_ylim(), ax.set_ylim)):
            labels = [t.get_text() for t in axis.get_ticklabels()]
            if isinstance(axis.get_major_formatter(), mpl.ticker.ScalarFormatter) or [up(l) for l in labels] == labels:
                continue
            # set_ticks() fixes the tick positions and would widen the view to off-screen ticks; keep the limits.
            axis.set_ticks(axis.get_ticklocs(), [up(l) for l in labels])
            set_lim(lim)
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
    minsep = fs * 1.4 * fig.dpi / 72
    half = fs * 0.6 * fig.dpi / 72
    ys = _spread(disp[order], minsep, ax.bbox.y0 + half, ax.bbox.y1 - half)
    x_right = ax.get_xlim()[1]
    out = []
    for k, i in enumerate(order):
        lab, x, y, col = items[i]
        y_lab = ax.transData.inverted().transform((0, ys[k]))[1]
        ax.plot([x], [y], "o", ms=3, color=col, clip_on=False, zorder=5, label="_callout")
        out.append(ax.annotate(_upper(lab) if _archive() else lab, xy=(x_right, y_lab), xytext=(gap + pad, 0),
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
            out.append(ax.annotate(_upper(label) if _archive() else label, xy=(x, 1), xycoords=("data", "axes fraction"),
                                   xytext=(3, -3), textcoords="offset points", ha="left", va="top", fontsize=fs, color=muted))
    if y is not None:
        out.append(ax.axhline(y, color=ink, lw=hair, ls=(0, (4, 3)), zorder=1.5, **kw))
        if label and x is None:
            out.append(ax.annotate(_upper(label) if _archive() else label, xy=(0, y), xycoords=("axes fraction", "data"),
                                   xytext=(4, 3), textcoords="offset points", ha="left", va="bottom", fontsize=fs, color=muted))
    return out


def _mode():
    from .theme import CURRENT
    return CURRENT["mode"]


def subtitle(ax=None, text="", **kw):
    """Grey subtitle under the title (units live here in economist / swiss / rams). Returns the Text."""
    ax = ax or plt.gca()
    fs = mpl.rcParams["xtick.labelsize"]
    _raise_title(ax, fs * 1.6)
    return ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(0, fs * 0.9), textcoords="offset points",
                       ha="left", va="bottom", fontsize=fs, color=mpl.rcParams["axes.edgecolor"] if _mode() == "print" else _muted(), **kw)


def _raise_title(ax, extra):
    """Move the title up by extra points, keeping its text. get_title() alone reads the centre title,
    which is empty when axes.titlelocation is "left"."""
    loc = mpl.rcParams["axes.titlelocation"]
    ax.set_title(ax.get_title(loc=loc), loc=loc, pad=mpl.rcParams["axes.titlepad"] + extra)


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
    _raise_title(ax, fs * 1.6)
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
        x += (t.get_window_extent().width + (16 + fs * 1.2) * fig.dpi / 72) / axw  # text offset and gap are in points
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
    # Outside the plot area, so data running to the right edge never passes under a label.
    ax.tick_params(axis="y", length=0, pad=mpl.rcParams["ytick.major.pad"])
    for t in ax.get_yticklabels():
        t.set_va("bottom")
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
    Before writing it prepares the figure: capitals in archive mode (labviz.caps), one marker per scatter
    series in print mode, evenly spaced markers on dense lines, and boxed legends placed again for the final layout. fig.savefig() skips these steps.
    Never rescale after export; size the figure with labviz.figure() instead.
    """
    from .theme import CURRENT
    if CURRENT["mode"] == "archive":
        caps(fig)
    for ax in fig.axes:
        _texture_scatter(ax)
    _space_markers(fig)
    _replace_legends(fig)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for f in formats:
        p = path.with_suffix(f".{f}")
        fig.savefig(p, format=f, **kwargs)
        out.append(p)
    return out
