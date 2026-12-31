"""Score a clockwise quarter turn of a triangular sprite cutout."""

from random import Random


def generate(seed, n):
    """Pick a pivot at a pixel corner relative to the atlas region."""
    rng = Random(0 if seed is None else seed)
    px = rng.getrandbits(6) - 16
    py = rng.getrandbits(6) - 16
    y, x = ("var", 0), ("var", 1)
    # Centers move from cell (x, y) to (px + py - 1 - y, py - px + x).
    dx = ("-", px + py - 1, ("+", y, x))
    dy = ("+", py - px, ("-", x, y))
    expr = ("+", ("*", dx, dx), ("*", dy, dy))
    return ((n,), (1, 1)), expr


def direct(bounds, expr):
    """Visit each covered pixel and add its squared displacement."""
    height = bounds[0][0]
    first, slope = bounds[1]
    horizontal = expr[1][1][1]
    vertical = expr[2][1][1]
    total = 0
    for y in range(height):
        left = horizontal - y
        down = vertical - y
        for x in range(first + slope * y):
            dx = left - x
            dy = down + x
            total += dx * dx + dy * dy
    return total
