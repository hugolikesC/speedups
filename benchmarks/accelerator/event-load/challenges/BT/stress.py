"""Analytic load histograms for recurring, disjoint work intervals."""


def cases():
    horizon = 10**15
    mid = horizon // 2

    # Four logs contribute interleaved slots. Each block of eight slots
    # occupies 1 + 2 + ... + 8 = 36 ticks out of 80 at load 13.
    train = tuple(
        (10 * i, 10 * i + 1 + i % 8, 13)
        for channel in (3, 0, 2, 1)
        for i in range(channel, 128, 4)
    )
    return (
        (
            "islands", 16,
            ((11, 15, 6), (2, 5, 6), (7, 9, 6)),
            ((0, 7), (6, 9)),
        ),
        (
            "relay", 14,
            ((8, 14, -3), (0, 3, -3), (8, 8, -3), (3, 8, -3)),
            ((-3, 14),),
        ),
        (
            "residue", 21,
            ((1, 6, 7), (10, 16, 7), (3, 5, -4), (18, 21, 3), (10, 13, -4)),
            ((0, 7), (3, 8), (7, 6)),
        ),
        (
            "notches", 24,
            (
                (0, 6, -2), (9, 15, -2), (18, 24, -2),
                (2, 4, 2), (11, 13, 1), (20, 22, 2),
            ),
            ((-2, 12), (-1, 2), (0, 10)),
        ),
        (
            "crossing", 20,
            ((0, 4, 4), (6, 10, 4), (12, 16, 4), (2, 14, -6), (18, 20, -2)),
            ((-6, 4), (-2, 10), (0, 2), (4, 4)),
        ),
        (
            "pulses", horizon,
            (
                (horizon - 1, horizon, 1_000_000), (mid, mid + 1, 1_000_000),
                (0, 1, 1_000_000), (mid - 1, mid, 1_000_000),
                (horizon, horizon, -1_000_000),
            ),
            ((0, horizon - 4), (1_000_000, 4)),
        ),
        (
            "onegap", horizon,
            ((mid + 1, horizon, -1_000_000), (0, mid, -1_000_000)),
            ((-1_000_000, horizon - 1), (0, 1)),
        ),
        (
            "train", 1280, train,
            ((0, 16 * 44), (13, 16 * 36)),
        ),
    )
