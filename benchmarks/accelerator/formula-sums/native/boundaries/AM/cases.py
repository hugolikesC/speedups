"""Daily equipment hire prices around a brief peak in demand.

A depot compares its forecast demand minus capacity with zero to select
a standard rate or a surcharge that rises with the rental day. Prices are
in cents. The forecasts deliberately use extreme negative curvature to
expose ties lost to rounding. The longest rentals also stress the price
coefficient limits with a cubic surcharge.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 2 * 10**15
    base = rng.randint(1200, 4800)
    standard = (base, 0, 0, 0)
    premium = (base + rng.randint(100, 900), rng.randint(1, 12), 0, 0)
    extreme = (10**6, 1, -10**6, 10**6)

    # Hold the two roots at 1 and last while the rental end moves.
    last = rng.randint(8, 248)
    scale = limit // (last + 1)
    fixed = (-last * scale, (last + 1) * scale, -scale)

    # The second peak crosses twice near the start of a long rental.
    right = rng.randint(5, 32)
    steep = (limit - 1) // (2 * right)
    horizon = rng.randint(10**12, 10**15 - 1)
    half = limit // 2
    a = (limit - 2) // 4

    for op in ("<", "<=", "==", "!=", ">=", ">"):
        # Adjacent ties at days zero and one, then a negative margin.
        yield 3, (0, limit, -limit), op, premium, standard

        for d in (-1, 0, 1):
            # Full curvature with a one-unit change in the margin on day one.
            yield 3, (limit, d, -limit), op, premium, standard

            # Raise or lower the peak of -half * (x - 1)**2 by one unit.
            yield 10**15, (d - half, limit, -half), op, extreme, standard

            # -a * (x - 2)**2 + d * (x - 2) has discriminant d**2.
            tilted = (-4 * a - 2 * d, 4 * a + d, -a)
            yield 5, tilted, op, premium, standard

            yield last + 1 + d, fixed, op, premium, standard

            # At both days 2 and right the margin is exactly d.
            band = (d - 2 * right * steep, (2 + right) * steep, -steep)
            yield horizon, band, op, premium, standard
