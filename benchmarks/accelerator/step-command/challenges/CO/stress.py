"""Exact counter controls with simultaneous updates and signed boundaries."""

from math import comb


def _carousel(ticks):
    start = tuple(10 * i - 75 for i in range(16))
    deposits = tuple((i + 1) ** 2 * (-1 if i % 2 else 1) for i in range(16))
    schedule = tuple(
        tuple(
            tuple(int(j == (i + 1) % 16) for j in range(16))
            + (amount if i == 0 else 0,)
            for i in range(16)
        )
        for amount in deposits
    )
    laps, tail = divmod(ticks, 16)
    # A deposit in phase j rotates left once per subsequent step.
    phases = tuple((i + tail - 1) % 16 for i in range(16))
    answer = tuple(
        start[(i + tail) % 16] + deposits[j] * (laps + int(j < tail))
        for i, j in enumerate(phases)
    )
    return "carousel", start, schedule, ticks, answer


def cases():
    horizon = 10**15
    limit = 1 << 63
    positive_pairs, positive_rem = divmod(limit - 1, 9223 + 9225)
    negative_pairs, negative_rem = divmod(limit, 12000 + 6700)
    pairs = (horizon - 1) // 2
    return (
        (
            "crossing",
            (17, -9),
            (((0, 1, 4), (1, 0, -5)),),
            1,
            (-5, 12),
        ),
        (
            "reset",
            (-1_000_000, 900_000, 123),
            (((0, 0, 0, 7), (1_000_000, 0, 0, -9), (1, -1, 1, 0)),),
            1,
            (7, -1_000_000_000_009, -1_899_877),
        ),
        (
            "shared",
            (12, -7, 4),
            (((2, 1, 1, 5), (1, 2, 1, 5), (-2, -2, -1, -10)),),
            1,
            (26, 7, -24),
        ),
        (
            "ceiling",
            (9223, positive_rem - 9223, 9225),
            (((0, 0, 1, 0), (1, 1, 0, 0), (1, 0, 0, 0)),),
            2 * positive_pairs + 1,
            (9225, limit - 1, 9223),
        ),
        (
            "floor",
            (12000 - negative_rem, 17),
            (
                ((0, 1, 37), (1, 0, -12000)),
                ((0, 1, -6700), (1, 0, -37)),
            ),
            2 * negative_pairs + 1,
            (54, -limit),
        ),
        (
            "successive",
            (-3, 11, -7),
            (((1, 0, 0, 2), (1, 1, 0, 0), (0, 1, 1, 0)),),
            horizon,
            (
                -3 + 2 * horizon,
                11 - 3 * horizon + 2 * comb(horizon, 2),
                -7 + 11 * horizon - 3 * comb(horizon, 2) + 2 * comb(horizon, 3),
            ),
        ),
        (
            "phase",
            (3, 7, 13),
            (
                ((0, 1, 0, 0), (1, 0, 0, 1), (0, -1, 1, 0)),
                ((0, 1, 0, 2), (1, 0, 0, 1), (-1, 0, 1, 0)),
            ),
            horizon - 1,
            (7 + pairs, 4 + 3 * pairs, 6 - 14 * pairs - pairs * pairs),
        ),
        _carousel(horizon - 3),
    )
