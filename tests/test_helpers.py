"""Tests for annotation defaults, options, and editable SVG text."""

import io
import unittest
import xml.etree.ElementTree as ET

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba

import labviz


class AnnotationTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_default_has_no_box_and_draws_above_data(self):
        for mode in labviz.MODES:
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure()
                label = labviz.annotate("Value", (0.5, 0.5), ax=ax)
                line, = ax.plot([0, 1], [0.5, 0.5])  # Added after the label.
                self.assertIsNone(label.get_bbox_patch())
                self.assertGreater(label.get_zorder(), line.get_zorder())
                fig.canvas.draw()

    def test_auto_background_uses_axes_then_figure_colour(self):
        for mode in labviz.MODES:
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure()
                label = labviz.annotate("Value", (0.5, 0.5), ax=ax, background="auto")
                self.assertEqual(label.get_bbox_patch().get_facecolor(), to_rgba(fig.get_facecolor(), 0.92))
                ax.set_facecolor("#234567")
                label = labviz.annotate("Value", (0.5, 0.5), ax=ax, background="auto")
                box = label.get_bbox_patch()
                self.assertEqual(box.get_facecolor(), to_rgba("#234567", 0.92))
                self.assertEqual(box.get_boxstyle().pad, 0.2)
                self.assertIsNone(label.get_alpha())  # Opacity applies to the box only.
                fig.canvas.draw()

    def test_custom_background_padding_and_coordinates(self):
        fig, ax = plt.subplots()
        label = labviz.annotate("Reference", (0.9, 0.5), ax=ax,
                                xycoords=ax.get_yaxis_transform(), xytext=(2, 4),
                                textcoords="offset points", background="red",
                                background_alpha=0.4, padding=0.5, zorder=30)
        self.assertEqual(label.get_bbox_patch().get_facecolor(), to_rgba("red", 0.4))
        self.assertEqual(label.get_bbox_patch().get_boxstyle().pad, 0.5)
        self.assertEqual(label.get_position(), (2, 4))
        self.assertEqual(label.get_zorder(), 30)
        fig.canvas.draw()

    def test_box_can_be_removed_replaced_or_transparent(self):
        fig, ax = plt.subplots()
        self.assertIsNone(labviz.annotate("Bare", (0, 0), ax=ax, bbox=None).get_bbox_patch())
        style = {"facecolor": "blue", "boxstyle": "square,pad=0.1"}
        label = labviz.annotate("Custom", (0, 1), ax=ax, bbox=style)
        self.assertEqual(label.get_bbox_patch().get_facecolor(), to_rgba("blue"))
        self.assertEqual(style, {"facecolor": "blue", "boxstyle": "square,pad=0.1"})
        label = labviz.annotate("Clear", (1, 1), ax=ax, background="auto", background_alpha=0)
        self.assertEqual(label.get_bbox_patch().get_alpha(), 0)

    def test_invalid_box_options_fail(self):
        for kwargs in ({"padding": -1}, {"padding": float("nan")},
                       {"background_alpha": -0.1}, {"background_alpha": 1.1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                labviz.annotate("Invalid", (0, 0), **kwargs)

    def test_line_labels_share_defaults_and_allow_override(self):
        with labviz.theme(font="DejaVu Sans"):
            fig, ax = plt.subplots()
            ax.plot([0, 1], [0, 1], label="Series")
            self.assertIsNone(labviz.label_lines(ax)[0].get_bbox_patch())
            labels = labviz.label_lines(ax, background="auto", background_alpha=0.6, zorder=25)
            self.assertEqual(len(labels), 1)
            self.assertEqual(labels[0].get_bbox_patch().get_alpha(), 0.6)
            self.assertEqual(labels[0].get_zorder(), 25)

    def test_svg_keeps_annotation_as_text_without_raster(self):
        with labviz.theme(font="DejaVu Sans"):
            fig, ax = labviz.figure()
            label = labviz.annotate("Editable label", (0.5, 0.5), ax=ax)
            stream = io.StringIO()
            fig.savefig(stream, format="svg")
        svg = ET.fromstring(stream.getvalue())
        ns = {"s": "http://www.w3.org/2000/svg"}
        self.assertIn(label.get_text(), [t.text for t in svg.findall(".//s:text", ns)])
        self.assertFalse(svg.findall(".//s:image", ns))


class LayoutTests(unittest.TestCase):
    """Labels, legends and bars must not cover data or each other."""

    def tearDown(self):
        plt.close("all")

    def test_caps_keep_units(self):
        from labviz.helpers import _upper
        cases = {"Inhibitor (nM)": "INHIBITOR (nM)", "IC$_{50}$ 50 nM": "IC$_{50}$ 50 nM",
                 "Conversion at 24 h": "CONVERSION AT 24 h", "Optimum shifts with pH": "OPTIMUM SHIFTS WITH pH",
                 "Wild type": "WILD TYPE", "Product (µM)": "PRODUCT (µM)"}
        for text, expected in cases.items():
            self.assertEqual(_upper(text), expected)

    def test_caps_keep_left_title(self):
        with labviz.theme(mode="archive", font="DejaVu Sans"):
            fig, ax = labviz.figure()
            ax.set_title("Mutants slow turnover")
            labviz.caps(fig)
            self.assertEqual(ax.get_title(loc="left"), "MUTANTS SLOW TURNOVER")

    def test_round_bars_keep_bar_extent_and_square_base(self):
        for mode in ("paper", "slides"):
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure()
                bars = ax.bar([0, 1, 2], [3, -2, 5])
                fig.canvas.draw()
                before = [b.get_window_extent() for b in bars]
                new = labviz.round_bars(ax)
                fig.canvas.draw()
                for b, p in zip(before, new):
                    after = p.get_window_extent()
                    for got, want in zip(after.extents, b.extents):
                        self.assertAlmostEqual(got, want, delta=0.5)
                    base_y = ax.transData.transform((0, 0))[1]
                    verts = p.get_path().vertices
                    # two vertices sit exactly on the baseline: the square corners
                    self.assertEqual(int(np.sum(np.isclose(verts[:-1, 1], base_y))), 2)

    def test_legend_boxed_clears_scatter_without_squashing(self):
        rng = np.random.default_rng(0)
        for mode in ("paper", "slides", "bauhaus"):
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure("halfslide" if mode != "paper" else "single")
                for c in range(3):
                    ax.scatter(rng.normal(c, 0.5, 40), rng.normal(c, 0.5, 40), label=f"S{c}")
                lo, hi = ax.get_ylim()
                leg = labviz.legend_boxed(ax)
                labviz.panel_labels(fig)
                fig.canvas.draw()
                from labviz.helpers import _covers_data
                self.assertFalse(_covers_data(ax, leg.get_window_extent()))
                self.assertLessEqual(ax.get_ylim()[1] - lo, (hi - lo) * 1.2 + 1e-9)

    def test_label_lines_stay_inside_axes_and_apart(self):
        with labviz.theme(mode="slides", font="DejaVu Sans"):
            fig, ax = labviz.figure("halfslide")
            for k in range(5):
                ax.plot([0, 1], [0, 10 + 0.1 * k], label=f"Line {k}")
            labels = labviz.label_lines(ax)
            fig.canvas.draw()
            boxes = sorted((t.get_window_extent() for t in labels), key=lambda b: b.y0)
            for a, b in zip(boxes, boxes[1:]):
                self.assertLessEqual(a.y1, b.y0 + 1)
            self.assertGreaterEqual(boxes[0].y0, ax.bbox.y0 - 1)
            self.assertLessEqual(boxes[-1].y1, ax.bbox.y1 + 1)

    def test_markers_spaced_on_dense_lines_only(self):
        import tempfile
        for mode in ("bauhaus", "print"):
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"), tempfile.TemporaryDirectory() as d:
                fig, ax = labviz.figure()
                ax.plot([0, 1], [0, 1])  # print: first cycle entry has no marker; take the next one
                curve, = ax.plot(np.linspace(0, 1, 60), np.linspace(0, 1, 60) ** 2)  # unlabelled, like most fits
                points, = ax.plot(np.arange(8), np.arange(8) * 0.01, "o", label="data")
                labviz.save(fig, f"{d}/fig", formats=("png",))
                self.assertIsNotNone(curve.get_markevery())
                self.assertIsNone(points.get_markevery())

    def test_print_scatter_series_get_distinct_markers(self):
        with labviz.theme(mode="print", font="DejaVu Sans"):
            fig, ax = labviz.figure()
            groups = [ax.scatter([k, k + 1], [k, k + 1], label=f"S{k}") for k in range(3)]
            labviz.legend_boxed(ax)
            shapes = {(len(g.get_paths()[0].vertices), tuple(g.get_facecolor()[0])) for g in groups}
            self.assertEqual(len(shapes), 3)

    def test_panel_label_clears_axis_label(self):
        for mode in ("paper", "slides"):
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure()
                ax.set(ylabel="Melting temperature (°C)", title="Title")
                label, = labviz.panel_labels(fig)
                fig.canvas.draw()
                self.assertLess(label.get_window_extent().x1, ax.yaxis.label.get_window_extent().x0)


if __name__ == "__main__":
    unittest.main()
