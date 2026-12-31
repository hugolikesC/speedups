"""Independent checks for finishing tickets and cumulative occupied time."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def inspect_inputs(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    assert all(type(c) is int and 1 <= c <= 1000000 for c in cost)
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        start, count = q
        assert type(start) is int and 0 <= start < n
        assert type(count) is int and horizon // 2 <= count <= horizon
    if queries:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def inspect_bays(nxt):
    # Each backward edge closes exactly one bay's recurring work list.
    start = 0
    for last, first in enumerate(nxt):
        if first > last:
            continue
        if last - start + 1 >= 8:
            assert first == start + 4
            assert nxt[start:start + 4] == (start + 1, start + 3, start + 3, first)
        else:
            assert first == start
        assert all(nxt[i] == i + 1 for i in range(first, last))
        start = last + 1
    assert start == len(nxt)


def independent(nxt, cost, queries):
    # Progress all requests in rounds. A completed request holds its result.
    positions = [origin for origin, _ in queries]
    clocks = [0] * len(queries)
    rounds = max((count for _, count in queries), default=0)
    assert rounds <= 75
    for turn in range(rounds):
        for i, (_, count) in enumerate(queries):
            if turn < count:
                previous = positions[i]
                positions[i] = nxt[previous]
                clocks[i] += cost[previous]
    return tuple(zip(positions, clocks))


def hand_calculation():
    # Cold startup takes 900 + 420 + 120 seconds and restart takes 180 + 120.
    # The four recurring cards total 210 + 135 + 1800 + 75 = 2220 seconds.
    nxt = (1, 3, 3, 4, 5, 6, 7, 4)
    cost = (900, 420, 180, 120, 210, 135, 1800, 75)
    queries = ((0, 3), (2, 2), (4, 4), (0, 7), (6, 5), (2, 2), (5, 0))
    expected = ((4, 1440), (4, 300), (4, 2220), (4, 3660), (7, 4020), (4, 300), (5, 0))
    assert direct(nxt, cost, queries) == expected == independent(nxt, cost, queries)


def check_sizes():
    for n in (1, 2, 4, 7, 8, 11, 23, 57, 128, 257):
        for seed, m in ((-77, 0), (0, 1), (2, 8), (19, 17), (401, 32)):
            fixed = None
            for horizon in (0, 1, 2, 7, 25, 75):
                data = generate(seed, n, m, horizon)
                assert generate(seed, n, m, horizon) == data
                stable = inspect_inputs(data, n, m, horizon)
                if fixed is None:
                    fixed = stable
                    inspect_bays(data[0])
                assert stable == fixed
                result = direct(*data)
                assert type(result) is tuple and len(result) == m
                assert result == independent(*data)
                assert all(type(pair) is tuple and len(pair) == 2 for pair in result)
                assert all(type(value) is int for pair in result for value in pair)


def check_horizons():
    # Generation only. Never advance through a large observation window.
    n, m = 317, 103
    manifests = []
    for seed in (4, 809):
        reference = inspect_inputs(generate(seed, n, m, 1), n, m, 1)
        manifests.append(reference)
        for horizon in (10**12, 10**15 - 1, 10**15):
            data = generate(seed, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            assert inspect_inputs(data, n, m, horizon) == reference
            assert len({k for _, k in data[2]}) > 1
        assert len(set(reference[1])) > 1
        assert len(set(reference[2])) > 1
    assert all(a != b for a, b in zip(*manifests))


if __name__ == "__main__":
    hand_calculation()
    check_sizes()
    check_horizons()
    print("Verified 300 small workloads, the hand example and large-horizon generation")
