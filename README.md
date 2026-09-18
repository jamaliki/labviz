# labviz

The group's figure style for matplotlib and seaborn: palettes from [design-corner](https://github.com/jamaliki/design-corner),
Nature-width figures, Figtree, left-and-bottom spines only, direct labels.

```bash
pip install "git+https://github.com/jamaliki/labviz"          # add [seaborn] for the seaborn extra
```

Install [Figtree](https://fonts.google.com/specimen/Figtree) (static TTFs) on each machine, then delete
`~/.cache/matplotlib` once so matplotlib picks it up. Without it labviz falls back to Helvetica/Arial and warns.
Any installed family works via `font=`; sizes, weights and everything else stay the same.

## Use

```python
import labviz, matplotlib.pyplot as plt

labviz.use("Deep Sea Harvest", mode="paper")      # global; modes: paper | slides | dark | print
labviz.use("Deep Sea Harvest", font="Arial")      # when a journal (e.g. Nature) requires Arial/Helvetica

fig, ax = labviz.figure("single")                  # 89 mm wide, golden-ratio tall
ax.plot(t, wt, label="Wild type")
ax.plot(t, mut, label="S195A")
ax.set(xlabel="Time (min)", ylabel="Product (µM)", title="Mutants slow turnover")
labviz.label_lines(ax)                             # labels at line ends, no legend
labviz.save(fig, "figures/fig1a")                  # fig1a.pdf + fig1a.svg

with labviz.theme("Cobalt Citrus", mode="dark"):   # scoped
    fig, axes = labviz.figure("slide", ncols=2)
    ...
    labviz.panel_labels(fig)                       # bold a b c

ax.bar(x, y); labviz.round_bars(ax)                # slightly rounded bar corners
im = labviz.heatmap(M, ax); fig.colorbar(im)       # rounded cells, hairline gaps, palette ramp
sns.heatmap(M, cmap=labviz.sequential("Deep Sea Harvest"))   # or plain; cmap="viridis" is also fine
```

## Readable annotations

Use `annotate()` for values, callouts, and labels over data. Its rounded box uses
the actual axes background with 92% opacity, keeping the text opaque. It defaults
to `zorder=10`, above ordinary lines, markers, and legends. For unusually high
data layers, set a larger `zorder` explicitly. Standard Matplotlib text is not
modified. `label_lines()` uses this helper automatically.

```python
labviz.annotate("4.53 Å", (3, 4.53), ax=ax,
                xytext=(0, 8), textcoords="offset points", ha="center")
labviz.annotate("Reference", (0.98, 1.60), ax=ax,
                xycoords=ax.get_yaxis_transform(), ha="right",
                background_alpha=1, padding=0.25, zorder=20)
labviz.label_lines(ax, background_alpha=0.85)
labviz.label_lines(ax, bbox=None)  # no background; custom bbox dicts also work
```

`background=` overrides the box colour; `background_alpha=0` makes the box fully
transparent, which **does not hide underlying lines**. `padding` is measured in
fractions of the font size. Other keywords pass through to `Axes.annotate()`.

Rounded bars remain explicit: use `round_bars(ax)` after choosing axis limits and
layout. Ordinary `ax.bar()` deliberately retains Matplotlib's square corners.

## What a mode sets

| | paper / print | slides / dark |
|---|---|---|
| widths | 89 mm single, 183 mm double | 13.33 × 7.5 in (16:9) |
| type | 7 pt ticks, 8 pt labels and title | 18 / 20 / 22 pt |
| line, spine, tick | 1.25 pt, 0.6 pt, 3 pt out | 3 pt, 1.2 pt, 6 pt out |
| paper | white | `#fbfafc` light, `#0f172a` dark |

`print` swaps the palette for four greys paired with solid / dashed / dotted / dash-dot lines and o s ^ D markers.

## Colour rules encoded in `labviz.palette()`

1. Colours are checked against the paper (WCAG ≥ 2:1) and nudged in Oklab lightness until they read, so pastel
   palettes work on white and dark palettes work on navy.
2. Series order is chosen for contrast: first the colour that reads best, then always the one farthest from
   what is already in use. `ordered=False` keeps Design Corner's order for ordinal categories.
3. `labviz.sequential(name)` runs paper → strongest palette colour; `labviz.diverging(name)` joins the two most
   distant palette colours through the paper. Both register with matplotlib under `"<name> seq"` / `"<name> div"`.

## Gallery

```bash
python -m labviz.gallery --out gallery                 # 8 chart types × 4 modes, default palette
python -m labviz.gallery --all-palettes --formats png svg
```

## Tests

```bash
PYTHONPATH=src MPLBACKEND=Agg python -m unittest discover -s tests -v
```
