"""Check literal forecasts and independently total elapsed time around loops."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def verify(nxt, cost, queries, expected):
    answers = solve(nxt, cost, queries)
    assert type(answers) is tuple and len(answers) == len(expected) == len(queries)
    for pair, reference, query in zip(answers, expected, queries):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == reference, (len(nxt), query, pair, reference)


def by_elapsed_time(nxt, cost, start, steps):
    # Find the first repeated waypoint independently for this request.
    # Sum actual durations first, then subtract the scheduled time once.
    seen = {}
    path = []
    x = start
    while x not in seen:
        seen[x] = len(path)
        path.append(x)
        x = nxt[x]
    entry = seen[x]
    assert entry <= 11
    if steps < entry:
        elapsed = sum(cost[y] + 10000 for y in path[:steps])
        final = path[steps]
    else:
        loop = path[entry:]
        laps, remaining = divmod(steps - entry, len(loop))
        elapsed = sum(cost[y] + 10000 for y in path[:entry])
        elapsed += laps * sum(cost[y] + 10000 for y in loop)
        elapsed += sum(cost[y] + 10000 for y in loop[:remaining])
        final = loop[remaining]
    return final, elapsed - 10000 * steps


def main():
    spec = importlib.util.spec_from_file_location("patrol", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    sizes = tuple(range(1, 21)) + (23, 24, 47, 48, 73, 101, 191, 192, 215, 216, 1103)
    horizons = (0, 1, 2, 6, 9, 10, 11, 12, 19, 48, 160, 317)
    trials = 0
    for j, seed in enumerate((-69, 0, 1, 5, 17, 81, 592, 2**52 + 7)):
        for i, n in enumerate(sizes):
            horizon = horizons[(i + j) % len(horizons)]
            sample = app.generate(seed, n, (3*i + j) % 21, horizon)
            verify(*sample, app.direct(*sample))
            trials += 1

    # Probe both sides of the approach bound at every possible start.
    nxt, cost, _ = app.generate(0, 211, 0, 0)
    # The image of all starts still shrinks at step eleven and then
    # stabilizes, confirming that this layout attains the exact bound.
    frontier = set(range(len(nxt)))
    for _ in range(10):
        frontier = {nxt[x] for x in frontier}
    cycles = {nxt[x] for x in frontier}
    assert cycles < frontier and {nxt[x] for x in cycles} == cycles
    queries = tuple((x, k) for x in range(len(nxt)) for k in (11, 10, 12, 0, 1, 53, 11))
    expected = app.direct(nxt, cost, queries)
    verify(nxt, cost, queries, expected)
    verify(nxt, cost, queries[::-1], expected[::-1])

    limit = 10**15
    for seed, n, count in ((78, 1, 8), (3, 7, 15), (-49, 1559, 32), (91, 1201, 145)):
        nxt, cost, generated = app.generate(seed, n, count, limit)
        queries = generated + ((0, 0), (n - 1, 10), (n - 1, limit), (0, 11)) + generated[:4]
        expected = tuple(by_elapsed_time(nxt, cost, x, k) for x, k in queries)
        verify(nxt, cost, queries, expected)
        verify(nxt, cost, queries[::-1], expected[::-1])
    print(f"Verified {trials} literal batches, every start on a boundary layout and four long batches")


if __name__ == "__main__":
    main()
