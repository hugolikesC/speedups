"""Test preview load histograms without running a large tick scan."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(case, n, horizon):
    assert type(case) is tuple and len(case) == 2
    ticks, rows = case
    assert type(ticks) is int and ticks == horizon
    assert type(rows) is tuple and len(rows) == n
    for row in rows:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, slots = row
        assert 0 <= a <= b <= horizon
        assert -1000000 <= slots <= 1000000 and slots != 0


def literal(horizon, events):
    counts = {}
    for tick in range(horizon):
        free = sum(load for a, b, load in events if a <= tick < b)
        counts[free] = counts.get(free, 0) + 1
    return tuple(sorted(counts.items()))


def check():
    # At ticks 3 and 4 five requested workers exceed four available.
    # At tick 5 the three-worker job ends and two more slots arrive.
    orders = ((1, 9, 4), (2, 5, -3), (3, 7, -2), (5, 8, 2), (7, 9, -1))
    assert direct(10, orders) == ((-1, 2), (0, 2), (1, 1), (3, 1), (4, 3), (5, 1))
    assert direct(5, ((0, 5, 2), (0, 5, -2), (2, 2, 4))) == ((0, 5),)
    for seed in (-12, 0, 1, 2, 147, 2**63 + 9):
        for n in (0, 1, 2, 5, 13, 23, 24, 35, 40, 90, 121, 157, 256):
            for horizon in (0, 1, 8, 39, 96):
                case = generate(seed, n, horizon)
                validate(case, n, horizon)
                assert generate(seed, n, horizon) == case
                result = direct(*case)
                assert result == literal(*case)
                assert type(result) is tuple
                assert all(type(p) is tuple and len(p) == 2
                           and all(type(v) is int for v in p) for p in result)
                assert all(duration > 0 for _, duration in result)
                assert sum(duration for _, duration in result) == horizon
                assert sum(k * d for k, d in result) == sum(
                    (b - a) * w for a, b, w in case[1])

    horizon = 10**15
    n = 1229
    case = generate(4, n, horizon)
    validate(case, n, horizon)
    assert case == generate(4, n, horizon)
    assert case != generate(5, n, horizon)
    # Coarsening by an integral factor must preserve shared boundaries.
    coarse = tuple((a // 10**12, b // 10**12, w) for a, b, w in case[1])
    assert generate(4, n, 1000) == (1000, coarse)

    left = right = 0
    overlap = gap = False
    for a, b, w in case[1]:
        assert 0 < a < b < horizon
        if w > 0 and b > right:
            if right:
                overlap |= a < right
                gap |= a > right
            left, right = a, b
        else:
            assert left < a < b < right
    assert overlap and gap
    assert {w for _, _, w in case[1] if w < 0} == {-1, -2, -4}


if __name__ == "__main__":
    check()
