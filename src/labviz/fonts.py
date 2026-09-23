"""Register the pinned, redistributable font faces without installing OS fonts."""
import logging
from functools import lru_cache
from pathlib import Path

from matplotlib import font_manager


class _NoWeightFallbackNotice(logging.Filter):
    """Drop matplotlib's notice that a family lacks a weight (e.g. semibold in Liberation Sans or the
    DejaVu Sans glyph fallback); matplotlib then uses the nearest weight, which is what labviz wants."""

    def filter(self, record):
        return not record.getMessage().startswith("findfont: Failed to find font weight")


@lru_cache(maxsize=1)
def register_fonts():
    """Prefer bundled Figtree/Liberation Sans to machine-specific versions, once per process."""
    directory = Path(__file__).with_name("fonts")
    files = sorted(directory.glob("*.ttf")) + sorted(directory.glob("*.otf"))
    if not files:
        raise RuntimeError("labviz font assets are missing; reinstall the package")
    families = {font_manager.FontProperties(fname=str(f)).get_name() for f in files}
    logging.getLogger("matplotlib.font_manager").addFilter(_NoWeightFallbackNotice())
    manager = font_manager.fontManager
    manager.ttflist[:] = [f for f in manager.ttflist if f.name not in families]
    for font_file in files:
        manager.addfont(str(font_file))
    return tuple(str(f) for f in files)
