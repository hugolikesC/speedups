"""Compare packaging forecasts with direct steps and an independent cycle walk."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def orbit(nxt, start):
    """Find the tail and period with two walkers, ignoring physical layout."""
    slow, fast = nxt[start], nxt[nxt[start]]
    while slow != fast:
        slow, fast = nxt[slow], nxt[nxt[fast]]
    depth = 0
    node = start
    while node != slow:
        node, slow = nxt[node], nxt[slow]
        depth += 1
    period = 1
    node = nxt[slow]
    while node != slow:
        node = nxt[node]
        period += 1
    assert depth <= 36 and period <= 120
    return depth, period


def cycle_answer(nxt, cost, start, steps):
    def walk(node, count):
        assert count <= 120
        total = 0
        for _ in range(count):
            total += cost[node]
            node = nxt[node]
        return node, total

    depth, period = orbit(nxt, start)
    if steps <= depth:
        return walk(start, steps)
    entry, tail_cost = walk(start, depth)
    back, one_turn = walk(entry, period)
    assert back == entry
    turns, rest = divmod(steps - depth, period)
    end, rest_cost = walk(entry, rest)
    return end, tail_cost + turns * one_turn + rest_cost


def compare(nxt, cost, queries, expected):
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for query, pair, want in zip(queries, actual, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == want, (len(nxt), query, pair, want)


def check(app):
    small = 0
    for seed in (-11, 0, 1, 3, 17, 52, 91, 765):
        for n in (1, 2, 11, 12, 23, 37, 89, 167, 401, 1201):
            for m, horizon in ((0, 0), (1, 0), (7, 1), (9, 8),
                               (11, 9), (16, 23), (31, 180)):
                data = app.generate(seed, n, m, horizon)
                compare(*data, app.direct(*data))
                small += 1

    # Include walks ending exactly at and just before each return.
    # Every closing carton with depth > 1 returns to a repacking list.
    nested = 0
    for seed in range(6):
        nxt, cost, _ = app.generate(seed, 400, 0, 0)
        queries = []
        for node, resume in enumerate(nxt):
            if resume <= node:
                depth, period = orbit(nxt, node)
                nested += depth > 1
                for boundary in (0, 1, depth, depth + period):
                    for step in (max(0, boundary - 1), boundary, boundary + 1):
                        queries.append((node, step))
        batch = tuple(queries)
        compare(nxt, cost, batch, app.direct(nxt, cost, batch))
    assert nested > 0

    large = 0
    for seed, n, m in ((1, 1, 5), (8, 127, 11), (11, 2049, 4),
                       (9, 1409, 137), (72, 3001, 80)):
        nxt, cost, queries = app.generate(seed, n, m, 10**15)
        extra = ((n - 1, 0), (0, 7), (0, 10**15), (0, 10**15 - 1))
        for batch in (queries, extra + queries[::-1] + queries[:1] * 2):
            expected = tuple(cycle_answer(nxt, cost, x, t) for x, t in batch)
            compare(nxt, cost, batch, expected)
            large += 1
    print(small, "direct trials,", nested, "nested returns,", large, "long batches")


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("packing_workload", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    check(app)
