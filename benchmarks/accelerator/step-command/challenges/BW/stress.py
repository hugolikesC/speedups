"""Exact controls for sixteen-phase counter schedules."""

from math import comb


def _difference_entry(phase, gap):
    # N has ones on the first superdiagonal. Use (I+N)^2 first,
    # I+N for the middle phases and its finite inverse last.
    if gap < 0:
        return 0
    if phase == 0:
        return (1, 2, 1)[gap] if gap <= 2 else 0
    if phase == 15:
        return 1 if gap % 2 == 0 else -1
    return int(gap <= 1)


def cases():
    horizon = 10**15
    periods = horizon // 16
    q = periods - 1
    ceiling = (1 << 63) - 1

    initial = tuple(
        ((0, 1, 0, k), (1, 0, 0, -k), (1, -1, 1, 0))
        for k in range(16)
    )
    seam = tuple(
        ((0, 1, 0, 0, 0), (0, 0, 1, 0, 0),
         (0, 0, 0, 1, 0), (0, 0, 0, 0, k + 1))
        for k in range(16)
    )
    rising = tuple(
        ((1, 0, 16369 + 2 * k), (1, 0, 0))
        for k in range(16)
    )
    falling = tuple(
        ((1, 0, 1), (-1, 1, -int(k < 7 or k == 15)))
        for k in range(16)
    )
    ledgers = tuple(
        ((1, 0, 0, 0, int(k == 0)),
         (int(k == 5), 1, 0, 0, 0),
         (0, int(k == 14), 1, 0, 0),
         (0, 0, 0, 1, k + 1))
        for k in range(16)
    )
    differences = tuple(
        tuple(
            tuple(_difference_entry(k, j - i) for j in range(16)) + (0,)
            for i in range(16)
        )
        for k in range(16)
    )
    exchange = tuple(
        ((1, 0, k + 1), (0, 1, -k - 1))
        for k in range(15)
    ) + (((0, 1, -16), (1, 0, 16)),)
    rollover = tuple(
        ((1, 0, 0, k + 1), (0, 1, 0, 0), (0, 0, 1, 0))
        for k in range(15)
    ) + (((0, 0, 0, 0), (1, 1, 0, 16), (1, 0, 0, 16)),)

    return (
        ("initial", (9, -3, 4), initial, 3, (-2, 8, 18)),
        ("seam", (2, 3, 5, 7), seam, 17, (14, 15, 16, 1)),
        ("ceiling", (16398, -7), rising, (1 << 49) - 1,
         (ceiling, ceiling - 16397)),
        ("floor", (3, -4), falling, (1 << 32) - 3,
         (1 << 32, -(1 << 63))),
        ("ledgers", (0, 0, 0, 0), ledgers, horizon - 2,
         (q + 1, comb(q + 2, 2), comb(q + 2, 3), 136 * q + 105)),
        ("differences", (0,) * 15 + (1,), differences, horizon - 15,
         tuple(comb(15 * q + 2, degree) for degree in range(15, -1, -1))),
        ("exchange", (123, -41), exchange, horizon - 7, (-132, 214)),
        ("rollover", (-347, 18, 29), rollover, horizon,
         (0, 136 * periods - 329, 136)),
    )
