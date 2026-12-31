"""Verify frame tables and compare independent previews tick by tick."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def check_input(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def simultaneous(nxt, cost, queries):
    # Advance all active previews together, freezing each at its target tick.
    frames = [start for start, _ in queries]
    offsets = [0] * len(frames)
    for tick in range(max((steps for _, steps in queries), default=0)):
        for i, (_, stop) in enumerate(queries):
            if tick < stop:
                old = frames[i]
                frames[i] = nxt[old]
                offsets[i] += cost[old]
    return tuple(zip(frames, offsets))


def check():
    # Two lead-ins feed the same two-frame loop. Frame 5 holds still.
    routes = (1, 2, 3, 2, 2, 5)
    motion = (2, 4, 6, -2, -5, 0)
    previews = ((0, 0), (0, 4), (4, 3), (5, 6), (2, 3), (0, 4), (3, 1))
    expected = ((0, 0), (2, 10), (2, -1), (5, 0), (3, 10), (2, 10), (2, -2))
    assert direct(routes, motion, previews) == simultaneous(routes, motion, previews) == expected
    assert direct((0,), (-5,), ()) == ()
    assert direct((0,), (-5,), ((0, 7),)) == ((0, -35),)

    for seed in (-1, 0, 1, 2, 19, 42, 614):
        for n in (1, 2, 5, 11, 31, 96):
            for horizon in (0, 1, 2, 5, 9, 25):
                m = (seed + 3 * n + 7 * horizon) % 13
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                fixed = check_input(data, n, m, horizon)
                other = generate(seed, n, m, horizon + 1)
                assert fixed == check_input(other, n, m, horizon + 1)
                answer = direct(*data)
                assert type(answer) is tuple and len(answer) == m
                for pair in answer:
                    assert type(pair) is tuple and len(pair) == 2
                    assert type(pair[0]) is type(pair[1]) is int
                assert answer == simultaneous(*data)

    # Generation only. The same entry points must survive a horizon change.
    for seed in (4, 103):
        huge = generate(seed, 2048, 512, 10**15)
        fixed = check_input(huge, 2048, 512, 10**15)
        assert fixed == check_input(generate(seed, 2048, 512, 0), 2048, 512, 0)
        nxt, cost, queries = huge
        assert min(cost) < 0 < max(cost)
        assert len(set(nxt)) < len(nxt) and any(i == x for i, x in enumerate(nxt))
        assert len({steps for _, steps in queries}) > 1
    assert generate(4, 96, 12, 8) != generate(103, 96, 12, 8)


if __name__ == "__main__":
    check()
