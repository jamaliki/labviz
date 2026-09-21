# labviz

The group's figure style for matplotlib and seaborn: palettes from [design-corner](https://github.com/jamaliki/design-corner),
Nature-width figures, Figtree, left-and-bottom spines only, direct labels. Plus an `archive` mode that draws like a
1970s technical report.

```bash
pip install "git+https://github.com/jamaliki/labviz"          # add [seaborn] for the seaborn extra
```

Install [Figtree](https://fonts.google.com/specimen/Figtree) (static TTFs) on each machine, then delete
`~/.cache/matplotlib` once so matplotlib picks it up. Without it labviz falls back to Helvetica/Arial and warns.
Any installed family works via `font=`; sizes, weights and everything else stay the same.

## Use

```python
import labviz, matplotlib.pyplot as plt

labviz.use("Deep Sea Harvest", mode="paper")      # global; modes: paper | slides | dark | print | archive
labviz.use("Deep Sea Harvest", font="Arial")      # when a journal (e.g. Nature) requires Arial/Helvetica

fig, ax = labviz.figure("single")                  # 89 mm wide, golden-ratio tall
ax.plot(t, wt, label="Wild type")
ax.plot(t, mut, label="S195A")
ax.set(xlabel="Time (min)", ylabel="Product (µM)", title="Mutants slow turnover")
labviz.label_lines(ax)                             # labels at line ends, no legend
labviz.save(fig, "figures/fig1a")                  # fig1a.pdf + fig1a.svg, transparent

with labviz.theme("Cobalt Citrus", mode="dark"):   # scoped
    fig, axes = labviz.figure("slide", ncols=2)
    ...
    labviz.panel_labels(fig)                       # bold a b c

ax.bar(x, y); labviz.round_bars(ax)                # slightly rounded bar corners
labviz.legend_boxed(ax)                            # legend in a hairline box, best corner, headroom if needed
im = labviz.heatmap(M, ax); fig.colorbar(im)       # rounded cells, hairline gaps, palette ramp
sns.heatmap(M, cmap=labviz.sequential("Deep Sea Harvest"))   # or plain; cmap="viridis" is also fine
```

## Archive mode

```python
labviz.use("Deep Sea Harvest", mode="archive")     # Helvetica, cream-tuned, closed hairline box, ticks in
fig, ax = labviz.figure("single")
ax.plot(t, wt, label="Wild type"); ax.plot(t, mut, label="S195A")
labviz.refline(ax, x=12, label="Induction")        # dashed construction line
labviz.callout(ax)                                 # dot, straight leader, capital label in the margin
labviz.save(fig, "figures/fig1")                   # save() sets all text in capitals first (labviz.caps)
```

One accent, `labviz.accent(name)`: the palette colour with the best contrast on cream. The other series are greys
in solid / dashed / dotted. Continuous data runs cream → accent. Legends, if you must, are square hairline boxes.

## Style modes

Six more voices, each with its own spec page in design-corner. All export transparent.

| mode | takes palette | what it does | helpers |
|---|---|---|---|
| `economist` | yes, ordered by contrast | sentence title, subtitle with units, y labels right and above gridlines, no y spine, key row, source line | `subtitle`, `key_row`, `source`, `right_labels` (automatic via `figure()`) |
| `print` (Bertin) | no, ink only | series by texture: heavy solid, thin + hollow marks, thin + ticks, thin dashed; hatch for areas; grey ramp for matrices | `hatch_bars`, `label_lines(samples=True)` (automatic) |
| `rams` | signal = `labviz.signal(name)` | one chromatic signal colour, ink at falling opacity, minor ticks, no grid | `label_lines` |
| `swiss` | no: red + black weights | hairline horizontals, no spines, 8 pt module | `module_grid`, `subtitle` |
| `bauhaus` | no: red, blue, yellow, black | circle / square / triangle markers from the cycler, slide scale, caps labels | `label_lines` |
| `midcentury` | no: brick, teal, mustard, warm grey | stippled uncertainty, offset print shadow, small caps labels | `stipple_band`, `print_shadow` |

## What a mode sets

| | paper / print / archive | slides / dark |
|---|---|---|
| widths | 89 mm single, 183 mm double | 13.33 × 7.5 in (16:9) |
| type | 7 pt ticks, 8 pt labels and title | 18 / 20 / 22 pt |
| line, spine, tick | 1.25 pt, 0.6 pt (0.5 archive), 3 pt | 3 pt, 1.2 pt, 6 pt |
| spines | left + bottom (all four in archive) | left + bottom |
| tuned on | white (cream `#F7F5EE` archive) | white / `#0f172a` dark |

`print` swaps the palette for four greys paired with solid / dashed / dotted / dash-dot lines and o s ^ D markers.

Every export is transparent (`savefig.transparent=True`), so a figure drops onto any slide or page. On screen the
figure window shows the mode's paper colour so dark-mode figures are readable while you work. Legend and box
fills use `figure.facecolor`; pass `facecolor=` to `save()` if you need a solid file.

## Colour rules encoded in `labviz.palette()`

1. Colours are checked against the paper (WCAG ≥ 2:1) and nudged in Oklab lightness until they read, so pastel
   palettes work on white and dark palettes work on navy.
2. Series order is chosen for contrast: first the colour that reads best, then always the one farthest from
   what is already in use. `ordered=False` keeps Design Corner's order for ordinal categories.
3. `labviz.sequential(name)` runs paper → strongest palette colour; `labviz.diverging(name)` joins the two most
   distant palette colours through the paper. Both register with matplotlib under `"<name> seq"` / `"<name> div"`.

## Palettes

`src/labviz/palettes.json` is a copy of design-corner's `palettes.json`. Add palettes there, not here:

```bash
cd design-corner
python palettes.py add "Harbour Dusk" "#1F3A5F" "#4F7CAC" "#C0E0DE" "#F4D35E" "#EE964B" --labviz ../labviz
```

That rewrites `palettes.json`, regenerates `index.html`, and copies the JSON into labviz. Commit both repos.

## Gallery

```bash
python -m labviz.gallery --out gallery                 # 9 chart types × 5 modes, default palette
python -m labviz.gallery --all-palettes --formats png svg
```
