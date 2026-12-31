"""Different sets of active intervals can produce the same load."""


def cases():
    h = 10**15
    mid = h // 2
    seam = 2**49 + 1

    relay = ((4, 9, -4), (9, 12, 3), (0, 4, 6), (4, 9, 10),
             (9, 12, 3), (12, 12, -1000000))
    gaps = ((13, 16, -1), (6, 10, 7), (10, 12, -1),
            (1, 4, -2), (13, 16, -1), (6, 10, -9))
    balanced = ((seam, h, -700000), (0, h, 1000000), (0, seam, -1000000),
                (seam, h, -300000), (seam + 1, h - 1, 17), (seam + 1, h - 1, -17))
    dip = ((h - 1, h, 5), (0, h, -3), (h - 2, h, 3),
           (0, h - 2, 8), (h - 2, h - 1, -2))

    nested = ((6, 14, -2), (2, 18, -12), (8, 12, -12),
              (0, 20, 7), (4, 16, 14))
    flat = ((12, 14, 7), (16, 18, -5), (10, 12, -5), (0, 2, 7),
            (4, 6, 9), (8, 10, -5), (18, 20, 7), (6, 8, 7),
            (2, 4, -5), (14, 16, 9), (6, 6, -1000000), (0, 20, 0))
    shared = ((-5, 8), (7, 8), (9, 4))

    base = -2148 * 1000000
    wide = ((0, h, -1000000),) * 2148 + (
        (mid + 1, h, 15), (0, mid - 1, 9), (mid + 1, h, -6))

    pulses = []
    for i in range(24):
        a = 7 * i
        pulses.extend(((a, a + 3, 20 + i), (a + 3, a + 6, 17 + i),
                       (a, a + 3, -17 - i), (a + 3, a + 6, -20 - i)))

    return (
        ("sixrelay", 12, relay, ((6, 12),)),
        ("debtgaps", 17, gaps, ((-2, 10), (-1, 2), (0, 5))),
        ("mutejoin", h, balanced, ((0, h),)),
        ("lastdip", h, dip, ((-2, 1), (5, h - 1))),
        ("nestpair", 20, nested, shared),
        ("flatpair", 20, flat, shared),
        ("widedebt", h, wide, ((base, 2), (base + 9, h - 2))),
        ("steppairs", 168, tuple(pulses), ((-3, 72), (0, 24), (3, 72))),
    )
