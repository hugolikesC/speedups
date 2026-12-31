"""Small direct comparisons and independent first-repeat checks."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from specialist import solve


def orbit(nxt, cost, state, steps):
    # Discover repeats by identity, without assuming anything about numbering.
    seen, route, sums = {}, [], [0]
    while state not in seen:
        seen[state] = len(route)
        route.append(state)
        sums.append(sums[-1] + cost[state])
        state = nxt[state]
    if steps < len(route):
        return route[steps], sums[steps]
    head = seen[state]
    rounds, rest = divmod(steps - head, len(route) - head)
    return route[head + rest], sums[head + rest] + rounds * (sums[-1] - sums[head])


def compare(nxt, cost, queries, expected):
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for request, pair, target in zip(queries, actual, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
        assert pair == target, (len(nxt), request, pair, target)
    return actual


def long_check(nxt, cost, queries):
    expected = tuple(orbit(nxt, cost, s, t) for s, t in queries)
    actual = compare(nxt, cost, queries, expected)
    # Split each walk and restart at the first answer.
    before = solve(nxt, cost, tuple((s, t//3) for s, t in queries))
    after = solve(nxt, cost, tuple((mid, t-t//3)
                                  for (mid, _), (_, t) in zip(before, queries)))
    assert actual == tuple((end, c1+c2) for (_, c1), (end, c2) in zip(before, after))


def check(workload):
    sizes = (1, 2, 5, 13, 23, 24, 25, 27, 31, 47, 48, 49, 60, 71, 72, 93,
             167, 168, 169, 189, 271, 335, 336, 337, 365, 498, 781)
    trials = 0
    for j, n in enumerate(sizes):
        for i, horizon in enumerate((0, 1, 2, 3, 7, 8, 9, 31, 59)):
            seed = 439*j - 67*i
            args = workload.generate(seed, n, 1+(i+3*j)%18, horizon)
            compare(*args, workload.direct(*args))
            trials += 1
    empty = workload.generate(17, 77, 0, 0)
    compare(*empty, workload.direct(*empty))

    # A four-interval closing hold resumes at the final calendar phase.
    # A second chain rejoins at phase ten. Neither hold is repeated.
    nxt = tuple(range(1, 24)) + (0, 23, 24, 25, 26, 10, 28)
    cost = (-600,)*7 + (300,) + (1200,)*11 + (-600,)*5 + (1200,)*4 + (-600,)*2
    edge = ((27, 4), (27, 5), (29, 1), (29, 2), (27, 0), (27, 4))
    compare(nxt, cost, edge, ((23, 4800), (0, 4200), (28, -600),
                              (10, -1200), (27, 0), (23, 4800)))
    exhaustive = tuple((s, t) for s in range(30) for t in (0, 1, 2, 3, 4, 5, 23, 24, 25, 51))
    compare(nxt, cost, exhaustive, workload.direct(nxt, cost, exhaustive))

    for n, m in ((1, 3), (19, 15), (88, 31), (350, 21), (883, 119),
                 (1300, 1), (2048, 6), (4097, 5)):
        args = workload.generate(1507+n, n, m, 10**15)
        long_check(*args)
        if n == 1:
            assert solve(*args)[0][1] > 2**63 - 1

    # Singletons exercise the small-batch path from several countdowns.
    nxt, cost, _ = workload.generate(187, 1641, 1, 9)
    holds = [s for s, target in enumerate(nxt)
             if s and target == s-1 and nxt[s-1] < s-1]
    assert holds
    for state in holds[:12]:
        queries = ((state, 3), (state, 0), (state, 1), (state, 3))
        compare(nxt, cost, queries, workload.direct(nxt, cost, queries))
        long_check(nxt, cost, ((state, 10**15),))
    print(trials, "generated direct comparisons passed with countdown and long-walk checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py file as the only argument")
    spec = importlib.util.spec_from_file_location("assigned", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
