import unittest
import xml.etree.ElementTree as ET
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from svg_compat import SvgCompatibilityError, normalize_svg_text


class SvgCompatTest(unittest.TestCase):
    def test_removes_numeric_px_sizes_and_preserves_viewbox(self):
        out = normalize_svg_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="11px" '
            'height="15px" viewBox="0 0 11 15"><path d="M0 0"/></svg>',
        )
        root = ET.fromstring(out)

        self.assertEqual(root.get("width"), "11")
        self.assertEqual(root.get("height"), "15")
        self.assertEqual(root.get("viewBox"), "0 0 11 15")

    def test_flattens_decoded_whitespace_in_path_data(self):
        out = normalize_svg_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="11px" '
            'height="11px" viewBox="0 0 11 11">'
            '<path d="M5,5&#10;&#9;C1,1 2,2 3,3&#xA;&#x9;z" />'
            "</svg>",
        )
        path = ET.fromstring(out).find("{http://www.w3.org/2000/svg}path")

        self.assertEqual(path.get("d"), "M5,5 C1,1 2,2 3,3 z")

    def test_converts_param_style_to_presentation_attribute(self):
        out = normalize_svg_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="11px" '
            'height="11px" viewBox="0 0 11 11">'
            '<path d="M0 0" style="fill:param(fill)" />'
            "</svg>",
        )
        path = ET.fromstring(out).find("{http://www.w3.org/2000/svg}path")

        self.assertEqual(path.get("fill"), "param(fill)")
        self.assertIsNone(path.get("style"))

    def test_preserves_existing_and_extended_param_attributes(self):
        out = normalize_svg_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="580" height="580" '
            'viewBox="0 0 580 580"><path d="M0 0" fill="param(fill)" '
            'fill-opacity="param(fill-opacity)" stroke="param(outline)" '
            'stroke-opacity="param(outline-opacity)" '
            'stroke-width="param(outline-width)" /></svg>',
        )
        path = ET.fromstring(out).find("{http://www.w3.org/2000/svg}path")

        self.assertEqual(path.get("fill"), "param(fill)")
        self.assertEqual(path.get("fill-opacity"), "param(fill-opacity)")
        self.assertEqual(path.get("stroke"), "param(outline)")
        self.assertEqual(path.get("stroke-opacity"), "param(outline-opacity)")
        self.assertEqual(path.get("stroke-width"), "param(outline-width)")

    def test_keeps_non_param_style_declarations(self):
        out = normalize_svg_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="4.8" height="4.8">'
            '<path d="M0 0" style="fill:none;stroke:#000;stroke-width:.5px" />'
            "</svg>",
        )
        path = ET.fromstring(out).find("{http://www.w3.org/2000/svg}path")

        self.assertEqual(path.get("style"), "fill:none;stroke:#000;stroke-width:.5px")

    def test_rejects_invalid_xml(self):
        with self.assertRaises(SvgCompatibilityError):
            normalize_svg_text('<svg xmlns="http://www.w3.org/2000/svg"><path></svg>')


if __name__ == "__main__":
    unittest.main()
