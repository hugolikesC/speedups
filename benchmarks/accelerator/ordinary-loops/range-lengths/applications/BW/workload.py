"""Quote separate deliveries to a rectangle of plots on a virtual map.

Every delivery starts at the origin. Its fee in credits includes a fixed
handling charge and a rate per grid step east and north. The plot list
runs west and south from the northeast corner. The quote covers every
plot in the last row even when that takes the count slightly above n.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    east = 10**10 + rng.randint(1, 1000)
    north = 10**10 - rng.randint(1, 1000)
    east_rate = rng.randint(1, 5)
    north_rate = rng.randint(1, 5)
    handling = rng.randint(1, 5)
    return east, columns, north, rows, east_rate, north_rate, handling


def total(east, columns, north, rows, east_rate, north_rate, handling, /):
    credits = 0
    for x in range(east, east - columns, -1):
        for y in range(north, north - rows, -1):
            credits += x * east_rate + y * north_rate + handling
    return credits


def check(east, columns, north, rows, east_rate, north_rate, handling, /):
    # Every plot and its opposite have the same combined fee as the
    # northeast and southwest corners. This pairs each plot twice.
    corner = east * east_rate + north * north_rate + handling
    opposite = (east - columns + 1) * east_rate + (north - rows + 1) * north_rate + handling
    return rows * columns * (corner + opposite) // 2
