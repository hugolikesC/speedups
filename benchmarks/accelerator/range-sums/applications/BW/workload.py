"""Total tool travel while tiling the stepped side panel of a stair flight."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    run = rng.randrange(240, 341, 10)
    rise = rng.randrange(140, 201, 10)
    reach = rng.randrange(10, 61, 5)

    # The first tile centre is half a pitch from each edge. Returning
    # to the feeder doubles both half pitches and the approach stroke.
    base = run + rise + 2 * reach
    horizontal = ("*", 2 * run, ("var", 0))
    vertical = ("*", 2 * rise, ("var", 1))
    return ((n,), (1, 1)), ("+", ("+", horizontal, vertical), base)


def direct(bounds, expr):
    (columns,), (first, growth) = bounds
    _, (_, horizontal, vertical), base = expr
    across = horizontal[1]
    up = vertical[1]
    distance = 0
    for column in range(columns):
        bottom = base + across * column
        for row in range(first + growth * column):
            distance += bottom + up * row
    return distance
