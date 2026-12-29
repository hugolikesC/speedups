"""Print fractional-inch labels from a sign shop's metric cut list."""

from math import gcd as _gcd


def label():
    return "Sign blanks from millimetres to fractional inches"


def make(seed, n, k):
    if not n:
        return ()
    rows = []
    for i in range(n):
        # Walk a grid of stock dimensions in 5 mm increments.
        cell = (7_919 * seed + 1_009 * (i % k)) % 65_536
        x, y = divmod(cell, 256)
        width, height = 100 + 5 * x, 100 + 5 * y
        rows.append(b"%04dx%04d mm,JOB%d-P%04d" % (width, height, seed, i + 1))
    return tuple(rows)


def prepare(item):
    """Extract the metric size without the job and piece numbers."""
    return item[:12].decode("ascii")


def _inches(mm):
    # One millimetre is exactly 80/127 of a sixteenth of an inch.
    whole, part = divmod((80 * mm + 63) // 127, 16)
    if not part:
        return str(whole)
    common = _gcd(part, 16)
    fraction = f"{part // common}/{16 // common}"
    return f"{whole} {fraction}" if whole else fraction


def finish(value):
    width = _inches(int(value[:4]))
    height = _inches(int(value[5:9]))
    return f"{width} x {height} in"


def fast(items):
    # Only the two fixed-width fields affect a label. Either side can
    # use the same conversion, even on opposite axes of different pieces.
    labels = {}
    sides = {}
    result = []
    for row in items:
        size = row[:9]
        text = labels.get(size)
        if text is None:
            w, h = size[:4], size[5:]
            width = sides.get(w)
            if width is None:
                width = sides[w] = _inches(int(w))
            height = sides.get(h)
            if height is None:
                height = sides[h] = _inches(int(h))
            text = labels[size] = f"{width} x {height} in"
        result.append(text)
    return tuple(result)
