"""Exact controls for long counter schedules and signed result boundaries."""

from math import comb


def cases():
    high = 2**63 - 1
    horizon = 10**15
    rate = 18447
    pairs, remainder = divmod(high - 6, rate)
    shear = 2**19 - 1
    periods = horizon // 3
    base = 2**15
    scale = 2**16

    # Each slot adds the preceding slot. The first adds a constant one.
    pascal = tuple(
        tuple(int(j == i or j + 1 == i) for j in range(16)) + (int(i == 0),)
        for i in range(16)
    )

    return (
        (
            "openingcredit",
            (372, 36854, 775807),
            (
                (
                    (0, 0, 0, 0),
                    (1000000, 0, 0, 0),
                    (0, 1000000, 1, 9223),
                ),
            ),
            horizon,
            (0, 0, high),
        ),
        (
            "pairedlimits",
            (remainder, -remainder - 7),
            (
                ((0, 1, 0), (1, 0, 5)),
                ((0, 1, rate - 5), (1, 0, -rate)),
            ),
            2 * pairs + 1,
            (-2**63, high - 1),
        ),
        (
            "matchedgrowth",
            (-1, -2, 5, -7, 9),
            (
                (
                    (1 + shear, -shear, 0, 0, 0, 1),
                    (shear, 1 - shear, 0, 0, 0, 1),
                    (0, 0, 0, 1, 0, 0),
                    (0, 0, 0, 0, 1, 0),
                    (0, 0, 1, 0, 0, 0),
                ),
            ),
            2**44,
            (high, high - 1, -7, 9, 5),
        ),
        (
            "alternatingunit",
            (0, 0, 0),
            (
                (
                    (1, 0, 0, 1),
                    (0, -1, 0, 1),
                    (1, 1, 1, 0),
                ),
            ),
            2**32,
            (2**32, 0, 2**63),
        ),
        (
            "subsetcounts",
            (0,) * 16,
            (pascal,),
            horizon,
            tuple(comb(horizon, k) for k in range(1, 17)),
        ),
        (
            "threepostings",
            (4, -7, 11),
            (
                ((0, 1, 0, 0), (1, 0, 0, 0), (1, 0, 1, 0)),
                ((0, 1, 0, 2), (1, 0, 0, -1), (0, -2, 1, 0)),
                ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 3)),
            ),
            horizon,
            (-7 - periods, 4 + 2 * periods, 15 + 2 * periods - periods**2),
        ),
        (
            "stagecarry",
            (7, 0, 0, 0, 0),
            (
                (
                    (0, 0, 0, 0, 0, 0),
                    (base, 0, 0, 0, 0, base - 1),
                    (0, base, 0, 0, 0, base - 1),
                    (0, 0, base, 0, 0, base - 1),
                    (0, 0, 0, base, 0, base - 1),
                ),
            ),
            4,
            (0, base - 1, base**2 - 1, base**3 - 1, high),
        ),
        (
            "opposingtotals",
            (1000000, 967232, 0, 0, 0, 0, 0),
            (
                (
                    (0, 0, 0, 0, 0, 0, 0, 0),
                    (0, 0, 0, 0, 0, 0, 0, 0),
                    (scale, 0, 0, 0, 0, 0, 0, 0),
                    (0, scale, 0, 0, 0, 0, 0, 0),
                    (0, 0, scale, 0, 0, 0, 0, 0),
                    (0, 0, 0, scale, 0, 0, 0, 0),
                    (0, 0, 0, 0, scale, -scale, 0, -2),
                ),
            ),
            3,
            (0, 0, 0, 0, 0, 0, high - 1),
        ),
    )
