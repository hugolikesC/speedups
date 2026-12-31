"""Exact histograms around adjacent cancellations and zero-width events."""


def cases():
    h = 10**15
    middle = h // 2
    q = h // 4
    w = 1_000_000

    # Every eight-tick cell has three zero ticks on each side. At a seam
    # the source events change completely while the observable load stays zero.
    stripes = []
    for i in reversed(range(16)):
        t = 8 * i
        sign = 1 if i % 2 == 0 else -1
        stripes.extend((
            (t + 5, t + 8, -17 * sign),
            (t + 1, t + 3, -17 * sign),
            (t, t + 8, 17 * sign),
            (t + 4, t + 5, -2 * sign),
            (t + 1, t + 1, w),
            (t, t + 1, -17 * sign),
        ))

    # The middle quarters both cancel fully. The last lacks one positive copy.
    plateau = (
        ((2*q, 3*q, w),) * 31
        + ((0, h, -w),) * 31
        + ((3*q, h, w),) * 30
        + ((q, 2*q, w),) * 31
    )

    return (
        ("empty", 0, ((0, 0, w), (0, 0, -w), (0, 0, 0)), ()),
        ("seams", 12,
         ((3, 5, -7), (8, 11, 4), (1, 5, 7), (3, 3, w),
          (1, 3, -7), (5, 8, 0), (8, 11, -4), (12, 12, 2)),
         ((0, 12),)),
        ("pockets", 14,
         ((8, 10, -11), (1, 13, 8), (3, 5, -8), (10, 12, -3),
          (5, 8, -8), (8, 8, 9)),
         ((-3, 2), (0, 7), (5, 2), (8, 3))),
        ("handoff", 8,
         ((4, 7, -2), (0, 4, -6), (1, 7, 2), (4, 4, w),
          (1, 4, -2), (4, 8, 6), (0, 0, -w), (8, 8, 10)),
         ((-6, 4), (6, 4))),
        ("copies", 11,
         ((0, 11, -1), (3, 7, 1), (0, 11, -1), (7, 7, w),
          (0, 3, 1), (9, 11, -1), (3, 7, 1)),
         ((-3, 2), (-2, 2), (-1, 3), (0, 4))),
        ("stripes", 128, tuple(stripes),
         ((-17, 8), (-15, 8), (0, 96), (15, 8), (17, 8))),
        ("notches", h,
         ((middle, h-1, -w), (0, h, w), (middle, middle+1, -1),
          (1, middle, -w), (middle-1, middle, 1), (h, h, -w)),
         ((-1, 1), (0, h-4), (1, 1), (w, 2))),
        ("plateau", h, plateau, ((-31*w, q), (-w, q), (0, 2*q))),
    )
