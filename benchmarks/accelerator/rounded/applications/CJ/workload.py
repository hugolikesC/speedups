"""Rotational inertia of a foam staircase on a stage turntable.

A radial line model divides the prop into narrow strips starting at the hub.
Each strip carries a backing and a whole number of foam layers. The total
is three times the moment of inertia in milligrams times micrometres squared.
The model ignores the transverse spread of the mass.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.choice((10, 12, 15, 20))  # micrometres per strip
    tread = rng.randint(220000, 330000)
    offset = rng.randrange(tread)

    # Start one layer high. Each completed tread adds a layer at the
    # first strip whose inner edge reaches the next riser.
    b = tread + offset
    backing = width * rng.randint(2, 6)  # milligrams per strip
    layer = width * rng.randint(3, 9)

    # Three times the mean squared radius of strip x is
    # width squared times (3*x*x + 3*x + 1). Outer steps cost more inertia.
    base = backing * width * width
    foam = layer * width * width
    c = (base, 3*base, foam, 3*base, 3*foam, 0, 0, 3*foam, 0, 0)
    return n, width, b, tread, c


def direct(n, a, b, d, c):
    backing = c[0] // (a * a)
    layer = c[2] // (a * a)
    offset = b - d
    total = 0
    for x in range(n):
        inner = a * x
        outer = inner + a
        steps = 1 + (offset + inner) // d
        mass = backing + layer * steps
        # Integrate the squared radius across a strip of uniform density.
        total += mass * (outer**3 - inner**3) // a
    return total
