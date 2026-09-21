"""Modes, sizes and rcParams. `use()` sets them globally; `theme()` scopes them to a block."""
import contextlib
import warnings

import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler

from .palettes import DEFAULT, GREYS, palette, sequential, diverging

MM = 1 / 25.4
# Nature: 89 mm single column, 183 mm double; slides are 16:9 at 13.33 × 7.5 in (1920 × 1080 @ 144 dpi)
WIDTHS = {"single": 89 * MM, "onehalf": 120 * MM, "double": 183 * MM, "slide": 13.333, "halfslide": 6.4}

# Colour roles per mode. Light values are Design Corner's page colours; dark is Triad Sketch's dark-paper look.
COLOURS = {
    "paper":  dict(paper="#ffffff", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
    "slides": dict(paper="#fbfafc", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
    "dark":   dict(paper="#0f172a", ink="#f2efe8", muted="#a8a49c", spine="#6b7280", grid="#1e293b"),
    "print":  dict(paper="#ffffff", ink="#242126", muted="#706a72", spine="#8c868e", grid="#e8e5e9"),
}

# Type and stroke scale per mode (points)
_PAPER = dict(font=7, label=8, title=8, lw=1.25, axlw=0.6, tick=3, pad=2.5, marker=4, grid=0.5, cap=2, figsize=(WIDTHS["single"], WIDTHS["single"] * 0.618))
_SLIDE = dict(font=18, label=20, title=22, lw=3, axlw=1.2, tick=6, pad=6, marker=8, grid=1, cap=4, figsize=(WIDTHS["slide"], 7.5))
SCALES = {"paper": _PAPER, "slides": _SLIDE, "dark": _SLIDE, "print": _PAPER}
MODES = tuple(SCALES)

LINESTYLES = ["-", "--", ":", "-."]
MARKERS = ["o", "s", "^", "D"]

_FONT_WARNED = set()
FALLBACK_FONTS = ["Helvetica", "Arial", "DejaVu Sans"]


def _check_font(font):
    if font in _FONT_WARNED:
        return
    _FONT_WARNED.add(font)
    names = {f.name for f in mpl.font_manager.fontManager.ttflist}
    if font not in names:
        hint = (" Install the static TTFs from https://fonts.google.com/specimen/Figtree" if font == "Figtree" else "")
        warnings.warn(
            f"labviz: font '{font}' is not installed; falling back to {'/'.join(FALLBACK_FONTS)}.{hint} "
            "After installing a font, delete ~/.cache/matplotlib so matplotlib rebuilds its font list.", stacklevel=3)


def rc(palette_name=None, mode="paper", font="Figtree"):
    """The rcParams dict for a palette, mode and font, without applying it.

    font is any installed family name, e.g. "Arial" for a Nature submission. Sizes and weights are unchanged.
    """
    if mode not in SCALES:
        raise ValueError(f"mode must be one of {MODES}")
    palette_name = palette_name or DEFAULT
    c, s = COLOURS[mode], SCALES[mode]
    if mode == "print":
        cyc = cycler(color=GREYS) + cycler(linestyle=LINESTYLES) + cycler(marker=MARKERS)
    else:
        cyc = cycler(color=palette(palette_name, background=c["paper"]))
    seq = sequential(palette_name, background=c["paper"])
    diverging(palette_name, background=c["paper"])
    return {
        "font.family": "sans-serif",
        "font.sans-serif": [font] + [f for f in FALLBACK_FONTS if f != font],
        "font.size": s["font"],
        "axes.titlesize": s["title"], "axes.labelsize": s["label"],
        "xtick.labelsize": s["font"], "ytick.labelsize": s["font"],
        "legend.fontsize": s["font"], "legend.title_fontsize": s["font"], "figure.titlesize": s["title"],
        "axes.titlelocation": "left", "axes.titleweight": "semibold", "axes.titlepad": s["pad"] * 3,
        "axes.labelpad": s["pad"] * 1.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": c["spine"], "axes.linewidth": s["axlw"],
        "axes.labelcolor": c["ink"], "text.color": c["ink"],
        "axes.facecolor": c["paper"], "figure.facecolor": c["paper"], "savefig.facecolor": c["paper"],
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": c["grid"], "grid.linewidth": s["grid"], "grid.linestyle": "-",
        "axes.axisbelow": True,
        "xtick.direction": "out", "ytick.direction": "out",
        "xtick.color": c["spine"], "ytick.color": c["spine"], "xtick.labelcolor": c["ink"], "ytick.labelcolor": c["ink"],
        "xtick.major.size": s["tick"], "ytick.major.size": s["tick"],
        "xtick.major.width": s["axlw"], "ytick.major.width": s["axlw"],
        "xtick.major.pad": s["pad"], "ytick.major.pad": s["pad"],
        "xtick.minor.visible": False, "ytick.minor.visible": False,
        "lines.linewidth": s["lw"], "lines.markersize": s["marker"], "lines.markeredgewidth": 0,
        "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "patch.linewidth": 0, "patch.force_edgecolor": False,
        "errorbar.capsize": s["cap"],
        "legend.frameon": False, "legend.handlelength": 1.4, "legend.handletextpad": 0.5, "legend.labelspacing": 0.35, "legend.borderaxespad": 0.2,
        "axes.prop_cycle": cyc,
        "image.cmap": "gray" if mode == "print" else seq.name,
        "image.aspect": "auto",
        "figure.figsize": s["figsize"], "figure.dpi": 120,
        "figure.constrained_layout.use": True,
        "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "savefig.transparent": False,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "axes.formatter.use_mathtext": True, "axes.formatter.limits": (-3, 4),
        "axes.unicode_minus": True,
    }


def _apply_seaborn(palette_name, mode):
    try:
        import seaborn as sns
    except ImportError:
        return
    colors = GREYS if mode == "print" else palette(palette_name, background=COLOURS[mode]["paper"])
    sns.set_palette(colors)


def use(palette_name=None, mode="paper", font="Figtree"):
    """Apply the style globally.

    palette_name: any key of labviz.PALETTES. mode: paper | slides | dark | print.
    font: an installed family; use font="Arial" when a journal requires it.
    """
    _check_font(font)
    mpl.rcParams.update(rc(palette_name, mode, font))
    _apply_seaborn(palette_name, mode)


@contextlib.contextmanager
def theme(palette_name=None, mode="paper", font="Figtree"):
    """Scoped version of use(): `with labviz.theme("Cobalt Citrus", "dark", font="Arial"): ...`"""
    _check_font(font)
    with mpl.rc_context(rc(palette_name, mode, font)):
        _apply_seaborn(palette_name, mode)
        yield


def figure(width="single", aspect=0.618, nrows=1, ncols=1, height=None, **kwargs):
    """plt.subplots sized to a real page. width: 'single' (89 mm), 'onehalf', 'double' (183 mm), 'slide', 'halfslide', or inches.

    Height defaults to golden-ratio panels; slides are fixed 16:9.
    """
    w = WIDTHS.get(width, width)
    if width in ("slide", "halfslide") and height is None:
        h = w * 9 / 16
    else:
        h = height or (w / ncols) * aspect * nrows
    return plt.subplots(nrows, ncols, figsize=(w, h), **kwargs)
