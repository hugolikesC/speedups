"""Exact checks for weighted cycles reached after long stems."""

from itertools import accumulate


def _repeat(length, pattern):
    copies, extra = divmod(length, len(pattern))
    return pattern * copies + pattern[:extra]


def _track(label, stem, ring, requests, feeders=(), scrambled=False):
    """Lay out a stem, its ring and optional feeders into either section."""
    cut = len(stem)
    end = cut + len(ring)
    charges = list(stem + ring)
    links = list(range(1, end)) + [cut]
    branches = []
    for fees, target in feeders:
        start = len(links)
        charges.extend(fees)
        links.extend(range(start + 1, start + len(fees)))
        links.append(target)
        branches.append((start, len(links), target, tuple(accumulate(fees, initial=0))))

    # Compute the oracle from the authored sequences, before numbering
    # the graph. A coordinate can extend arbitrarily far past the stem.
    path_sum = tuple(accumulate(stem, initial=0))
    lap_sum = tuple(accumulate(ring, initial=0))

    def point(coordinate):
        if coordinate < cut:
            return coordinate, path_sum[coordinate]
        turns, phase = divmod(coordinate - cut, len(ring))
        return cut + phase, path_sum[-1] + turns * lap_sum[-1] + lap_sum[phase]

    def answer(start, steps):
        paid = 0
        for lo, hi, target, prefix in branches:
            if lo <= start < hi:
                if steps < hi - start:
                    return start + steps, prefix[start + steps - lo] - prefix[start - lo]
                paid = prefix[-1] - prefix[start - lo]
                steps -= hi - start
                start = target
                break
        final, after = point(start + steps)
        return final, paid + after - point(start)[1]

    logical = tuple(answer(*query) for query in requests)
    n = len(links)
    ids = tuple(range(n))
    if scrambled:
        ids = ids[::2][::-1] + ids[1::2]
    nxt = [0] * n
    cost = [0] * n
    for pos, code in enumerate(ids):
        nxt[code] = ids[links[pos]]
        cost[code] = charges[pos]
    queries = tuple((ids[x], k) for x, k in requests)
    expected = tuple((ids[x], total) for x, total in logical)
    return label, tuple(nxt), tuple(cost), queries, expected


def _disconnected(h):
    # Components have a common pair of fees but different signed lap sums.
    _, la, ca, qa, ra = _track(
        "left", _repeat(2201, (3, -8, 11)), (53, -71),
        ((0, h), (2202, 1), (2200, 2), (0, 2201), (2201, h), (0, h)))
    _, lb, cb, qb, rb = _track(
        "right", _repeat(2303, (11, -8, 3)), (53, -71, 17, 83, -13),
        ((0, h), (2304, 1), (2302, 2), (0, 2303), (2303, h), (0, h)), scrambled=True)
    offset = len(la)

    def weave(a, b):
        return tuple(item for first, (x, y) in zip(a, b)
                     for item in (first, (x + offset, y)))

    return ("two-clocks", la + tuple(x + offset for x in lb), ca + cb,
            weave(qa, qb), weave(ra, rb))


def cases():
    h = 10**15
    short = _track(
        "tiny-preview", _repeat(5120, (9, -5, 3)), tuple(range(-60, 67)),
        ((0, 0), (0, 1), (0, 3), (5119, 1), (5119, 2), (0, 3)))

    # The last stem charge and first cycle charge differ even in sign.
    seam = _track(
        "entry-seam", (0,) * 4096 + (999983,), (-1000000, 7, 11, -4, 19),
        ((0, 4096), (0, 4097), (0, 4098), (0, 4101), (0, 4102), (0, 4103),
         (4096, 1), (4096, 2), (4097, 0), (4101, 1), (0, h), (0, 4097)))

    cut = 3031
    whole = cut + 7 * ((h - cut) // 7 - 1)
    balanced = _track(
        "zero-net-lap", _repeat(cut, (-40, 38, 12, -1)),
        (1000000, -999999, -1, 47111, -47111, 7, -7),
        ((0, whole - 1), (0, whole), (0, whole + 1), (0, h), (cut, 7),
         (cut + 6, 1), (cut + 3, h), (cut - 1, 8), (0, cut)), scrambled=True)

    downward = _track(
        "negative-drift", _repeat(2187, (1000000, -1)), (-1000000, -999999, 1),
        ((2189, h), (0, h), (2188, 1), (2187, 3), (0, 2187),
         (9, h - 1), (2186, h - 2), (2189, h)), scrambled=True)

    sink = _track(
        "metered-hold", _repeat(5201, (-2, 5, -9, 0)), (1000000,),
        ((0, h), (5201, h), (0, 5200), (0, 5201), (0, 5202),
         (17, h), (5200, 1), (5201, 0)))

    # The fee pattern repeats every three steps, the state every 768.
    motif = (17, -13, 4)
    repeated = _track(
        "repeated-fees", motif * 800, motif * 256,
        ((0, 3), (0, 2400), (0, 2403), (0, 3167), (0, 3168),
         (2400, 3), (2400, 768), (3167, h), (0, h), (0, h - 3)), scrambled=True)

    ring = (11, -3, 17, 1, 4, -8, 6, 21, -15, 0, 7)
    a = 2801 + len(ring)
    b = a + 1297
    merged = _track(
        "split-entrances", _repeat(2801, (7, 4, -6, 2)), ring,
        ((b, h), (0, h), (a, 1296), (a, 1297), (a, 1298), (a, 3249),
         (a, h), (b, 1433), (b, 1434), (b + 300, 1133), (a + 500, 800),
         (0, 2801), (2806, 11), (a, 1297)),
        feeders=((_repeat(1297, (5, -11)), 849), (_repeat(1433, (4, 9, -18)), 2806)),
        scrambled=True)

    return short, seam, balanced, downward, sink, repeated, merged, _disconnected(h)
