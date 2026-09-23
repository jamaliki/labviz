# labviz bertin: Print. No hue: greys by lightness and a different representation per chain, ink outline.
# Usage:  pymol -cq bertin.pml -- my.pdb        (or @bertin.pml inside PyMOL after loading a structure)
# Requires the labviz package on PyMOL's path; run it once with:  run /path/to/labviz/src/labviz/pymol/__init__.py
python
import sys, os
try:
    import labviz.pymol
except ImportError:
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    exec(open(os.path.join(here, "..", "src", "labviz", "pymol", "__init__.py")).read())
python end

# ---- style --------------------------------------------------------------
lv_use Deep Sea Harvest, bertin          # change the palette here: any key of palettes.json

# ---- what gets the colour (keep one, or combine) --------------------------
lv_chains                         # palette colours by chain (Bertin also varies the representation)
# lv_domains chain A and resi 1-120, chain A and resi 121-240
# lv_ligand organic                # protein grey, ligand in the first series colour, site residues as thin sticks
# lv_ss                            # helix / sheet / loop
# lv_bfactor polymer               # B-factor (or conservation in the b column) on the sequential ramp

# ---- view -----------------------------------------------------------------
remove solvent
orient polymer
# set_view (...)                   # paste a saved view for reproducible figures

# ---- export: transparent PNG, flat shading, ink outline ------------------------------------
lv_save figures/protein_bertin, 300, 90   # dpi, width in mm (90 single column, 180 double, 340 slide)
