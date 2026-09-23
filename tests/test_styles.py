"""Regression checks for styles, fonts, scope, and exports."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

import labviz
from labviz.fonts import register_fonts


class StyleTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_full_cycles_survive_with_or_without_seaborn(self):
        try:
            import seaborn as sns
        except ImportError:
            sns = None
        for mode in labviz.MODES:
            expected = labviz.rc(mode=mode)["axes.prop_cycle"]
            with self.subTest(mode=mode), labviz.theme(mode=mode):
                self.assertEqual(plt.rcParams["axes.prop_cycle"], expected)
                if sns is not None:
                    from matplotlib.colors import to_rgb
                    self.assertEqual(list(sns.color_palette()),
                                     [to_rgb(c) for c in expected.by_key()["color"]])
            with plt.rc_context(), patch.dict("sys.modules", {"seaborn": None}):
                labviz.use(mode=mode)
                self.assertEqual(plt.rcParams["axes.prop_cycle"], expected)

    def test_print_artists_have_distinct_visible_encodings(self):
        with labviz.theme(mode="print"):
            _, ax = labviz.figure()
            lines = [ax.plot(range(5), np.arange(5) + i)[0] for i in range(4)]
            self.assertGreater(lines[0].get_linewidth(), lines[1].get_linewidth())
            self.assertEqual(lines[1].get_marker(), "o")
            self.assertEqual(lines[2].get_marker(), "|")
            self.assertTrue(lines[3].is_dashed())
            for line in lines[1:3]:
                self.assertGreater(line.get_markeredgewidth(), 0)

    def test_theme_restores_cycle_and_helper_state_after_exception(self):
        with labviz.theme(mode="archive"):
            before = dict(labviz.CURRENT)
            cycle = plt.rcParams["axes.prop_cycle"]
            with self.assertRaises(RuntimeError):
                with labviz.theme(mode="dark"):
                    raise RuntimeError("test")
            self.assertEqual(labviz.CURRENT, before)
            self.assertEqual(plt.rcParams["axes.prop_cycle"], cycle)

    def test_bundled_fonts_cover_used_styles_and_are_registered_once(self):
        files = register_fonts()
        count = len(font_manager.fontManager.ttflist)
        self.assertEqual(register_fonts(), files)
        self.assertEqual(len(font_manager.fontManager.ttflist), count)
        for family in ("Figtree", "Liberation Sans"):
            for weight in ("normal", "semibold", "bold"):
                for style in ("normal", "italic"):
                    props = font_manager.FontProperties(family=family, weight=weight, style=style)
                    resolved = font_manager.findfont(props, fallback_to_default=False)
                    self.assertIn(resolved, files)
        for mode in labviz.MODES:
            with labviz.theme(mode=mode, strict_fonts=True):
                resolved = font_manager.findfont(font_manager.FontProperties())
                self.assertIn(resolved, files)

    def test_strict_font_check_rejects_missing_family(self):
        with self.assertRaises(ValueError):
            labviz.use(font="Labviz nonexistent font 123", strict_fonts=True)

    def test_bundled_outlines_are_compatible_with_pdf_type42(self):
        from fontTools.ttLib import TTFont
        for font_file in register_fonts():
            with TTFont(font_file) as font:
                self.assertIn("glyf", font, font_file)
                self.assertNotIn("CFF ", font, font_file)

    def test_all_modes_export_editable_vector_and_raster_files(self):
        with tempfile.TemporaryDirectory() as folder:
            for mode in labviz.MODES:
                with self.subTest(mode=mode), labviz.theme(mode=mode):
                    fig, ax = labviz.figure("slide" if mode in ("slides", "dark", "bauhaus") else "single")
                    ax.plot([0, 1], [0, 1], label="Sample")
                    labviz.label_lines(ax)
                    labviz.annotate("Note", (0.3, 0.6), ax=ax)
                    written = labviz.save(fig, Path(folder) / mode, formats=("svg", "pdf", "png"))
                    self.assertTrue(all(p.stat().st_size for p in written))
                    self.assertIn(b"/FontFile2", written[1].read_bytes())
                    root = ET.parse(written[0]).getroot()
                    self.assertTrue(root.findall(".//{http://www.w3.org/2000/svg}text"))
                    self.assertFalse(root.findall(".//{http://www.w3.org/2000/svg}image"))
                    plt.close(fig)

    def test_economist_labels_clear_right_ticks_after_export(self):
        with labviz.theme(mode="economist"):
            fig, ax = labviz.figure()
            for i in range(3):
                ax.plot([0, 1], [i, i + 1], label=f"Series {i}")
            labels = labviz.label_lines(ax)
            fig.savefig(io.BytesIO(), format="png")
            fig.canvas.draw()
            right = max(t.get_window_extent().x1 for t in ax.get_yticklabels() if t.get_visible())
            self.assertTrue(all(t.get_window_extent().x0 > right for t in labels))

    def test_key_row_obeys_vertical_position(self):
        with labviz.theme(mode="economist"):
            _, ax = labviz.figure()
            ax.plot([0, 1], [0, 1], label="Sample")
            labels = labviz.key_row(ax, y=1.15)
            self.assertEqual(labels[0].xy[1], 1.15)

    def test_subtitle_and_key_row_keep_left_title(self):
        with labviz.theme(mode="economist", font="DejaVu Sans"):
            _, ax = labviz.figure()
            ax.plot([0, 1], [0, 1], label="Sample")
            ax.set_title("Kept")
            labviz.subtitle(ax, "Units")
            labviz.key_row(ax)
            self.assertEqual(ax.get_title(loc="left"), "Kept")

    def test_key_row_items_do_not_overlap(self):
        for dpi in (72, 120, 300):
            with self.subTest(dpi=dpi), labviz.theme(mode="economist", font="DejaVu Sans"):
                fig, ax = labviz.figure(dpi=dpi)
                for name in ("Wild type", "S195A", "H57A"):
                    ax.plot([0, 1], [0, 1], label=name)
                labels = labviz.key_row(ax)
                fig.canvas.draw()
                swatches = [a for a in ax.texts if a.get_text() == ""]
                for text, next_swatch in zip(labels, swatches[1:]):
                    self.assertLess(text.get_window_extent().x1, next_swatch.get_window_extent().x0)

    def test_transparent_axes_annotation_uses_mode_paper(self):
        from matplotlib.colors import to_rgba
        with labviz.theme(mode="dark"):
            _, ax = labviz.figure()
            label = labviz.annotate("Note", (0, 0), ax=ax, background="auto")
            self.assertEqual(label.get_bbox_patch().get_facecolor(),
                             to_rgba(labviz.COLOURS["dark"]["paper"], 0.92))


if __name__ == "__main__":
    unittest.main()
