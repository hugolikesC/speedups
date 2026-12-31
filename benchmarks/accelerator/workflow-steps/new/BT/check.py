"""Validate the generator and reconstruct short journeys explicitly."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    assert all(type(part) is tuple for part in data)
    nxt, cost, queries = data
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    assert all(type(c) is int and -1000000 <= c <= 1000000 for c in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def trace(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        route = [start]
        while len(route) <= steps:
            route.append(nxt[route[-1]])
        answers.append((route[-1], sum(cost[i] for i in route[:-1])))
    return tuple(answers)


def check():
    # Stops 5 and 6 share stop 4. One complete round costs 7-4+9-3 = 9.
    # From 5 the first five costs are 6, 2, 7, -4, 9. Stop 3 is next.
    example = ((1, 2, 3, 0, 0, 4, 4, 7), (7, -4, 9, -3, 2, 6, -5, -2),
               ((5, 5), (6, 6), (0, 4), (2, 0), (7, 3), (1, 9), (5, 5)))
    expected = ((3, 20), (0, 6), (0, 9), (2, 0), (7, -6), (2, 14), (3, 20))
    assert direct(*example) == trace(*example) == expected
    assert direct((0,), (4,), ()) == ()

    for seed in (-11, 0, 1, 3, 9, 25, 122):
        for n in (1, 2, 7, 15, 36, 73):
            for horizon in (0, 1, 2, 7, 16, 37):
                m = (seed + n + 3 * horizon) % 14
                data = generate(seed, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                stable = validate(data, n, m, horizon)
                changed = generate(seed, n, m, horizon + 5)
                assert stable == validate(changed, n, m, horizon + 5)
                actual = direct(*data)
                assert type(actual) is tuple and len(actual) == m
                for pair in actual:
                    assert type(pair) is tuple and len(pair) == 2
                    assert type(pair[0]) is type(pair[1]) is int
                assert actual == trace(*data)

    # Large horizons exercise generation and input invariance only.
    for seed in (2, 113):
        huge = generate(seed, 2048, 640, 10**15)
        fixed = validate(huge, 2048, 640, 10**15)
        assert fixed == validate(generate(seed, 2048, 640, 0), 2048, 640, 0)
        nxt, cost, queries = huge
        assert len(set(nxt)) < len(nxt) and min(cost) < 0 < max(cost)
        assert len({start for start, _ in queries}) > 1
        assert len({steps for _, steps in queries}) > 1
    assert generate(2, 90, 12, 9) != generate(113, 90, 12, 9)


if __name__ == "__main__":
    check()
