# labviz for PyMOL

These scripts apply the labviz figure styles to protein structures. Each `.pml` file sets one style. All of them
call the `labviz.pymol` module (`src/labviz/pymol/__init__.py`). Every style shows cartoon plus sticks, and ray-traces
to a PNG with a transparent background.

## Quick start

From a shell, in the repo root or in `pymol/`:

```bash
pymol -cq pymol/rams.pml -- my.pdb
```

Inside PyMOL:

```
run /path/to/labviz/src/labviz/pymol/__init__.py, module
fetch 1TRN
lv_use Deep Sea Harvest, rams
lv_ligand organic
lv_save figures/trypsin, 300, 90
```

Keep `, module` on the `run` line. Without it, the module cannot find `palettes.json`. Put the `run` line in
`~/.pymolrc` to load the commands in every session. `import labviz.pymol` does not work in PyMOL's bundled Python,
because the `labviz` package imports matplotlib and that Python does not include it.

## Commands

| command | what it does |
|---|---|
| `lv_use palette, style` | sets shading and outline, defines colours `lv1`–`lv4`, `lv_ink`, `lv_muted`, `lv_grey` and `lv_ramp0`–`lv_ramp6`, shows cartoon and sticks, colours the protein grey |
| `lv_chains [sel]` | one palette colour per chain; in Bertin style each chain also gets a different representation (cartoon, ribbon, tube, loop) |
| `lv_domains sel1, sel2, ...` | each selection in the next palette colour, everything else grey |
| `lv_ligand [sel]` | protein grey, ligand in the signal, accent or first series colour, residues within 4 Å as thin sticks |
| `lv_ss [sel]` | helices in series colour 1, sheets in colour 2, loops grey |
| `lv_bfactor [sel], [min], [max]` | the b column on the sequential ramp (paper colour to key colour) |
| `lv_save path, [dpi], [width_mm]` | transparent PNG at the given width, plus a `.pse` session |
| `lv_gallery [pdb], [ligand], [out], [palette]` | renders every style from one view, for comparison |

## Styles

| script | look |
|---|---|
| `paper.pml` | Palette colours by chain, two soft lights. |
| `dark.pml` | As paper, with colours contrast-checked for a dark slide background. |
| `archive.pml` | 1970s technical report: grey protein, one accent colour on the ligand, ink outline. |
| `economist.pml` | Palette colours in contrast order, two soft lights. |
| `bertin.pml` | No hue: chains in greys of different lightness, each in a different representation, ink outline. |
| `rams.pml` | One signal colour on the ligand, the protein in tints of the ink, two soft lights. |
| `swiss.pml` | Red with three weights of black and grey, flat shading, ink outline. |
| `bauhaus.pml` | Red, blue, yellow and black, flat shading, ink outline. |
| `midcentury.pml` | Brick, teal, mustard and warm grey, two soft lights. |

The flat styles (archive, bertin, swiss, bauhaus) use `ray_trace_mode 3`: flat colour, an outline in the style's ink
colour, and no specular highlights. The soft styles use two lights, low specular and depth cueing. Colours come from
`palettes.json` through the same contrast rules as the plots (`palette`, `accent`, `signal`), so chain 1 in PyMOL
has the same colour as series 1 in a matplotlib figure with the same palette and style.

## Notes on editing the scripts

PyMOL splits a line at every `;`, including inside comments. It also passes a comment written after an `lv_`
command to that command as part of its arguments. Keep comments on their own lines and do not use semicolons in them.
