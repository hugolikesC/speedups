"""Verify the lighting specialist independently on both playback paths."""

import importlib.util
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("lighting_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def orbit_answer(nxt, cost, cue, ticks):
    # Follow links without using numerical adjacency or the order of
    # scenes. A second visit certifies the exact charge of a full turn.
    seen = {}
    charges = []
    while cue not in seen and len(charges) < ticks:
        seen[cue] = len(charges)
        charges.append(cost[cue])
        cue = nxt[cue]
    if len(charges) == ticks:
        return cue, sum(charges)
    repeated = charges[seen[cue]:]
    turns, extra = divmod(ticks - len(charges), len(repeated))
    total = sum(charges) + turns * sum(repeated)
    for _ in range(extra):
        total += cost[cue]
        cue = nxt[cue]
    return cue, total


def verify(nxt, cost, queries, expected):
    answers = solve(nxt, cost, queries)
    assert type(answers) is tuple and len(answers) == len(queries)
    for i, pair in enumerate(answers):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
        assert pair == expected[i], (len(nxt), queries[i], pair, expected[i])


def direct_checks(app):
    for seed in range(-4, 20):
        for n in (1, 2, 3, 4, 6, 9, 13, 21, 34, 57, 119, 257, 601):
            horizon = (seed * 5 + n) % 73
            m = (3 * seed + 7 * n) % 20
            data = app.generate(seed, n, m, horizon)
            verify(*data, app.direct(*data))

    # Cover every cue in short scenes and both sides of a block ending.
    # Check each query on its own as well as in a single indexed batch.
    for seed in (1, 2, 5, 17, 31):
        for n in (1, 2, 3, 4, 5, 7, 15, 24, 39):
            nxt, cost, _ = app.generate(seed, n, 0, 0)
            queries = tuple((s, t) for s in range(n)
                            for t in (0, 1, 2, 3, n - s, n, n + 1, 2 * n + 1))
            expected = app.direct(nxt, cost, queries)
            verify(nxt, cost, queries, expected)
            for q, result in zip(queries, expected):
                verify(nxt, cost, (q,), (result,))

    # An initial short preview does not constrain later queries.
    nxt, cost, _ = app.generate(8723, 1091, 0, 0)
    for ticks in (0, 1, 4, 5, 32, 33):
        requests = tuple((s, ticks) for s in range(0, len(nxt), 10))
        verify(nxt, cost, requests, app.direct(nxt, cost, requests))
        mixed = requests + ((896, 118), (76, 41))
        verify(nxt, cost, mixed, app.direct(nxt, cost, mixed))


def huge_checks(app):
    horizon = 10**15
    for seed, n, m in ((3, 1, 1), (6, 3, 9), (55, 1051, 4),
                       (798, 2051, 17), (3481, 4099, 96)):
        nxt, cost, queries = app.generate(seed, n, m, horizon)
        expected = tuple(orbit_answer(nxt, cost, *q) for q in queries)
        verify(nxt, cost, queries, expected)
        for q, pair in zip(queries, expected):
            verify(nxt, cost, (q,), (pair,))

        # Mix huge walks with short replays and duplicates. Include the
        # final cue, whose scene may have been truncated to fill the table.
        mixed = ((n - 1, 0), (n - 1, horizon), (0, 1), (0, horizon - 1))
        mixed += queries[::-1] + queries[:2]
        expected = tuple(orbit_answer(nxt, cost, *q) for q in mixed)
        verify(nxt, cost, mixed, expected)

    # Inspect both sides of every nonconsecutive link on a larger table.
    nxt, cost, _ = app.generate(781, 1237, 0, 0)
    edges = tuple((cue, horizon - s) for s, dest in enumerate(nxt)
                  if dest != s + 1 for cue in (s, dest))
    expected = tuple(orbit_answer(nxt, cost, *q) for q in edges)
    verify(nxt, cost, edges, expected)
    for q, answer in zip(edges, expected):
        verify(nxt, cost, (q,), (answer,))


if __name__ == "__main__":
    application = load_application(sys.argv[1])
    direct_checks(application)
    huge_checks(application)
