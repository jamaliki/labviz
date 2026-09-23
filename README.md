# labviz

The group's figure style for matplotlib and seaborn. It sets palettes from
[design-corner](https://github.com/jamaliki/design-corner), Nature column widths, the Figtree font, left and bottom
spines only, and labels at the ends of lines in place of legends. Ten modes cover journal figures, slides, and
several historical print styles.

```bash
pip install "git+https://github.com/jamaliki/labviz"          # add [seaborn] for the seaborn extra
```

labviz needs Python 3.11 or later. The package ships static Figtree and Liberation Sans faces with their licenses.
Liberation Sans has the same metrics as Helvetica and Arial. labviz registers both families with matplotlib when
it loads, so nothing needs to be downloaded or installed, and the bundled files take precedence over any copies
installed on the machine. Pass `font=` to use another installed family. Pass `strict_fonts=True` to `use()` or
`theme()` to raise an error when that family is missing; by default labviz warns and falls back. Sources,
licenses and checksums for the fonts are in `src/labviz/fonts/`.

## Use

```python
import labviz, matplotlib.pyplot as plt

labviz.use("Deep Sea Harvest", mode="paper")      # labviz.MODES lists all ten modes
labviz.use("Deep Sea Harvest", font="Arial")      # for journals that require Arial or Helvetica

fig, ax = labviz.figure("single")                  # 89 mm wide, height 0.618 × width
ax.plot(t, wt, label="Wild type")
ax.plot(t, mut, label="S195A")
ax.set(xlabel="Time (min)", ylabel="Product (µM)", title="Mutants slow turnover")
labviz.label_lines(ax)                             # label each line at its end, remove the legend
labviz.save(fig, "figures/fig1a")                  # writes fig1a.pdf and fig1a.svg, transparent

with labviz.theme("Cobalt Citrus", mode="dark"):   # applies only inside the block
    fig, axes = labviz.figure("slide", ncols=2)
    ...
    labviz.panel_labels(fig)                       # bold a, b, c

ax.bar(x, y); labviz.round_bars(ax)                # round the outer corners; the baseline stays square
labviz.legend_boxed(ax)                            # legend in a hairline box, placed where it covers no data
im = labviz.heatmap(M, ax); fig.colorbar(im)       # rounded cells with hairline gaps
sns.heatmap(M, cmap=labviz.sequential("Deep Sea Harvest"))   # any cmap works, e.g. "viridis"
```

## Archive mode

```python
labviz.use("Deep Sea Harvest", mode="archive")     # Liberation Sans, colours tuned for cream, closed box, ticks in
fig, ax = labviz.figure("single")
ax.plot(t, wt, label="Wild type"); ax.plot(t, mut, label="S195A")
labviz.refline(ax, x=12, label="Induction")        # dashed hairline
labviz.callout(ax)                                 # dot at each line end, straight leader, label in the margin
labviz.save(fig, "figures/fig1")                   # save() sets text in capitals first, except units (labviz.caps)
```

Archive mode uses one colour, `labviz.accent(name)`: the palette colour with the highest contrast on cream. The
other series are greys drawn solid, dashed and dotted. Continuous data runs from cream to the accent. Legends, if
used, sit in square hairline boxes.

## Style modes

Six further modes follow their own spec pages in design-corner. All of them export with a transparent background.

| mode | palette | what it does | helpers |
|---|---|---|---|
| `economist` | yes, in contrast order | title written as a sentence, subtitle with units, y tick labels on the right above their gridlines, no y spine, key row, source line | `subtitle`, `key_row`, `source`, `right_labels` (`figure()` calls it) |
| `print` (Bertin) | no, ink only | series told apart by texture: heavy solid, thin with hollow markers, thin with ticks, thin dashed; hatching for areas; grey ramp for matrices | `hatch_bars`, `label_lines(samples=True)` (set automatically) |
| `rams` | one signal colour, `labviz.signal(name)` | the signal colour plus ink at decreasing opacity, minor ticks, no grid | `label_lines` |
| `swiss` | no: red and black | hairline horizontal gridlines, no spines, 8 pt grid module | `module_grid`, `subtitle` |
| `bauhaus` | no: red, blue, yellow, black | circle, square and triangle markers, slide sizes, labels in capitals | `label_lines` |
| `midcentury` | no: brick, teal, mustard, warm grey | stippled uncertainty bands, offset shadow under lines, labels in small capitals | `stipple_band`, `print_shadow` |

## What a mode sets

| | paper / print / archive | slides / dark |
|---|---|---|
| widths | 89 mm single, 183 mm double | 13.33 × 7.5 in (16:9) |
| type | 7 pt ticks, 8 pt labels and title | 18 / 20 / 22 pt |
| line, spine, tick | 1.25 pt, 0.6 pt (0.5 archive), 3 pt | 3 pt, 1.2 pt, 6 pt |
| spines | left and bottom (all four in archive) | left and bottom |
| colours tuned for | white (cream `#F7F5EE` in archive) | white, or `#0f172a` in dark |

Gridlines are horizontal only, in paper, slides, dark, archive, economist and swiss; the other modes draw
none. Vertical gridlines would cut through bars and violins.

`print` uses one ink colour and four line textures: a heavy solid line, a thin line with hollow circles, a thin
line with tick marks, and a dashed line. `hatch_bars()` adds hatching to bars. Scatter series get a filled
circle, hollow circle, filled triangle and hollow square, set by `legend_boxed()` or `save()`. Liberation Sans is the default font
for `archive`, `print`, `rams`, `swiss` and `bauhaus`; the other modes use Figtree.

Seaborn uses the colours labviz sets and keeps its line widths, markers and dashes. If you also call a seaborn
theme function, call it before `labviz.use()`, or it will overwrite the labviz settings.

## Annotations

```python
labviz.annotate("Reference", (12, 40), ax=ax)                        # text only, drawn above the data
labviz.annotate("Over a busy region", (12, 40), ax=ax, background="auto")   # adds a box in the background colour
labviz.label_lines(ax, background="auto", background_alpha=0.8)
```

`annotate()` takes the usual `Axes.annotate` arguments plus `background`, `background_alpha` and `padding`. By
default it draws no box, so labels never hide data or gridlines. `background="auto"` adds a box filled with the axes
colour, or with the figure colour when the axes are transparent; any other colour fills the box with that colour.
`background_alpha` sets the opacity of the box, not the text. A `bbox` dict replaces the box entirely. `zorder`
(default 20) keeps the text above the data. Text stays editable in SVG.

Use a box sparingly. Exports are transparent, but the box keeps its fill, so on a slide or page of another colour
it shows as a rectangle.

In economist mode, `label_lines()` places labels to the right of the right-hand tick labels. Call label helpers
after setting limits and ticks, and check the layout again if you change them later. When direct labels would
crowd, `key_row(ax, y=...)` places a key above the axes instead.

## Layout helpers

`legend_boxed()` tries the four corners and the edge centres, and checks each against every point, line,
bar and filled band. If none is clear, it raises the upper y-limit in 4 % steps, up to 20 %. If that is
not enough, as often happens with slide-size type, the legend goes outside the axes on the right.
`panel_labels()` measures the tick and axis labels and puts each letter to their left, level with the top
of the title. Both change the layout, so each places boxed legends again when it runs.

`save()` prepares the figure before writing it: capitals in archive mode, evenly spaced markers on lines
with more than 12 points (so a fitted curve in bauhaus or print mode does not become a string of beads),
and boxed legends placed again for the final layout. `fig.savefig()` skips these steps.

In capitals, units keep their case: text in parentheses, math, a word right after a number, and "pH".
"Inhibitor (nM)" becomes "INHIBITOR (nM)".

## Backgrounds

Every export is transparent (`savefig.transparent=True`), so a figure can go on any slide or page. On screen the
figure window uses the mode's paper colour, so dark-mode figures are readable while you work. Legend boxes are
filled with `figure.facecolor`. Pass `facecolor=` to `save()` for a file with a solid background.

## Colour rules in `labviz.palette()`

1. Each colour's Oklab lightness is shifted until its WCAG contrast with the paper is at least 2:1, so pastel
   palettes work on white and dark palettes work on navy.
2. Series are ordered for contrast. The first is the colour with the highest contrast on the paper; each next one
   is the colour farthest from those already chosen. `ordered=False` keeps design-corner's order, for ordinal
   categories.
3. `labviz.sequential(name)` runs from the paper colour to the palette colour with the highest contrast.
   `labviz.diverging(name)` runs between the two most distant palette colours through the paper colour. Both are
   registered with matplotlib as `"<name> seq"` and `"<name> div"`.

## Palettes

`src/labviz/palettes.json` is a copy of design-corner's `palettes.json`. Add palettes in design-corner:

```bash
cd design-corner
python palettes.py add "Harbour Dusk" "#1F3A5F" "#4F7CAC" "#C0E0DE" "#F4D35E" "#EE964B" --labviz ../labviz
```

This rewrites `palettes.json`, regenerates `index.html`, and copies the JSON into labviz. Commit both repos.

## Gallery

```bash
python -m labviz.gallery --out gallery                 # 9 chart types × 10 modes, default palette
python -m labviz.gallery --all-palettes --formats png svg
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests check font registration, annotation defaults and options, style cycles, and export in all ten modes.
Run them against an installed wheel as well as the source tree, with and without seaborn. PDF exports embed the
fonts. SVG exports keep text as text, so whoever opens them needs the same fonts installed.

## PyMOL

`src/labviz/pymol` applies the same styles to protein structures; see `pymol/README.md`. In PyMOL:

```
run /path/to/labviz/src/labviz/pymol/__init__.py, module
lv_use Deep Sea Harvest, rams
lv_ligand
lv_save figures/x, 300, 90
```
