"""Editable annotations with local background fills and predictable layering."""
import math

import matplotlib.pyplot as plt


def annotate(text, xy, ax=None, *, background=None, background_alpha=0.92,
             padding=0.2, zorder=20, **kwargs):
    """Like Axes.annotate, with a theme-aware box behind text (not behind arrows).

    Explicit bbox=None removes the box; a bbox dict replaces the defaults.
    Transparent axes inherit their figure's background. Opacity affects only
    the default box, never the text. No font conversion or rasterization occurs.
    """
    if not math.isfinite(padding) or padding < 0:
        raise ValueError("padding must be finite and nonnegative")
    if not math.isfinite(background_alpha) or not 0 <= background_alpha <= 1:
        raise ValueError("background_alpha must be between 0 and 1")
    ax = ax or plt.gca()
    if background is None:
        background = ax.get_facecolor()
        if background[3] == 0:
            background = ax.figure.get_facecolor()
    kwargs.setdefault("bbox", dict(facecolor=background, edgecolor="none",
                                   alpha=background_alpha,
                                   boxstyle=f"square,pad={padding}"))
    return ax.annotate(text, xy, zorder=zorder, **kwargs)
