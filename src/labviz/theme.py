"""Modes, sizes and rcParams. `use()` sets them globally; `theme()` scopes them to a block."""
import contextlib
import warnings

import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler

from .palettes import DEFAULT, GREYS, palette, accent, sequential, diverging
from .fonts import register_fonts

MM = 1 / 25.4
# Nature: 89 mm single column, 183 mm double; slides are 16:9 at 13.33 × 7.5 in (1920 × 1080 @ 144 dpi)
WIDTHS = {"single": 89 * MM, "onehalf": 120 * MM, "double": 183 * MM, "slide": 13.333, "halfslide": 6.4}

# Colour roles per mode. paper/bg is what colours are tuned against; figures always export with a transparent background.
COLOURS = {
    "paper":  dict(paper="#ffffff", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
    "slides": dict(paper="#ffffff", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
    "dark":   dict(paper="#0f172a", ink="#f2efe8", muted="#a8a49c", spine="#6b7280", grid="#1e293b"),
    "print":  dict(paper="#ffffff", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
    # 1970s technical-report look: cream paper, one accent, greys, hairline box. See README § archive.
    "archive": dict(paper="#F7F5EE", ink="#1c1a17", muted="#6e6a62", spine="#1c1a17", grid="#dcd7cb"),
    # style-sheet modes (see design-corner/*.html)
    "economist":  dict(paper="#ffffff", ink="#121212", muted="#555555", spine="#121212", grid="#c8c8c8"),
    "rams":       dict(paper="#ffffff", ink="#1e1e1e", muted="#777777", spine="#1e1e1e", grid="#e6e6e6"),
    "swiss":      dict(paper="#ffffff", ink="#111111", muted="#666666", spine="#111111", grid="#c8c8c8"),
    "bauhaus":    dict(paper="#ffffff", ink="#111111", muted="#555555", spine="#111111", grid="#dddddd"),
    "midcentury": dict(paper="#ffffff", ink="#3B322C", muted="#7A6E66", spine="#3B322C", grid="#e1d9cc"),
}
ARCHIVE_GREYS = ["#5b5751", "#9a958b", "#c4bfb3"]
ARCHIVE_FONT = "Liberation Sans"
# fixed palettes of the historical styles
SWISS = ["#E63312", "#111111", "#666666", "#aaaaaa"]
BAUHAUS = ["#D8262C", "#1B4FA3", "#F2B705", "#111111"]
MIDCENTURY = ["#B5482F", "#2E6E6A", "#C99A2E", "#7A6E66"]
HELVETICA_MODES = ("archive", "rams", "swiss", "bauhaus", "print")

# what use() last applied; helpers read it to adapt (caps, leaders, square legend frames)
CURRENT = {"palette": None, "mode": "paper"}

# Type and stroke scale per mode (points)
_PAPER = dict(font=7, label=8, title=8, lw=1.25, axlw=0.6, tick=3, pad=2.5, marker=4, grid=0.5, cap=2, figsize=(WIDTHS["single"], WIDTHS["single"] * 0.618))
_SLIDE = dict(font=18, label=20, title=22, lw=3, axlw=1.2, tick=6, pad=6, marker=8, grid=1, cap=4, figsize=(WIDTHS["slide"], 7.5))
SCALES = {"paper": _PAPER, "slides": _SLIDE, "dark": _SLIDE, "print": _PAPER, "archive": _PAPER,
          "economist": _PAPER, "rams": _PAPER, "swiss": _PAPER, "bauhaus": _SLIDE, "midcentury": _PAPER}
MODES = tuple(SCALES)

LINESTYLES = ["-", "--", ":", "-."]
MARK_SPACING = 0.06  # minimum gap between markers, as a fraction of the axes diagonal
MARKERS = ["o", "s", "^", "D"]

_FONT_WARNED = set()
FALLBACK_FONTS = ["Helvetica", "Arial", "DejaVu Sans"]


def _check_font(font, strict=False):
    register_fonts()
    if strict:
        mpl.font_manager.findfont(font, fallback_to_default=False)
        return
    if font in _FONT_WARNED:
        return
    _FONT_WARNED.add(font)
    names = {f.name for f in mpl.font_manager.fontManager.ttflist}
    if font not in names:
        warnings.warn(
            f"labviz: font '{font}' is unavailable; falling back to {'/'.join(FALLBACK_FONTS)}. "
            "Use a bundled family or register custom files with font_manager.addfont().", stacklevel=3)


def _default_font(mode):
    return ARCHIVE_FONT if mode in HELVETICA_MODES else "Figtree"


def rc(palette_name=None, mode="paper", font=None):
    """The rcParams dict for a palette, mode and font, without applying it.

    font is any installed family name, e.g. "Arial" for a Nature submission. Sizes and weights are unchanged.
    Defaults to bundled Figtree, or Liberation Sans in the historical modes.
    """
    if mode not in SCALES:
        raise ValueError(f"mode must be one of {MODES}")
    register_fonts()
    palette_name = palette_name or DEFAULT
    font = font or _default_font(mode)
    c, s = COLOURS[mode], SCALES[mode]
    archive = mode == "archive"
    if mode == "print":
        # Bertin: texture, never hue. weight / hollow marks / dashes; hatch_bars() adds the area textures.
        # Markers on dense lines are spaced out at export (helpers._space_markers), not here: a markevery
        # in the cycle would also drop points from marker-only plots.
        cyc = (cycler(color=[c["ink"]] * 4) + cycler(linewidth=[s["lw"] * 1.8, s["lw"] * 0.7, s["lw"] * 0.7, s["lw"] * 0.7])
               + cycler(linestyle=["-", "-", "-", (0, (3, 2.5))]) + cycler(marker=["", "o", "|", ""])
               + cycler(markerfacecolor=["none", c["paper"], c["ink"], "none"]))
    elif archive:
        cyc = cycler(color=[accent(palette_name, c["paper"])] + ARCHIVE_GREYS) + cycler(linestyle=LINESTYLES)
    elif mode == "rams":
        from .palettes import signal, mix
        sig = signal(palette_name, c["paper"])
        cyc = cycler(color=[sig] + [mix(c["ink"], c["paper"], t) for t in (0.1, 0.38, 0.58)]) + cycler(linewidth=[s["lw"] * 1.4, s["lw"] * 0.7, s["lw"] * 0.7, s["lw"] * 0.7])
    elif mode == "swiss":
        cyc = cycler(color=SWISS) + cycler(linewidth=[s["lw"] * 1.6, s["lw"] * 0.9, s["lw"] * 0.9, s["lw"] * 0.9])
    elif mode == "bauhaus":
        cyc = cycler(color=BAUHAUS) + cycler(marker=["o", "s", "^", "."])
    elif mode == "midcentury":
        cyc = cycler(color=MIDCENTURY) + cycler(linewidth=[s["lw"] * 1.6, s["lw"], s["lw"], s["lw"]])
    else:
        cyc = cycler(color=palette(palette_name, background=c["paper"]))
    seq = _mode_sequential(palette_name, mode, c["paper"])
    diverging(palette_name, background=c["paper"])
    hair = 0.5 if archive else (0.45 if mode == "rams" else s["axlw"])
    spines_lb = mode not in ("economist", "swiss")
    grid_axis = {"archive": "y", "economist": "y", "swiss": "y", "paper": "y", "slides": "y", "dark": "y"}.get(mode, "none")
    return {
        # A list of families, not the "sans-serif" alias, so matplotlib falls back per glyph:
        # Figtree has no ≈ or superscript minus, and those come from DejaVu Sans instead of a box.
        "font.family": [font, "DejaVu Sans"] if font != "DejaVu Sans" else [font],
        "font.sans-serif": [font] + [f for f in FALLBACK_FONTS if f != font],
        "font.size": s["font"],
        "axes.titlesize": s["title"], "axes.labelsize": s["label"],
        "xtick.labelsize": s["font"], "ytick.labelsize": s["font"],
        "legend.fontsize": s["font"], "legend.title_fontsize": s["font"], "figure.titlesize": s["title"],
        "axes.titlelocation": "left", "axes.titleweight": "bold" if mode in ("archive", "economist", "swiss", "bauhaus", "rams") else "semibold", "axes.titlepad": s["pad"] * 3,
        "axes.labelpad": s["pad"] * 1.6,
        "axes.spines.top": archive, "axes.spines.right": archive,
        "axes.spines.left": spines_lb, "axes.spines.bottom": mode != "swiss",
        "axes.edgecolor": c["spine"], "axes.linewidth": hair,
        "axes.labelcolor": c["ink"], "text.color": c["ink"],
        "axes.facecolor": "none", "figure.facecolor": c["paper"], "savefig.facecolor": "none", "savefig.transparent": True,
        "axes.grid": grid_axis != "none", "axes.grid.axis": "both" if grid_axis == "both" else "y", "grid.color": c["grid"], "grid.linewidth": 0.3 if archive else s["grid"], "grid.linestyle": "-",
        "axes.axisbelow": True,
        "xtick.direction": "in" if archive else "out", "ytick.direction": "in" if archive else "out",
        "xtick.top": archive, "ytick.right": archive,
        "xtick.minor.visible": mode == "rams", "ytick.minor.visible": mode == "rams",
        "ytick.left": mode not in ("economist", "swiss"), "xtick.bottom": mode != "swiss",
        "xtick.color": c["spine"], "ytick.color": c["spine"], "xtick.labelcolor": c["ink"], "ytick.labelcolor": c["ink"],
        "xtick.major.size": s["tick"], "ytick.major.size": s["tick"],
        "xtick.major.width": hair, "ytick.major.width": hair,
        "xtick.major.pad": s["pad"], "ytick.major.pad": s["pad"],
        "xtick.minor.size": s["tick"] * 0.5, "ytick.minor.size": s["tick"] * 0.5, "xtick.minor.width": hair * 0.8, "ytick.minor.width": hair * 0.8,
        "lines.linewidth": s["lw"], "lines.markersize": s["marker"], "lines.markeredgewidth": 0.8 if mode == "print" else 0,
        "lines.solid_capstyle": "butt" if archive else "round", "lines.solid_joinstyle": "round",
        "lines.dashed_pattern": [6, 3], "lines.dotted_pattern": [1.5, 3], "lines.dashdot_pattern": [6, 3, 1.5, 3],
        "patch.linewidth": 0, "patch.force_edgecolor": False,
        "errorbar.capsize": s["cap"],
        "legend.frameon": False, "legend.handlelength": 1.4, "legend.handletextpad": 0.5, "legend.labelspacing": 0.35, "legend.borderaxespad": 0.2,
        "axes.prop_cycle": cyc,
        "image.cmap": seq.name if hasattr(seq, "name") else "gray_r",
        "image.aspect": "auto",
        "figure.figsize": s["figsize"], "figure.dpi": 120,
        "figure.constrained_layout.use": True,
        "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "axes.formatter.use_mathtext": True, "axes.formatter.limits": (-3, 4),
        "axes.unicode_minus": True,
    }


def _mode_sequential(palette_name, mode, paper):
    """Continuous ramp per mode: paper → the mode's key colour (palette-derived where the mode takes a palette)."""
    from .palettes import mix, signal
    from matplotlib.colors import LinearSegmentedColormap
    import matplotlib as mpl
    if mode in ("paper", "slides", "dark"):
        return sequential(palette_name, background=paper)
    if mode == "print":
        return mpl.colormaps["gray_r"]
    key = {"archive": lambda: accent(palette_name, paper), "rams": lambda: signal(palette_name, paper), "economist": lambda: palette(palette_name, background=paper)[0],
           "swiss": lambda: SWISS[0], "bauhaus": lambda: BAUHAUS[1], "midcentury": lambda: MIDCENTURY[1]}[mode]()
    cmap = LinearSegmentedColormap.from_list(f"{palette_name} {mode}", [mix(key, paper, 0.94), key], N=256)
    mpl.colormaps.register(cmap, name=cmap.name, force=True)
    return cmap


def use(palette_name=None, mode="paper", font=None, *, strict_fonts=False):
    """Apply the style globally.

    palette_name: any key of labviz.PALETTES. mode: paper | slides | dark | print | archive | economist | rams | swiss | bauhaus | midcentury.
    font: an available family; default bundled Figtree (Liberation Sans for historical modes).
    strict_fonts: reject an unavailable requested family rather than falling back.
    """
    font = font or _default_font(mode)
    _check_font(font, strict_fonts)
    mpl.rcParams.update(rc(palette_name, mode, font))
    CURRENT.update(palette=palette_name or DEFAULT, mode=mode)


@contextlib.contextmanager
def theme(palette_name=None, mode="paper", font=None, *, strict_fonts=False):
    """Scoped version of use(): `with labviz.theme("Cobalt Citrus", "dark", font="Arial"): ...`"""
    font = font or _default_font(mode)
    _check_font(font, strict_fonts)
    before = dict(CURRENT)
    with mpl.rc_context(rc(palette_name, mode, font)):
        CURRENT.update(palette=palette_name or DEFAULT, mode=mode)
        try:
            yield
        finally:
            CURRENT.update(before)


def theme_mode():
    """The mode use()/theme() last applied; one of labviz.MODES."""
    return CURRENT["mode"]


def figure(width="single", aspect=0.618, nrows=1, ncols=1, height=None, **kwargs):
    """plt.subplots sized for the printed page or slide. width: 'single' (89 mm), 'onehalf', 'double' (183 mm), 'slide', 'halfslide', or inches.

    Height defaults to golden-ratio panels; slides are fixed 16:9.
    """
    w = WIDTHS.get(width, width)
    if width in ("slide", "halfslide") and height is None:
        h = w * 9 / 16
    else:
        h = height or (w / ncols) * aspect * nrows
    fig, axes = plt.subplots(nrows, ncols, figsize=(w, h), **kwargs)
    if CURRENT["mode"] == "economist":
        from .helpers import right_labels
        grid = axes if hasattr(axes, "flat") else None
        for ax in (axes.flat if grid is not None else [axes]):
            right_labels(ax)
        if grid is not None and kwargs.get("sharey") in (True, "all", "row"):
            # shared y: only the rightmost column shows the tick labels (subplots() left them on the first)
            for col, column in enumerate(grid.reshape(nrows, ncols).T):
                for ax in column:
                    ax.tick_params(axis="y", labelright=col == ncols - 1)
    return fig, axes
