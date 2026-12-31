"""Check literal dispatches and independent cycle lengths at large horizons."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("spooler", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cycle_answer(nxt, cost, start, count):
    # Find a meeting point without using ticket order or tray boundaries.
    slow, fast = nxt[start], nxt[nxt[start]]
    while slow != fast:
        slow = nxt[slow]
        fast = nxt[nxt[fast]]
    # Advance the start and meeting point together until the first cycle
    # vertex, charging any approach exactly once.
    vertex = start
    total = 0
    while vertex != slow:
        if count == 0:
            return vertex, total
        total += cost[vertex]
        count -= 1
        vertex = nxt[vertex]
        slow = nxt[slow]

    period = 1
    net = cost[vertex]
    cursor = nxt[vertex]
    while cursor != vertex:
        net += cost[cursor]
        period += 1
        cursor = nxt[cursor]
    cycles, remainder = divmod(count, period)
    total += cycles * net
    for _ in range(remainder):
        total += cost[vertex]
        vertex = nxt[vertex]
    return vertex, total


def check(case, expected):
    nxt, cost, queries = case
    received = solve(nxt, cost, queries)
    assert type(received) is tuple and len(received) == len(queries)
    for query, answer, want in zip(queries, received, expected, strict=True):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is type(answer[1]) is int
        assert answer == want, (len(nxt), query, answer, want)


def tiny(app, case):
    assert all(k <= 120 for _, k in case[2])
    check(case, app.direct(*case))


def huge(case):
    nxt, cost, queries = case
    assert queries[0][1] == 10**15
    expected = tuple(cycle_answer(nxt, cost, s, k) for s, k in queries)
    check(case, expected)


def main():
    app = load_workload(sys.argv[1])
    rng = Random(273913)
    for i in range(264):
        seed = rng.randrange(10**8)
        n = (1, 2, 3, 7, 13, 39, 84, 167, 315, 671, 1133)[i % 11]
        m = (0, 1, 2, 23, 61)[i % 5]
        horizon = (0, 1, 4, 9, 24, 61, 117)[i % 7]
        tiny(app, app.generate(seed, n, m, horizon))

    # Start from each end of a release so some lookups meet a previously
    # indexed suffix. Include dispatch counts just inside and past its end.
    for seed in (4, 13, 97):
        nxt, cost, _ = app.generate(seed, 145, 0, 0)
        for order in (range(145), reversed(range(145))):
            queries = tuple((s, k) for s in order
                            for k in (0, 5, 6, 8, 15, 17, 23, 24, 25, 95, 6))
            tiny(app, (nxt, cost, queries))
    tiny(app, app.generate(11, 4097, 3, 117))

    for seed, n, m in ((2, 1, 9), (13, 2, 11), (920, 31, 57),
                       (4, 145, 109), (23, 1937, 129), (941, 4097, 3)):
        huge(app.generate(seed, n, m, 10**15))
    print("Verified 264 generated small batches, seven extra literal checks and six huge batches")


if __name__ == "__main__":
    main()
