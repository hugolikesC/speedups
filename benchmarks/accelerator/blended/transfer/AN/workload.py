"""Accumulate the slope diagonal for a westbound temperature survey.

A crew samples along a straight transect starting east of a local origin.
Each reading is filed in the metre cell [y, y+1) containing the stop.
The cell midpoint is 2*y+1 in half metres. For a least-squares fit of
temperature against midpoint with an intercept, the slope diagonal of
the normal matrix adds the squared midpoint once per reading.

A second crew overlaps the first few stops. The crews take extra readings
in a strip around the origin to compare with a reference sensor. Some
transects also enter woodland farther west, where they repeat readings
to capture variation in shade.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    step_cm = rng.randrange(20, 76, 5)
    east_cm = rng.randrange(1200, 2801, 25)
    regular = rng.randint(1, 4)
    shared_stops = rng.randint(5, 18)
    overlap = ("if", "x", "<", 0, 1, -shared_stops, rng.randint(1, 3), 0)

    # The strip covers the same number of whole cells on each side.
    # Its outermost midpoints tie at distance 2*width-1 half metres.
    width = rng.randint(2, 6)
    radius = 2 * width - 1
    repeats = rng.randint(3, 8)
    woodland = 0
    if rng.randrange(2):
        west_m = rng.randint(7, 15)
        woodland = ("if", "y", "<", 0, 1, west_m, rng.randint(1, 4), 0)
    extra = ("if", "y", "<=", 4, 4, 1 - radius * radius, repeats, woodland)
    readings = ("+", ("+", regular, overlap), extra)
    midpoint = ("+", ("*", 2, "y"), 1)
    expr = ("*", readings, ("*", midpoint, midpoint))
    return n, -step_cm, east_cm, 100, expr


def direct(n, a, b, d, expr):
    """Count readings at each stop and accumulate their squared midpoints."""
    _, base, extra = expr[1]
    _, regular, overlap = base
    shared_stops, second_crew = -overlap[5], overlap[6]
    width = (isqrt(1 - extra[5]) + 1) // 2
    repeats, woodland = extra[6:]
    west_edge, shade_repeats = (-woodland[5], woodland[6]) if woodland else (0, 0)

    diagonal = 0
    for x in range(n):
        cell = (b + a * x) // d
        count = regular
        if x < shared_stops:
            count += second_crew
        if -width <= cell < width:
            count += repeats
        elif shade_repeats and cell < west_edge:
            count += shade_repeats
        midpoint = 2 * cell + 1
        diagonal += count * midpoint * midpoint
    return diagonal
