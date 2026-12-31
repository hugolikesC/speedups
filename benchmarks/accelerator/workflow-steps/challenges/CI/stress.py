"""Exact walks with zero and one steps interleaved among longer requests."""


def _short_only():
    n = 4093
    nxt = tuple((x + 67) % n for x in range(n))
    cost = tuple(2 * x - 4092 for x in range(n))
    starts = (0, 1, 4092, 2046, 4025, 4026, 7, 0,
              4092, 34, 1, 1023, 2047, 4091, 65, 4092)
    queries = tuple(q for x in starts for q in ((x, 0), (x, 1), (x, 1), (x, 0)))
    answers = tuple(((x + 67 * k) % n, k * (2 * x - 4092)) for x, k in queries)
    return "short-only", nxt, cost, queries, answers


def _merge(h):
    # The first edge has the individual price. Each subsequent edge costs 5.
    nxt = (4, 4, 4, 4, 5, 6, 4)
    cost = (11, -11, 0, 999999, 5, 5, 5)
    queries = tuple((x, k) for k in (1, 0, 2, 3, 1, h, 0, 4, 5, h - 1, 1)
                    for x in (2, 1, 3, 0))
    answers = tuple((4 + (k - 1) % 3, cost[x] + 5 * (k - 1)) if k else (x, 0)
                    for x, k in queries)
    return "merge", nxt, cost, queries, answers


def _tail(h):
    # Unroll one infinite tape of odd numbers followed by a periodic triple.
    edge = 5997
    nxt = tuple(range(1, edge + 3)) + (edge,)
    cost = tuple(2 * i + 1 for i in range(edge)) + (1000000, -999999, -3)

    def at(t):
        if t < edge:
            return t, t * t
        laps, offset = divmod(t - edge, 3)
        return edge + offset, edge * edge - 2 * laps + (0, 1000000, 1)[offset]

    queries = (
        (0, 0), (0, 1), (0, edge - 1), (edge - 1, 0), (edge - 1, 1),
        (0, edge), (edge, 0), (0, edge + 1), (edge, 1), (0, edge + 2),
        (edge + 2, 1), (0, edge + 3), (edge + 2, 0), (0, edge + 4),
        (0, h), (1, h), (edge + 1, h), (0, 1), (edge - 1, 1), (0, 0),
    )
    answers = []
    for x, k in queries:
        destination, final = at(x + k)
        answers.append((destination, final - at(x)[1]))
    return "tail-entry", nxt, cost, queries, tuple(answers)


def _islands(h):
    # Adding the change in vertex number to a flat rate telescopes.
    rings = ((0, 1, 0), (1, 2, 999000), (3, 5, -890000), (8, 7, 350000))
    nxt = []
    cost = []
    for base, size, rate in rings:
        for x in range(base, base + size):
            y = base if x + 1 == base + size else x + 1
            nxt.append(y)
            cost.append(rate + y - x)
    queries = []
    answers = []
    for k in (0, 1, h, 1, h - 1, 0, 2, 5, 7, 1):
        for base, size, rate in reversed(rings):
            start = base + size - 1
            end = base + (size - 1 + k) % size
            queries.append((start, k))
            answers.append((end, rate * k + end - start))
    return "islands", tuple(nxt), tuple(cost), tuple(queries), tuple(answers)


def _late(h):
    # Descending odd costs sum to a difference of squares. State zero bills
    # only for steps taken after arrival.
    nxt = (0,) + tuple(range(64))
    cost = (1000000,) + tuple(2 * x - 1 for x in range(1, 65))
    queries = tuple(((23 * i) % 65, i % 2) for i in range(63)) + ((64, h),)
    answers = []
    for x, k in queries:
        end = max(0, x - k)
        answers.append((end, x * x - end * end + 1000000 * max(0, k - x)))
    return "late-long", nxt, cost, queries, tuple(answers)


def cases():
    h = 10**15
    empty = ("empty", (1, 2, 1), (-1, 0, 1), (), ())
    queries = tuple((0, k) for k in (0, 1, h, 0, h - 1, 1, 1, 0))
    debit = ("debit", (0,), (-1000000,), queries,
             tuple((0, -1000000 * k) for _, k in queries))

    # A complete two-step turn costs zero. The output contains many small
    # integers whose values alone would not distinguish bool from int.
    queries = tuple((x, k) for x in (1, 0, 1) for k in (1, 0, h, 1, 2, h - 1, 0))
    binary = ("two-states", (1, 0), (1, -1), queries,
              tuple(((x + k) % 2, (x + k) % 2 - x) for x, k in queries))
    return empty, debit, _short_only(), binary, _merge(h), _tail(h), _islands(h), _late(h)
