"""Compare short ticket replays and check large turn counts independently."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def application(path):
    spec = spec_from_file_location("press_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def checked(nxt, cost, queries):
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries)
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int
        assert 0 <= row[0] < len(nxt) and row[1] >= 0
    return result


def tiny(app):
    sizes = (1, 2, 4, 7, 11, 23, 24, 37, 64, 117, 156, 231, 244, 310, 491)
    lengths = (0, 1, 2, 3, 6, 10, 15, 26, 43, 79, 128, 231, 256, 341)
    for i, size in enumerate(sizes):
        for j, length in enumerate(lengths):
            count = (7 * i + 3 * j) % 26
            data = app.generate(101 * i + j - 13, size, count, length)
            assert checked(*data) == app.direct(*data), (i, j)
    # Exercise the sparse index with a single saved start on many presses.
    for seed in range(6):
        data = app.generate(seed, 1501, 3, 31 + seed)
        assert checked(*data) == app.direct(*data)


def interruptions(app):
    # Initial backlog 0..2, steady rotation 3..6. The chain 9, 8, 7
    # resumes at 1. Querying in reverse discovery order forces several
    # separate blocks to share a suffix of the same backlog.
    nxt = (1, 2, 3, 4, 5, 6, 3, 1, 7, 8)
    sheets = (1, 2, 4, 6, 8, 12, 16, 10, 15, 20)
    cost = tuple(3000 + 600 * s for s in sheets)
    prefix = ((5, 8), (2, 5), (1, 2), (7, 4), (8, 3), (9, 3))
    queries = prefix + tuple((x, t) for x in range(10) for t in range(21)) + prefix
    for order in (queries, queries[::-1]):
        assert checked(nxt, cost, order) == app.direct(nxt, cost, order)
    # Changing print speed must not inherit elapsed values from a prior call.
    revised = tuple(3000 + 500 * s for s in sheets)
    assert checked(nxt, revised, queries) == app.direct(nxt, revised, queries)

    # From 9, five jobs lead to 3. Every four more leave 3 next.
    laps = (10**15 - 5) // 4
    large = (9, 5 + 4 * laps)
    total = sum(cost[i] for i in (9, 8, 7, 1, 2)) + laps * sum(cost[3:7])
    assert checked(nxt, cost, (large, large)) == ((3, total), (3, total))


def composition(app):
    h = 10**15
    # One repeated heavy job exceeds the signed 64-bit range.
    assert checked((0,), (603000,), ((0, h),)) == ((0, 603000 * h),)
    for seed in (0, 7, 49, 143):
        nxt, cost, queries = app.generate(seed, 647, 107, h)
        answers = checked(nxt, cost, queries)
        # Every press has at most 232 tickets. After 232 departures
        # the press must be on a rotation, even for a nested rush start.
        for (x, t), answer in zip(queries[:8], answers):
            anchor, startup = app.direct(nxt, cost, ((x, 232),))[0]
            position = anchor
            lap = 0
            for period in range(1, 233):
                lap += cost[position]
                position = nxt[position]
                if position == anchor:
                    break
            assert position == anchor
            turns, tail = divmod(t - 232, period)
            end, last = app.direct(nxt, cost, ((anchor, tail),))[0]
            assert answer == (end, startup + turns * lap + last)
        first = tuple((x, t // 3) for x, t in queries)
        intermediate = checked(nxt, cost, first)
        rest = tuple((end, t - t // 3) for (end, _), (_, t) in zip(intermediate, queries))
        second = checked(nxt, cost, rest)
        assert answers == tuple((end, a + b) for (_, a), (end, b) in zip(intermediate, second))
        # Also verify charging the last transfer from the state before it.
        shorter = checked(nxt, cost, tuple((x, t - 1) for x, t in queries))
        assert answers == tuple((nxt[x], time + cost[x]) for x, time in shorter)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one application module")
    app = application(sys.argv[1])
    tiny(app)
    interruptions(app)
    composition(app)
