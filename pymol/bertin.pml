# labviz bertin: No hue: chains in greys of different lightness, each in a different representation, ink outline.
# Usage:  pymol -cq bertin.pml -- my.pdb        (or @bertin.pml inside PyMOL after loading a structure)
# Finds src/labviz/pymol when run from the repo root or from pymol/. Elsewhere, first run:  run /path/to/labviz/src/labviz/pymol/__init__.py, module
python
import importlib.util, os, sys
from pymol import cmd
if "lv_use" not in cmd.keyword:
    try:
        import labviz.pymol
    except ImportError:
        # PyMOL's Python has no matplotlib, so load the module file from the repo root or from pymol/.
        paths = [os.path.join(root, "src", "labviz", "pymol", "__init__.py") for root in (os.getcwd(), os.pardir)]
        paths = [p for p in paths if os.path.exists(p)]
        if not paths:
            raise ImportError("labviz.pymol not found. Run this script from the labviz repo root or from pymol/")
        spec = importlib.util.spec_from_file_location("labviz_pymol", paths[0])
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
# Structure files given after `--` on the command line, skipping any already loaded.
for f in sys.argv[1:]:
    name, ext = os.path.splitext(os.path.basename(f))
    if os.path.isfile(f) and ext.lower() not in (".pml", ".py") and name not in cmd.get_names():
        cmd.load(f)
python end

# ---- style --------------------------------------------------------------
# change the palette here: any key of palettes.json
lv_use Deep Sea Harvest, bertin

# ---- what gets the colour (use one, or combine them) ----------------------
# palette colours by chain (Bertin also varies the representation)
lv_chains
# lv_domains chain A and resi 1-120, chain A and resi 121-240
# protein grey, ligand in the first series colour, site residues as thin sticks
# lv_ligand organic
# helix / sheet / loop
# lv_ss
# B-factor (or conservation in the b column) on the sequential ramp
# lv_bfactor polymer

# ---- view -----------------------------------------------------------------
remove solvent
orient polymer
# paste a saved view for reproducible figures
# set_view (...)

# ---- export: transparent PNG, flat shading, ink outline ------------------------------------
# dpi, width in mm (90 single column, 180 double, 340 slide)
lv_save figures/protein_bertin, 300, 90
