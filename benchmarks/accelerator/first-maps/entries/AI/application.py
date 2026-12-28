"""Estimate raster allocation for label artwork with a bleed on every edge."""

from operator import itemgetter


_UNITS = ("mm", "in", "pt")
# Length of one thousandth of each unit in a common integer scale.
_STEPS = (360, 9144, 127)
_INCH = 9_144_000


def label():
    return "Pixel area of print proofs including bleed"


def unique(seed, n):
    def dimension(thousandths):
        return f"{thousandths // 1000}.{thousandths % 1000:03d}"

    # A grid of trim sizes, with a small offset for each stock collection.
    collection, start = divmod(seed - 1, 65536)
    dx, dy = divmod(collection, 128)
    rows = []
    for i in range(n):
        code = (start * 7919 + i * 40503) % 65536
        profile = code >> 12
        unit = profile % 3
        base, step = ((24000, 2000), (750, 125), (54000, 6000))[unit]
        width = dimension(base + dx + (code & 63) * step)
        height = dimension(base + dy + ((code >> 6) & 63) * step)
        bleed = ("0.000 mm", "3.000 mm", "0.125 in", "6.000 pt")[profile % 4]
        dpi = (150, 300, 600, 1200)[profile // 4]
        rows.append(f"{width} x {height} {_UNITS[unit]} + {bleed} @ {dpi} dpi")
    return tuple(rows)


def convert(item):
    w, _, h, unit, _, bleed, edge_unit, _, dpi, _ = item.split()
    scale = _STEPS[_UNITS.index(unit)]
    margin = 2 * int(bleed.replace(".", "")) * _STEPS[_UNITS.index(edge_unit)]
    resolution = int(dpi)
    width = int(w.replace(".", "")) * scale + margin
    height = int(h.replace(".", "")) * scale + margin
    columns = (width * resolution + _INCH - 1) // _INCH
    rows = (height * resolution + _INCH - 1) // _INCH
    return columns * rows


def fast(items):
    if not items:
        return ()
    if len(items) == 1:
        return (convert(items[0]),)
    areas = dict.fromkeys(items)
    if len(areas) == 1:
        return (convert(items[0]),) * len(items)

    profiles = {}
    for item in areas:
        w, _, h, suffix = item.split(" ", 3)
        profile = profiles.get(suffix)
        if profile is None:
            unit, _, bleed, edge_unit, _, dpi, _ = suffix.split()
            resolution = int(dpi)
            scale = resolution * _STEPS[_UNITS.index(unit)]
            margin = 2 * int(bleed.replace(".", "")) * _STEPS[_UNITS.index(edge_unit)]
            bias = resolution * margin + _INCH - 1
            axes = {}
            profiles[suffix] = scale, bias, axes
        else:
            scale, bias, axes = profile
        columns = axes.get(w)
        if columns is None:
            columns = axes[w] = (int(w.replace(".", "")) * scale + bias) // _INCH
        rows = axes.get(h)
        if rows is None:
            rows = axes[h] = (int(h.replace(".", "")) * scale + bias) // _INCH
        areas[item] = columns * rows

    if len(areas) == len(items):
        return tuple(areas.values())
    return itemgetter(*items)(areas)
