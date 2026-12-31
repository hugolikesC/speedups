"""Signed interval patterns translated to the right edge of a long timeline."""


def _at_end(horizon, width, rows, unit=1):
    offset = horizon - width * unit
    return tuple((offset + a*unit, offset + b*unit, w) for a, b, w in rows)


def _handoff(label, h, unit):
    rows = ((3, 7, -2), (6, 8, 2), (1, 5, -3), (0, 3, 5), (3, 3, 17))
    # Unit loads are 5, 2, 2, -5, -5, -2, 0, 2.
    answer = ((-5, 2*unit), (-2, unit), (0, h-7*unit), (2, 3*unit), (5, unit))
    return label, h, _at_end(h, 8, rows, unit), answer


def cases():
    h = 10**15
    last = ("last", h, ((h, h, 10**6), (h-1, h, -10**6)),
            ((-10**6, 1), (0, h-1)))

    # Two handoffs preserve the ongoing contributions at offsets 6 and 8.
    rows = ((6, 15, 9), (2, 8, -9), (4, 6, -2), (0, 6, 9),
            (8, 13, -9), (10, 15, -3), (6, 8, -2))
    cancel = ("cancel", h, _at_end(h, 15, rows),
              ((-3, 3), (-2, 4), (0, h-11), (6, 2), (9, 2)))

    end = 2**49 + 11
    gap = ("gap", end, ((end-2, end, -11), (end-5, end-4, 8),
                        (end-1_000_005, end-1_000_002, 8)),
           ((-11, 2), (0, end-6), (8, 4)))

    # Each depth occurs twice except at the unique innermost tick.
    depth = 97
    width = 2*depth-1
    nested = tuple((i, width-i, -7) for i in range(depth-1, -1, -1))
    levels = tuple((-7*j, 1 if j == depth else 2) for j in range(depth, 0, -1))
    deep = ("deep", h, _at_end(h, width, nested), levels + ((0, h-width),))

    # Both adjacent totals exceed the unsigned 32-bit magnitude limit.
    copies = 4295
    peak = copies * 10**6
    repeated = ((h-1, h, -10**6), (h-2, h-1, 10**6)) * copies
    wide = ("wide", h, repeated, ((-peak, 1), (0, h-2), (peak, 1)))

    end = 2**32 + 1
    rows = ((0, 11, 0), (7, 11, 21), (10, 10, -8), (7, 11, -21), (11, 11, 6))
    neutral = ("neutral", end, _at_end(end, 11, rows), ((0, end),))

    return (last, _handoff("swap", h-1, 1), _handoff("scaled", h, 2**20+1),
            cancel, gap, deep, wide, neutral)
