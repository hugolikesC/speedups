"""Independent checks of projected ascent and the directional route layout."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _leg, direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    links, costs, requests = data
    assert all(type(part) is tuple for part in data)
    assert len(links) == len(costs) == n and len(requests) == m
    assert all(type(v) is int and 0 <= v < n for v in links)
    assert all(type(c) is int and -10 <= c <= 33 for c in costs)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        origin, length = request
        assert type(origin) is int and 0 <= origin < n
        assert type(length) is int and horizon // 2 <= length <= horizon
    if m:
        assert requests[0][1] == horizon


def reference(links, costs, requests):
    # Recover gross ascent from each departure and deduct the plan once.
    results = []
    for origin, length in requests:
        walk = [origin]
        while len(walk) <= length:
            walk.append(links[walk[-1]])
        destination = walk.pop()
        ascent = sum(10 + costs[v] for v in walk)
        results.append((destination, ascent - length * 10))
    return tuple(results)


def check_elevations():
    # Twice gross ascent equals total vertical travel plus net height change.
    for delta in range(-43, 44):
        for offset in range(-6, 7):
            middle = delta // 2 + offset
            travel = abs(middle) + abs(delta - middle)
            assert 2 * (_leg(0, middle, delta) + 10) == travel + delta
            assert 2 * (_leg(delta, middle, 0) + 10) == travel - delta

    # The approach from 82 m gains 18 m. From 100 m the first leg dips
    # to 97 m before climbing to 105 m. The loop gains 8 + 20 + 0 m,
    # leaving it 2 m below the planned 30 m of climbing per circuit.
    heights = (100, 105, 125, 82)
    middles = (97, 117, 110, 91)
    links = (1, 2, 0, 0)
    costs = tuple(_leg(heights[x], middles[x], heights[y]) for x, y in enumerate(links))
    assert costs == (-2, 10, -10, 8)
    requests = ((3, 0), (3, 1), (3, 3), (1, 2), (0, 6), (2, 4), (3, 3), (2, 1))
    expected = ((3, 0), (0, 8), (2, 16), (0, 0), (0, -4), (0, -12), (2, 16), (0, -10))
    assert direct(links, costs, requests) == expected == reference(links, costs, requests)


def check_small():
    sizes = (1, 2, 3, 4, 6, 8, 11, 12, 13, 17, 22, 34, 59, 126, 291)
    horizons = (0, 1, 2, 5, 12, 39, 84, 155, 301)
    for i, n in enumerate(sizes):
        for j in range(16):
            seed = 31 * j - 135
            m = (3 * i + j) % 19
            horizon = horizons[(i + j) % len(horizons)]
            data = generate(seed, n, m, horizon)
            validate(data, n, m, horizon)
            assert data == generate(seed, n, m, horizon)
            other = generate(seed, n, m, horizon + 101)
            validate(other, n, m, horizon + 101)
            assert data[:2] == other[:2]
            assert [a for a, _ in data[2]] == [a for a, _ in other[2]]
            actual = direct(*data)
            assert type(actual) is tuple and len(actual) == m
            for result in actual:
                assert type(result) is tuple and len(result) == 2
                assert type(result[0]) is type(result[1]) is int
            assert actual == reference(*data), (seed, n, m, horizon)


def check_opposite_directions():
    links, costs, _ = generate(73, 893, 0, 0)
    pairs = 0
    for first in range(len(links) - 1):
        # At the first paired marker both departures increase the ID.
        if links[first] != first + 2 or links[first + 1] <= first + 1:
            continue
        last = links[first + 1] - 1
        length = 1 + (last - first) // 2
        a, b = direct(links, costs, ((first, length), (first + 1, length)))
        assert (a[0], b[0]) == (first, first + 1)
        assert a[1] == b[1]
        pairs += 1
    assert pairs > 1


def check_large_horizon():
    n, m, horizon = 1301, 293, 10**15
    data = generate(7, n, m, horizon)
    validate(data, n, m, horizon)
    assert data == generate(7, n, m, horizon)
    short = generate(7, n, m, 0)
    assert short[:2] == data[:2]
    assert short[2] == tuple((x, 0) for x, _ in data[2])
    changed = generate(8, n, m, horizon)
    assert all(a != b for a, b in zip(data, changed))
    assert min(data[1]) < 0 < max(data[1])
    assert len(set(data[0])) < n
    assert len({t for _, t in data[2]}) > 1


if __name__ == "__main__":
    check_elevations()
    check_small()
    check_opposite_directions()
    check_large_horizon()
