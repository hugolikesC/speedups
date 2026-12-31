"""Small islands of activity inside long, mostly constant loads."""


def cases():
    h = 10**15
    gap = h // 2 + 7
    center = h - 101

    # Each group of four visits all four offsets. Sixteen groups last
    # one tick per visit and sixteen last two, giving 48 ticks per offset.
    pulses = []
    for i in reversed(range(128)):
        start = h - 4096 + 16 * i
        length = 1 + (i // 4) % 2
        pulses.append((start, start + length, (4, -7, 8, 3)[i % 4]))

    # A one-tick dip takes the net level below the signed int32 limit.
    top = 2148 * 1_000_000
    blankets = ((0, h, 1_000_000),) * 2148
    dip = ((h - 2, h - 1, -1_000_000),) * 2

    return (
        ("pinhole", 9,
         ((4, 5, -5), (0, 9, 5)),
         ((0, 1), (5, 8))),

        ("handoff", 12,
         ((6, 8, 4), (5, 6, 10), (0, 12, -6), (3, 5, 4), (5, 5, -1_000_000)),
         ((-6, 7), (-2, 4), (4, 1))),

        ("seams", h,
         ((h - 1, h, -999_999), (0, h, 1_000_000),
          (1, 2, 1_000_000), (0, 1, -1_000_000)),
         ((0, 1), (1, 1), (1_000_000, h - 3), (2_000_000, 1))),

        ("channel", h,
         ((gap + 2, h, -999_999), (gap - 1, gap, 1_000_000),
          (0, gap, -999_999), (gap + 2, gap + 3, 1_000_000)),
         ((-999_999, h - 4), (0, 2), (1, 2))),

        ("nest", h,
         ((center, center + 1, -1_000_000), (center - 2, center + 3, 1),
          (0, h, 9), (center - 3, center + 4, -11), (center - 2, center + 3, 1)),
         ((-1_000_000, 1), (-2, 2), (0, 4), (9, h - 7))),

        ("drift", h,
         tuple(pulses) + ((0, h, -4),),
         ((-11, 48), (-4, h - 192), (-1, 48), (0, 48), (4, 48))),

        ("tower", h,
         dip + blankets + ((h - 1, h, 1),),
         ((top - 2_000_000, 1), (top, h - 2), (top + 1, 1))),

        ("shadow", 14,
         ((1, 13, 7), (3, 11, -7), (6, 8, -3), (7, 9, 3), (5, 5, 1_000_000)),
         ((-3, 1), (0, 8), (3, 1), (7, 4))),
    )
