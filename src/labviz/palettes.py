"""Palettes from jamaliki/design-corner, and the colour maths that turns a 5-colour palette into figure colours.

Everything is done in Oklab so lightness edits and interpolation look even.
"""
import math
from itertools import combinations

from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb

# Verbatim from design-corner/palettes.py
PALETTES = {
    "Pink-Lilac-Blue": ["#FF499E", "#D264B6", "#A480CF", "#779BE7", "#49B6FF"],
    "Cotton Candy Aurora": ["#F7AEF8", "#B388EB", "#8093F1", "#72DDF7", "#F4F4ED"],
    "Deep Sea Harvest": ["#222E50", "#007991", "#439A86", "#BCD8C1", "#E9D985"],
    "Cobalt Citrus": ["#909CC2", "#084887", "#F58A07", "#F9AB55", "#F7F5FB"],
    "Golden Terracotta": ["#2274A5", "#E7EB90", "#FADF63", "#E6AF2E", "#632B30"],
    "Tropical Rose": ["#048A81", "#21295C", "#FBC3BC", "#8A89C0", "#F87666"],
    "Royal Violet": ["#DABFFF", "#B59DEB", "#907AD6", "#6265A7", "#4E4983"],
    "Coastal Harvest": ["#A799B7", "#47A8BD", "#DE9151", "#D4E6B5", "#033F63"],
    "Smoky Aubergine": ["#A799B7", "#9888A5", "#776472", "#445552", "#294D4A"],
    "Midnight Fjord": ["#3E92CC", "#2A628F", "#18435A", "#16324F", "#13293D"],
    "Forest Dusk": ["#083F72", "#19381F", "#D6D8EA", "#748E54", "#B75D69"],
    "Meadow Orchid": ["#44AF69", "#DAB6FC", "#FCAB10", "#2B9EB3", "#70566D"],
    "Sage and Clay": ["#DBD56E", "#88AB75", "#2D93AD", "#7D7C84", "#DE8F6E"],
    "Dusty Ember": ["#DAD6D6", "#92BFB1", "#F4AC45", "#694A38", "#A61C3C"],
    "Deep Teal Moss": ["#095256", "#087F8C", "#5AAA95", "#86A873", "#BB9F06"],
    "Pastel Orchard": ["#A3D9FF", "#FFD2FC", "#96E6B3", "#BE6E46", "#F2E94E"],
    "Skybound Pastels": ["#56CBF9", "#7FBEEB", "#AFBED1", "#EAC5D8", "#DBD8F0"],
    "Candy Breeze": ["#89DAFB", "#FFD166", "#FFB5C2", "#86FEE4", "#B7B9F6"],
    "Ocean Candy": ["#05668D", "#FFD166", "#FFB5C2", "#02C39A", "#BBBDF6"],
    "Muted Sage": ["#E5C1BD", "#D2D0BA", "#B6BE9C", "#7B9E87", "#5E747F"],
    "Citrus Charcoal": ["#E9D758", "#297373", "#FF8552", "#E6E6E6", "#39393A"],
}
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
    """Nudge each colour's lightness away from the paper until it reads (WCAG ratio).

    Keeps hue and chroma, so a palette still looks like itself on cream, white or navy.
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

    First: the colour that reads best on the paper. Then greedily the colour farthest (Oklab)
    from everything already chosen, so series 1–2 are the most distinct pair, 1–3 the next, and so on.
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


def sequential(name=None, background="#ffffff", n=256, register=True):
    """Palette-derived sequential colormap: paper → the palette colour that reads strongest on it.

    Low values are near the paper, high values are saturated. For a perceptual map instead, pass
    cmap="viridis" / "cividis" to matplotlib directly; both are acceptable in the system.
    """
    name = name or DEFAULT
    far = _far_end(PALETTES[name], background)
    near = mix(far, background, 0.92)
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
