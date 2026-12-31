"""Compare the dense calculation with a separate scan at each instant."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked(seed, n, horizon):
    job = generate(seed, n, horizon)
    assert type(job) is tuple and job == generate(seed, n, horizon)
    ticks, events = job
    assert type(ticks) is int and ticks == horizon
    assert type(events) is tuple and len(events) == n
    for entry in events:
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(x) is int for x in entry)
        a, b, gain = entry
        assert 0 <= a <= b <= ticks and 0 < abs(gain) <= 1_000_000
    return job


def literal(horizon, events):
    counts = {}
    for tick in range(horizon):
        net = sum(g for a, b, g in events if a <= tick < b)
        counts[net] = counts.get(net, 0) + 1
    return tuple(sorted(counts.items()))


def verify(horizon, events):
    result = direct(horizon, events)
    assert type(result) is tuple and result == literal(horizon, events)
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert sum(d for _, d in result) == horizon
    assert sum(g*d for g, d in result) == sum((b-a)*g for a, b, g in events)


def main():
    # Gains are 0, -10, -30, -45, -45, -30, 0, 15, 5, 0, 5, 0.
    edits = ((1, 7, -10), (7, 11, 5), (2, 6, -20),
             (3, 5, -15), (6, 8, 10), (9, 10, -5))
    expected = ((-45, 2), (-30, 2), (-10, 1), (0, 4), (5, 2), (15, 1))
    assert direct(12, edits) == literal(12, edits) == expected
    verify(7, ((0, 7, -4), (0, 7, 4), (3, 3, 8)))
    for i in range(280):
        n = (0, 1, 2, 3, 10, 19, 41, 89)[i % 8]
        horizon = (0, 1, 2, 13, 46, 97, 145)[i % 7]
        verify(*checked(131 - i, n, horizon))

    for seed in (-77, 0, 18):
        _, high = checked(seed, 2048, 10**15)
        _, low = checked(seed, 2048, 1000)
        assert min(g for a, b, g in high) < 0 < max(g for a, b, g in high)
        for (a, b, g), (u, v, w) in zip(high, low):
            assert 0 < a < b < 10**15 and g == w
            # Rounding both resolutions can move a boundary by half
            # a coarse tick and half a fine tick in total.
            assert 2*abs(a - u*10**12) <= 10**12+1
            assert 2*abs(b - v*10**12) <= 10**12+1
    assert generate(2, 43, 200) != generate(3, 43, 200)


if __name__ == "__main__":
    main()
