"""labviz.pymol: protein illustrations in the group's figure styles.

Inside PyMOL:

    run /path/to/labviz/src/labviz/pymol/__init__.py, module   # `, module` sets __file__ so palettes.json is found
    lv_use Deep Sea Harvest, rams                          # palette, style
    lv_chains                                              # palette colours by chain
    lv_ligand resn STI                                     # ligand in the signal / accent colour, protein grey
    lv_save figures/kinase, 300                            # transparent PNG at 300 dpi + .pse

Every style: cartoon + sticks for ligands, transparent background, ray-traced. Flat styles (bertin, swiss, bauhaus,
archive) use cel shading with an ink outline; the rest use two soft lights. The module adds no labels; add them in Illustrator.

Needs only PyMOL and the standard library. The colour maths is copied from labviz.palettes because PyMOL's
bundled Python has no matplotlib, so `import labviz.pymol` fails there; use `run` as above.
"""
import json
import math
from pathlib import Path

try:
    from pymol import cmd
except ImportError:  # imported outside PyMOL, e.g. by the test or the docs build
    cmd = None

_HERE = Path(__file__).resolve().parent
PALETTES = json.loads((_HERE.parent / "palettes.json").read_text(encoding="utf-8"))
DEFAULT = "Deep Sea Harvest"

# ---- style table (mirrors labviz.theme.COLOURS and the design-corner pages) ------------------------------------

SWISS = ["#E63312", "#111111", "#666666", "#aaaaaa"]
BAUHAUS = ["#D8262C", "#1B4FA3", "#F2B705", "#111111"]
MIDCENTURY = ["#B5482F", "#2E6E6A", "#C99A2E", "#7A6E66"]

STYLES = {
    #            ink        muted      protein-grey  shading  outline  fixed palette / how series colours are made
    "paper":      dict(ink="#1c1a17", muted="#8a8580", grey="#c9c5bd", shading="soft", outline=False, colours="palette"),
    "slides":     dict(ink="#1c1a17", muted="#8a8580", grey="#c9c5bd", shading="soft", outline=False, colours="palette"),
    "dark":       dict(ink="#f2efe8", muted="#9a958b", grey="#5b5751", shading="soft", outline=False, colours="palette", on_dark=True),
    "archive":    dict(ink="#1c1a17", muted="#6e6a62", grey="#b8b3a8", shading="flat", outline=True,  colours="accent"),
    "economist":  dict(ink="#121212", muted="#555555", grey="#c8c8c8", shading="soft", outline=False, colours="palette"),
    "print":      dict(ink="#111111", muted="#555555", grey="#bdbdbd", shading="flat", outline=True,  colours="greys"),
    "rams":       dict(ink="#1e1e1e", muted="#777777", grey="#c4c4c4", shading="soft", outline=False, colours="signal"),
    "swiss":      dict(ink="#111111", muted="#666666", grey="#c8c8c8", shading="flat", outline=True,  colours=SWISS),
    "bauhaus":    dict(ink="#111111", muted="#555555", grey="#dddddd", shading="flat", outline=True,  colours=BAUHAUS),
    "midcentury": dict(ink="#3B322C", muted="#7A6E66", grey="#d9d2c6", shading="soft", outline=False, colours=MIDCENTURY),
}
STYLES["bertin"] = STYLES["print"]
CURRENT = {"palette": DEFAULT, "style": "paper", "colours": [], "signal": None}


# ---- colour maths (stdlib copy of labviz.palettes) ---------------------------------------------------------------

