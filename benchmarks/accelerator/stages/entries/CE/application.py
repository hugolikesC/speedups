"""Display badges for still images in a media project."""

from math import gcd as _gcd


def label():
    return "Image dimensions and aspect ratio after rotation"


def make(seed, n, k):
    records = []
    for i in range(n):
        # Walk a grid of export sizes in eight-pixel increments.
        cell = (seed + 7919 * (i % k)) % 65536
        row, column = divmod(cell, 256)
        width, height = 480 + 8 * column, 480 + 8 * row
        turns = (seed + i) % 4
        if turns % 2:
            width, height = height, width
        records.append(f"{width:04d}x{height:04d}@{turns} still-{seed}-{i + 1:04d}.jpg")
    return tuple(records)


def prepare(item):
    """Pack the two displayed dimensions into one decimal size code."""
    width, height = item[:4], item[5:9]
    return int(height + width if item[10] in "13" else width + height)


def _aspect(w, h):
    if w == h:
        return "square, 1:1"
    orientation = "landscape" if w > h else "portrait"
    divisor = _gcd(w, h)
    return f"{orientation}, {w // divisor}:{h // divisor}"


def finish(value):
    w, h = divmod(value, 10000)
    # One hundredth of a megapixel is 10,000 pixels. Round ties up.
    whole, hundredths = divmod((w * h + 5000) // 10000, 100)
    return f"{w:,} x {h:,} px, {_aspect(w, h)}, {whole}.{hundredths:02d} MP"


def _axis(axes, digits):
    pixels = int(digits)
    entry = pixels, f"{pixels:,}", {}
    axes[digits] = entry
    return entry


def fast(items):
    # Each axis can serve as a width or height. Its row stores badges by height.
    axes = {}
    areas = {}
    find = axes.get
    result = []
    append = result.append
    for item in items:
        x, y = item[:4], item[5:9]
        if item[10] in "13":
            x, y = y, x
        left = find(x)
        if left is None:
            left = _axis(axes, x)
        row = left[2]
        badge = row.get(y)
        if badge is None:
            right = find(y)
            if right is None:
                right = _axis(axes, y)
            w, h = left[0], right[0]
            units = (w * h + 5000) // 10000
            area = areas.get(units)
            if area is None:
                whole, fraction = divmod(units, 100)
                area = areas[units] = f"{whole}.{fraction:02d} MP"
            badge = row[y] = f"{left[1]} x {right[1]} px, {_aspect(w, h)}, {area}"
        append(badge)
    return tuple(result)
