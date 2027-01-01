"""Estimate the area of custom cladding beneath a rising workshop roof.

Each column takes as many whole rectangular panels as fit at its lower
edge. A trapezoid fills the space above them. The fabricator charges for
these custom pieces by area, so the billable quantity is the sum of their
areas in square millimetres.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = 20 * rng.randint(12, 18)  # Horizontal module in millimetres.
    # Vertical measurements use tenths of a millimetre.
    panel = 10 * rng.choice((125, 150, 175, 200))
    rise = rng.randint(183, 997)  # Height gained across one column.
    start = rng.randint(17600, 24000)

    # The mean roof height across column x is start + rise*x + rise/2.
    # Deduct the area covered by y whole panels. Width is a multiple
    # of 20, so both the half rise and the unit conversion are exact.
    fixed = (width // 20) * (2 * start + rise)
    increment = (width // 10) * rise
    panel_area = width * (panel // 10)
    c = (fixed, increment, -panel_area, 0, 0, 0, 0, 0, 0, 0)
    return n, rise, start, panel, c


def direct(n, a, b, d, c):
    width = -c[2] // (d // 10)
    area = 0
    for x in range(n):
        left = a * x + b
        rows = left // d
        # Both sides of the cut piece rest on the same stack of panels.
        low = left - rows * d
        high = left + a - rows * d
        area += width * (low + high) // 20
    return area
