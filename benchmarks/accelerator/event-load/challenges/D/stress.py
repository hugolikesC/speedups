"""Duration histograms for signed charges and rebate streaks."""


def cases():
    h = 10**15
    p = 1 << 47

    # Each block visits -9, -3, -6, -3, -9, then zero.
    repeats = 40
    pulses = tuple(
        event
        for i in reversed(range(repeats))
        for event in (
            (7 * i, 7 * i + 6, -9),
            (7 * i + 1, 7 * i + 5, 6),
            (7 * i + 2, 7 * i + 4, -3),
        )
    )

    # At depth k the active rebates are exactly 1 through k.
    depth = 16
    ladder = tuple((k, 2 * depth + 2 - k, -k) for k in range(1, depth + 1))
    levels = tuple((-(k * (k + 1) // 2), 2) for k in range(depth, -1, -1))

    # A constant rebate at the signed 32-bit minimum, with one tick
    # immediately below it and one tick immediately above it.
    stack = ((0, h, -1_000_000),) * 2147 + (
        (0, h, -483_648), (0, 1, -1), (h - 1, h, 1)
    )
    low = -(1 << 31)

    return (
        (
            "streak", 12,
            ((0, 12, 5), (1, 6, -7), (4, 8, -4), (8, 11, -6)),
            ((-6, 2), (-2, 3), (-1, 3), (1, 2), (5, 2)),
        ),
        (
            "handoff", 13,
            ((8, 11, -4), (1, 4, -4), (4, 8, -4), (2, 10, 4),
             (6, 9, -3), (4, 4, -1_000_000), (11, 13, 0)),
            ((-4, 2), (-3, 3), (0, 8)),
        ),
        (
            "pulses", 7 * repeats, pulses,
            ((-9, 2 * repeats), (-6, 2 * repeats), (-3, 2 * repeats), (0, repeats)),
        ),
        (
            "ladder", 2 * depth + 2, ladder[1::2] + ladder[::2], levels,
        ),
        (
            "cliff", h,
            ((h - 1, h, -1_000_000), (0, h, -1_000_000), (1, h - 1, 1),
             (0, 1, 1_000_000), (h, h, 1_000_000)),
            ((-2_000_000, 1), (-999_999, h - 2), (0, 1)),
        ),
        (
            "aligned", h,
            ((4 * p, 6 * p, -1), (p, 3 * p, -2), (2 * p, 5 * p, -1),
             (3 * p, 4 * p, 1), (3 * p, 3 * p + 1, -1)),
            ((-3, p), (-2, 2 * p), (-1, p + 1), (0, h - 4 * p - 1)),
        ),
        (
            "stack", h, stack,
            ((low - 1, 1), (low, h - 2), (low + 1, 1)),
        ),
        (
            "void", 0, ((0, 0, -1), (0, 0, -1_000_000), (0, 0, 1)), (),
        ),
    )
