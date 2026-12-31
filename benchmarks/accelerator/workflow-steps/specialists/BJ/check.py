"""Check each shipping result against a literal run or an independent orbit."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("library_application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def verify(nxt, cost, queries, expected):
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries)
    for query, result, want in zip(queries, got, expected):
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is int and type(result[1]) is int
        assert result == want, (query, result, want)
    assert got == expected


def route(nxt, start):
    path = []
    visited = {}
    node = start
    while node not in visited:
        visited[node] = len(path)
        path.append(node)
        node = nxt[node]
    cut = visited[node]
    return path[:cut], path[cut:]


def orbit_answer(nxt, cost, query):
    # Detect the actual first repeated state independently for each request.
    start, legs = query
    approach, lap = route(nxt, start)
    assert len(approach) <= 7 and 1 <= len(lap) <= 65
    if legs < len(approach):
        return approach[legs], sum(cost[x] for x in approach[:legs])
    turns, extra = divmod(legs - len(approach), len(lap))
    total = sum(cost[x] for x in approach)
    total += turns * sum(cost[x] for x in lap)
    total += sum(cost[x] for x in lap[:extra])
    return lap[extra], total


def check_small(app):
    trials = 0
    for n in (1, 2, 3, 7, 12, 23, 39, 81, 132, 299):
        for seed, m in ((-9, 0), (0, 1), (11, 4), (117, 23), (74, 51)):
            for horizon in (0, 1, 7, 8, 15, 72, 73, 163):
                data = app.generate(seed, n, m, horizon)
                verify(*data, app.direct(*data))
                trials += 1
    return trials


def check_boundaries(app):
    # Visit every stop from generated districts. Include the exact transfer,
    # the neighbors of the seven-leg cutoff and the first complete lap.
    nxt, cost, _ = app.generate(502, 193, 0, 0)
    queries = []
    lengths = set()
    for start in range(len(nxt)):
        approach, lap = route(nxt, start)
        k = len(approach)
        lengths.add(k)
        for legs in (0, 6, 7, 8, k, k + 1, k + len(lap), k + len(lap) + 1, 8):
            queries.append((start, legs))
    assert 0 in lengths and 7 in lengths
    queries = tuple(queries)
    expected = app.direct(nxt, cost, queries)
    verify(nxt, cost, queries, expected)
    verify(nxt, cost, queries[::-1], expected[::-1])


def check_long(app):
    for seed, n, m, horizon in (
        (-2, 1, 7, 10**15),
        (7, 3, 19, 10**15 - 1),
        (13, 37, 49, 10**12 + 5),
        (31, 1213, 93, 10**15),
        (56, 4097, 9, 10**15),
    ):
        nxt, cost, queries = app.generate(seed, n, m, horizon)
        expected = tuple(orbit_answer(nxt, cost, q) for q in queries)
        verify(nxt, cost, queries, expected)
        # Repeated starts, duplicate answers and a short trip after a huge one.
        mixed = queries[:2] + ((queries[0][0], 0), (queries[0][0], 7)) + queries[:2]
        verify(nxt, cost, mixed, tuple(orbit_answer(nxt, cost, q) for q in mixed))


if __name__ == "__main__":
    application = load_application(sys.argv[1])
    trials = check_small(application)
    check_boundaries(application)
    check_long(application)
    print(f"Verified {trials} generated trials, transfer boundaries and five long batches")
