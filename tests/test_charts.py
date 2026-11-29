import base64
from datetime import date, timedelta
from html.parser import HTMLParser
import unittest
import xml.etree.ElementTree as ET

from app import _line_chart, _rossmann_line_chart


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))


class ChartTests(unittest.TestCase):
    def test_forecast_charts_embed_complete_svg_as_images(self):
        dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(40)]
        values = list(range(100, 140))
        future = [dates[-1] + timedelta(days=i) for i in (1, 2)]
        arguments = (dates, values, dates[-3:], [135, 136, 137], future, [140, 141])
        charts = [
            _line_chart(*arguments, "Revenue"),
            _rossmann_line_chart(*arguments),
        ]
        for chart in charts:
            with self.subTest(chart=chart[:70]):
                parser = ImageParser()
                parser.feed(chart)
                self.assertEqual(len(parser.images), 1)
                image = parser.images[0]
                self.assertTrue(image["alt"])
                prefix, encoded = image["src"].split(",", 1)
                self.assertEqual(prefix, "data:image/svg+xml;base64")
                svg = ET.fromstring(base64.b64decode(encoded, validate=True))
                self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                paths = svg.findall("{http://www.w3.org/2000/svg}path")
                self.assertEqual(len(paths), 3)
                self.assertTrue(all(path.attrib["d"] for path in paths))


if __name__ == "__main__":
    unittest.main()
