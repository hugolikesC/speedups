"""Verify type, size, reproducibility and the reporting calendar."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def record(value, width):
    assert type(value) is tuple and len(value) == width
    assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in value)


def validate(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, q)
    rows, requests = result
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q

    # Recover day boundaries independently from resets of the admission clock.
    day_index = {0: 0}
    previous = 600
    late_days = []
    for position, row in enumerate(rows):
        record(row, 2)
        minute, size = row
        assert 600 <= minute < 1260 and minute % 15 == 0
        assert 1 <= size <= 6 or (12 <= size <= 30 and minute < 720)
        if minute < previous:
            assert minute == 600 and previous in (1065, 1245)
            if previous == 1245:
                late_days.append(len(day_index) - 1)
            day_index[position] = len(day_index)
        else:
            assert minute - previous in (0, 15)
        previous = minute
    assert rows[0][0] == 600
    assert all(b - a == 7 for a, b in zip(late_days, late_days[1:]))
    day_index[n] = len(day_index)

    for request in requests:
        record(request, 4)
        left, right, lo, hi = request
        assert 0 <= left < right <= n
        assert left in day_index and right in day_index
        first, end = day_index[left], day_index[right]
        assert any(first == max(0, end - span) for span in (1, 7, 28))
        assert 600 <= lo < hi <= 1260 and lo % 15 == hi % 15 == 0

    return result


def main():
    for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700), (5500, 93)):
        results = tuple(validate(seed, n, q) for seed in (0, 71, 292, -914))
        if n >= 127:
            assert len({rows for rows, _ in results}) == len(results)
            assert len({requests for _, requests in results}) == len(results)
    for n, q in ((0, 1), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError("Expected invalid dimensions to be rejected")
    print("Checks passed")


if __name__ == "__main__":
    main()
