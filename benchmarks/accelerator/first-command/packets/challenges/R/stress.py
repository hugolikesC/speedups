"""Mixed command batches with empty joins and nearby positive match counts."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _pack(jobs, separator=b"\n", final=True):
    return separator.join(_line(job) for job in jobs) + (separator if final else b"")


def _valid(label, pairs, separator=b"\n", final=True):
    jobs, results = zip(*pairs)
    return label, _pack(jobs, separator, final), _pack(results)


def _split(shared):
    # Each child can match one parent, but the two sets of parents are disjoint.
    orders = [(1, 20, 0, 9), (2, 10, 0, 11), (1, 20, 0, 9)]
    if shared:
        orders.append((1, 10, 0, 9))
    return (
        "sum",
        "sum((a[3] - b[3]) * c[3] for a in orders for b in bins if b[0] == a[0] "
        "for c in zones if c[1] == a[1])",
        {"orders": orders, "bins": [(1, 9, 3, 2), (1, -7, 4, -3)],
         "zones": [(-1, 10, 2, -4), (3, 10, 2, -4)]},
    )


def _triangle(n):
    return "ranges", "sum((i + 1) * (j + 1) for i in range(n) for j in range(i))", {"n": n}


def _ties(inclusive):
    strict = "sum(a[0] * b[0] for a in leftrows for b in rightrows if b[0] < a[0])"
    closed = "sum(a[0] * b[0] for a in leftrows for b in rightrows if b[0] <= a[0])"
    row = (1000000, -1000000, 0, 1)
    return "sum", closed if inclusive else strict, {"leftrows": [row] * 2, "rightrows": [row] * 3}


def _chain(limit):
    return (
        "sum",
        "sum(a[2] * b[3] + c[2] - d[1] for a in red for b in blue if b[0] == a[0] "
        "for c in green if c[1] >= b[1] for d in gold if d[2] > c[0])",
        {"red": [(1, 0, -8, 0)], "blue": [(1, 6, 0, 3), (2, 2, 0, 4)],
         "green": [(5, 6, 7, 0), (4, 2, -3, 0)], "gold": [(0, -2, limit, 0)]},
    )


def _constant(i):
    key = i - 64
    rows = [(0, 0, key + (1 if j < i % 4 else 0), 0) for j in range(3)]
    return (
        "sum", "sum(7 for x in lots for y in cuts if y[2] != x[1])",
        {"lots": [(0, key, 0, 0)] * 2, "cuts": rows},
    )


def cases():
    ticks = 10**15
    swap = ((0, 1, 3), (1, 0, -3))
    cycle = (1, 0)
    cost = (-1000000, 400000)
    empty = ("walk", "", (cycle, cost, ()))
    odd = ("step", "", ((9, -4), (swap,), ticks - 1))
    even = ("step", "", ((9, -4), (swap,), ticks))
    # The added parent gives two copies of each of -28 and -48.
    split = _valid("split", (
        (_split(False), 0), (_triangle(1), 0), (empty, ()), (odd, (-1, 6)),
        (_split(True), -152), (_triangle(4), 35), (even, (9, -4)), (_split(False), 0),
    ), final=False)

    # Every pair of departures costs -600000. The odd walk omits the last debit.
    queries = ((1, ticks - 1), (0, ticks), (1, 0), (1, ticks - 1))
    route = ("walk", "", (cycle, cost, queries))
    total = -600000 * (ticks // 2)
    visits = ((0, total + 1000000), (0, total), (1, 0), (0, total + 1000000))
    alternating = (((1, 1000000),), ((1, -1),))
    edges = _valid("edges", (
        (_ties(False), 0), (route, visits), (_triangle(0), 0),
        (("step", "", ((0,), alternating, ticks)), (999999 * (ticks // 2),)),
        (_ties(True), 6 * 10**12), (empty, ()), (_ties(False), 0),
    ), separator=b"\r\n")

    # Two copies on the left contribute fourteen per differing right row.
    full = _valid("full", tuple((_constant(i), 14 * (i % 4)) for i in range(128)))
    chain = _valid("chain", (
        (_chain(5), 0), (_chain(6), -15), (_chain(4), 0),
    ), separator=b"\r\n", final=False)

    malformed = _split(False)
    malformed[2]["zones"][1] = (3, 10, 2)
    ragged = _pack((_split(True), odd, _triangle(4), malformed))
    outside = ("walk", "", (cycle, cost, ((0, 4), (2, 0))))
    badstart = _pack((route, _ties(False), empty, outside), b"\r\n", False)
    negative = _pack((("step", "", ((9, -4), (swap,), -1)), _chain(5)))
    trailing = _line(_ties(False)) + b" null\n"
    return (
        split, edges, full, chain,
        ("ragged", ragged, None), ("badstart", badstart, None),
        ("negative", negative, None), ("trailing", trailing, None),
    )
