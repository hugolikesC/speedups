"""Check cart forecasts against direct steps and independent lap arithmetic."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def verify(nxt, cost, queries, expected):
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries) == len(expected)
    for query, pair, want in zip(queries, result, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == want, (query, pair, want)


def forecast(app, nxt, cost, start, steps):
    # Floyd's meeting point lies on the circuit. Measure one lap from
    # there without using the specialist's bounds or phase convention.
    slow = fast = start
    for elapsed in range(1, len(nxt) + 1):
        slow = nxt[slow]
        fast = nxt[nxt[fast]]
        if slow == fast:
            break
    assert slow == fast and steps >= elapsed
    length = 1
    point = nxt[slow]
    while point != slow:
        point = nxt[point]
        length += 1
    laps, remainder = divmod(steps - elapsed, length)
    before, after, last = app.direct(
        nxt, cost, ((start, elapsed), (start, elapsed + length),
                    (start, elapsed + remainder))
    )
    assert before[0] == after[0] == slow
    return last[0], last[1] + laps * (after[1] - before[1])


def check(app):
    horizons = (0, 1, 2, 8, 14, 15, 16, 19, 32, 65, 100, 180)
    sizes = (1, 2, 3, 4, 5, 7, 13, 31, 47, 48, 63, 96, 143, 158, 220)
    for seed in range(16):
        for i, n in enumerate(sizes):
            horizon = horizons[(seed + i) % len(horizons)]
            args = app.generate(seed, n, (7 * seed + i) % 24, horizon)
            verify(*args, app.direct(*args))

    nxt, cost, _ = app.generate(17, 1471, 0, 0)
    queries = tuple((s, k) for s in range(len(nxt)) for k in (14, 15, 16))
    verify(nxt, cost, queries, app.direct(nxt, cost, queries))

    limit = 10**15
    for n, m in ((1, 4), (2, 7), (1471, 1), (1471, 5), (1471, 173)):
        nxt, cost, queries = app.generate(61, n, m, limit)
        queries += ((queries[0][0], 0), queries[-1], queries[0])
        expected = tuple(forecast(app, nxt, cost, s, k) if k else (s, 0)
                         for s, k in queries)
        verify(nxt, cost, queries, expected)

    # Seven spur legs, eight aisle legs and a nine-leg circuit with
    # zero net drift. Prefix drift still matters after any number of laps.
    nxt = tuple(range(1, 24)) + (15,)
    cost = (11,) + (-7,) * 6 + (-2,) * 8 + (24,) + (-3,) * 8
    queries = tuple((s, k) for s in (0, 3, 14, 23) for k in range(30))
    verify(nxt, cost, queries, app.direct(nxt, cost, queries))
    queries = tuple((s, limit - i) for s in (0, 3, 14, 23) for i in range(9))
    expected = tuple(forecast(app, nxt, cost, *q) for q in queries)
    verify(nxt, cost, queries, expected)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("cart_workload", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    check(app)
    print("Passed 240 small trials, cutoff checks and long forecasts")
