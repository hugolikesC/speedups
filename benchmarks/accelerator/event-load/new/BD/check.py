"""Verify the ticket model and the dense control independently."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def ledger(seed, n, horizon):
    result = generate(seed, n, horizon)
    assert type(result) is tuple and len(result) == 2
    h, records = result
    assert type(h) is int and h == horizon and 0 <= h <= 10**15
    assert type(records) is tuple and len(records) == n <= 200000
    for i, entry in enumerate(records):
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(field) is int for field in entry)
        a, b, amount = entry
        assert 0 <= a <= b <= h and 0 < abs(amount) <= 22
        if amount < 0:
            assert i > 0
            issue, end, size = records[i - 1]
            assert issue <= a <= b == end and size > -amount
    assert generate(seed, n, horizon) == result
    return records


def compare(h, events):
    assert h <= 600
    durations = {}
    for t in range(h):
        total = sum(w for a, b, w in events if a <= t < b)
        durations[total] = durations.get(total, 0) + 1
    result = direct(h, events)
    assert type(result) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 and
               all(type(v) is int for v in pair) for pair in result)
    assert result == tuple(sorted(durations.items()))
    assert sum(d for _, d in result) == h
    assert sum(x * d for x, d in result) == sum((b - a) * w for a, b, w in events)
    return result


def check():
    # Four pairs leave at tick one. Two return at five and two at eight.
    # Another party takes three at exactly eight.
    hand = ((1, 8, 4), (5, 8, -2), (3, 6, 1), (8, 11, 3))
    assert compare(12, hand) == ((0, 2), (2, 2), (3, 4), (4, 2), (5, 2))
    assert compare(8, ((0, 6, -3), (1, 4, 3), (6, 8, -3))) == ((-3, 5), (0, 3))
    assert compare(3, ((1, 3, 2), (1, 3, 2), (0, 0, -8))) == ((0, 1), (4, 2))
    assert compare(0, ledger(7, 11, 0)) == ()
    assert compare(4, ledger(8, 0, 4)) == ((0, 4),)
    for seed in range(256):
        h = seed % 64
        entries = ledger(seed, (seed * 17 + 3) % 57, h)
        assert all(x >= 0 for x, _ in compare(h, entries))
    day = ledger(55, 321, 600)
    assert day != ledger(56, 321, 600)
    assert any(w < 0 for _, _, w in day)
    assert any(w > 5 for _, _, w in day)
    assert all(a < b for a, b, _ in day)
    assert all(x >= 0 for x, _ in compare(600, day))

    # Test the two sides of a day-count change without scanning the horizon.
    for n in (360, 361, 1001):
        big = ledger(123, n, 10**15)
        assert all(0 < a < b < 10**15 for a, b, _ in big)
        assert any(b > 10**15 // 2 for _, b, _ in big)
    print("Rental checks passed")


if __name__ == "__main__":
    check()
