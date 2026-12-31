"""Verify board geometry, score rules, query batches and literal walks."""

import os
import sys
from math import isqrt

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def reference(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        route = [start]
        for _ in range(steps):
            route.append(nxt[route[-1]])
        answers.append((route[-1], sum(cost[square] for square in route[:-1])))
    return tuple(answers)


def validate(batch, n, m, horizon):
    assert type(batch) is tuple and len(batch) == 3
    assert all(type(field) is tuple for field in batch)
    nxt, cost, queries = batch
    assert len(nxt) == len(cost) == n and len(queries) == m
    width = isqrt(n)
    fog = {}
    headings = {}
    for x, (y, score) in enumerate(zip(nxt, cost)):
        assert type(y) is int and 0 <= y < n
        assert type(score) is int and -10**6 <= score <= 10**6
        row, col = divmod(x, width)
        other, dest = divmod(y, width)
        assert abs(row - other) + abs(col - dest) == int(n > 1)
        crossing = row != other or n == 1
        if not crossing:
            direction = dest - col
            initial = direction if row % 2 == 0 else -direction
            assert headings.setdefault("first", initial) == initial
        net_light = score + (3 if crossing else 1)
        possible = [f for f in (0, 1) if net_light + f in (0, 2, 5)]
        assert len(possible) == 1
        assert fog.setdefault(row, possible[0]) == possible[0]
    if m:
        assert queries[0][1] == horizon
    for q in queries:
        assert type(q) is tuple and len(q) == 2
        start, steps = q
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon


def hand_example():
    # Clockwise around four squares, one lap earns 1 - 3 - 1 + 2 = -1.
    nxt, cost = (1, 3, 0, 2), (1, -3, 2, -1)
    qs = ((0, 0), (0, 1), (0, 2), (0, 4), (3, 3), (2, 5), (0, 2))
    expected = ((0, 0), (1, 1), (3, -2), (0, -1), (1, 2), (0, 1), (3, -2))
    assert direct(nxt, cost, qs) == expected == reference(nxt, cost, qs)


def main():
    hand_example()
    sizes = (1, 2, 3, 4, 5, 7, 8, 9, 10, 15, 16, 17, 24, 25, 26, 47,
             72, 81, 97, 143, 165, 169, 201, 257, 289, 303)
    count = 0
    for j, horizon in enumerate((0, 1, 2, 3, 5, 8, 13, 21, 31, 40)):
        for i, n in enumerate(sizes):
            seed = 1301 * j + i - 2704
            m = (5 * i + 3 * j) % 29
            batch = generate(seed, n, m, horizon)
            validate(batch, n, m, horizon)
            answers = direct(*batch)
            assert type(answers) is tuple and len(answers) == m
            assert all(type(pair) is tuple and len(pair) == 2 and
                       all(type(z) is int for z in pair) for pair in answers)
            assert answers == reference(*batch)
            assert batch == generate(seed, n, m, horizon)

            # Only construct and inspect the long-horizon requests.
            large = generate(seed, n, m, 10**15)
            validate(large, n, m, 10**15)
            assert batch[:2] == large[:2]
            assert tuple(q[0] for q in batch[2]) == tuple(q[0] for q in large[2])
            count += 1
    one = generate(2, 576, 24, 77)
    two = generate(33, 576, 24, 77)
    assert all(a != b for a, b in zip(one, two))
    assert count >= 180
    print(count, "small boards and their large-horizon variants passed")


if __name__ == "__main__":
    main()
