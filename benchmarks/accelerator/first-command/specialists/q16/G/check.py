"""Test short walks directly and long ones by independent path discovery."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("trail_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def verify(data, expected):
    answer = solve(*data)
    assert type(answer) is tuple and len(answer) == len(data[2])
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
    assert answer == expected
    return answer


def walk(nxt, cost, start, steps):
    # No assumptions about numbering. Visit each distinct marker once.
    seen = {}
    order = []
    node = start
    while node not in seen and len(order) < steps:
        seen[node] = len(order)
        order.append(node)
        node = nxt[node]
    total = sum(cost[v] for v in order)
    if len(order) == steps:
        return node, total
    loop = order[seen[node]:]
    repeats, extra = divmod(steps - len(order), len(loop))
    total += repeats * sum(cost[v] for v in loop)
    total += sum(cost[v] for v in loop[:extra])
    return loop[extra], total


def check(app):
    # A four-leg circuit costs -17 in either direction. The first forward
    # and backward legs differ, as do the approaches to their valleys.
    nxt = (2, 7, 4, 1, 6, 3, 0, 5, 0, 8, 9, 1)
    cost = (3, 2, 0, -10, -10, -10, -10, 1, 5, -3, -9, 8)
    queries = ((10, 8), (11, 5), (0, 5), (1, 5), (2, 0), (0, 5))
    sample = (nxt, cost, queries)
    hand = ((2, -21), (1, -9), (2, -14), (7, -15), (2, 0), (2, -14))
    assert app.direct(*sample) == hand
    verify(sample, hand)
    for v in range(len(nxt)):
        data = (nxt, cost, ((v, 14), (v, 15)))
        verify(data, app.direct(*data))

    # A deeper approach joins a prefix already discovered by the first
    # request. Subsequent walks end before, at and beyond the junction.
    nxt = tuple(range(1, 24)) + (0, 0, 24, 25, 26, 27, 28, 29, 30)
    cost = (10,) * 12 + (-10,) * 12 + (1, 3, 0, 4, -3, 7, 2, 6)
    joins = ((27, 8), (31, 5), (31, 8), (31, 33), (25, 6))
    data = (nxt, cost, joins)
    verify(data, app.direct(*data))

    cases = 0
    for seed in (-17, 0, 1, 9, 21, 86):
        for n in (1, 2, 7, 11, 12, 13, 19, 36, 73, 180):
            for m, horizon in ((0, 7), (1, 0), (8, 4), (11, 9), (17, 37)):
                data = app.generate(seed, n, m, horizon)
                verify(data, app.direct(*data))
                cases += 1
    assert cases == 300

    # Discover from arbitrary interior markers and from the ends of branches.
    for seed, n in ((1, 12), (15, 47), (3, 145), (81, 299)):
        nxt, cost, _ = app.generate(seed, n, 0, 0)
        queries = tuple((v, t) for v in reversed(range(n)) for t in (6, 2, 5, 17, 31))
        data = (nxt, cost, queries)
        expected = app.direct(*data)
        verify(data, expected)
        verify((nxt, cost, queries[::-1]), expected[::-1])

    for seed, n, m in ((0, 1, 3), (4, 2, 2), (24, 285, 64), (73, 4520, 2)):
        nxt, cost, queries = app.generate(seed, n, m, 10**15)
        expected = tuple(walk(nxt, cost, v, t) for v, t in queries)
        verify((nxt, cost, queries), expected)

        # A split walk must have the same endpoint and additive score.
        first = tuple((v, t // 3) for v, t in queries)
        partial = solve(nxt, cost, first)
        rest = tuple((u, t - t // 3) for (u, _), (_, t) in zip(partial, queries))
        final = solve(nxt, cost, rest)
        assert tuple((v, a + b) for (_, a), (v, b) in zip(partial, final)) == expected


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the application workload.py as the only argument")
    check(load_workload(sys.argv[1]))
