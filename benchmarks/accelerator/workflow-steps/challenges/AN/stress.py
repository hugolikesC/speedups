"""Eight exact walk batches probing backward indices and wrap boundaries."""


def _orbit(nxt, cost, start, steps):
    # Record each distinct departure at most once. The repeated state's
    # first position separates the one-way prefix from the repeating part.
    positions = {}
    path = []
    charges = [0]
    state = start
    while state not in positions:
        if len(path) == steps:
            return state, charges[-1]
        positions[state] = len(path)
        path.append(state)
        charges.append(charges[-1] + cost[state])
        state = nxt[state]
    cut = positions[state]
    turns, left = divmod(steps - cut, len(path) - cut)
    return path[cut + left], charges[cut + left] + turns * (charges[-1] - charges[cut])


def _record(label, nxt, cost, queries):
    answers = tuple(_orbit(nxt, cost, start, steps) for start, steps in queries)
    return label, nxt, cost, queries, answers


def cases():
    huge = 10**15

    # A short direct loop is a credible rival here. State zero stays put.
    short = (
        "short reverse steps",
        (0, 0, 1, 2, 3),
        (-5, 17, -3, 7, 1000000),
        ((4, 1), (0, 0), (3, 2), (1, 1), (1, 2), (4, 2), (2, 0), (0, 1), (3, 2)),
        ((3, 1000000), (0, 0), (1, 4), (0, 17), (0, 12), (2, 1000007),
         (2, 0), (0, -5), (1, 4)),
    )

    # start - steps hits 0, -1 and both neighbors of -7 at every phase.
    reverse = _record(
        "back through zero",
        (6, 0, 1, 2, 3, 4, 5),
        (999999, 800003, 890004, 999997, 750008, 990009, 913003),
        tuple((s, k) for s in (0, 6, 3, 1, 5, 2, 4)
              for k in (s, s + 1, s + 6, s + 7, s + 8, s + 14, huge - 1, huge)),
    )

    # Descending the whole ramp costs zero. Only a step taken after
    # arrival at zero pays the stationary charge.
    size = 4096
    nxt = (0,) + tuple(range(size))
    cost = (-1000000,) + tuple(2 * i - size - 1 for i in range(1, size + 1))
    queries = tuple((s, k) for s in (size, 1, 4095, 2048, 17)
                    for k in (s + 1, s - 1, s, 0, huge, s + 2, s))
    answers = []
    for s, k in queries:
        moves = min(s, k)
        charge = moves * (2 * s - moves - size) - (k - moves) * 1000000
        answers.append((s - moves, charge))
    ramp = "descending ramp", nxt, cost, queries, tuple(answers)

    # The cycle costs zero in total but has nonzero partial costs.
    # Crossing below state zero returns to six, not to the tail's end.
    balance = _record(
        "interior restart",
        (6,) + tuple(range(28)),
        (-10, 3, 0, -9, 11, 6, -1) + tuple(7 * s - 83 for s in range(7, 29)),
        tuple((s, s - 6 + k) for s in (28, 7, 14, 6)
              for k in (-1, 0, 1, 6, 7, 8, 13, 14, huge - 22)
              if s - 6 + k >= 0),
    )

    # A two-step branch enters each of the eleven ring positions. Edge
    # charges telescope to 19 per step plus the change in potential.
    nxt = (10,) + tuple(range(10)) + tuple(range(22))
    potential = tuple(37 * s * s - 900 * s for s in range(33))
    cost = tuple(19 + potential[s] - potential[t] for s, t in enumerate(nxt))
    queries = []
    answers = []
    for entry in (3, 1, 9, 7, 4, 0, 10, 2, 6, 8, 5):
        start = entry + 22
        for k in (huge, entry + 2, entry + 3, entry + 13, entry + 14):
            final = (entry - (k - 2)) % 11
            queries.append((start, k))
            answers.append((final, 19 * k + potential[start] - potential[final]))
    branches = "every ring entry", nxt, cost, tuple(queries), tuple(answers)

    # Paths through 8 and 5 share a descending suffix. The cycle visits
    # labels 0, 15 and 1. Consecutive array positions would be wrong.
    starts = (7, 10, 12, 14, 19, 18, 9, 8, 1, 0, 15, 11)
    joins = _record(
        "nested reverse joins",
        (15, 0, 1, 2, 3, 4, 5, 6, 5, 8, 9, 8, 11, 3, 13, 1, 15, 16, 17, 9),
        tuple((2 * i - 17) * 101 for i in range(20)),
        tuple((s, k) for s in starts for k in (huge - s, 7, 3, 11, 1)),
    )

    # A stride of twelve preserves the residue modulo four. Different
    # rings have different base charges, and x squared telescopes.
    nxt = tuple((s - 12) % 512 for s in range(512))
    charges = (200000, -200000, 0, 100000)
    cost = tuple(charges[s % 4] + s * s - t * t for s, t in enumerate(nxt))
    queries = tuple((s, k) for s in (0, 1, 2, 3, 511, 253, 366, 495)
                    for k in (1, 127, 128, 129, huge - 129, huge - 1, huge))
    answers = []
    for s, k in queries:
        t = (s - 12 * k) % 512
        answers.append((t, charges[s % 4] * k + s * s - t * t))
    stride = "four stride classes", nxt, cost, queries, tuple(answers)

    # The even labels run backwards into zero. The odd labels run
    # forwards and close a period of 257. Requests run longest first.
    path = tuple(range(512, -1, -2)) + tuple(range(1, 512, 2))
    nxt = [0] * len(path)
    for source, destination in zip(path, path[1:]):
        nxt[source] = destination
    cost = [1] * len(path)
    cost[0], cost[511], cost[512] = -1000000, 1000000, 25
    boundary = 256 + (huge - 257) // 257 * 257
    steps = (huge, boundary + 1, boundary, boundary - 1, 1025, 1024, 1023,
             515, 514, 513, 512, 511, 258, 257, 256, 255, 254, 2, 1, 0)
    fold = _record(
        "shrinking horizons",
        tuple(nxt), tuple(cost), tuple((512, k) for k in steps + (513, 256, huge)),
    )
    return short, reverse, ramp, balance, branches, joins, stride, fold
