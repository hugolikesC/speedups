"""Exact sums with two or more comparisons sharing the same pivot field."""


def cases():
    """Yield a static source string and its handwritten result for each input."""
    pivots = ((0, 1, 9, -1), (1, 2, 8, -2), (0, -1, 6, 2), (-1, 4, 3, 5))
    lows = ((-1, 2, 0, 0), (0, 3, 0, 0), (-1, 2, 0, 0), (1, -4, 0, 0))
    highs = ((0, 5, 0, 0), (2, -2, 0, 0), (1, 4, 0, 0), (0, 5, 0, 0))
    yield (
        "strict",
        "sum(1 for p in pivots for a in lows if a[0] < p[0] for b in highs if b[0] > p[0])",
        {"pivots": pivots, "lows": lows, "highs": highs},
        sum(1 for p in pivots for a in lows if a[0] < p[0] for b in highs if b[0] > p[0]),
    )
    yield (
        "inclusive",
        "sum(1 for p in pivots for a in lows if p[0] >= a[0] for b in highs if p[0] <= b[0])",
        {"pivots": pivots, "lows": lows, "highs": highs},
        sum(1 for p in pivots for a in lows if p[0] >= a[0] for b in highs if p[0] <= b[0]),
    )
    yield (
        "halfopen",
        "sum((b[0] - a[0]) * p[1] for p in pivots for b in highs if p[0] < b[0] for a in lows if a[0] <= p[0])",
        {"pivots": pivots, "highs": highs, "lows": lows},
        sum((b[0] - a[0]) * p[1]
            for p in pivots
            for b in highs if p[0] < b[0]
            for a in lows if a[0] <= p[0]),
    )
    yield (
        "weighted",
        "sum((p[1] - a[1]) * (p[1] - b[1]) for p in pivots for a in lows if p[0] > a[0] for b in highs if b[0] >= p[0])",
        {"pivots": pivots, "lows": lows, "highs": highs},
        sum((p[1] - a[1]) * (p[1] - b[1])
            for p in pivots
            for a in lows if p[0] > a[0]
            for b in highs if b[0] >= p[0]),
    )

    # Each pivot passes exactly one of the two filters.
    points = ((1, 1, 2, -1000000), (3, 4, -5, 1000000))
    floors = ((2, 0, -1, 2),)
    ceilings = ((8, 0, 0, -2),)
    yield (
        "disjoint",
        "sum(-7 * p[1] for p in points for a in floors if a[2] < p[3] for b in ceilings if b[1] >= p[3])",
        {"points": points, "floors": floors, "ceilings": ceilings},
        sum(-7 * p[1] for p in points for a in floors if a[2] < p[3]
            for b in ceilings if b[1] >= p[3]),
    )

    # A descendant of the lower branch intervenes before the upper comparison.
    groups = ((10, 2, 0, 0), (11, -3, 0, 0), (10, 2, 0, 0))
    centres = ((10, 7, 0, 0), (11, 1, 1, 0), (12, 5, 1, 0))
    starts = ((3, -1, 2, 0), (4, 0, -1, 0), (3, 1, 4, 0))
    factors = ((3, 3, 0, 0), (4, -2, 0, 0), (5, 1, 0, 0))
    stops = ((1, 0, 0, 3), (2, 0, 0, -2), (0, 0, 0, 1))
    yield (
        "nested",
        "sum(g[1] * a[2] * f[1] * b[3] for g in groups for p in centres if g[0] == p[0] for a in starts if p[2] >= a[1] for f in factors if f[0] != a[0] for b in stops if b[0] > p[2])",
        {"groups": groups, "centres": centres, "starts": starts,
         "factors": factors, "stops": stops},
        sum(g[1] * a[2] * f[1] * b[3]
            for g in groups
            for p in centres if g[0] == p[0]
            for a in starts if p[2] >= a[1]
            for f in factors if f[0] != a[0]
            for b in stops if b[0] > p[2]),
    )

    # Large, nearly equal coordinates leave small positive cubed distances.
    marks = ((0, 999999, 0, 0), (0, 999998, 0, 0), (0, 1000000, 0, 0))
    lefts = ((0, 0, 999997, 0), (0, 0, 999998, 0),
             (0, 0, 999998, 0), (0, 0, 999999, 0))
    rights = ((0, 0, 0, 1000000), (0, 0, 0, 999999), (0, 0, 0, 1000000))
    yield (
        "nearmax",
        "sum((p[1] - a[2]) * (b[3] - p[1]) * (p[1] - a[2]) * (b[3] - p[1]) * (p[1] - a[2]) * (b[3] - p[1]) for p in marks for a in lefts if a[2] < p[1] for b in rights if p[1] < b[3])",
        {"marks": marks, "lefts": lefts, "rights": rights},
        sum((p[1] - a[2]) * (b[3] - p[1]) * (p[1] - a[2]) * (b[3] - p[1])
            * (p[1] - a[2]) * (b[3] - p[1])
            for p in marks
            for a in lefts if a[2] < p[1]
            for b in rights if p[1] < b[3]),
    )

    # Four independent choices use the same physical tuple of limits.
    centres = ((4, -1, -6, 0), (6, 0, 2, 0), (1, 0, -3, 0), (5, 1, 3, 0))
    starts = stops = pads = caps = ((-2, -1, -1, 0), (-1, 0, 0, 1),
                                   (0, 0, 0, 1), (1, 1, 1, 2))
    scales = ((-3, 0, 0, 0), (1, 0, 0, 0))
    yield (
        "fanout",
        "sum(p[2] * s[0] for p in centres for a in starts if a[0] < p[1] for b in stops if p[1] <= b[2] for c in pads if c[1] <= p[1] for d in caps if p[1] < d[3] for s in scales)",
        {"centres": centres, "starts": starts, "stops": stops,
         "pads": pads, "caps": caps, "scales": scales},
        sum(p[2] * s[0]
            for p in centres
            for a in starts if a[0] < p[1]
            for b in stops if p[1] <= b[2]
            for c in pads if c[1] <= p[1]
            for d in caps if p[1] < d[3]
            for s in scales),
    )
