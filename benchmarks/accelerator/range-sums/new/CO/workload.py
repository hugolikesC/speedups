"""Paint in microlitres for a sample collection of three-block towers."""

from random import Random


def generate(seed, n):
    """Choose the stock dimensions and paint volume per square centimetre."""
    if not 0 <= n <= 10**12:
        raise ValueError("invalid number of stock widths")
    rng = Random(seed)
    unit_cm = 2 + rng.getrandbits(2)
    height_cm = 1 + rng.getrandbits(1)
    coat = 8 + rng.getrandbits(2)

    # A tower can narrow or stay the same width at each joint.
    bounds = ((n,), (1, 1), (1, 0, 1))
    base = ("var", 0)
    middle = ("var", 1)
    cap = ("var", 2)

    # Two coats on the exposed horizontal surfaces and one on the sides.
    width = ("+", base, 1)
    tops = ("*", 2 * coat * unit_cm * unit_cm, ("*", width, width))
    widths = ("+", ("+", base, middle), ("+", cap, 3))
    walls = ("*", 4 * coat * height_cm * unit_cm, widths)
    return bounds, ("+", tops, walls)


def direct(bounds, expr):
    """Visit each allowed stack and accumulate its two paint quantities."""
    (sizes,), (offset, slope), (start, base_slope, middle_slope) = bounds
    _, tops, walls = expr
    volume_per_square = tops[1]
    volume_per_width = walls[1]
    first_width = tops[2][1][2]
    width_offset = walls[2][2][2]

    total = 0
    for base in range(sizes):
        width = base + first_width
        horizontal = volume_per_square * width * width
        for middle in range(offset + slope * base):
            for cap in range(start + base_slope * base + middle_slope * middle):
                total += horizontal + volume_per_width * (base + middle + cap + width_offset)
    return total
