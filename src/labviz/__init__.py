"""labviz: one call, then plain matplotlib.

    import labviz
    labviz.use("Deep Sea Harvest", mode="paper")     # paper | slides | dark | print (Bertin) | archive | economist | rams | swiss | bauhaus | midcentury
"""
from .palettes import PALETTES, DEFAULT, palette, accent, signal, sequential, diverging, order_for_lines, ensure_contrast
from .theme import use, theme, rc, figure, MODES, WIDTHS, COLOURS, CURRENT, theme_mode
from .annotations import annotate
from .helpers import panel_labels, label_lines, save, despine, round_bars, heatmap, legend_boxed, callout, refline, caps, subtitle, key_row, source, right_labels, hatch_bars, module_grid, stipple_band, print_shadow

__version__ = "0.3.1"
__all__ = [
    "annotate",
    "PALETTES", "DEFAULT", "palette", "accent", "signal", "sequential", "diverging", "order_for_lines", "ensure_contrast",
    "use", "theme", "rc", "figure", "MODES", "WIDTHS", "COLOURS", "CURRENT", "theme_mode",
    "panel_labels", "label_lines", "save", "despine", "round_bars", "heatmap", "legend_boxed", "callout", "refline", "caps", "subtitle", "key_row", "source", "right_labels", "hatch_bars", "module_grid", "stipple_band", "print_shadow",
]
