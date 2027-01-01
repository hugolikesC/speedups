"""Estimate glaze area for tiles at the crossing of two diagonal bands.

On a square-cell design chart, two perpendicular bands pass through the
chart centre. A tile gets a glaze finish if its cell centre belongs to both
bands, including their edges. Band widths scale with the shorter chart side
so the crossing stays compact on a long wall.

The chart specifies placement before sizing. In the finished mosaic, each
successive column is one millimetre wider and each successive row is one
millimetre taller. Sum the glazed face area in square millimetres. The
estimate covers rectangular faces only and excludes joints and edges.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    p, q = rng.choice(((1, 1), (2, 1), (3, 2), (5, 4), (7, 5), (11, 6)))
    extent = (p + q) * min(width, height)
    rising = extent * rng.randint(30, 46) // 100
    falling = extent * rng.randint(30, 46) // 100

    # In doubled coordinates relative to the centre, keep |pX-qY| <= rising
    # and |qX+pY| <= falling. Flooring only the final bounds preserves ties
    # even when the centre lies between cells.
    u = p * (width - 1) - q * (height - 1)
    v = q * (width - 1) + p * (height - 1)
    rules = ((p, -q, (rising + u) // 2),
             (-p, q, (rising - u) // 2),
             (q, p, (falling + v) // 2),
             (-q, -p, (falling - v) // 2))

    # The tile in cell (x,y) measures (across+x) by (down+y) mm.
    across = rng.randint(24, 55)
    down = rng.randint(24, 55)
    area = (across * down, down, across, 0, 1, 0, 0, 0, 0, 0)
    return width, height, rules, area


def direct(width, height, rules, c):
    """Check the two projected coordinates of each candidate cell."""
    if not width or not height:
        return 0
    (p, _, top), (_, _, bottom), (q, _, high), (_, _, low) = rules
    across, down = c[2], c[1]
    area = 0
    for x in range(width):
        # Project the two band edges once per column.
        a, b = p * x - top, p * x + bottom
        left, right = -low - q * x, high - q * x
        tile_width = across + x
        for y in range(height):
            if a <= q * y <= b and left <= p * y <= right:
                area += tile_width * (down + y)
    return area
