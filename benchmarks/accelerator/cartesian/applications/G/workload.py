"""Four-corner flushness of a machine fixture assembled from measured parts."""

from random import Random


def _parts(rng, n, nominal, spread, offset, tilt):
    rows = []
    while len(rows) < n:
        # A machining setup is shared across a short production lot.
        size = min(n - len(rows), rng.randint(24, 64))
        center = nominal + offset + rng.randint(-spread, spread)
        slope_x = tilt + rng.randint(-1, 1)
        slope_y = rng.randint(-1, 1)
        for _ in range(size):
            h = center + rng.randint(-spread, spread) + rng.randint(-spread, spread)
            x = slope_x + rng.randint(-1, 1)
            y = slope_y + rng.randint(-1, 1)
            twist = rng.choice((-1, 0, 0, 0, 1))
            # Clockwise from the corner beside the locating pin.
            rows.append((h - x - y + twist, h + x - y - twist,
                         h + x + y + twist, h - x + y - twist))
    return tuple(rows)


def _squared_error(corner):
    depth, base, shim, wear = (("col", i, corner) for i in range(4))
    stack = ("+", ("+", base, shim), wear)
    error = ("-", stack, depth)
    return "*", error, error


def generate(seed, n):
    """Return four inventories and the sum of squared corner errors in µm²."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    mode = rng.choice(("centered", "offset", "tilt"))
    affected = rng.randrange(4)
    offset = rng.choice((-10, 10)) if mode == "offset" else 0
    tilt = rng.choice((-5, 5)) if mode == "tilt" else 0
    dimensions = ((16000, 3), (10000, 2), (1000, 1), (5000, 2))
    tables = tuple(
        _parts(rng, n, nominal, spread,
               offset if i == affected else 0, tilt if i == affected else 0)
        for i, (nominal, spread) in enumerate(dimensions)
    )
    nw, ne, se, sw = (_squared_error(k) for k in range(4))
    return tables, ("+", ("+", nw, ne), ("+", se, sw))
