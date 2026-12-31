"""Analytic cases for empty timelines, instantaneous events and tied changes."""


def cases():
    h = 10**15
    instants = tuple((0, 0, w) for w in (1000000, -1, -2, 37, -999999, 0) * 17)
    marks = tuple((t, t, w) for t, w in (
        (h, -1), (1, 93), (h - 1, 1000000), (0, -1000000),
        (h // 2, 5), (h // 2, -4), (h, 0),
    ))
    single = (
        (1, 1, 1000000), (0, 1, -10), (0, 0, -1000000),
        (0, 1, 4), (1, 1, -3), (0, 1, 0), (0, 0, 11),
    )
    handoff = (
        (7, 12, 5), (3, 3, -1000000), (1, 3, 5), (0, 0, -2),
        (3, 7, -2), (7, 7, 1000000), (12, 12, -5), (14, 14, 1),
    )
    # The last thirteen ticks carry +7, -2, 0, -2, -9 and 0 for
    # respectively 3, 1, 5, 1, 2 and 1 ticks.
    offset = (
        (h - 10, h - 1, -9), (h - 9, h - 9, 17), (h - 13, h - 3, 7),
        (h - 4, h - 4, -17), (h - 9, h - 4, 2), (h - 1, h - 1, -9),
    )
    # The two edge ticks retain the baseline. The interior loses one.
    high = 2148 * 1000000
    wide = ((0, h, 1000000),) * 2148 + (
        (1, 1, -1000000), (1, h - 1, -1), (h - 1, h - 1, 999999), (h, h, -1),
    )

    # One seven-tick period has loads -1, -2, -2, 3, 3, 3, 0.
    pattern = [(0, 91, 4), (91, 91, -4)]
    for a in range(0, 91, 7):
        pattern.extend((
            (a, a + 1, -5), (a, a, 8), (a + 1, a + 3, -6),
            (a + 1, a + 1, -7), (a + 3, a + 6, -1),
            (a + 3, a + 3, 13), (a + 6, a + 7, -4), (a + 6, a + 6, -12),
        ))
    return (
        ("empty", 0, (), ()),
        ("instants", 0, instants, ()),
        ("idle", h, marks, ((0, h),)),
        ("single", 1, single, ((-6, 1),)),
        ("handoff", 14, handoff, ((-2, 4), (0, 3), (5, 7))),
        ("offset", h, offset, ((-9, 2), (-2, 2), (0, h - 7), (7, 3))),
        ("wide", h, wide, ((high - 1, h - 2), (high, 2))),
        ("pattern", 91, tuple(reversed(pattern)), ((-2, 26), (-1, 13), (0, 13), (3, 39))),
    )
