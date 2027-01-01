"""Estimate trolley travel in metres to set out picnic tables at a festival.

A widening lawn seats a few more guests in each successive row. The crew
takes one table from the depot per trip and returns after each delivery.
A fenced stage forces a detour to some rows. Within each row one or two
pedestrian paths add gaps between otherwise evenly spaced tables.
"""

from math import isqrt
from random import Random


def _crossing(after, width):
    # Only tables beyond the last position on the near side cross this path.
    extra = ("*", width, ("-", "y", after))
    return ("if", "y", ">", 0, 1, -after, extra, 0)


def generate(seed, n):
    rng = Random(seed)
    seats = rng.choice((6, 8, 10))
    guests = rng.randint(18, 36)
    growth = rng.randint(1, seats - 1)
    offset = guests + seats - 1
    row_pitch = rng.randint(4, 7)
    table_pitch = rng.randint(3, 5)
    approach = ("+", rng.randint(12, 35), ("*", row_pitch, "x"))

    # The fence blocks both end rows of the stage as well as those between.
    radius = rng.randint(1, 5)
    centre = radius + rng.randint(1, 6)
    bypass = ("if", "x", "<=", 1, -2 * centre, centre**2 - radius**2,
              rng.randint(6, 15), 0)
    to_rows = ("*", "y", ("+", approach, bypass))

    near = offset // seats + rng.randint(2, 5)
    paths = _crossing(near, rng.randint(2, 6))
    if rng.randrange(2):
        far = near + rng.randint(3, 8)
        paths = ("+", paths, _crossing(far, rng.randint(2, 6)))

    # The table offsets on each leg run from zero to y-1 pitches.
    round_trips = ("*", 2, ("+", to_rows, paths))
    spacing = ("*", table_pitch, ("*", "y", ("-", "y", 1)))
    return n, growth, offset, seats, ("+", round_trips, spacing)


def direct(n, a, b, d, expr):
    """Add the outward and return distances of each row's deliveries."""
    _, round_trips, spacing = expr
    _, _, (_, to_rows, paths) = round_trips
    _, _, (_, approach, bypass) = to_rows
    _, depot, (_, row_pitch, _) = approach
    centre = -bypass[4] // 2
    radius = isqrt(centre**2 - bypass[5])
    detour = bypass[6]
    table_pitch = spacing[1]
    crossings = paths[1:] if paths[0] == "+" else (paths,)
    gaps = tuple((-path[5], path[6][1]) for path in crossings)

    guests = b - d + 1
    distance = 0
    for row in range(n):
        full, remaining = divmod(guests, d)
        tables = full + int(remaining != 0)
        first = depot + row * row_pitch
        if abs(row - centre) <= radius:
            first += detour
        last = first + (tables - 1) * table_pitch
        distance += tables * (first + last)
        for after, width in gaps:
            distance += 2 * width * max(0, tables - after)
        guests += a
    return distance
