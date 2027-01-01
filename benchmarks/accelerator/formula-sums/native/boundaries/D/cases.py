"""Switch printing rates according to the cost of missing a delivery date.

The scheduling penalty reaches zero on one whole day. A small tilt can
make delivery a day early cheaper than a day late, or vice versa.
Compare the two quotes at that minimum and on the surrounding days.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Length, delivery day, quadratic penalty and linear adjustment.
    # Include an empty run, both endpoints and the excluded day after a run.
    schedules = (
        (0, 0, 1, 0),
        (1, 0, 2 * 10**15, 0),
        (2, 1, 10**15, 0),
        (7, 0, 3, -2),
        (8, 7, 8, 7),
        (17, 17, 5, 0),
        (51, 25, 1, 0),
        (96, rng.randint(2, 93), 11, -10),
        (250, rng.randint(2, 247), 13, 12),
        # One neighbor can have penalty one even at a very large scale.
        (10**12, 1, 10**15, 10**15 - 1),
        (10**12 + 1, 1, 666_666_666_666_667, -666_666_666_666_666),
        (10**13, 5_000_000, 80, 0),
        (10**14, 31_622_776, 2, -1),
        (10**15 - 1, rng.randint(1000, 9_000_000), 20, 19),
        (10**15, 44_721_359, 1, 0),
    )
    for n, day, scale, tilt in schedules:
        # Expand scale * (x - day)**2 + tilt * (x - day).
        guard = (day * (scale * day - tilt), tilt - 2 * scale * day, scale)
        setup = rng.randint(150, 500)
        daily = rng.randint(3, 15)
        yes = (setup - 30, daily, 0, 0)
        no = (setup, daily + 1, 0, 0)
        if scale == 2 and tilt == -1:
            # Stress large signed coefficients with a credit and a charge.
            yes = (-1_000_000, 0, -1_000_000, -1_000_000)
            no = (1_000_000, 1_000_000, 0, 1_000_000)
        for op in ("==", "!=", "<", "<=", ">", ">="):
            yield n, guard, op, yes, no
