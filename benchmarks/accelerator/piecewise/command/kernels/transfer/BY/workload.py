"""Sum quotes for rectangular netting enclosures, in units of 1/n² cent.

The roof is priced by area. Two-metre side panels include edge binding
and are priced per running metre, with a discount on long perimeters.
"""

from random import Random


def _scale(n):
    # Encode n ticks per metre without exceeding the integer leaf limit.
    if n <= 1000000:
        return n
    high, low = divmod(n, 1000000)
    if high > 1000000:
        top, middle = divmod(high, 1000000)
        high = ("+", ("*", top, 1000000), middle)
    return ("+", ("*", high, 1000000), low)


def generate(seed, n):
    rng = Random(seed)
    w, length = rng.randint(2, 4), rng.randint(6, 9)
    mesh = rng.randint(110, 240)
    regular = 2 * mesh + rng.randint(65, 95)
    bulk = regular - rng.randint(20, 50)
    start = 2 * (w + length)
    cutoff = start + rng.randint(7, 9)
    scale = _scale(n)

    def line(base, slope):
        return ("+", ("*", base, scale), ("*", slope, "x"))

    # Widen by 2/n m per quote. A path halves the length increment halfway.
    width = line(w, 2)
    depth = ("if", "<", 0, 2, -n, line(length, 4), line(length + 1, 2))
    roof = ("*", mesh, ("*", width, depth))
    perimeter = ("if", "<", 0, 2, -n, line(start, 12), line(start + 2, 8))
    # The first section adds at most six metres, so only the second can qualify.
    rate = ("if", ">=", 0, 8, (start + 2 - cutoff) * n, bulk, regular)
    panels = ("*", scale, ("*", rate, perimeter))
    return n, ("+", roof, panels)


def direct(n, expr):
    _, roof, panels = expr
    _, mesh, dimensions = roof
    _, width, depth = dimensions
    initial_width = width[1][1] * n
    initial_depth = depth[5][1][1] * n
    rate = panels[2][1]
    bulk, regular = rate[5], rate[6]
    cutoff = 2 * (initial_width + initial_depth + n) - rate[4]

    total = 0
    for x in range(n):
        wide = initial_width + 2 * x
        long = initial_depth + 2 * x + min(2 * x, n)
        edge = 2 * (wide + long)
        price = bulk if edge >= cutoff else regular
        total += mesh * wide * long + price * edge * n
    return total
