"""Exact duration profiles with many simultaneous starts and stops."""


def cases():
    handoff = (
        (4, 9, 2), (1, 4, -3), (9, 12, 6),
        (4, 9, 4), (0, 4, 9), (9, 9, -1_000_000),
    )
    debt = (
        (6, 10, -5), (4, 8, 3), (2, 6, 4), (2, 6, -9),
        (6, 6, 1_000_000),
    )
    # One continuous contribution is cancelled by several different groups.
    silence = (
        (4, 10, -7), (10, 17, -11), (0, 4, -11), (0, 17, 11),
        (4, 10, -4), (17, 17, -1), (0, 0, 1), (10, 17, 0),
    )
    # Equal counts of starting and ending events can also change the load.
    reentry = (
        (21, 24, -2), (21, 24, 1), (17, 21, -1),
        (9, 12, -2), (9, 12, 1), (12, 14, -3), (12, 14, 2),
        (24, 29, 2), (29, 30, 3), (29, 30, -1),
        (0, 4, 4), (0, 4, -2), (4, 9, 8), (4, 9, -6),
    )

    # Forty-eight adjacent blocks cover 120 ticks at level seven.
    # A one-tick correction replaces one of those sevens with minus twelve.
    groups = ((1_000_000, -999_993), (-1_000_000, 500_000, 500_000, 7), (7,))
    blocks = []
    start = 3
    for i in range(48):
        stop = start + 1 + i % 4
        blocks.extend((start, stop, load) for load in groups[i % 3])
        start = stop
    chain = tuple(blocks[1::2] + [(43, 44, -19)] + blocks[::2][::-1])

    h = 10**15
    cut = 1 << 49
    # The base load remains minus one on both sides of a one-tick peak.
    hinge = (
        (cut + 1, h, 4), (cut - 1, cut + 1, 999_999),
        (0, cut - 1, -1), (cut, cut + 1, 4),
        (cut - 1, cut + 1, -1_000_000), (cut + 1, h, -5),
    )

    # At the midpoint 2,200 ending rows hand off to 4,400 starting rows.
    # A smaller contribution crosses that boundary without interruption.
    mid = h // 2
    crowd = (
        (mid, h - 2, -600_000),
        (1, mid, -1_000_000),
        (mid, h - 2, -400_000),
    ) * 2200 + ((mid - 1, mid + 1, 1),)
    base = -2_200_000_000

    return (
        ("handoff", 13, handoff, ((0, 1), (6, 11), (9, 1))),
        ("debt", 12, debt, ((-5, 4), (-2, 4), (0, 4))),
        ("silence", 17, silence, ((0, 17),)),
        ("reentry", 33, reentry, ((-1, 12), (0, 6), (2, 15))),
        ("chain", 130, chain, ((-12, 1), (0, 10), (7, 119))),
        ("hinge", h, hinge, ((-1, h - 1), (3, 1))),
        ("crowd", h, crowd, ((base, h - 5), (base + 1, 2), (0, 3))),
        ("empty", 0, ((0, 0, 1_000_000), (0, 0, -1), (0, 0, 0)), ()),
    )
