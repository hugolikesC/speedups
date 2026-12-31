"""Signed costs and boundary queries on prime-length rotations."""


HUGE = 10**15
UNIT = 1000000


def _probes(p):
    multiple = ((HUGE - 1) // p) * p
    return (
        (p - 1, 0), (p - 1, 1), (0, p - 1), (0, p), (0, p + 1),
        (p // 2, HUGE), (1, 2 * p - 1), (1, 2 * p), (p - 1, 2),
        (0, multiple - 1), (0, multiple), (0, multiple + 1), (p - 1, HUGE),
        (p // 2, HUGE), (0, 1), (p - 2, 2), (1, HUGE - 1),
    )


def _last_charge():
    p = 5987
    nxt = tuple(range(1, p)) + (0,)
    cost = (-2,) * (p - 1) + (UNIT,)
    queries = _probes(p)
    # Every wrap replaces one ordinary debit with the final credit.
    expected = tuple(
        ((x + k) % p, (UNIT + 2) * ((x + k) // p) - 2 * k)
        for x, k in queries
    )
    return "last charge", nxt, cost, queries, expected


def _reverse():
    p = 5003
    nxt = (p - 1,) + tuple(range(p - 1))
    cost = (-990000,) + tuple(-990000 + 2 * x - p for x in range(1, p))
    queries = _probes(p) + ((0, HUGE), (1, 1), (0, 2))
    # The variable part is the change in x*(p-1-x), even at the wrap.
    expected = []
    for x, k in queries:
        y = (x - k) % p
        expected.append((y, -990000 * k + y * (p - 1 - y) - x * (p - 1 - x)))
    return "reverse debits", nxt, cost, queries, tuple(expected)


def _aisles():
    p = 4093
    # Visit the even labels, then the odd ones. Costs depend on the rank.
    order = tuple(range(0, p, 2)) + tuple(range(1, p, 2))
    nxt, cost = [0] * p, [0] * p
    for i, x in enumerate(order):
        nxt[x] = order[(i + 1) % p]
        cost[x] = 2 * i + 1 - p
    queries, expected = [], []
    for i, k in _probes(p) + ((p // 2, 1), (p // 2 + 1, 1)):
        j = (i + k) % p
        queries.append((order[i], k))
        # Sum the odd numbers and subtract p per step. A full turn costs zero.
        expected.append((order[j], j * (j - p) - i * (i - p)))
    return "even then odd aisles", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _two_rounds():
    p, q = 2999, 2971
    a, b = (p + 1) // 2, (q - 1) // 2
    nxt = tuple(range(1, p)) + (0,) + tuple(range(p + 1, p + q)) + (p,)
    cost = (UNIT,) * a + (-UNIT,) * (p - a) + (UNIT,) * b + (-UNIT,) * (q - b)
    lengths = (0, 1, q - 1, q, q + 1, p - 1, p, p + 1, p * q, HUGE, HUGE - 1)
    queries = tuple((x, k) for k in lengths for x in (0, p, a - 1, p + b))
    expected = []
    for x, k in queries:
        base, period, width = (0, p, a) if x < p else (p, q, b)
        start = x - base
        turns, end = divmod(start + k, period)
        # Count positive slots before each endpoint in the infinite schedule.
        positive = turns * width + min(end, width) - min(start, width)
        expected.append((base + end, UNIT * (2 * positive - k)))
    return "opposite round totals", nxt, cost, queries, tuple(expected)


def _gate():
    p = 2039
    t = 6000 - p
    nxt = tuple(range(1, t + p)) + (t,)
    cost = tuple(-2 * i - 1 for i in range(t)) + (UNIT,) + (0,) * (p - 2) + (-UNIT,)
    queries = tuple((0, k) for k in (
        0, 1, t - 1, t, t + 1, t + p - 1, t + p, t + p + 1, HUGE,
    )) + ((t - 1, 1), (t - 1, 2), (t, 0), (t, p), (t + p - 1, 1),
          (1, HUGE), (t, HUGE), (t + 1, HUGE), (0, t))

    def balance(k):
        # Reaching the gate pays only for the tail. The first cycle step
        # adds a deposit and the last returns it.
        if k <= t:
            return -(k * k)
        return -(t * t) + (UNIT if (k - t) % p else 0)

    expected = []
    for start, k in queries:
        end = start + k
        target = end if end < t else t + (end - t) % p
        expected.append((target, balance(end) - balance(start)))
    return "gate deposit", nxt, cost, queries, tuple(expected)


def _entrances():
    p = 3919
    nxt = tuple(range(1, p)) + (0,)
    queries = [(0, 0), (p - 1, HUGE)]
    targets = [0, (p - 1 + HUGE) % p]
    for length, anchor in ((733, p - 1), (1049, p // 3)):
        base = len(nxt)
        nxt += tuple(range(base + 1, base + length)) + (anchor,)
        for skip in (0, 13, length - 1):
            distance = length - skip
            for k in (distance - 1, distance, distance + 1, distance + p, HUGE):
                x = base + skip
                y = x + k if k < distance else (anchor + k - distance) % p
                queries.append((x, k))
                targets.append(y)
    # The location corrections telescope across both entry edges.
    cost = tuple(900000 + 7 * (y - x) for x, y in enumerate(nxt))
    replies = tuple((y, 900000 * k + 7 * (y - x))
                    for (x, k), y in zip(queries, targets))
    return "two entry phases", nxt, cost, tuple(queries), replies


def _short():
    p = 5479
    nxt = tuple((x + 37) % p for x in range(p))
    cost = tuple(4 * x - 11000 for x in range(p))
    queries = ((p - 1, 1), (0, 0), (p - 2, 2), (47, 7), (0, 3), (p - 1, 1), (p - 37, 3))
    expected = tuple(
        ((x + 37 * k) % p, sum(4 * ((x + 37 * i) % p) - 11000 for i in range(k)))
        for x, k in queries
    )
    return "short transfers", nxt, cost, queries, expected


def _one_unit():
    p = 4001
    nxt = tuple(range(1, p)) + (0,)
    cost = (UNIT, -UNIT) * (p // 2) + (1,)
    lengths = (0, p - 1, p, p + 1, 2 * p, HUGE, HUGE - 1, HUGE // p * p)
    queries = tuple((x, k) for k in lengths for x in (0, 1, p - 1, 6, p - 2, 1, 313, 904))
    expected = []
    for x, k in queries:
        turns, y = divmod(x + k, p)
        # One extra unit per lap. The partial prefix is UNIT exactly at odd ranks.
        expected.append((y, turns + UNIT * ((y % 2) - (x % 2))))
    return "one unit per round", nxt, cost, queries, tuple(expected)


def cases():
    return (
        _last_charge(), _reverse(), _aisles(), _two_rounds(),
        _gate(), _entrances(), _short(), _one_unit(),
    )
