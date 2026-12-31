"""Compare both setup choices with literal replay and independent orbit sums."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("harbor_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare(data, expected):
    actual = solve(*data)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, answer in enumerate(actual):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is type(answer[1]) is int
        assert answer == expected[i], (data[2][i], answer, expected[i])


def orbit(nxt, start):
    # Follow arbitrary arrows until a state recurs. No use of tile numbering.
    seen = {}
    path = []
    x = start
    while x not in seen:
        seen[x] = len(path)
        path.append(x)
        x = nxt[x]
    return path, seen[x]


def from_orbit(cost, path, cut, steps):
    if steps < cut:
        return path[steps], sum(cost[x] for x in path[:steps])
    turns, offset = divmod(steps - cut, len(path) - cut)
    lap = sum(cost[x] for x in path[cut:])
    pay = sum(cost[x] for x in path[:cut + offset])
    return path[cut + offset], pay + turns * lap


def check(app):
    sizes = (1, 2, 3, 4, 5, 11, 12, 13, 31, 32, 47, 68, 79, 80, 91, 125, 167, 211)
    for i in range(288):
        n = sizes[i % len(sizes)]
        data = app.generate(47 * i + 5, n, (7 * i) % 37, (11 * i) % 113)
        compare(data, app.direct(*data))

    # All starts and all short stops, including repeated queries.
    nxt, cost, _ = app.generate(77, 65, 0, 0)
    queries = tuple((x, k) for k in range(68, -1, -1) for x in range(len(nxt)))
    data = nxt, cost, queries + queries[:3]
    compare(data, app.direct(*data))

    huge = 10**15
    for n, m in ((1, 9), (3, 12), (1153, 2), (1153, 160), (4097, 5), (4097, 300)):
        data = app.generate(21 + m, n, m, huge)
        nxt, cost, queries = data
        expected = tuple(from_orbit(cost, *orbit(nxt, x), k) for x, k in queries)
        compare(data, expected)

    # Test every approach just before, at, and just after cycle entry.
    # At a fixed phase, an extra full turn must change only the amount.
    nxt, cost, _ = app.generate(349, 1057, 0, 0)
    queries = []
    expected = []
    for x in range(len(nxt)):
        path, cut = orbit(nxt, x)
        lap = len(path) - cut
        for k in (huge, huge - lap, max(0, cut - 1), cut, cut + 1, cut + lap):
            queries.append((x, k))
            expected.append(from_orbit(cost, path, cut, k))
    compare((nxt, cost, tuple(queries)), tuple(expected))
    # Reorder a subset so even a mixed batch begins with zero bells.
    indices = [2, 0, 1, 2, -1, -2, -3, -4, -5, -6]
    compare((nxt, cost, tuple(queries[i] for i in indices)),
            tuple(expected[i] for i in indices))
    print("Passed 288 small trials, exhaustive short walks and long orbit checks.")


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
