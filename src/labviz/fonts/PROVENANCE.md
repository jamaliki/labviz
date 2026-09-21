# Bundled fonts

These unmodified static faces are package data. labviz registers them with
Matplotlib at runtime; it neither downloads fonts nor installs system fonts.

- **Figtree:** Regular, SemiBold, Bold and their italic faces from
  https://github.com/erikdkennedy/figtree, commit
  `032dfa7fe219ef3a02890d6d3add84eacc9aebfe`, `fonts/ttf/`.
  Copyright 2022 The Figtree Project Authors. See `Figtree-OFL.txt`.
- **TeX Gyre Heros 2.004:** regular, italic, bold and bold italic OpenType
  faces from https://mirrors.ctan.org/fonts/tex-gyre.zip, retrieved 2026-09-21.
  Helvetica-compatible design; no Helvetica files are included.
  See the upstream Heros README/manifest, `GUST-FONT-LICENSE.txt`, and
  `LPPL-1.3c.txt`. Only the four uncondensed OpenType faces are bundled;
  the upstream manifest also lists other formats and condensed faces.

The `SHA256SUMS.txt` file records the exact font binaries distributed here.
Keep licenses and this provenance with redistributed font files.
