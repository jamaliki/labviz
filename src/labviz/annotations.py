"""Text annotations drawn above the data, with an optional background box."""
import math

import matplotlib.pyplot as plt


def annotate(text, xy, ax=None, *, background=None, background_alpha=0.92,
             padding=0.2, zorder=20, **kwargs):
    """Axes.annotate, drawn above the data, with an optional box behind the text.

    By default there is no box, so the text never hides data or gridlines and
    exports stay transparent. background="auto" fills the box with the axes
    colour, or the figure colour if the axes are transparent; any other colour
    fills it with that colour. background_alpha and padding apply to that box
    only. A bbox dict replaces the box; bbox=None removes it. Text stays text
    in SVG and PDF.
    """
    if not math.isfinite(padding) or padding < 0:
        raise ValueError("padding must be finite and nonnegative")
    if not math.isfinite(background_alpha) or not 0 <= background_alpha <= 1:
        raise ValueError("background_alpha must be between 0 and 1")
    ax = ax or plt.gca()
    if background is not None:
        if isinstance(background, str) and background == "auto":
            background = ax.get_facecolor()
            if background[3] == 0:
                background = ax.figure.get_facecolor()
        kwargs.setdefault("bbox", dict(facecolor=background, edgecolor="none",
                                       alpha=background_alpha,
                                       boxstyle=f"square,pad={padding}"))
    return ax.annotate(text, xy, zorder=zorder, **kwargs)
