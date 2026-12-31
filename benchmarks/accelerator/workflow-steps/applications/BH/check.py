"""Verify small dispatch forecasts and horizon-independent route construction."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def replay(nxt, cost, queries):
    # Store the visited departure states, then bill each recorded visit.
    result = []
    for start, count in queries:
        trace = [start]
        while len(trace) <= count:
            trace.append(nxt[trace[-1]])
        result.append((trace[-1], sum(cost[s] for s in trace[:-1])))
    return tuple(result)


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(t) is int and 0 < t <= 1000000 for t in cost)
    assert not queries or queries[0][1] == horizon
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        s, k = request
        assert type(s) is int and 0 <= s < n
        assert type(k) is int and horizon // 2 <= k <= horizon


def topology(nxt):
    # Read each circuit up to its return to the depot. Any following yard
    # transfers must share a check-in that leads directly to that depot.
    i = 0
    lengths = set()
    yard_counts = set()
    while i < len(nxt):
        depot = i
        while nxt[i] == i + 1:
            i += 1
        assert nxt[i] == depot and (i > depot or len(nxt) == 1)
        i += 1
        lengths.add(i - depot)
        if i < len(nxt) and nxt[i] == depot:
            gate = i
            i += 1
            while i < len(nxt) and nxt[i] == gate:
                i += 1
            assert 1 <= i - gate - 1 <= 4
            yard_counts.add(i - gate - 1)
    return lengths, yard_counts


def check_small():
    for seed in range(-7, 9):
        for index, n in enumerate((1, 2, 3, 4, 7, 9, 10, 14, 18, 26, 37, 52, 73, 117)):
            m = (5 * seed + 3 * index) % 31
            horizon = (7 * seed + index * index) % 81
            data = generate(seed, n, m, horizon)
            schema(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            topology(data[0])
            other = generate(seed, n, m, 2 * horizon + 1)
            assert data[:2] == other[:2]
            assert [s for s, _ in data[2]] == [s for s, _ in other[2]]
            actual = direct(*data)
            assert type(actual) is tuple and len(actual) == m
            assert all(type(pair) is tuple and len(pair) == 2
                       and all(type(x) is int for x in pair) for pair in actual)
            assert actual == replay(*data)

    # A three-stage round costs 960 seconds. Yard 4 takes 180 seconds to
    # inspection and 120 more to loading, then two stages cost 420 + 210.
    nxt = (1, 2, 0, 0, 3, 3)
    cost = (420, 210, 330, 120, 180, 240)
    queries = ((4, 0), (0, 3), (4, 4), (5, 5), (3, 1), (4, 4))
    expected = ((4, 0), (0, 960), (2, 930), (0, 1320), (0, 120), (2, 930))
    assert direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ()) == ()


def check_generation():
    horizon = 10**15
    for seed in (0, 1, 995):
        large = generate(seed, 1024, 251, horizon)
        schema(large, 1024, 251, horizon)
        assert large == generate(seed, 1024, 251, horizon)
        zero = generate(seed, 1024, 251, 0)
        schema(zero, 1024, 251, 0)
        assert zero[:2] == large[:2]
        assert tuple((s, 0) for s, _ in large[2]) == zero[2]
        assert len({k for _, k in large[2]}) > 1
        lengths, yards = topology(large[0])
        assert len(lengths) > 3 and max(yards) > 1
    a, b = (generate(seed, 257, 45, 17) for seed in (3, 4))
    assert all(x != y for x, y in zip(a, b))


if __name__ == "__main__":
    check_small()
    check_generation()
