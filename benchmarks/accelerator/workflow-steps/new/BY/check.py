"""Small literal checks for the synthetic display cue library."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, requests = data
    assert all(type(part) is tuple for part in data)
    assert len(nxt) == len(cost) == n and len(requests) == m
    assert all(type(dest) is int and 0 <= dest < n for dest in nxt)
    assert all(type(q) is int and 0 < q <= 1000000 and q % 250 == 0 for q in cost)
    for item in requests:
        assert type(item) is tuple and len(item) == 2
        cue, steps = item
        assert type(cue) is int and 0 <= cue < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert requests[0][1] == horizon
    return tuple(cue for cue, _ in requests)


def verify_playback(data):
    nxt, cost, requests = data
    actual = direct(*data)
    assert type(actual) is tuple and len(actual) == len(requests)
    for result, (start, steps) in zip(actual, requests):
        assert type(result) is tuple and len(result) == 2
        assert all(type(x) is int for x in result)
        assert steps <= 128
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        expected = (route[-1], sum(cost[v] for v in route[:-1]))
        assert result == expected, (start, steps, result, expected)


def hand_example():
    # The cycle draws 10 mA for 2 s, 8 mA for 1 s and 6 mA for 2 s.
    # Its 40000 microcoulombs follow an optional 6 mA hold lasting 3 s.
    requests = ((3, 4), (1, 2), (0, 0), (2, 5), (0, 6), (3, 4))
    data = ((1, 2, 0, 0), (20000, 8000, 12000, 18000), requests)
    expected = ((0, 58000), (0, 20000), (0, 0), (1, 72000), (0, 80000), (0, 58000))
    assert direct(*data) == expected
    verify_playback(data)
    verify_playback(((0, 0, 1), (-7, 3, -2), ((0, 1), (1, 0), (2, 6))))


def small_cases():
    horizons = (0, 1, 2, 3, 4, 11, 25, 67, 120)
    for trial in range(252):
        seed = trial - 123
        n = 1 + (57 * trial) % 241
        m = (7 * trial) % 23
        h = horizons[trial % len(horizons)]
        data = generate(seed, n, m, h)
        assert data == generate(seed, n, m, h)
        starts = validate(data, n, m, h)
        verify_playback(data)
        other = generate(seed, n, m, 36)
        assert other[:2] == data[:2]
        assert validate(other, n, m, 36) == starts

    for n in range(1, 17):
        data = generate(61, n, 17, 33)
        validate(data, n, 17, 33)
        verify_playback(data)
    assert generate(0, 1, 0, 0)[0] == (0,)
    assert generate(0, 2, 0, 0)[0] == (0, 0)
    assert generate(0, 7, 0, 0)[0] == (1, 2, 0, 0, 3, 4, 5)
    assert generate(0, 12, 0, 0)[0] == (3, 4, 5, 6, 7, 8, 1, 2, 0, 0, 1, 2)


def long_forecasts():
    n, m = 611, 121
    base = generate(11, n, m, 0)
    starts = validate(base, n, m, 0)
    other = generate(12, n, m, 0)
    assert base[0] != other[0] and base[1] != other[1]
    assert starts != validate(other, n, m, 0)
    assert len(set(starts)) > 1 and len(set(base[1])) > 1
    for h in (10**15 - 1, 10**15):
        data = generate(11, n, m, h)
        assert data[:2] == base[:2]
        assert validate(data, n, m, h) == starts
        assert len({steps for _, steps in data[2]}) > 1


if __name__ == "__main__":
    hand_example()
    small_cases()
    long_forecasts()
    print("Checks passed")