def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb):
    return "#" + "".join(f"{round(min(1, max(0, v)) * 255):02x}" for v in rgb)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _unlin(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def to_oklab(color):
    r, g, b = (_lin(v) for v in _rgb(color))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def from_oklab(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return _hex((_unlin(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
                 _unlin(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
                 _unlin(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)))


def luminance(color):
    r, g, b = (_lin(v) for v in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix(a, b, t):
    p, q = to_oklab(a), to_oklab(b)
    return from_oklab(tuple(p[i] + (q[i] - p[i]) * t for i in range(3)))


def chroma(color):
    r, g, b = _rgb(color)
    return max(r, g, b) - min(r, g, b)


def ensure_contrast(colors, background="#ffffff", ratio=2.0):
    out = []
    for c in colors:
        L, a, b = to_oklab(c)
        step = -0.02 if luminance(background) > 0.5 else 0.02
        for _ in range(60):
            if contrast(from_oklab((L, a, b)), background) >= ratio:
                break
            L += step
        out.append(from_oklab((L, a, b)))
    return out


def order_for_lines(colors, background="#ffffff"):
    rest = list(colors)
    out = [max(rest, key=lambda c: contrast(c, background))]
    rest.remove(out[0])
    while rest:
        nxt = max(rest, key=lambda c: min(math.dist(to_oklab(c), to_oklab(o)) for o in out))
        out.append(nxt)
        rest.remove(nxt)
    return out


def palette(name=None, background="#ffffff"):
    return order_for_lines(ensure_contrast(PALETTES[name or DEFAULT], background, 2.0), background)


def accent(name=None, background="#ffffff"):
    return max(ensure_contrast(PALETTES[name or DEFAULT], background, 2.5), key=lambda c: contrast(c, background))


def signal(name=None, background="#ffffff"):
    return max(ensure_contrast(PALETTES[name or DEFAULT], background, 3.0), key=chroma)


def ramp(name, style, n=7):
    """Sequential ramp for B-factor / conservation: paper → key colour, like the matrices on the spec pages."""
    key = series_colours(name, style)[0]
    bg = "#1c1a17" if STYLES[style].get("on_dark") else "#ffffff"
    return [mix(bg, key, 0.06 + 0.94 * i / (n - 1)) for i in range(n)]


def series_colours(name, style):
    st = STYLES[style]
    bg = "#1c1a17" if st.get("on_dark") else "#ffffff"
    spec = st["colours"]
    if spec == "palette":
        return palette(name, bg)
    if spec == "accent":
        return [accent(name, bg), "#5b5751", "#9a958b", "#c4bfb3"]
    if spec == "signal":
        return [signal(name, bg), mix(st["ink"], "#ffffff", 0.1), mix(st["ink"], "#ffffff", 0.38), mix(st["ink"], "#ffffff", 0.58)]
    if spec == "greys":
        return ["#111111", "#5a5a5a", "#8f8f8f", "#bdbdbd"]
    return list(spec)


# ---- PyMOL side --------------------------------------------------------------------------------------------------

def _set_named_colours(colours, prefix="lv"):
    for i, c in enumerate(colours):
        cmd.set_color(f"{prefix}{i + 1}", list(_rgb(c)))


def _shading(style):
    st = STYLES[style]
    cmd.set("ray_opaque_background", 0)
    cmd.bg_color("white")  # invisible once ray_opaque_background is 0; keeps the viewport readable
    cmd.set("antialias", 2)
    cmd.set("cartoon_sampling", 14)
    cmd.set("cartoon_fancy_helices", 1)
    cmd.set("cartoon_highlight_color", "grey85")
    cmd.set("stick_radius", 0.22)
    cmd.set("sphere_scale", 0.22)
    cmd.set("cartoon_transparency", 0)
    if st["shading"] == "flat":
        cmd.set("ray_trace_mode", 3 if st["outline"] else 0)   # 3: flat colour + outline
        cmd.set("ray_trace_color", "lv_ink")  # named colour set by use(), since this setting rejects hex strings
        cmd.set("ray_trace_gain", 0.0)
        cmd.set("ambient", 0.9)
        cmd.set("direct", 0.1)
        cmd.set("specular", 0)
        cmd.set("reflect", 0)
        cmd.set("shininess", 0)
        cmd.set("depth_cue", 0)
        cmd.set("light_count", 1)
    else:
        cmd.set("ray_trace_mode", 0)
        cmd.set("ambient", 0.45)
        cmd.set("direct", 0.45)
        cmd.set("specular", 0.2)
        cmd.set("spec_power", 200)
        cmd.set("spec_reflect", 0.15)
        cmd.set("reflect", 0.35)
        cmd.set("shininess", 10)
        cmd.set("depth_cue", 1)
        cmd.set("fog_start", 0.55)
        cmd.set("light_count", 2)
        cmd.set("light", [-0.4, -0.4, -1.0])
        cmd.set("light2", [0.6, 0.2, -1.0])
    if style == "bertin" or style == "print":
        cmd.set("cartoon_smooth_loops", 0)
    if style == "swiss" or style == "bauhaus":
        cmd.set("cartoon_flat_sheets", 1)
        cmd.set("cartoon_loop_radius", 0.28)
    if style == "midcentury":
        cmd.set("cartoon_loop_radius", 0.32)
        cmd.set("ambient", 0.55)


def use(palette_name=DEFAULT, style="paper"):
    """lv_use palette, style  -  apply a figure style to the current session. Styles: paper slides dark archive
    economist print|bertin rams swiss bauhaus midcentury. The palette is ignored by the fixed-palette styles."""
    style = style.strip().lower()
    if style not in STYLES:
        raise ValueError(f"style must be one of {sorted(STYLES)}")
    palette_name = palette_name.strip()
    cols = series_colours(palette_name, style)
    CURRENT.update(palette=palette_name, style=style, colours=cols, signal=cols[0])
    st = STYLES[style]
    _set_named_colours(cols)
    cmd.set_color("lv_ink", list(_rgb(st["ink"])))
    cmd.set_color("lv_muted", list(_rgb(st["muted"])))
    cmd.set_color("lv_grey", list(_rgb(st["grey"])))
    for i, c in enumerate(ramp(palette_name, style)):
        cmd.set_color(f"lv_ramp{i}", list(_rgb(c)))
    _shading(style)
    cmd.hide("everything")
    cmd.show("cartoon", "polymer")
    cmd.show("sticks", "organic and not resn HOH")
    cmd.show("spheres", "inorganic and not resn HOH")
    cmd.color("lv_grey", "polymer")
    cmd.color("lv1", "organic")
    cmd.util.cnc("organic")  # heteroatoms keep element colours on the sticks
    cmd.set("cartoon_side_chain_helper", 1)
    print(f"labviz.pymol: {style} · {palette_name} · series {cols}")


def chains(selection="polymer"):
    """lv_chains [selection]  -  one palette colour per chain, in the style's series order.
    Bertin (print) also varies the representation: cartoon, ribbon, tube, cartoon-loop per chain."""
    ch = cmd.get_chains(selection)
    bertin = CURRENT["style"] in ("print", "bertin")
    reps = ["cartoon", "ribbon", "tube", "loop"]
    for i, c in enumerate(ch):
        sel = f"({selection}) and chain {c}"
        cmd.color(f"lv{i % len(CURRENT['colours']) + 1}", sel)
        if bertin:
            rep = reps[i % 4]
            cmd.hide("cartoon", sel)
            if rep == "ribbon":
                cmd.show("ribbon", sel)
                cmd.set("ribbon_width", 4)
            elif rep == "tube":
                cmd.show("cartoon", sel)
                cmd.cartoon("tube", sel)
            elif rep == "loop":
                cmd.show("cartoon", sel)
                cmd.cartoon("loop", sel)
            else:
                cmd.show("cartoon", sel)
                cmd.cartoon("automatic", sel)


def domains(*selections):
    """lv_domains sel1, sel2, ...  -  user-defined regions in palette order; the rest stays grey."""
    cmd.color("lv_grey", "polymer")
    for i, s in enumerate(selections):
        cmd.color(f"lv{i % len(CURRENT['colours']) + 1}", s)


def ligand(selection="organic"):
    """lv_ligand [selection]  -  protein in the style grey, the ligand in the signal / accent / first series colour,
    binding-site residues (4 Å) as thin sticks in ink."""
    cmd.color("lv_grey", "polymer")
    cmd.show("sticks", selection)
    cmd.color("lv1", selection)
    cmd.util.cnc(selection)
    site = f"byres (polymer within 4 of ({selection}))"
    cmd.show("sticks", f"{site} and not name N+C+O")
    cmd.set_bond("stick_radius", 0.14, site)
    cmd.color("lv_muted", f"{site} and not ({selection}) and elem C")
    cmd.util.cnc(site)


def ss(selection="polymer"):
    """lv_ss [selection]  -  helices, sheets, loops in series 1, 2 and the style grey."""
    cmd.color("lv1", f"({selection}) and ss H")
    cmd.color("lv2", f"({selection}) and ss S")
    cmd.color("lv_grey", f"({selection}) and not ss H+S")


def bfactor(selection="polymer", minimum=None, maximum=None):
    """lv_bfactor [selection], [min], [max]  -  B-factor (or any value put into the b column, e.g. conservation)
    on the style's sequential ramp: paper → key colour, seven steps."""
    n = 7
    ramp_names = " ".join(f"lv_ramp{i}" for i in range(n))
    kw = {}
    if minimum is not None:
        kw["minimum"] = float(minimum)
    if maximum is not None:
        kw["maximum"] = float(maximum)
    cmd.spectrum("b", ramp_names, selection, **kw)


def save(path, dpi=300, width_mm=90, pse=True):
    """lv_save path, [dpi], [width_mm]  -  ray-trace a transparent PNG at the figure width, plus the .pse scene.
    width_mm 90 is a single journal column, 180 double; use 340 for a 16:9 slide at 1920 px."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    dpi = int(dpi)
    w_px = int(round(float(width_mm) / 25.4 * dpi))
    cmd.set("ray_opaque_background", 0)
    cmd.png(str(path.with_suffix(".png")), width=w_px, dpi=dpi, ray=1)
    if pse:
        cmd.save(str(path.with_suffix(".pse")))
    print(f"labviz.pymol: wrote {path.with_suffix('.png')} ({w_px} px, transparent)")


def gallery(pdb="1TRN", ligand_sel="organic", out="pymol_gallery", palette_name=DEFAULT):
    """lv_gallery [pdb], [ligand], [out], [palette]  -  fetch a structure and render every style, same view."""
    out = Path(out)
    cmd.reinitialize()
    try:
        cmd.fetch(pdb, **{"async_": 0})
    except TypeError:  # older PyMOL builds spell the keyword `async`
        cmd.fetch(pdb, **{"async": 0})
    cmd.refresh()
    cmd.remove("solvent")
    cmd.orient("polymer")
    view = cmd.get_view()
    for style in ["paper", "dark", "archive", "economist", "print", "rams", "swiss", "bauhaus", "midcentury"]:
        use(palette_name, style)
        chains()
        if cmd.count_atoms(ligand_sel):
            ligand(ligand_sel)
        cmd.set_view(view)
        save(out / f"{pdb}__{style}", dpi=150, width_mm=90, pse=False)


if cmd is not None:
    cmd.extend("lv_use", use)
    cmd.extend("lv_chains", chains)
    cmd.extend("lv_domains", domains)
    cmd.extend("lv_ligand", ligand)
    cmd.extend("lv_ss", ss)
    cmd.extend("lv_bfactor", bfactor)
    cmd.extend("lv_save", save)
    cmd.extend("lv_gallery", gallery)
    cmd.auto_arg[0]["lv_use"] = [lambda: cmd.Shortcut(sorted(PALETTES)), "palette", ", "]
    cmd.auto_arg[1]["lv_use"] = [lambda: cmd.Shortcut(sorted(STYLES)), "style", ""]
