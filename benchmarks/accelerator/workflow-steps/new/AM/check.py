"""Validate local transfers and replay short walks using elapsed seconds."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(nxt, cost, queries):
    replies = []
    for start, steps in queries:
        assert steps <= 100
        zone = start
        elapsed = 0
        remaining = steps
        while remaining:
            elapsed += 180 + cost[zone]
            zone = nxt[zone]
            remaining -= 1
        replies.append((zone, elapsed - 180 * steps))
    return tuple(replies)


def compare(case):
    result = direct(*case)
    assert type(result) is tuple and result == simulate(*case)
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)


def validate(case, n, m, horizon):
    assert type(case) is tuple and len(case) == 3
    nxt, cost, queries = case
    assert all(type(table) is tuple for table in case)
    assert len(nxt) == n and len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -91 <= x <= 92 for x in cost)
    if n >= 4:
        # Vertical steps reveal the grid width. Horizontal steps stay on a row.
        width = max(abs(zone - dest) for zone, dest in enumerate(nxt))
        assert 2 <= width <= 22
        for zone, dest in enumerate(nxt):
            assert (abs(zone - dest) == width or
                    (abs(zone - dest) == 1 and zone // width == dest // width))
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon//2 <= steps <= horizon
    assert m == 0 or queries[0][1] == horizon


def invariant(seed, n, m, horizon, alternate):
    original = generate(seed, n, m, horizon)
    other = generate(seed, n, m, alternate)
    validate(original, n, m, horizon)
    validate(other, n, m, alternate)
    assert generate(seed, n, m, horizon) == original
    assert original[:2] == other[:2]
    assert [s for s, _ in original[2]] == [s for s, _ in other[2]]
    return original


def main():
    # 4 -> 2 -> 0 -> 1 -> 3 adds -10 + 15 + 30 - 20 seconds.
    example = ((1, 3, 0, 2, 2), (30, -20, 15, -5, -10),
               ((4, 4), (4, 0), (0, 4), (4, 5), (4, 4)))
    assert direct(*example) == ((3, 15), (4, 0), (0, 20), (2, 10), (3, 15))
    compare(example)

    for i in range(286):
        n = (1, 2, 3, 4, 6, 11, 19, 63, 89, 179, 521)[i % 11]
        m = (0, 1, 2, 11, 23)[i % 5]
        horizon = (0, 1, 2, 4, 17, 35, 91)[i % 7]
        compare(invariant(37421*i, n, m, horizon, 99 - horizon))

    # Only inspect the generated tables for the large horizons.
    big = invariant(891, 4001, 331, 10**15, 10**15-1)
    alternate = generate(892, 4001, 331, 10**15)
    validate(alternate, 4001, 331, 10**15)
    assert all(a != b for a, b in zip(big, alternate))
    assert min(big[1]) < 0 < max(big[1])
    assert len(set(big[0])) < len(big[0])
    assert len({x for x, _ in big[2]}) > 1 and len({k for _, k in big[2]}) > 1


if __name__ == "__main__":
    main()
