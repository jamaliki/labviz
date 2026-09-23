"""Palettes from jamaliki/design-corner, and the colour maths that turns a 5-colour palette into figure colours.

Everything is done in Oklab so lightness edits and interpolation look even.
"""
import json
import math
from itertools import combinations
from pathlib import Path

from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb

# Loaded from palettes.json, the file design-corner/palettes.py writes (python palettes.py add ...).
PALETTES = json.loads((Path(__file__).parent / "palettes.json").read_text(encoding="utf-8"))
DEFAULT = "Deep Sea Harvest"

# Greyscale series for print mode; paired with line styles and markers in theme.py
GREYS = ["#111111", "#5a5a5a", "#8f8f8f", "#bdbdbd"]


# ---- Oklab ---------------------------------------------------------------

def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _unlin(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def to_oklab(color):
    r, g, b = (_lin(v) for v in to_rgb(color))
    l = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def from_oklab(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return to_hex((
        _unlin(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
        _unlin(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
        _unlin(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s),
    ))


def luminance(color):
    r, g, b = (_lin(v) for v in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _dist(p, q):
    return math.dist(p, q)


def mix(a, b, t):
    """Interpolate a→b in Oklab, t in [0, 1]."""
    p, q = to_oklab(a), to_oklab(b)
    return from_oklab(tuple(x + (y - x) * t for x, y in zip(p, q)))


# ---- palette → series colours --------------------------------------------

def ensure_contrast(colors, background="#ffffff", ratio=2.0):
    """Shift each colour's Oklab lightness away from the paper until its WCAG contrast reaches ratio.

    Hue and chroma are kept, so a palette keeps its character on cream, white or navy.
    """
    dark_bg = luminance(background) < 0.2
    out = []
    for c in colors:
        L, a, b = to_oklab(c)
        h = to_hex(c)
        for _ in range(40):
            if contrast(h, background) >= ratio:
                break
            L += 0.02 if dark_bg else -0.02
            h = from_oklab((L, a, b))
        out.append(h)
    return out


def order_for_lines(colors, background="#ffffff"):
    """Reorder for maximum contrast between consecutive series.

    The first colour has the highest contrast on the paper. Each next one is the colour farthest (Oklab)
    from all colours already chosen, so series 1–2 are the most distinct pair, 1–3 the next, and so on.
    """
    labs = {c: to_oklab(c) for c in colors}
    rest = list(colors)
    first = max(rest, key=lambda c: contrast(c, background))
    order = [first]
    rest.remove(first)
    while rest:
        nxt = max(rest, key=lambda c: min(_dist(labs[c], labs[o]) for o in order))
        order.append(nxt)
        rest.remove(nxt)
    return order


def palette(name=None, n=None, background="#ffffff", ordered=True, min_contrast=2.0):
    """Series colours for a palette, contrast-checked against the paper and ordered for lines.

    ordered=False keeps Design Corner's order (use it for ordinal categories).
    """
    colors = list(PALETTES[name or DEFAULT])
    colors = ensure_contrast(colors, background, min_contrast)
    if ordered:
        colors = order_for_lines(colors, background)
    if n:
        colors = (colors * math.ceil(n / len(colors)))[:n]
    return colors


def _far_end(colors, background):
    return max(colors, key=lambda c: contrast(c, background))


def accent(name=None, background="#F7F5EE"):
    """The one colour the archive mode uses: the palette colour with the best contrast on the paper,
    after the same lightness nudge palette() applies (2.5:1 minimum)."""
    cs = ensure_contrast(PALETTES[name or DEFAULT], background, 2.5)
    return _far_end(cs, background)


def chroma(color):
    r, g, b = to_rgb(color)
    return max(r, g, b) - min(r, g, b)


def signal(name=None, background="#ffffff"):
    """The Rams signal colour: the most chromatic palette colour with at least 3:1 contrast on the paper.
    Choosing by chroma keeps it distinct from the ink; a navy, for example, would look black."""
    cs = ensure_contrast(PALETTES[name or DEFAULT], background, 3.0)
    return max(cs, key=chroma)


def sequential(name=None, background="#ffffff", n=256, register=True):
    """Palette-derived sequential colormap: paper → the palette colour with the highest contrast on it.

    Low values are near the paper, high values are saturated. For a perceptual map instead, pass
    cmap="viridis" / "cividis" to matplotlib directly; both are acceptable in the system.
    """
    name = name or DEFAULT
    far = _far_end(PALETTES[name], background)
    # On a dark ground the lowest step must still show as a cell, not vanish into the paper.
    near = mix(far, background, 0.92 if luminance(background) > 0.2 else 0.8)
    stops = [mix(near, far, i / (n - 1)) for i in range(n)]
    cmap = LinearSegmentedColormap.from_list(f"{name} seq", stops, N=n)
    if register:
        _register(cmap)
    return cmap


def diverging(name=None, background="#ffffff", n=256, register=True):
    """Palette-derived diverging colormap: the two most distant palette colours through the paper."""
    name = name or DEFAULT
    cs = ensure_contrast(PALETTES[name], background, 2.5)
    a, b = max(combinations(cs, 2), key=lambda p: _dist(to_oklab(p[0]), to_oklab(p[1])))
    mid = mix(background, "#808080", 0.06)
    half = n // 2
    stops = [mix(a, mid, i / (half - 1)) for i in range(half)] + [mix(mid, b, i / (half - 1)) for i in range(half)]
    cmap = LinearSegmentedColormap.from_list(f"{name} div", stops, N=n)
    if register:
        _register(cmap)
    return cmap


def _register(cmap):
    import matplotlib as mpl
    try:
        mpl.colormaps.register(cmap, name=cmap.name, force=True)
    except Exception:  # very old matplotlib
        pass
