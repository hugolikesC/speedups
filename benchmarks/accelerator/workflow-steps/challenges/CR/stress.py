"""Converging combs with signed costs and ordered endpoint checks."""


def _answer(column, height, steps, roots, ring):
    # Column c is c spine edges from the ring. Column zero denotes a
    # start already on the ring, with height giving the starting phase.
    total = 0
    if column:
        # Each step down a tooth raises the next departure cost by 131.
        k = min(steps, height)
        first = 20011 + 5 * column - 131 * height
        total += k * (2 * first + 131 * (k - 1)) // 2
        steps -= k
        height -= k
        if height:
            return roots[column] + height, total

        # Each spine edge reduces the next spine departure cost by 37.
        k = min(steps, column)
        first = 37 * column - 22003
        total += k * (2 * first - 37 * (k - 1)) // 2
        steps -= k
        column -= k
        if column:
            return roots[column], total
        phase = roots[0]
    else:
        phase = height

    # Count the departures from each phase separately. The first occurs
    # at 'delay' and the last allowed departure time is steps - 1.
    period = len(ring)
    for slot, value in enumerate(ring):
        delay = (slot - phase) % period
        visits = (steps + period - 1 - delay) // period
        total += visits * value
    return (phase + steps) % period, total


def _comb(heights, ring, entry, requests):
    # In logical order, the ring precedes a spine node and its tooth
    # for each column. Fold the numbering to separate adjacent states.
    nxt = list(range(1, len(ring))) + [0]
    cost = list(ring)
    roots = [entry]
    for c, height in enumerate(heights, 1):
        base = len(nxt)
        nxt.append(roots[-1])
        cost.append(37 * c - 22003)
        roots.append(base)
        for h in range(1, height + 1):
            nxt.append(base + h - 1)
            cost.append(20011 + 5 * c - 131 * h)

    n = len(nxt)
    ids = [i // 2 if i % 2 == 0 else n - 1 - i // 2 for i in range(n)]
    targets, charges = [0] * n, [0] * n
    for i, label in enumerate(ids):
        targets[label] = ids[nxt[i]]
        charges[label] = cost[i]

    queries, expected = [], []
    for c, h, steps in requests:
        assert 0 <= c <= len(heights)
        assert 0 <= h <= (heights[c - 1] if c else len(ring) - 1)
        start = roots[c] + h if c else h
        end, total = _answer(c, h, steps, roots, ring)
        queries.append((ids[start], steps))
        expected.append((ids[end], total))
    return tuple(targets), tuple(charges), tuple(queries), tuple(expected)


def _twins(limit):
    # Alternate identical local starts on disjoint copies. Only the
    # cycle entry and the cycle charges differ between the two graphs.
    teeth = (3, 5, 2, 1, 4, 2, 6, 3, 2)
    starts = ((7, 6), (0, 1), (9, 2), (4, 0), (2, 5), (7, 6))
    probes = [(c, h, k) for c, h in starts for k in (0, 8, 13, limit)]
    a, ca, qa, ea = _comb(teeth, (1000000, -7, 5, 3), 1, probes)
    b, cb, qb, eb = _comb(teeth, (-1000000, 7, -5, -3), 3, probes)
    offset = len(a)

    def alternate(left, right):
        result = []
        for original, (state, value) in zip(left, right):
            result.extend((original, (state + offset, value)))
        return tuple(result)

    return (a + tuple(v + offset for v in b), ca + cb,
            alternate(qa, qb), alternate(ea, eb))


def cases():
    limit = 10**15
    tiny = _comb(
        (1, 2, 3, 2) * 180, (5, -2, 7), 1,
        ((720, 2, 0), (719, 3, 1), (301, 1, 2), (0, 2, 1), (719, 3, 1)),
    )

    # Six departures reach the spine, seventeen reach the ring, and
    # twenty-two reach the same ring state after the first full lap.
    borders = _comb(
        (2, 4, 1, 3, 2, 5, 1, 2, 4, 3, 6, 1, 2), (41, -53, 71, -97, 131), 3,
        [(11, 6, k) for k in (0, 5, 6, 7, 16, 17, 18, 21, 22, 23, 17, limit)]
        + [(0, 3, 1), (11, 0, 11), (6, 5, 11)],
    )

    # Expose a new piece of spine at each start. The second sweep
    # stops four steps from the ring across many earlier joins.
    sweep = _comb(
        (1,) * 28, (5, -2, 8), 2,
        [(c, 1, limit - c + 1) for c in range(1, 29)]
        + [(c, 1, c - 3) for c in range(28, 3, -1)]
        + [(28, 1, k) for k in (28, 29, 30, 12, 12)],
    )

    # All tips have depth 26. At step 12 some are still on separate
    # teeth while others have already met on the spine.
    columns = (1, 16, 2, 15, 3, 14, 4, 13, 5, 12, 6, 11, 7, 10, 8, 9)
    levels = _comb(
        tuple(26 - c for c in range(1, 17)), (19, 5, -11, 8), 2,
        [(c, 26 - c, k) for c in columns for k in (12, 25, 26, limit)],
    )

    wide = _comb(
        (1,) * 2999, (1000000, -1000000), 1,
        [(2999, 1, k) for k in (1, 2, 2999, 3000, 3001, 3002, limit - 1, limit)]
        + [(2301, 1, limit), (17, 0, limit), (0, 1, limit)],
    )
    deep = _comb(
        (2,) * 10 + (4097,) + (3,) * 10, (-1000000,), 0,
        [(11, 4097, k) for k in (1, 4095, 4096, 4097, 4098, 4107, 4108, 4109, limit - 1, limit)]
        + [(11, 3, 14), (21, 3, limit), (0, 0, limit)],
    )

    ring = (900000, -810000, 700000, 80000, 450000, 1000000,
            230000, -700000, 910000, 33333, 750000)
    rotations = _comb(
        tuple(range(1, 12)), ring, 8,
        [probe for c in range(1, 12) for probe in
         ((0, c - 1, limit), (c, c, limit - c), (0, c - 1, 11), (c, 0, c + 11))],
    )

    return (
        ("five short walks", *tiny),
        ("three boundaries", *borders),
        ("spine discovered inside out", *sweep),
        ("equal depth tips", *levels),
        ("zero cost laps", *wide),
        ("deep tooth and negative hold", *deep),
        ("eleven entry phases", *rotations),
        ("opposite twin cycles", *_twins(limit)),
    )
