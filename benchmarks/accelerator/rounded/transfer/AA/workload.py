"""Score a zoom lens carriage moving down a rail from a reference mark.

The target moves a fixed number of nanometres each millisecond. The drive
applies a trial calibration offset, then rounds to a whole micrometre.
Compare settings by summing squared tracking errors in square nanometres
against the original target. Large misses carry a larger penalty.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    a = -rng.randint(125, 475)
    start = rng.randint(-320, 320)
    trim = rng.randint(-75, 75)
    d = 1000  # Nanometres per motor step.

    # Half a step before floor division rounds ties toward the larger
    # coordinate, including positions on the negative side of the mark.
    b = start + trim + d // 2
    # Expand the squared distance between d*y and the line start + a*x.
    c = (start * start, 2 * a * start, -2 * d * start,
         a * a, -2 * a * d, d * d, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    # Recover the untrimmed starting coordinate from the linear y term.
    start = -c[2] // (2 * d)
    total = 0
    for tick in range(n):
        target = start + a * tick
        step = (a * tick + b) // d
        error = d * step - target
        total += error * error
    return total
