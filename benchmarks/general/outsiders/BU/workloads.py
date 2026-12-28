"""Tile distortion reports for an RGB565 thumbnail preview."""

from random import Random

try:
    from math import sumprod
except ImportError:
    from operator import mul

    def sumprod(a, b):
        return sum(map(mul, a, b))


def label():
    return ("RGB565 image error at overview and zoom levels",
            "RGB565 image error for a single grid of separate tiles")


def cases(seed):
    draw = Random(seed).random

    # Interleave coordinate bits so an aligned quadtree tile is contiguous.
    spread = [sum(((i >> b) & 1) << (2*b) for b in range(6)) for i in range(64)]
    planes = []
    for steps in (31, 63, 31):
        first, last, accent = (int(256*draw()) for _ in range(3))
        errors = [0] * 4096
        for y in range(64):
            for x in range(64):
                t = x + y
                value = (first*(126-t) + last*t + 63) // 126
                if 12 <= x < 52 and 22 <= y < 42:
                    value = accent
                code = (value*steps + 127) // 255
                decoded = (code*255 + steps//2) // steps
                errors[spread[x] + 2*spread[y]] = value - decoded
        planes.append(tuple(errors))
    sources = tuple(planes)

    def tiles(x0, y0, side, size):
        for y in range(y0, y0+side, size):
            for x in range(x0, x0+side, size):
                start = spread[x] + 2*spread[y]
                for channel in range(3):
                    yield channel, start, start + size*size

    overview = []
    for size in (64, 32, 16):
        overview.extend(tiles(0, 0, 64, size))
    quadrant = int(4*draw())
    overview.extend(tiles(32*(quadrant % 2), 32*(quadrant // 2), 32, 8))
    grid = tuple(tiles(0, 0, 64, 8))
    return {"ordinary": ("energy", sources, tuple(overview)),
            "adverse": ("energy", sources, grid)}


def _squares(source, a, b):
    part = source[a:b]
    return sumprod(part, part)


def _sales(source, a, b):
    return sum(n*price - credit for n, price, credit in source[a:b])


def _breaks(source, a, b):
    return source.count(b"\n", a, b)


def special(payload):
    """Use direct scans or store cumulative totals only at requested cuts."""
    kind, sources, queries = payload
    if kind == "energy":
        scan = _squares
    elif kind == "sales":
        scan = _sales
    elif kind == "breaks":
        scan = _breaks
    else:
        raise ValueError(kind)

    if sum(b-a for _, a, b in queries) <= sum(map(len, sources)):
        return tuple(scan(sources[k], a, b) for k, a, b in queries)

    tables = [{} for _ in sources]
    for k, a, b in queries:
        tables[k][a] = tables[k][b] = 0
    for source, table in zip(sources, tables):
        if not table:
            continue
        cuts = sorted(table)
        previous = cuts[0]
        total = 0
        for end in cuts[1:]:
            total += scan(source, previous, end)
            table[end] = total
            previous = end
    return tuple(tables[k][b] - tables[k][a] for k, a, b in queries)
