"""labviz: one call, then plain matplotlib.

    import labviz
    labviz.use("Deep Sea Harvest", mode="paper")
"""
from .palettes import PALETTES, DEFAULT, palette, sequential, diverging, order_for_lines, ensure_contrast
from .theme import use, theme, rc, figure, MODES, WIDTHS, COLOURS
from .helpers import annotate, panel_labels, label_lines, save, despine, round_bars, heatmap, legend_boxed

__version__ = "0.1.0"
__all__ = [
    "PALETTES", "DEFAULT", "palette", "sequential", "diverging", "order_for_lines", "ensure_contrast",
    "use", "theme", "rc", "figure", "MODES", "WIDTHS", "COLOURS",
    "annotate", "panel_labels", "label_lines", "save", "despine", "round_bars", "heatmap", "legend_boxed",
]
