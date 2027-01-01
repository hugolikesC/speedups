"""Score a row of laser cut positions along a descending beam edge.

A locating pin fixes the reference point for a cutting jig. A small rotation
about that pin displaces distant cuts more. For a given rotation the sum of
squared displacements is proportional to the sum of squared distances from
the pin. The score uses squared units of 0.05 mm.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Survey the horizontal run and vertical drop in millimetres.
    run = rng.randint(1250, 3100)
    drop = rng.randint(31, 210)

    # All table coordinates and pitches below are in units of 0.05 mm.
    dx = rng.randint(1, 3)
    dy = rng.randint(1, 3)
    start_y = rng.randint(-250, 250)
    pin_x = -rng.randint(120, 700)
    pin_y = rng.randint(-600, 600)

    # Choose the highest transverse stop at or below the edge, even below
    # the table origin. This moves the cut and changes its distance to the pin.
    a, b, d = -drop * dx, start_y * run, dy * run
    c = (pin_x * pin_x + pin_y * pin_y, -2 * dx * pin_x, -2 * dy * pin_y,
         dx * dx, 0, dy * dy, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    dx, dy = isqrt(c[3]), isqrt(c[5])
    pin_x = -c[1] // (2 * dx)
    pin_y = -c[2] // (2 * dy)
    score = 0
    for x in range(n):
        stop = (a * x + b) // d
        along = dx * x - pin_x
        across = dy * stop - pin_y
        score += along * along + across * across
    return score
