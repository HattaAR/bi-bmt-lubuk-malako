"""Read the SVG payload from the chart image rendered through st.html."""
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree.ElementTree import fromstring


class _Images(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.images = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))


def chart_svg(html, cls):
    for node in _Images(html).images:
        if cls in node.get("class", "").split():
            prefix, payload = node["src"].split(",", 1)
            if prefix != "data:image/svg+xml":
                raise ValueError("Expected embedded SVG")
            return fromstring(unquote(payload))
    raise AssertionError(f"Missing SVG image {cls}")
