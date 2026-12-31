"""Verify motion records, replay order and forecast horizons."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(d) is int and 0 <= d <= 1000000 for d in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not queries or queries[0][1] == horizon
    return tuple(start for start, _ in queries)


def trace(nxt, cost, queries):
    # Materialize each short route, then measure the outgoing moves.
    result = []
    for start, steps in queries:
        assert steps <= 128
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        result.append((path[-1], sum(cost[pos] for pos in path[:-1])))
    return tuple(result)


def check_replay(data):
    answer = direct(*data)
    assert type(answer) is tuple and len(answer) == len(data[2])
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair)
    assert answer == trace(*data)


def hand_example():
    # Stops (0,0), (3,0), (3,4) return home in 3 + 4 + 7 travel units.
    # Restart from (1,2) via (0,2) adds 1 + 2 before that circuit.
    nxt = (1, 2, 0, 0, 3)
    cost = (3, 4, 7, 2, 1)
    queries = ((4, 5), (0, 0), (3, 1), (1, 5), (4, 3), (4, 5))
    expected = ((0, 17), (0, 0), (0, 2), (0, 25), (1, 6), (0, 17))
    assert direct(nxt, cost, queries) == expected == trace(nxt, cost, queries)
    check_replay(((0, 0, 1), (-4, 5, -8), ((0, 0), (2, 3), (0, 9))))


def check_small():
    horizons = (0, 1, 2, 3, 6, 17, 34, 81, 128)
    for trial in range(240):
        seed = 7919 * trial - 13789
        n = 1 + (47 * trial) % 79
        m = trial % 17
        h = horizons[trial % len(horizons)]
        data = generate(seed, n, m, h)
        assert data == generate(seed, n, m, h)
        starts = validate(data, n, m, h)
        other = generate(seed, n, m, 19)
        assert other[:2] == data[:2]
        assert validate(other, n, m, 19) == starts
        check_replay(data)


def check_programs():
    # With eight states there are four holes on a single row, two
    # registration marks and a restart that rejoins at the second mark.
    route, travel, _ = generate(8, 8, 0, 0)
    assert route == (1, 2, 3, 4, 0, 6, 0, 6)
    assert travel[1] == travel[2] == travel[3] > 0
    assert travel[4] == sum(travel[:4])
    assert travel[6] == travel[5] + travel[0] - 400
    assert generate(0, 1, 0, 0) == ((0,), (0,), ())

    data = generate(131, 1600, 64, 63)
    starts = validate(data, 1600, 64, 63)
    check_replay(data)
    nxt, cost, _ = data
    other = generate(132, 1600, 64, 63)
    assert nxt != other[0] and cost != other[1]
    assert starts != validate(other, 1600, 64, 63)
    assert len(set(starts)) > 1 and len(set(cost)) > 1

    # Every sheet loop must have even axis travel. Each positive movement
    # along one axis is offset by the same total in the reverse direction.
    visited = set()
    cycles = 0
    for pos in range(len(nxt)):
        if pos in visited:
            continue
        at = {}
        distance = 0
        while pos not in visited:
            visited.add(pos)
            at[pos] = distance
            distance += cost[pos]
            pos = nxt[pos]
        if pos in at:
            cycles += 1
            assert (distance - at[pos]) % 2 == 0
    assert cycles > 1 and len(set(nxt)) < len(nxt)


def check_horizons():
    # Do not run either literal replay on large forecasts.
    n, m = 773, 127
    base = generate(97, n, m, 0)
    starts = validate(base, n, m, 0)
    for h in (10**15 - 1, 10**15):
        data = generate(97, n, m, h)
        assert data[:2] == base[:2]
        assert validate(data, n, m, h) == starts
        assert len({steps for _, steps in data[2]}) > 1


if __name__ == "__main__":
    hand_example()
    check_small()
    check_programs()
    check_horizons()
    print("Verified 240 small instances, hand examples, routes and horizon invariance")
