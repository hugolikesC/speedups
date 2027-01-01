"""Total the area of square tiles in a synthetic drawing.

The renderer places one tile at each successive integer position. Its
width in drawing units equals the position plus a fixed offset. The sum
counts each tile's full area in square units, even where tiles overlap.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(-100, 100)
    offset = rng.randint(1, 9)
    return base, n, offset


def total(base, span, offset, /):
    area = 0
    for position in range(base, base + span):
        area += (position + offset)**2
    return area


def check(base, span, offset, /):
    # Expand (first + i)**2 for i from zero through span - 1.
    first = base + offset
    linear = span * (span - 1) // 2
    squares = span * (span - 1) * (2 * span - 1) // 6
    return span * first**2 + 2 * first * linear + squares
