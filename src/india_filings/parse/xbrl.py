import xml.etree.ElementTree as ET
from html.parser import HTMLParser


def parse_file(path):
    """Facts from an XBRL filing as a list of row dicts. Handles raw XBRL
    (.xml) and inline XBRL (.html/.htm with ix: tags)."""
    with open(path, "rb") as fh:
        data = fh.read()
    low = data.lower()
    if b"ix:nonfraction" in low or b"ix:nonnumeric" in low or low.lstrip()[:5] == b"<html":
        return _inline(data.decode("utf-8", "replace"))
    return _xbrl(data)


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _xbrl(data):
    root = ET.fromstring(data)
    rows = []
    for el in root.iter():
        ctx = el.get("contextRef")
        val = (el.text or "").strip()
        if ctx and val:
            rows.append({"concept": _local(el.tag), "context": ctx,
                         "unit": el.get("unitRef", ""),
                         "decimals": el.get("decimals", ""), "value": val})
    return rows


class _IX(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self._stack = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("ix:nonfraction", "ix:nonnumeric"):
            a = dict(attrs)
            self._stack.append({"name": a.get("name", ""), "ctx": a.get("contextref", ""),
                                "unit": a.get("unitref", ""), "scale": a.get("scale", ""),
                                "buf": []})

    def handle_data(self, data):
        if self._stack:
            self._stack[-1]["buf"].append(data)

    def handle_endtag(self, tag):
        if tag in ("ix:nonfraction", "ix:nonnumeric") and self._stack:
            f = self._stack.pop()
            self.rows.append({"concept": f["name"].split(":")[-1], "context": f["ctx"],
                              "unit": f["unit"], "decimals": f["scale"],
                              "value": "".join(f["buf"]).strip()})


def _inline(html):
    p = _IX()
    p.feed(html)
    return p.rows
