# labviz · PyMOL

Protein illustrations in the same styles as the figures. One `.pml` per style here, and the `labviz.pymol` module they all
call (`src/labviz/pymol/__init__.py`). Everything renders on a transparent background, ray-traced, cartoon + sticks.

## Quick start

```
# inside PyMOL, once per session
run /path/to/labviz/src/labviz/pymol/__init__.py
fetch 1TRN
lv_use Deep Sea Harvest, rams
lv_ligand organic
lv_save figures/trypsin, 300, 90
```

or from a shell: `pymol -cq pymol/rams.pml` after editing the load line. To make the module importable permanently,
add `/path/to/labviz/src` to PyMOL's `sys.path` in `~/.pymolrc` (`python` / `import sys; sys.path.append(...)` / `python end`).

## Commands

| command | does |
|---|---|
| `lv_use palette, style` | applies shading, outline, named colours `lv1..lv4`, `lv_ink`, `lv_grey`, `lv_ramp0..6`; cartoon + sticks, protein grey |
| `lv_chains [sel]` | palette colours per chain; Bertin also cycles cartoon / ribbon / tube / loop |
| `lv_domains sel1, sel2, ...` | regions in palette order, rest grey |
| `lv_ligand [sel]` | protein grey, ligand in the signal / accent / first colour, 4 Å site as thin sticks |
| `lv_ss [sel]` | helix, sheet in series 1 and 2, loops grey |
| `lv_bfactor [sel], [min], [max]` | b column on the sequential ramp (paper → key colour) |
| `lv_save path, [dpi], [width_mm]` | transparent PNG at the figure width + .pse |
| `lv_gallery [pdb], [ligand], [out], [palette]` | every style from one view, for checking |

## Styles

| script | look |
|---|---|
| `paper.pml` | Main (paper). Palette colours by chain, soft studio light. |
| `dark.pml` | Main (dark slides). Same, contrast-checked against a dark ground. |
| `archive.pml` | 1970s technical report. Grey protein, one accent on the ligand, ink outline. |
| `economist.pml` | Editorial. Palette ordered by contrast, soft light. |
| `bertin.pml` | Print. No hue: greys by lightness and a different representation per chain, ink outline. |
| `rams.pml` | One signal colour on the ligand, the protein in ink tints, soft light. |
| `swiss.pml` | Red on black weights, flat, ink outline. |
| `bauhaus.pml` | Red, blue, yellow, black, flat, ink outline. |
| `midcentury.pml` | Gouache tints, soft light. |

Flat styles (archive, bertin, swiss, bauhaus) use `ray_trace_mode 3`: flat colour with an ink outline, no specular.
Soft styles use two lights, low specular and depth cue. Colours come from `palettes.json` through the same contrast
rules as the plots (`palette`, `accent`, `signal`), so a chain in PyMOL matches series 1 in the neighbouring chart.
