"""Quote a run of square printer calibration labels in millionths of a cent.

The printer assigns consecutive serials to progressively larger squares.
Subtracting the series origin from a serial gives the side in printer dots.
A run may begin partway through a series. Each label costs a feed charge,
ink per printed dot and trimming per dot of perimeter. The model ignores
sheet size limits. An empty run costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    origin = rng.randint(10**8, 10**13 - 2000)
    first = origin + rng.randint(1, 2000)
    stop = first + n
    feed = rng.randint(200, 900)
    ink = rng.randint(1, 8)
    trim = rng.randint(10, 80)
    return first, stop, origin, feed, ink, trim


def total(first, stop, origin, feed, ink, trim):
    return sum(
        feed + ink * (serial - origin) ** 2 + 4 * trim * (serial - origin)
        for serial in range(first, stop)
    )


def check(first, stop, origin, feed, ink, trim):
    """Subtract the cumulative areas and perimeters before the first label."""
    before = first - origin - 1
    last = stop - origin - 1
    dots = (
        last * (last + 1) * (2 * last + 1)
        - before * (before + 1) * (2 * before + 1)
    ) // 6
    perimeter = 2 * (last * (last + 1) - before * (before + 1))
    return (stop - first) * feed + dots * ink + perimeter * trim
