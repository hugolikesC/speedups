"""Paper area for a stepped installation of origami cranes."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.choice((60, 75, 90, 100, 120))
    taper = 5 * rng.randint(1, 2)
    gain = taper + 5 * rng.randint(1, 3)
    bottom = ("+", base, ("*", gain, ("var", 0)))
    side = ("-", bottom, ("*", taper, ("var", 1)))
    return ((n,), (1, 1)), ("*", side, side)


def direct(bounds, expr):
    """Count the area of every square as the cutter works up each column."""
    _, bottom, reduction = expr[1]
    base, gain, taper = bottom[1], bottom[2][1], reduction[1]
    initial_count = bounds[1][0]
    total = 0
    for column in range(bounds[0][0]):
        side = base + column * gain
        for _ in range(column + initial_count):
            total += side * side
            side -= taper
    return total
