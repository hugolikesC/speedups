"""Compare the calendar calculation with an independent per-second count."""

from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def oracle(horizon, events):
    seconds = {}
    for t in range(horizon):
        count = sum(q for a, b, q in events if a <= t < b)
        seconds[count] = seconds.get(count, 0) + 1
    return tuple(sorted(seconds.items()))


def validate(seed, n, horizon):
    case = generate(seed, n, horizon)
    assert type(case) is tuple and len(case) == 2
    h, records = case
    assert type(h) is int and h == horizon
    assert type(records) is tuple and len(records) == n
    assert case == generate(seed, n, horizon)
    for i, row in enumerate(records):
        assert type(row) is tuple and len(row) == 3
        assert all(type(x) is int for x in row)
        a, b, q = row
        assert 0 <= a <= b <= h and b - a <= 60
        assert h == 0 or a < b
        assert 0 < abs(q) <= 48
        if q < 0:
            assert i > 0
            left, right, sold = records[i - 1]
            assert (left, right) == (a, b) and -q <= sold
    return case


def small(seed, n, horizon):
    case = validate(seed, n, horizon)
    result = direct(*case)
    assert type(result) is tuple and result == oracle(*case)
    assert all(type(pair) is tuple and len(pair) == 2
               and type(pair[0]) is int and pair[0] >= 0
               and type(pair[1]) is int and pair[1] > 0 for pair in result)
    assert sum(seconds for _, seconds in result) == horizon
    assert sum(q * seconds for q, seconds in result) == sum(
        (b - a) * q for a, b, q in case[1]
    )


def main():
    # Four seconds at 10, two at 13, four at 9, one at 6 and one idle.
    example = ((0, 6, 10), (4, 10, 4), (4, 10, -1), (6, 11, 6))
    assert direct(12, example) == ((0, 1), (6, 1), (9, 4), (10, 4), (13, 2))
    assert direct(9, ((0, 9, 2), (0, 9, -2))) == ((0, 9),)
    assert direct(3, ((0, 2, -1), (2, 3, 1), (3, 3, 4))) == ((-1, 2), (1, 1))
    assert direct(0, ((0, 0, 42),)) == ()

    for h in (0, 1, 5, 6, 7, 14, 15, 16, 29, 30, 31, 60):
        for n in (0, 1, 2, 19):
            small(n - h, n, h)
    rng = Random(405)
    for _ in range(240):
        small(rng.randrange(10**9), rng.randrange(48), rng.randrange(360))

    # No dense allocation for this case.
    h = 10**15
    _, records = validate(75, 1000, h)
    assert records != validate(76, 1000, h)[1]
    assert any(q < 0 for _, _, q in records)
    assert any(a > h // 2 for a, _, _ in records)
    assert any(x[1] == y[0] for x, y in zip(records, records[1:]))
    print("All checks passed.")


if __name__ == "__main__":
    main()
