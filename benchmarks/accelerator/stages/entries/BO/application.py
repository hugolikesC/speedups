"""Turn numeric picture mat listings into shop category breadcrumbs."""

from math import gcd as _gcd


def label():
    return "Picture mat catalog paths with fractional opening sizes"


def make(seed, n, k):
    records = []
    for i in range(n):
        # Four textures, eight colors and two independent 64-step dimensions.
        variant = (1021 * seed + 4051 * (i % k)) % (4 * 8 * 64 * 64)
        style, dimensions = divmod(variant, 64 * 64)
        texture, color = divmod(style, 8)
        across, down = divmod(dimensions, 64)
        category = (10 * texture + color) * 1_000_000 + (40 + across) * 1000 + 64 + down
        listing = (8191 * seed + i) % 10_000_000
        records.append(category * 10_000_000 + listing)
    return tuple(records)


def prepare(item):
    """Recover the eight-digit supplier category, including leading zeros."""
    return str(item // 10_000_000).zfill(8)


def _heading(texture, color):
    surface = ("Smooth", "Pebbled", "Linen", "Suede")[texture]
    face = ("White", "Ivory", "Sand", "Stone", "Black", "Navy", "Sage", "Rust")[color]
    return f"Window mats > {surface} > {face} > "


def _inches(eighths):
    whole, rest = divmod(eighths, 8)
    if not rest:
        return str(whole)
    divisor = _gcd(rest, 8)
    fraction = f"{rest // divisor}/{8 // divisor}"
    return f"{whole} {fraction}" if whole else fraction


def finish(value):
    heading = _heading(int(value[0]), int(value[1]))
    a, b = int(value[2:5]), int(value[5:])
    if a > b:
        a, b = b, a
    return f"{heading}{_inches(a)} x {_inches(b)} in"


def fast(items):
    paths = {}
    headings = [None] * 40
    openings = {}
    lengths = {}
    result = []
    for item in items:
        category = item // 10_000_000
        path = paths.get(category)
        if path is None:
            style, size = divmod(category, 1_000_000)
            heading = headings[style]
            if heading is None:
                heading = headings[style] = _heading(style // 10, style % 10)

            opening = openings.get(size)
            if opening is None:
                a, b = divmod(size, 1000)
                if a > b:
                    a, b = b, a
                if a not in lengths:
                    lengths[a] = _inches(a)
                if b not in lengths:
                    lengths[b] = _inches(b)
                opening = openings[size] = f"{lengths[a]} x {lengths[b]} in"
            path = paths[category] = heading + opening
        result.append(path)
    return tuple(result)
