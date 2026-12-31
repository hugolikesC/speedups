"""Equal-sum range queries with tied and changing extrema."""


def _tiny(label, values, first, second):
    ends = range(len(values) + 1)
    windows = tuple((l, r) for l in ends for r in range(l, len(values) + 1))
    return label, values, (first, second) + windows


def _bands(label, radii, center, probes):
    # Each pair contributes twice the center, whatever its radius.
    m = len(radii)
    start = m % 2
    left = tuple(x for d in radii for x in (center - d, center + d))
    right = tuple(
        x for d in reversed(radii) for x in (center + d // 2, center - d // 2)
    )
    values = (center,) * start + left + right
    width = len(left)
    mid = start + width
    n = len(values)
    anchors = (
        (start, mid), (mid, n), (0, n), (0, 0), (n, n), (mid, mid),
        (0, 1), (n - 1, n), (mid - 1, mid + 1),
        (start + 1, mid - 1), (mid + 1, n - 1),
    )

    def group(i):
        # Choose endpoints in the outer thirds, then cut and shift the span.
        band = m // 3 + 1
        l = start + 2 * ((17 * i + 1) % band)
        r = mid - 2 * ((29 * i + 3) % band)
        return (l, r), (l + width, r + width), (l + 1, r - 1), (l + m, r + m)

    windows = tuple(q for i in range(probes) for q in group(i))
    return label, values, anchors + windows + ((start, mid),)


def cases():
    """Yield a dataset and its ordered half-open ranges under each label."""
    low, high = -(1 << 31), (1 << 31) - 1
    yield _tiny("zero_pair", (-1, 1, 0, 0, 1, -1), (0, 2), (2, 4))

    fixed = ((low, high, 0) + (low + 1, high, -1)) * 2
    yield _tiny("fixed_high", fixed, (0, 3), (3, 6))
    yield _tiny("fixed_low", tuple(~x for x in fixed), (0, 3), (3, 6))

    positive = tuple(high - x for x in (0, 4, 0, 4, 1, 2, 3, 2))
    signed = positive + tuple(~x for x in positive)
    yield _tiny("wide_totals", signed, (0, 4), (4, 8))

    # Both parents have the same full summary. Their inner ranges differ.
    pair, flat = (-8, 8), (0, 0)
    parents = pair * 2 + flat * 2 + pair + flat * 2 + pair
    yield _tiny("equal_parents", parents, (2, 6), (10, 14))

    sliding = (-9, 9) * 2 + (0,) * 11 + (3, -3) * 2
    yield _tiny("sliding_ties", sliding, (0, 15), (4, 19))

    terraces = (2,) * 8 + (17,) * 8 + (31,) * 8 + (1,) * 7
    yield _bands("terraces", terraces, 0, 5)
    yield _bands("alternating", (8, 31) * 32, 1000, 13)
    yield _bands("outer_peaks", (high,) * 2 + (2,) * 109 + (high,) * 2, 0, 21)
    peaks = (3,) * 118 + (1 << 30,) * 3 + (3,) * 118
    yield _bands("inner_peaks", peaks, -(1 << 30), 35)

    ramp = tuple(1 + (13 * i) % 127 for i in range(1023))
    steps = tuple(1 + (i // 8) % 64 for i in range(1024))
    yield _bands("near_min", ramp, low + 127, 57)
    yield _bands("near_max", steps, high - 64, 57)
