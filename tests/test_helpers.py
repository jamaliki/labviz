"""Annotation defaults, overrides, and editable export regression checks."""

import io
import unittest
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba

import labviz


class AnnotationTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_defaults_use_actual_axes_background_and_top_layer(self):
        for mode in labviz.MODES:
            with self.subTest(mode=mode), labviz.theme(mode=mode, font="DejaVu Sans"):
                fig, ax = labviz.figure()
                ax.set_facecolor("#234567")
                label = labviz.annotate("Value", (0.5, 0.5), ax=ax)
                line, = ax.plot([0, 1], [0.5, 0.5])  # Added after the label.
                box = label.get_bbox_patch()
                self.assertEqual(box.get_facecolor(), to_rgba("#234567", 0.92))
                self.assertEqual(box.get_boxstyle().pad, 0.2)
                self.assertGreater(label.get_zorder(), line.get_zorder())
                self.assertIsNone(label.get_alpha())  # Opacity applies to box only.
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
        label = labviz.annotate("Clear", (1, 1), ax=ax, background_alpha=0)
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
            labels = labviz.label_lines(ax, background_alpha=0.6, zorder=25)
            self.assertEqual(len(labels), 1)
            self.assertEqual(labels[0].get_bbox_patch().get_alpha(), 0.6)
            self.assertEqual(labels[0].get_zorder(), 25)
            self.assertIsNone(labviz.label_lines(ax, bbox=None)[0].get_bbox_patch())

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


if __name__ == "__main__":
    unittest.main()
