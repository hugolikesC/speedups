"""Differential checks of complete quote streams and scalar discovery counts."""

import importlib.util
from random import Random
import sys

import improved as new


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def enumerate_plans(payload):
    kind, data, fees = payload
    if kind == "route":
        paths = [[(0, 0)]]
        for row in data:
            paths.append([(a + price, b + 1) for u, price in row for a, b in paths[u]])
        plans = paths[-1]
    else:
        plans = []
        size = len(data[1]) if kind == "cover" else len(data)
        for mask in range(1 << size):
            chosen = [i for i in range(size) if mask >> i & 1]
            if kind == "cover":
                parents, costs = data
                if any(i not in chosen and p not in chosen for i, p in enumerate(parents, 1)):
                    continue
                base = sum(costs[i] for i in chosen)
            else:
                if any(data[i][1] > data[j][0] for i, j in zip(chosen, chosen[1:])):
                    continue
                base = -sum(data[i][2] for i in chosen)
            plans.append((base, len(chosen)))
    return tuple(min((a + b * x, b) for a, b in plans) for x in fees)


def exact(value, want):
    return (type(value) is tuple and value == want and
            all(type(pair) is tuple and len(pair) == 2 and
                all(type(part) is int for part in pair) for pair in value))


def verify(payload, tiny=False):
    want = trial.direct(payload)
    assert len(want) == len(payload[2]) and exact(want, want)
    if tiny:
        assert exact(want, enumerate_plans(payload)), payload
    for method in (trial.strong, trial.optimized, rival.competitor, new.improved):
        got = method(payload)
        if not exact(got, want):
            raise AssertionError((method.__name__, payload, want, got))
    return want


class Meter:
    def __init__(self, solve):
        self.solve = solve
        self.count = 0

    def __call__(self, *args):
        self.count += 1
        return self.solve(*args)


