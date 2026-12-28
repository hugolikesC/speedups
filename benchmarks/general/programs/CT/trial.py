"""Exact batch quotes for a common surcharge per selected unit."""

from bisect import bisect_left, bisect_right
from random import Random


def label():
    return (
        "Route cost and leg count under changing per-leg fees",
        "Minimum tree inspection cover under changing site fees",
        "Best nonoverlapping bookings under changing reservation fees",
        "Independent bookings with a different optimum at every fee",
    )


def cases(seed):
    draw = Random(seed).random

    def price_list():
        return tuple(20 + int(381 * draw()) for _ in range(144))

    # Incoming edges in topological order, including a local connection.
    rows = tuple(
        tuple((i - d, 40 * d + 9 * d * d + int(120 * draw()))
              for d in range(1, min(i, 5) + 1))
        for i in range(1, 27)
    )
    route = ("route", rows, price_list())

    # Branch junctions have higher installation costs than individual sites.
    parents, costs = [], [100 + int(150 * draw())]
    for _ in range(12):
        junction = len(costs)
        parents.append(0)
        costs.append(400 + int(400 * draw()))
        for _ in range(2 + int(2 * draw())):
            parents.append(junction)
            costs.append(100 + int(160 * draw()))
    cover = ("cover", (tuple(parents), tuple(costs)), price_list())

    jobs = tuple((i - int(12 * draw()), i + 1, 100 + int(600 * draw()))
                 for i in range(88))
    bookings = ("book", jobs, price_list())

    # Two independent jobs become uneconomic in each successive price band.
    step = 10 + int(draw() * 20)
    grid = tuple(i * step for i in range(49))
    disjoint = tuple((i, i + 1, (i // 2) * step + 1 + int((step - 1) * draw()))
                     for i in range(96))
    order = tuple(x for _, x in sorted((draw(), x) for x in grid))
    return {"first": route, "second": cover, "third": bookings,
            "adverse": ("book", disjoint, order)}


def _route(rows):
    def solve(fee):
        dp = [(0, 0)]
        for edges in rows:
            best = None
            for prev, cost in edges:
                value, legs = dp[prev]
                value += cost
                if best is None or value < best or (value == best and legs < count):
                    best, count = value, legs
            dp.append((best + fee, count + 1))
        return dp[-1]
    return solve


def _cover(tree):
    parents, costs = tree

    def solve(fee):
        take = [(c + fee, 1) for c in costs]
        skip = [(0, 0)] * len(costs)
        for i in range(len(parents), 0, -1):
            parent = parents[i - 1]
            # Skipping the parent requires taking this child.
            a, b = skip[parent]
            u, v = take[i]
            skip[parent] = a + u, b + v
            a, b = take[parent]
            u, v = min(take[i], skip[i])
            take[parent] = a + u, b + v
        return min(take[0], skip[0])
    return solve


def _book(jobs):
    ends = [end for _, end, _ in jobs]
    links = [(bisect_right(ends, start), reward) for start, _, reward in jobs]

    def solve(fee):
        dp = [(0, 0)]
        for prev, reward in links:
            value, count = dp[prev]
            dp.append(min(dp[-1], (value + fee - reward, count + 1)))
        return dp[-1]
    return solve


def _solver(kind, data):
    if kind == "route":
        return _route(data)
    if kind == "cover":
        return _cover(data)
    if kind == "book":
        return _book(data)
    raise ValueError("unknown application")


def direct(payload):
    kind, data, fees = payload
    solve = _solver(kind, data)
    return tuple(map(solve, fees))


def _batch(solve, fees, crossing):
    """Discover optimal affine cost functions at the requested integer fees."""
    xs = sorted(set(fees))
    n = len(xs)
    if n < 2:
        return (solve(xs[0]),) * len(fees) if n else ()

    def line(i):
        x = xs[i]
        cost, units = solve(x)
        return cost - units * x, units

    winner = [None] * n
    winner[0], winner[-1] = line(0), line(n - 1)
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        left, right = winner[i], winner[j]
        a, b = left
        c, d = right
        if b == d:
            winner[i + 1:j] = [left] * (j - i - 1)
        elif not crossing:
            mid = (i + j) // 2
            winner[mid] = line(mid)
            stack.append((i, mid))
            stack.append((mid, j))
        else:
            # The right line wins ties. Split at ceil((c-a)/(b-d)).
            gap = b - d
            k = bisect_left(xs, (c - a + gap - 1) // gap, i + 1, j + 1)
            if gap == 1:
                # There is no intermediate integral slope.
                winner[i + 1:k] = [left] * (k - i - 1)
                winner[k:j] = [right] * (j - k)
            else:
                if k - 1 > i:
                    winner[k - 1] = line(k - 1)
                    stack.append((i, k - 1))
                if k < j:
                    winner[k] = line(k)
                    stack.append((k, j))

    table = {x: (a + b * x, b) for x, (a, b) in zip(xs, winner)}
    return tuple(map(table.__getitem__, fees))


def strong(payload):
    kind, data, fees = payload
    return _batch(_solver(kind, data), fees, False)


def optimized(payload):
    kind, data, fees = payload
    return _batch(_solver(kind, data), fees, True)
