"""Check the event schema, matched power reductions and sampled demand."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def verify_job(seed, n, horizon):
    args = generate(seed, n, horizon)
    assert type(args) is tuple and args == generate(seed, n, horizon)
    ticks, records = args
    assert type(ticks) is int and ticks == horizon
    assert type(records) is tuple and len(records) == n
    for i, row in enumerate(records):
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, w = row
        assert 0 <= a <= b <= horizon and -10**6 <= w <= 10**6
        if w < 0:
            assert i > 0
            left, right, power = records[i-1]
            assert left <= a and right == b and 3*w == -2*power
        else:
            assert w in (90, 120, 150)
    if records:
        assert records[0][0] == 0 and max(b for _, b, _ in records) == horizon
    return args


def reference(ticks, records):
    counts = {}
    for t in range(ticks):
        watts = sum(w for a, b, w in records if a <= t < b)
        assert 0 <= watts <= 16 * 150
        counts[watts] = counts.get(watts, 0) + 1
    return tuple(sorted(counts.items()))


def sample(ticks, records):
    result = direct(ticks, records)
    assert type(result) is tuple and result == reference(ticks, records)
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert sum(d for _, d in result) == ticks
    assert sum(w*d for w, d in result) == sum((b-a)*w for a, b, w in records)


def main():
    # Tick loads are 120, 120, 210, 210, 130, 130, 90, 30, 30, 50, 0, 0.
    hand = ((0, 6, 120), (4, 6, -80), (2, 9, 90), (7, 9, -60), (9, 10, 50))
    expected = ((0, 2), (30, 2), (50, 1), (90, 1), (120, 2), (130, 2), (210, 2))
    assert direct(12, hand) == expected == reference(12, hand)
    for i in range(280):
        n = (0, 1, 2, 3, 10, 25, 47, 92)[i % 8]
        ticks = (0, 1, 2, 11, 31, 73, 167)[i % 7]
        sample(*verify_job(i - 127, n, ticks))

    for seed in (-15, 0, 31):
        _, fine = verify_job(seed, 1501, 10**15)
        assert any(w < 0 for _, _, w in fine)
        assert len({w for _, _, w in fine if w > 0}) > 1
        assert all(a < b for a, b, _ in fine)
        _, coarse = verify_job(seed, 1501, 1000)
        scale = 10**12
        assert tuple(((a+scale-1)//scale, (b+scale-1)//scale, w)
                     for a, b, w in fine) == coarse
    assert generate(2, 73, 503) != generate(3, 73, 503)


if __name__ == "__main__":
    main()
