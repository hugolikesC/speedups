"""Signed costs around independent cycles and their incoming paths."""


def _walk(nxt, cost, start, steps):
    # Remember the counter and remaining distance on each first visit.
    seen = {}
    x, total = start, 0
    while steps and x not in seen:
        seen[x] = steps, total
        total += cost[x]
        x = nxt[x]
        steps -= 1
    if steps:
        before, partial = seen[x]
        turns, rest = divmod(steps, before - steps)
        total += turns * (total - partial)
        for _ in range(rest):
            total += cost[x]
            x = nxt[x]
    return x, total


def _case(label, nxt, cost, queries):
    expected = tuple(_walk(nxt, cost, x, steps) for x, steps in queries)
    return label, nxt, cost, queries, expected


def _around(start, depth, period):
    # Reach the entry, then travel one more complete turn.
    return tuple(
        (start, depth + offset)
        for offset in (-1, 0, 1, period - 1, period, period + 1)
    ) + ((start, 10**15 - 1), (start, 10**15))


def _unequal_periods():
    links, costs, requests = [], [], []
    # Stride three visits every position of each ring. A full turn
    # includes both nonzero charges exactly once and loses one unit.
    for length in (2, 7, 16, 17, 31):
        base = len(links)
        links.extend(base + (j + 3) % length for j in range(length))
        costs.extend((-1000000,) + (0,) * (length - 2) + (999999,))
        full = ((10**15 - 1) // length) * length
        for steps in (length - 1, length, length + 1, full - 1, full, full + 1):
            requests.extend(((base, steps), (base + length - 1, steps)))
    return _case("unequal periods", tuple(links), tuple(costs), tuple(requests))


def _deep_merge():
    length = 2113
    join = length // 2
    branch = length + 5
    # A second start descends three edges into the middle of the path.
    # The final four vertices form a separate negative cycle.
    nxt = tuple(range(1, branch)) + (length,) + (
        join, branch, branch + 1, branch + 4, branch + 5, branch + 6, branch + 3
    )
    cost = tuple(2 * i - length for i in range(length)) + (
        17, -800000, 1234, 600001, -8,
        -4, 999999, -19, -1000000, 7000, -999999, 13,
    )
    queries = (
        _around(branch + 2, 3 + length - join, 5)
        + ((branch + 3, 10**15), (0, join), (branch + 2, 3))
        + _around(0, length, 5)
        + ((branch + 6, 4), (0, 10**15), (join, 0))
    )
    return _case("deep merge", nxt, cost, queries)


def _wide_totals():
    # The charge is a fixed negative rate on each of eight rings, plus
    # the change in 11*x. All intermediate changes cancel in the sum.
    nxt = tuple((x + 8) % 88 for x in range(88))
    rates = tuple(-990000 - 1000 * (x % 8) for x in range(88))
    cost = tuple(rates[x] + 11 * (y - x) for x, y in enumerate(nxt))
    horizons = (0, 1, 2**31 - 1, 2**31, 2**49 - 1, 2**49, 2**49 + 1, 10**15)
    queries = tuple((9 * i, k) for k in horizons for i in range(8))
    answers = []
    for x, k in queries:
        y = (x + 8 * k) % 88
        answers.append((y, rates[x] * k + 11 * (y - x)))
    return "wide signed totals", nxt, cost, queries, tuple(answers)


def cases():
    # Direct replay needs just four steps across this entire batch.
    quick = (
        "four steps",
        (2, 4, 3, 0, 5, 1),
        (7, -8, -4, -12, 6, -5),
        ((3, 0), (1, 1), (2, 2), (1, 1), (4, 0)),
        ((3, 0), (4, -8), (0, -16), (4, -8), (4, 0)),
    )

    charges = (-1000000, -1, 1000000, 0)
    requests = ((0, 10**15), (2, 1), (1, 10**15), (3, 10**15), (2, 10**15), (0, 0))
    fixed = (
        "fixed charges", (0, 1, 2, 3), charges, requests,
        tuple((x, charges[x] * k) for x, k in requests),
    )

    # Four interleaved rings share their first three charges. The fourth
    # makes the turn totals -1, 0, -999980 and 1 respectively.
    equal = _case(
        "equal lengths",
        tuple((x + 4) % 16 for x in range(16)),
        (19,) * 4 + (-5,) * 4 + (6,) * 4 + (-21, -20, -1000000, -19),
        tuple(
            (x, k)
            for k in (3, 4, 5, 10**15 - 1, 10**15)
            for x in (0, 1, 2, 3, 15, 14, 13, 12)
        ),
    )

    entry = _case(
        "charge at entry",
        (1, 2, 3, 4, 5, 3, 7, 8, 9, 4, 11, 10, 8),
        (90, -14, 3, -1000000, 999999, -1, 17, -13, -3, 77, 6, -8, 200),
        _around(0, 3, 3) + _around(6, 4, 3) + _around(12, 3, 3)
        + ((10, 10**15), (11, 10**15 - 1), (0, 3)),
    )

    # Each start earns one million before a cycle loses one unit every
    # two steps or two units every three steps. Both totals cross zero.
    crossing = _case(
        "exact cancellation",
        (1, 2, 1, 4, 5, 6, 4),
        (1000000, -1000000, 999999, 1000000, 5, 8, -15),
        tuple(
            (x, zero + offset)
            for offset in (-6, -1, 0, 1, 6)
            for x, zero in ((0, 2000001), (3, 1500001))
        ) + ((0, 1), (3, 1), (3, 10**15), (0, 10**15), (0, 2000001)),
    )
    return quick, fixed, equal, entry, _unequal_periods(), _deep_merge(), crossing, _wide_totals()
