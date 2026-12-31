"""Small commissioning tests and generation checks for long forecasts."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 and x + 800 > 0
               for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, count = query
        assert type(start) is int and 0 <= start < n
        assert type(count) is int and horizon // 2 <= count <= horizon
    if m:
        assert queries[0][1] == horizon


def clock_totals(nxt, cost, queries):
    # Add absolute transit durations and subtract the planned time once.
    legs = tuple(zip(nxt, (800 + delta for delta in cost)))
    results = []
    for start, count in queries:
        zone, elapsed, remaining = start, 0, count
        while remaining:
            zone, duration = legs[zone]
            elapsed += duration
            remaining -= 1
        results.append((zone, elapsed - 800 * count))
    return tuple(results)


def hand_case():
    # Both loaders enter zone 4. The return loop 1, 2, 0 costs five
    # milliseconds per lap. The transfer from zone 4 costs ninety.
    nxt = (1, 2, 0, 4, 1, 4)
    cost = (-20, 35, -10, -15, 90, 60)
    queries = ((3, 0), (3, 1), (3, 2), (5, 2), (3, 5), (1, 3), (0, 1), (3, 2))
    expected = ((3, 0), (4, -15), (1, 75), (1, 150), (1, 80), (1, 5), (1, -20), (1, 75))
    assert clock_totals(nxt, cost, queries) == direct(nxt, cost, queries) == expected


def small_cases():
    sizes = (1, 2, 3, 4, 5, 6, 7, 9, 12, 18, 23, 31, 47, 64, 72, 79,
             96, 127, 181, 255, 401, 520, 541, 713)
    count = 0
    for seed in (-307, -1, 0, 1, 2, 9, 31, 174, 701, 2**62 + 1):
        for n in sizes:
            m = (count * 11 + 5) % 29
            horizon = (count * 23) % 61
            data = generate(seed, n, m, horizon)
            validate(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            other = generate(seed, n, m, horizon + 13)
            validate(other, n, m, horizon + 13)
            assert other[:2] == data[:2]
            assert [q[0] for q in other[2]] == [q[0] for q in data[2]]
            answers = direct(*data)
            assert type(answers) is tuple and answers == clock_totals(*data)
            for pair in answers:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(x) is int for x in pair)
            count += 1
    assert count >= 180


def route_structure():
    # Remove the loading branches. Every remaining component must be
    # a closed recirculator, with no zone combining three feeds.
    nxt, cost, _ = generate(35, 2048, 0, 0)
    incoming = [0] * len(nxt)
    for dst in nxt:
        incoming[dst] += 1
    assert max(incoming) == 2 and min(cost) < 0 < max(cost)
    leaves = [i for i, degree in enumerate(incoming) if not degree]
    assert len(leaves) > 1
    while leaves:
        dest = nxt[leaves.pop()]
        incoming[dest] -= 1
        if incoming[dest] == 0:
            leaves.append(dest)
    lengths = []
    for zone in range(len(nxt)):
        if incoming[zone]:
            start = zone
            size = 0
            while incoming[zone]:
                assert incoming[zone] == 1
                incoming[zone] = 0
                zone = nxt[zone]
                size += 1
            assert zone == start
            lengths.append(size)
    assert len(set(lengths)) > 1 and min(lengths) >= 3


def long_forecasts():
    # Only generate long forecasts. Never replay their requested steps.
    n, m, horizon = 4096, 2048, 10**15
    data = generate(59, n, m, horizon)
    validate(data, n, m, horizon)
    assert data == generate(59, n, m, horizon)
    zero = generate(59, n, m, 0)
    validate(zero, n, m, 0)
    assert zero[:2] == data[:2]
    starts = [q[0] for q in data[2]]
    assert starts == [q[0] for q in zero[2]]
    assert 1 < len(set(starts)) < m
    assert len({q[1] for q in data[2]}) > 1
    varied = generate(60, n, m, horizon)
    validate(varied, n, m, horizon)
    assert varied[0] != data[0] and varied[1] != data[1]
    assert [q[0] for q in varied[2]] != starts
    validate(generate(0, 1, 1, horizon - 1), 1, 1, horizon - 1)
    validate(generate(0, 1, 0, horizon), 1, 0, horizon)


if __name__ == "__main__":
    hand_case()
    small_cases()
    route_structure()
    long_forecasts()
