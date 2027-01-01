"""Count whole tiles for a sequence of square mosaic panels.

Panel size k has a central square measuring k plus the base length in
tiles on each side. A contrasting border of constant width surrounds it.
The total includes the four corners once each and assumes no cutting
waste. An empty order requires no tiles.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    stride = rng.randint(1, 3)
    base = rng.randint(1, 5)
    border = rng.randint(1, 5)
    if distant:
        first += 10**10
    stop = first + n * stride
    return first, stop, stride, base, border


def total(first, stop, stride, base, border):
    # Each border strip includes one square corner.
    return sum(
        (k + base) ** 2 + 4 * border * (k + base + border)
        for k in range(first, stop, stride)
    )


def check(first, stop, stride, base, border):
    """Sum the areas of the complete outer squares as their sides grow."""
    count = len(range(first, stop, stride))
    side = first + base + 2 * border
    # Expand (side + j * stride) squared for j from zero through count - 1.
    indices = count * (count - 1) // 2
    squares = count * (count - 1) * (2 * count - 1) // 6
    return count * side ** 2 + 2 * side * stride * indices + stride ** 2 * squares
