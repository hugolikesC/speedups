"""Exact signed boundaries and cancellations for repeated large starting values."""

from math import comb


def cases():
    m = 1000000
    horizon = 10**15

    # Equal readings cancel on either side of the swap, adding 10000 per step.
    ticks = 922337203685378
    largest = (
        "largest", (995807, m, m),
        (((1, 1, -1, 10000), (0, 0, 1, 0), (0, 1, 0, 0)),),
        ticks, (995807 + ticks * 10000, m, m),
    )

    # Period j subtracts 4*j + 2 before increasing the last reading.
    turns = 2**31
    smallest = (
        "smallest", (0, m, m),
        (((1, 4, -4, -2), (0, 1, 0, 0), (0, 0, 1, 0)),
         ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 1))),
        2 * turns, (-2 * turns * turns, m, m + turns),
    )

    # Successive summation of the old values produces binomial coefficients.
    t = horizon
    cascade = (
        "cascade", (m, m, m),
        (((1, 0, 0, 1), (1, 1, 0, 0), (0, 1, 1, 0)),),
        t, (m + t, m + m * t + comb(t, 2),
            m + m * t + m * comb(t, 2) + comb(t, 3)),
    )

    # Each full period maps (x,y,z) to (x+1,y-1,z+y-x). One swap remains.
    turns = horizon // 3
    partial = (
        "partial", (m, m, m),
        (((0, 1, 0, 0), (1, 0, 0, 0), (-1, 0, 1, 0)),
         ((0, 1, 0, 0), (1, 0, 0, 0), (1, 0, 1, 0)),
         ((1, 0, 0, 1), (0, 1, 0, -1), (0, 0, 1, 0))),
        horizon, (m - turns, m + turns, -turns * turns),
    )

    # Changing just the first field by one turns constant drift into
    # a decreasing arithmetic progression of counter increments.
    drift = (((1, 0, 0, 0, 0), (0, 1, 0, 0, 0),
              (m, -m, 1, 0, 0), (0, 0, 1, 1, 1 - m)),)
    t = horizon - 1
    equal = ("equal", (m, m, m, m), drift, t, (m, m, m, m + t))
    perturbed = (
        "perturbed", (m - 1, m, m, m), drift, t,
        (m - 1, m, m - m * t, m + t - m * comb(t, 2)),
    )

    # Rotate all sixteen slots simultaneously, then add a repeating offset.
    offsets = (m, -m, -m, m) * 4
    step = tuple(tuple(int(j == (i + 1) % 16) for j in range(16)) + (offsets[i],)
                 for i in range(16))
    rotate = (
        "rotate", (m, m, -m, -m) * 4, (step,), 1,
        (2 * m, -2 * m, -2 * m, 2 * m) * 4,
    )

    # The reset clears the amplified field before the next multiplication.
    reset = (
        "reset", (m, m, m),
        (((m, 0, 0, 7), (1, 1, 0, 0), (-1, 0, 1, 0)),
         ((0, 0, 0, 0), (0, 1, 0, 0), (1, 0, 1, 0))),
        3, (7, 2 * m, m * m + 7),
    )
    return largest, smallest, cascade, partial, equal, perturbed, rotate, reset
