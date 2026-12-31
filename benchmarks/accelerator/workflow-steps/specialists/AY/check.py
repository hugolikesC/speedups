"""Cross-check the bus specialist with literal trips and independent orbits."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("bus_application", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def orbit(nxt, start):
    # State identity alone determines the first repetition.
    seen = {}
    path = []
    x = start
    while x not in seen:
        seen[x] = len(path)
        path.append(x)
        x = nxt[x]
    entry = seen[x]
    return path[:entry], path[entry:]


def whole_turns(nxt, cost, start, steps):
    tail, cycle = orbit(nxt, start)
    if steps < len(tail):
        return tail[steps], sum(cost[x] for x in tail[:steps])
    turns, remaining = divmod(steps - len(tail), len(cycle))
    total = sum(cost[x] for x in tail)
    total += turns * sum(cost[x] for x in cycle)
    total += sum(cost[x] for x in cycle[:remaining])
    return cycle[remaining], total


def compare(nxt, cost, queries, expected):
    answers = solve(nxt, cost, queries)
    assert type(answers) is tuple and len(answers) == len(queries) == len(expected)
    for request, actual, want in zip(queries, answers, expected):
        assert type(actual) is tuple and len(actual) == 2
        assert all(type(value) is int for value in actual)
        assert actual == want, (request, actual, want)


def boundaries(application):
    # Exercise both sides of entry and wrap for every possible block,
    # including starts in the middle of the common approach.
    for seed, n in ((11, 5), (37, 84), (-5, 173)):
        nxt, cost, _ = application.generate(seed, n, 0, 0)
        requests = [(0, 80)]
        for start in range(n):
            tail, cycle = orbit(nxt, start)
            a, b = len(tail), len(tail) + len(cycle)
            assert a <= 9 and 1 <= len(cycle) <= 70
            for k in (0, 1, max(0, a - 1), a, a + 1, 8, 9, b - 1, b, b + 1):
                requests.append((start, k))
        queries = tuple(requests + requests[::11])
        compare(nxt, cost, queries, application.direct(nxt, cost, queries))
        # Short first request, then unrelated lengths and duplicates.
        mixed = ((0, 0),) + queries
        compare(nxt, cost, mixed, application.direct(nxt, cost, mixed))


def longest_runs(application):
    # Find the two geometric limits in generated inputs, independently
    # of their state numbers. Exercise both implementations at each cut.
    wanted = {"approach", "rotation"}
    for seed in range(12):
        nxt, cost, _ = application.generate(seed, 1151, 0, 0)
        for x in range(len(nxt)):
            tail, cycle = orbit(nxt, x)
            if "approach" in wanted and len(tail) == 9:
                wanted.remove("approach")
            elif "rotation" in wanted and len(cycle) == 70:
                wanted.remove("rotation")
            else:
                continue
            entry = len(tail)
            wrap = entry + len(cycle)
            cuts = (wrap + 1, max(0, entry - 1), entry, entry + 1, wrap - 1, wrap)
            queries = tuple((x, k) for k in cuts)
            expected = application.direct(nxt, cost, queries)
            compare(nxt, cost, queries, expected)
            compare(nxt, cost, queries * 8, expected * 8)
            long = tuple((x, 10**15 - k) for k in cuts)
            exact = tuple(whole_turns(nxt, cost, x, k) for x, k in long)
            compare(nxt, cost, long, exact)
            compare(nxt, cost, long * 8, exact * 8)
            if not wanted:
                return
    assert not wanted


def check(application):
    for seed in (-13, 0, 1, 2, 9, 18, 523, 8003):
        for n in (1, 2, 3, 5, 7, 12, 23, 41, 71, 126, 257):
            for m, horizon in ((0, 13), (7, 0), (4, 1), (9, 8),
                               (5, 9), (13, 26), (1, 83), (20, 125)):
                data = application.generate(seed, n, m, horizon)
                compare(*data, application.direct(*data))
    boundaries(application)
    longest_runs(application)

    # Large horizons use no literal iteration. The long examples include
    # both one-off requests and whole batches on the same route network.
    for seed, n in ((63, 1), (14, 9), (5, 1301), (133, 2147)):
        for m in (1, 137):
            nxt, cost, queries = application.generate(seed, n, m, 10**15)
            expected = tuple(whole_turns(nxt, cost, x, k) for x, k in queries)
            compare(nxt, cost, queries, expected)
            if m == 1:
                compare(nxt, cost, queries * 3, expected * 3)


if __name__ == "__main__":
    check(load_application(sys.argv[1]))
