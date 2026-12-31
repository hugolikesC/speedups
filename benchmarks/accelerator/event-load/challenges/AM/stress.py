"""One-tick gaps in half-open schedules, with exact duration histograms."""


def _spaced_runs():
    # Widths grow by one large unit. Only the gaps stay one tick wide.
    unit = (1 << 32) + 1
    groups = 171
    count = 3 * groups
    weights = (-9, 4, 13)
    rows = []
    for i in range(count):
        start = i * (i + 1) // 2 * unit + i
        rows.append((start, start + (i + 1) * unit, weights[i % 3]))
    horizon = count * (count + 1) // 2 * unit + count - 1
    # Each residue class has widths (3k+r) units for r in 1, 2, 3.
    common = 3 * groups * (groups - 1) // 2
    answer = (
        (-9, (common + groups) * unit),
        (0, count - 1),
        (4, (common + 2 * groups) * unit),
        (13, (common + 3 * groups) * unit),
    )
    events = tuple(rows[::3] + rows[1::3][::-1] + rows[2::3])
    return "spacedruns", horizon, events, answer


def cases():
    h = 10**15
    p = (1 << 49) - 1
    return (
        (
            "onegap", 3,
            ((2, 3, 5), (0, 1, 5)),
            ((0, 1), (5, 2)),
        ),
        (
            "busybridge", 8,
            ((4, 8, 9), (0, 8, -4), (0, 3, 9)),
            ((-4, 1), (5, 7)),
        ),
        (
            "relaygap", 14,
            (
                (3, 6, 11), (0, 3, 4), (7, 11, -2), (3, 6, -3),
                (0, 3, 4), (11, 14, -4), (7, 11, -2),
            ),
            ((-4, 7), (0, 1), (8, 6)),
        ),
        (
            "nestedzero", 13,
            ((4, 9, -2), (0, 13, 7), (6, 7, -2), (1, 12, -3)),
            ((0, 1), (2, 4), (4, 6), (7, 2)),
        ),
        (
            "edgegaps", 15,
            ((7, 12, -9), (3, 6, 5), (7, 14, 6), (1, 6, -8)),
            ((-8, 2), (-3, 8), (0, 3), (6, 2)),
        ),
        (
            "lastgap", h,
            (
                (h - 1, h, 1000000), (0, h - 2, -1000000),
                (h, h, 100), (h - 2, h - 1, 0),
                (0, h - 2, -1000000), (h - 2, h - 2, -50),
            ),
            ((-2000000, h - 2), (0, 1), (1000000, 1)),
        ),
        (
            "bitcarry", h,
            ((p + 1, h - 1, 10), (0, p, 16), (p + 1, h, -20), (1, p, -6)),
            ((-20, 1), (-10, h - p - 2), (0, 1), (10, p - 1), (16, 1)),
        ),
        _spaced_runs(),
    )
