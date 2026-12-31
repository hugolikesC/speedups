"""Signed occupancy during successive handoffs between shifts."""


def _roster():
    # In each ten-tick rotation the two rosters jointly supply
    # +5 for one tick, zero for three, -3 for two, and +5 for four.
    arrivals = []
    releases = []
    for rotation in range(16):
        base = rotation * 10
        for start, end, net in ((0, 1, 5), (1, 4, 0), (4, 6, -3), (6, 10, 5)):
            supply = 10 + rotation + start
            arrivals.append((base + start, base + end, supply))
            releases.append((base + start, base + end, net - supply))
    events = tuple(arrivals) + tuple(reversed(releases))
    return "roster", 160, events, ((-3, 32), (0, 48), (5, 80))


def cases():
    """Return eight timelines and their analytically derived histograms."""
    h = 10**15
    split = h // 2 + 1
    # Each station contributes a million units. A single shared unit
    # stays occupied on both sides of the fleet handoff.
    fleet = (
        ((split, h, -1_000_000),) * 2149
        + ((0, h, 1),)
        + ((0, split, 1_000_000),) * 2148
    )

    return (
        (
            "relay",
            12,
            ((9, 12, 7), (3, 4, 7), (0, 3, 7), (4, 9, 7)),
            ((7, 12),),
        ),
        (
            "vacancy",
            18,
            (
                (1, 4, 5), (4, 7, 2), (7, 7, 1_000_000), (7, 8, 0),
                (8, 12, 2), (11, 16, 5), (16, 18, -3),
            ),
            ((-3, 2), (0, 2), (2, 6), (5, 7), (7, 1)),
        ),
        (
            "relief",
            15,
            (
                (5, 10, -9), (10, 15, 6), (2, 5, -2), (0, 5, 6),
                (10, 13, -6), (2, 5, -2), (5, 10, 6),
            ),
            ((-3, 5), (0, 3), (2, 3), (6, 4)),
        ),
        (
            "stagger",
            17,
            ((0, 5, 4), (5, 10, 4), (10, 17, 4), (0, 8, -4), (8, 17, -4)),
            ((0, 17),),
        ),
        (
            "instant",
            0,
            ((0, 0, -42), (0, 0, 8), (0, 0, 1_000_000)),
            (),
        ),
        _roster(),
        (
            "longgap",
            h,
            (
                (h - 3, h - 2, -5), (1, 2, -5), (2, 3, 4),
                (h - 2, h - 1, 4), (0, 1, 4), (h - 1, h, -5),
            ),
            ((-5, 3), (0, h - 6), (4, 3)),
        ),
        (
            "fleet",
            h,
            fleet,
            ((-2_148_999_999, h - split), (2_148_000_001, split)),
        ),
    )
