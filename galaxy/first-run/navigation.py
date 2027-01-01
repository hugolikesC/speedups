"""Make a lightweight offline navigation layer over the original first-answer illustration."""
from base64 import b64encode
from html import escape
from pathlib import PurePosixPath
import re
from urllib.parse import quote, urlparse, parse_qs
from xml.etree import ElementTree as ET

from catalog import GROUPS, HUB, FOLDER, CHART
from art import POINTS, box


def interactive(files):
    image = b64encode(files["Artwork/First answer chart.jpg"]).decode("ascii")
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'viewBox="0 0 1600 1000" width="1600" height="1000">',
        '<title>Speedups Galaxy · Open a report in Obsidian</title>',
        '<desc>Choose a star for an individual report, a side panel for a reading route, or the '
        'center for the guide. Use the tab key to focus a destination and enter to open it.</desc>',
        '<style>a{cursor:pointer} a .hit{fill:transparent;stroke:transparent;stroke-width:3} '
        'a:hover .hit,a:focus .hit{stroke:#fff;fill:#bce1ff;fill-opacity:.16}'
        '.caption{visibility:hidden;pointer-events:none} a:hover .caption,a:focus .caption{visibility:visible}'
        'text{font:500 20px system-ui,sans-serif;fill:#f2f6ff}</style>',
        f'<image width="1600" height="1000" xlink:href="data:image/jpeg;base64,{image}"/>']
    names = {}
    for filename, data in files.items():
        if filename.startswith(FOLDER+"/Reports/") and filename.endswith(".md"):
            src = re.search(r'(?m)^source_path: "benchmarks/accelerator/([^"]+)/SUMMARY.md"$',data.decode())
            assert src
            names[src.group(1)] = filename
    assert len(names) == sum(len(g.papers) for g in GROUPS)

    def caption(text):
        return (f'<g class="caption"><rect x="38" y="881" width="1524" height="85" rx="14" fill="#071121"/>'
                f'<text x="800" y="932" text-anchor="middle">{escape(text)}</text></g>')

    def note(title):
        return f"{FOLDER}/{title}.md"

    def target(path, rect, description=None):
        assert path in files
        label = escape(description or PurePosixPath(path).stem)
        x,y,w,h,r = rect
        href = "obsidian://open?vault=Speedups%20Galaxy&amp;file="+quote(path,safe="")
        parts.append(f'<a xlink:href="{href}" tabindex="0" aria-label="{label}"><title>{label}</title>'
                     f'<rect class="hit" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'
                     +caption(description or PurePosixPath(path).stem)+'</a>')

    parts.append('<text x="800" y="932" text-anchor="middle">Tab to explore · Enter to open</text>')
    target(note(HUB),(727,438,146,146,73))
    for j,g in enumerate(GROUPS):
        target(note(g.title),(*box(j),18))
        for (x,y),key in zip(POINTS[j],g.papers,strict=True):
            target(names[key],(x-22,y-22,44,44,22))
    target(CHART,(48,44,202,54,12),"Open the Obsidian canvas")
    target("Start Here.md",(1325,44,227,54,12),"Home")
    parts.append("</svg>")
    out = "".join(parts).encode()
    tree = ET.fromstring(out)
    links = tree.findall("{http://www.w3.org/2000/svg}a")
    assert len(links) == len(names) + len(GROUPS) + 3
    seen = set()
    areas = []
    for a in links:
        rect = a.find("{http://www.w3.org/2000/svg}rect")
        x, y, w, h = (int(rect.attrib[k]) for k in ("x", "y", "width", "height"))
        assert 0 <= x < x+w <= 1600 and 0 <= y < y+h <= 1000
        assert all(x+w <= a or a+c <= x or y+h <= b or b+d <= y for a,b,c,d in areas)
        areas.append((x,y,w,h))
        url = urlparse(a.attrib["{http://www.w3.org/1999/xlink}href"])
        request = parse_qs(url.query,strict_parsing=True)
        assert (url.scheme,url.netloc) == ("obsidian","open")
        assert request["vault"] == ["Speedups Galaxy"]
        path, = request["file"]
        assert path in files and path not in seen
        seen.add(path)
    assert set(names.values()) <= seen
    return out