def report(label, payload):
    want = verify(payload)
    kind, data, fees = payload
    counts = [len(fees)]
    for crossing in (False, True):
        meter = Meter(trial._solver(kind, data))
        assert exact(trial._batch(meter, fees, crossing), want)
        counts.append(meter.count)

    low, high = min(fees), max(fees)
    n = len(data[1]) if kind == "cover" else len(data)
    scale = n * n + 1
    old_form = new_form = None
    if kind == "route":
        old_solve = rival._routes(data)
        solve = new._route(data, scale)
        before = after = sum(map(len, data))
    elif kind == "cover":
        old_form = rival._shallow(*data, fees)
        new_form = new._branches(*data, fees, low, high)
        old_solve = rival._tree(*data)
        kernel = new._compress(*data, scale, low, high)
        solve = new._tree(*kernel)
        before, after = n, len(kernel[2])
        if new_form is None and not after:
            new_form = tuple((kernel[0] // scale + kernel[1] * x, kernel[1]) for x in fees)
    else:
        if all(a[1] <= b[0] for a, b in zip(data, data[1:])):
            old_form = rival._disjoint(data, fees)
        new_form = new._independent(data, fees)
        links = new._links(data, scale, low)
        old_solve = rival._bookings(data)
        solve = new._schedule(links)
        before, after = n, len(links)

    old = Meter(old_solve)
    cur = Meter(solve)
    if old_form is None:
        old_form = rival._support(old, n, fees)
    if new_form is None:
        new_form = new._support(cur, scale, fees, low, high)
    assert exact(old_form, want) and exact(new_form, want)
    counts += [old.count, cur.count]
    print(label, "solves", *counts, "rival/new DP visits", before * old.count, after * cur.count)


def edges():
    big = 10**50
    fees = (7, 1, 2, 0, 7, 5, 3, 4, 6, 8, 9, 11)
    sparse = (big, 0, 1, big - 1, big + 1, 0)
    yield "route", (), ()
    yield "route", (), (0, 0)
    yield "route", (((0, -big), (0, -big)), ((0, 1), (1, 5))), sparse
    yield "route", (((0, 1),), ((0, 7), (1, 1))), fees
    yield "route", (((0, 0),), ((1, 0),), ((2, 0), (0, 5))), fees
    yield stages((3, 7), (0, 3, 7, 1000, 3, 7))
    yield "cover", ((), (0,)), (0,)
    yield "cover", ((), (-big,)), sparse
    yield "cover", ((0, 1, 0, 1, 0, 1, 0), (4, 29, 0, 3, 0, 2, 2, 0)), fees
    yield "cover", ((0, 1, 1, 1, 1, 0, 0), (10, 14, 0, 0, 0, 0, 0, 0)), (0, 2, 9, 10, big)
    yield "cover", ((0, 1, 1, 3, 4, 5), (0, -12, 8, 9, 30, -5, 0)), fees
    yield "cover", ((0, 0, 1, 2), (-1, 0, 3, -2, 4)), (2, 3, 4, big)
    yield "book", (), fees
    yield "book", ((0, 1, 4),), ()
    yield "book", ((-3, 0, -1), (0, 4, 0), (4, 5, big)), sparse
    yield "book", ((0, 2, 5), (2, 3, 7), (1, 4, 14), (1, 4, 18)), fees
    yield "book", ((0, 4, 11), (2, 5, 13), (4, 6, 5), (3, 7, 4)), fees
    yield "book", ((0, 4, 10), (0, 4, 15), (4, 6, 3), (5, 7, 9)), fees


def tiny_cases(seed):
    rng = Random(seed)
    for turn in range(48):
        n = rng.randrange(1, 8)
        fees = tuple(rng.randrange(0, 20) for _ in range(12))
        if turn % 2:
            fees += (10**32,)
        rows = tuple(tuple((rng.randrange(i), rng.randrange(-30, 51))
                           for _ in range(rng.randrange(1, 4))) for i in range(1, n + 1))
        yield "route", rows, fees
        parents = tuple(rng.randrange(i) for i in range(1, n))
        costs = tuple(rng.randrange(-12 if turn % 3 else 0, 30) for _ in range(n))
        yield "cover", (parents, costs), fees
        ends = sorted(rng.randrange(-4, 11) for _ in range(n))
        jobs = tuple((end - rng.randrange(1, 7), end, rng.randrange(-8, 32)) for end in ends)
        yield "book", jobs, fees


def stages(thresholds, fees):
    # Each stage chooses a direct leg or an extra leg to save a fixed amount.
    rows = []
    for cost in thresholds:
        i = len(rows)
        rows.extend((((i, 0),), ((i, cost), (i + 1, 0))))
    return "route", tuple(rows), fees


def extra():
    fees = tuple(range(15, -1, -1)) + tuple(range(100000, 100016))
    yield "unrequested crossings", stages(range(10000, 10016), fees)
    yield "dense switches", stages([i for i in range(1, 17) for _ in range(2)], tuple(range(17)))
    yield "repeated endpoints", stages(range(1, 25), (0, 25) * 16)
    rows = (((0, 0),), ((1, 0),), ((2, 0),), ((3, 0), (0, 5)))
    yield "one fractional switch", ("route", rows, (0, 1, 2, 3))
    groups = tuple((10*i + j, 10*i + 5 + j, i*4 + j)
                   for i in range(12) for j in range(3))
    yield "competing groups", ("book", groups, tuple(range(50)))
    deep = (tuple(range(31)), tuple((i * 19) % 37 - 9 for i in range(32)))
    yield "mixed chain", ("cover", deep, (3, 5, 4, 11, 7, 20, 5, 0, 1, 10**20))
    # A spine with many fixed leaf terms and changing internal gains.
    parents = tuple(range(7)) + tuple(i for i in range(8) for _ in range(8))
    sites = tuple(70 * i + 10 for i in range(8)) + (1,) * 64
    yield "leaf reduction", ("cover", (parents, sites), tuple(range(80)))


def check_support(seed):
    rng = Random(seed)
    for i in range(100):
        n = rng.randrange(2, 16)
        scale = n * n + 1
        origin = 10**30 if i % 3 == 0 else 0
        plans = [(rng.randrange(-50, 51) - origin * b, b) for b in range(n + 1)]
        prices = tuple(origin + rng.randrange(32) for _ in range(12))
        if i % 2:
            prices += (origin + 10**10,)

        def solve(h):
            return min(scale * a + h * b for a, b in plans)

        expected = tuple(min((a + b * x, b) for a, b in plans) for x in prices)
        result = new._support(solve, scale, prices, min(prices), max(prices))
        assert exact(result, expected), (plans, prices)


if __name__ == "__main__":
    _, first, second = sys.argv
    trial = load("trial", first)
    rival = load("rival", second)
    print("Solve order is direct, strong, optimized, competitor, improved.")
    for seed in (1, 2):
        check_support(seed)
        for name, payload in trial.cases(seed).items():
            report(f"{seed} {name}", payload)
    for label, payload in extra():
        report(label, payload)
    total = 0
    for stream in (edges(), tiny_cases(1), tiny_cases(2)):
        for payload in stream:
            verify(payload, tiny=True)
            total += 1
    print("PASS with", total, "additional fully enumerated cases and 200 line families")
