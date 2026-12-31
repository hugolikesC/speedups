"""Eight late-window histograms with closed-form expected durations."""


def cases():
    h = 10**15
    p = 2**49

    # Each layer adds one net unit. Except for the highest point,
    # each positive height occurs on both sides of the peak.
    top = 48
    end = h - 1
    start = end - (2 * top - 1)
    layers = tuple(
        (start + i, end - i, weight)
        for weight in (-16, 17)
        for i in range(top - 1, -1, -1)
    )
    pyramid = ((0, start),) + tuple((i, 2) for i in range(1, top)) + ((top, 1),)

    # Two separated one-tick extremes have exactly zero combined integral.
    copies = 4300
    peak = copies * 1000000
    pulses = ((h - 1, h, 1000000), (h - 3, h - 2, -1000000)) * copies

    return (
        ("lastflash", h,
         ((h, h, -1000000), (h - 1, h, 1000000), (0, 0, 1000000), (3, h, 0)),
         ((0, h - 1), (1000000, 1))),

        ("handoff", 12,
         ((10, 12, 7), (7, 10, 5), (9, 10, 3), (10, 11, 1), (8, 11, -2)),
         ((0, 7), (3, 1), (5, 1), (6, 2), (7, 1))),

        ("notch", h,
         ((h - 4, h - 3, -2), (h - 8, h - 1, 999990), (0, h, -1000000),
          (h - 1, h, 999999), (h - 5, h - 2, 12)),
         ((-1000000, h - 8), (-10, 4), (-1, 1), (0, 1), (2, 2))),

        ("twinpeaks", 35,
         ((34, 35, 11), (28, 35, -3), (29, 30, 11), (30, 34, 2), (30, 34, -4)),
         ((-5, 4), (-3, 1), (0, 28), (8, 2))),

        ("pyramid", end, layers, pyramid),

        ("pileup", h, pulses, ((-peak, 1), (0, h - 2), (peak, 1))),

        ("belowzero", 14,
         ((13, 14, 8), (0, 14, -9), (10, 13, 5), (11, 12, -4)),
         ((-9, 10), (-8, 1), (-4, 2), (-1, 1))),

        ("binaryedge", p + 3,
         ((p + 1, p + 2, 9), (p - 3, p + 2, 2), (p + 1, p + 3, 1),
          (p - 3, p, -1), (p, p + 1, -1), (0, 1, -4)),
         ((-4, 1), (0, p - 4), (1, 5), (12, 1))),
    )
