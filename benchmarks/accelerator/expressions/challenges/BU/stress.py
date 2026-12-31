"""Directed comparisons near the lowest legal signed key."""


def cases():
    lo = -1_000_000
    hi = 1_000_000

    # Adjacent thresholds, duplicate parent rows and cancelling child scores.
    p = tuple((k, 0, 0, 0) for k in (lo + 2, lo, lo + 1, lo + 1))
    q = ((0, 7, 0, lo + 2), (0, 3, 0, lo), (0, 11, 0, hi),
         (0, 5, 0, lo + 1), (0, -3, 0, lo))
    yield "below", (p, q), ((0, 0, ">", 3),), 0, ("col", 1, 1)
    yield "through", (p, q), ((0, 0, ">=", 3),), 0, ("col", 1, 1)

    # Equal endpoints contribute zero distance even when they count.
    p = tuple((0, 0, k, 0) for k in (hi, -1, lo + 1, lo, 0))
    q = tuple((0, k, 0, 0) for k in (lo + 1, hi, lo, -1, lo + 1, 0))
    distance = ("-", ("col", 1, 1), ("col", 0, 2))
    yield "above", (p, q), ((0, 2, "<", 1),), 2, distance
    yield "onward", (p, q), ((0, 2, "<=", 1),), 2, distance

    # A matching intermediate key may have no qualifying leaf.
    p = ((lo, -3, 2, 0), (lo + 1, -4, -3, 0), (lo + 2, -5, 5, 0))
    q = ((2, lo, lo + 1, 0), (-5, lo, lo, 0),
         (3, lo + 1, lo + 2, 0), (4, lo + 2, lo, 0))
    r = ((lo, 2, 0, 0), (lo, 1, 0, 0), (lo + 1, -1, 0, 0), (lo + 2, 5, 0, 0))
    expr = ("*", ("col", 0, 2), ("+", ("col", 1, 0), ("col", 2, 1)))
    yield "interior", (p, q, r), ((0, 0, "==", 1), (1, 2, ">", 0)), 1, expr

    # Two independent choices from the same table straddle the parent key.
    p = ((0, lo, 0, 7), (0, lo + 1, 0, -8), (0, lo + 2, 0, 7), (0, lo + 3, 0, 9))
    side = tuple((lo + d, 0, 0, 0) for d in (1, 0, 2, 1, 3))
    unused = ((lo, 0, 0, hi),) * 3
    edges = ((0, 1, ">=", 0), (0, 1, "<", 0), (1, 2, "*", 3))
    gap = ("-", ("col", 2, 0), ("col", 1, 0))
    yield "fork", (p, side, side, unused), edges, 3, ("*", gap, gap)

    p = tuple((0, 0, 0, k) for k in (lo + 2, -1, lo, hi, lo + 1))
    q = ((3, 0, lo, 0), (3, 0, lo, 0), (-6, 0, lo + 1, 0),
         (7, 0, -1, 0), (-7, 0, hi, 0))
    yield "exclude", (p, q), ((0, 3, "!=", 2),), 3, ("*", -1, ("col", 1, 0))

    # Even 4,096 candidate selections cannot put a key below the minimum.
    band = tuple((i - 4, lo + i, hi - i, lo) for i in range(8))
    edges = ((0, 3, ">", 1), (1, 2, ">=", 2), (0, 0, "*", 0))
    yield "none", (band,) * 4, edges, 0, lo
