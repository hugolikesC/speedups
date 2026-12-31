"""Validate route construction and compare exact walk answers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _round, direct, generate


def validate(case, n, m, horizon):
    assert type(case) is tuple and len(case) == 3
    nxt, cost, queries = case
    assert all(type(part) is tuple for part in case)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and 0 < x <= 1000000 for x in cost)
    if n > 1:
        assert all(i != x for i, x in enumerate(nxt))
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon


def replay(nxt, cost, queries):
    tasks = tuple(zip(cost, nxt))
    answers = []
    for start, remaining in queries:
        durations = []
        while remaining:
            elapsed, start = tasks[start]
            durations.append(elapsed)
            remaining -= 1
        answers.append((start, sum(durations)))
    return tuple(answers)


def hand_cases():
    # A two-room reset takes 210 + 190 seconds to reach the closet.
    # A full circuit takes another 60 + 30 + 50 seconds.
    nxt = (1, 2, 0, 4, 0)
    cost = (60, 30, 50, 210, 190)
    queries = ((3, 0), (3, 2), (3, 5), (2, 4), (3, 2), (0, 1))
    expected = ((3, 0), (0, 400), (0, 540), (0, 190), (0, 400), (1, 60))
    assert direct(nxt, cost, queries) == expected
    assert direct((0,), (-5,), ((0, 3), (0, 0))) == ((0, -15), (0, 0))
    assert _round(5, 3) == [0, 1, 2, 3, 5, 4]
    for width in range(4, 13):
        for count in range(3 * width + 1):
            order = _round(count, width)
            assert order[0] == 0 and sorted(order) == list(range(count + 1))
            for pos in range(count):
                row, col = divmod(pos, width)
                last = min((row + 1) * width, count)
                assert order[pos + 1] == (last - col if row % 2 else pos + 1)


def check():
    hand_cases()
    sizes = (1, 2, 3, 4, 7, 12, 23, 24, 31, 32, 53, 112, 188, 229, 407)
    for seed in (-17, 0, 1, 7, 610, 2**64 - 1):
        for i, n in enumerate(sizes):
            for j, horizon in enumerate((0, 1, 9, 48)):
                m = (seed + i * 3 + j * 5) % 14
                case = generate(seed, n, m, horizon)
                validate(case, n, m, horizon)
                assert case == generate(seed, n, m, horizon)
                actual = direct(*case)
                assert type(actual) is tuple and len(actual) == m
                assert all(type(p) is tuple and len(p) == 2
                           and all(type(v) is int for v in p) for p in actual)
                assert actual == replay(*case)

                long_case = generate(seed, n, m, 10**15)
                validate(long_case, n, m, 10**15)
                assert long_case[:2] == case[:2]
                assert [a for a, _ in long_case[2]] == [a for a, _ in case[2]]

    a = generate(1, 1536, 128, 10**15)
    b = generate(2, 1536, 128, 10**15)
    for case in (a, b):
        validate(case, 1536, 128, 10**15)
        assert len(set(case[0])) < 1536
        assert len({s for s, _ in case[2]}) > 1
        assert len({k for _, k in case[2]}) > 1
    assert all(x != y for x, y in zip(a, b))


if __name__ == "__main__":
    check()
