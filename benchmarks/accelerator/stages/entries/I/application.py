"""Dual-unit labels for the internal dimensions of rectangular storage bins."""
from math import gcd as _gcd


_PREFIX = 15  # Fourteen serial digits and one space.


def label():
    return "Storage bin dimensions in metric and fractional inches"


def make(seed, n, k):
    rows = []
    for i in range(n):
        model = i % k
        width = 100 + 5 * ((13 * seed + 37 * model) % 100)
        depth = 75 + 5 * ((29 * seed + 41 * model) % 99)
        height = 25 + 5 * ((23 * seed + 31 * model) % 80)
        serial = 10000 * seed + i + 1
        rows.append(b"%014d %dx%dx%d" % (serial, width, depth, height))
    return tuple(rows)


def prepare(item):
    return item[_PREFIX:]


def _inches(mm):
    # A millimetre is 80/127 of a sixteenth of an inch.
    whole, part = divmod((80 * mm + 63) // 127, 16)
    if not part:
        return b"%d" % whole
    divisor = _gcd(part, 16)
    fraction = b"%d/%d" % (part // divisor, 16 // divisor)
    return b"%d %s" % (whole, fraction) if whole else fraction


def _render(size, volume, width, depth, height):
    litres, tenths = divmod((volume + 50000) // 100000, 10)
    return b"%s mm / %s x %s x %s in / %d.%d L" % (
        size, width, depth, height, litres, tenths)


def finish(value):
    w, d, h = map(int, value.split(b"x"))
    return _render(value, w * d * h, _inches(w), _inches(d), _inches(h))


def fast(items):
    if len(items) < 2:
        return tuple(map(finish, map(prepare, items)))

    labels = {}
    sides = {}

    def side(token):
        mm = int(token)
        sides[token] = pair = (mm, _inches(mm))
        return pair

    result = []
    lookup = sides.get
    for item in items:
        size = item[_PREFIX:]
        text = labels.get(size)
        if text is None:
            a, b, c = size.split(b"x")
            w, width = lookup(a) or side(a)
            d, depth = lookup(b) or side(b)
            h, height = lookup(c) or side(c)
            text = _render(size, w * d * h, width, depth, height)
            labels[size] = text
        result.append(text)
    return tuple(result)
