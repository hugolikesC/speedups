"""Check signed durations and the structure of synthetic trips."""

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
        a, b, kw = row
        assert 0 <= a <= b <= horizon and -1000000 <= kw <= 1000000


def measured_ticks(horizon, events):
    counts = {}
    for tick in range(horizon):
        load = sum(kw for a, b, kw in events if a <= tick < b)
        counts[load] = counts.get(load, 0) + 1
    return tuple(sorted(counts.items()))


def check():
    # Both cars draw power at ticks 5 and 6. At ticks 7 and 8 the
    # first returns four units while the second still consumes two.
    runs = ((1, 3, 8), (3, 7, 3), (7, 9, -4),
            (5, 7, 6), (7, 11, 2), (11, 13, -3))
    expected = ((-3, 2), (-2, 2), (0, 2), (2, 2), (3, 2), (8, 2), (9, 2))
    assert direct(14, runs) == expected
    assert direct(3, ((0, 3, 7), (0, 3, -7), (1, 1, 12))) == ((0, 3),)

    for seed in (-17, 0, 1, 3, 89, 2**63 + 15):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 11, 15, 38, 84, 173):
            for horizon in (0, 1, 6, 31, 135):
                case = generate(seed, n, horizon)
                validate(case, n, horizon)
                assert case == generate(seed, n, horizon)
                result = direct(*case)
                assert result == measured_ticks(*case)
                assert type(result) is tuple
                assert all(type(pair) is tuple and len(pair) == 2
                           and all(type(x) is int for x in pair) for pair in result)
                assert all(d > 0 for _, d in result)
                assert sum(d for _, d in result) == horizon
                assert sum(k * d for k, d in result) == sum(
                    (b - a) * kw for a, b, kw in case[1])

    n = 1202
    horizon = 10**15
    large = generate(13, n, horizon)
    validate(large, n, horizon)
    assert large == generate(13, n, horizon)
    assert large != generate(14, n, horizon)
    events = large[1]
    prior_stop = 0
    overlap = gap = False
    for i in range(0, n - n % 3, 3):
        (a, b, p), (c, d, q), (e, f, r) = events[i:i + 3]
        assert 0 < a < b == c < d == e < f < horizon
        assert p > 0 > r and q - r == 3 * (p - q) // 4
        assert abs((b - a) - (f - e)) <= 1
        if prior_stop:
            overlap |= a < prior_stop
            gap |= a > prior_stop
        prior_stop = max(prior_stop, f)
    assert overlap and gap
    assert any(kw < 0 for _, _, kw in events[1:n - 2:3])


if __name__ == "__main__":
    check()
