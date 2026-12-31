"""Check the generator's public contract and consistency of score selections."""

import sys
from itertools import accumulate
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def possible_notes():
    for ticks in (120, 160, 240, 480, 720, 960, 1440, 1920):
        for bpm in (60, 72, 84, 90, 96, 108, 120, 132, 144):
            for percent in (*range(45, 66), *range(70, 86), *range(88, 101)):
                whole, rest = divmod(ticks * 600_000 * percent, 480 * bpm)
                yield ticks, whole + int(2 * rest >= 480 * bpm)


def check(seed, n, q, notes):
    output = generate(seed, n, q)
    assert type(output) is tuple and len(output) == 2
    rows, requests = output
    assert type(rows) is tuple and len(rows) == n
    assert type(requests) is tuple and len(requests) == q
    assert output == generate(seed, n, q)
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        assert all(type(x) is int and 0 < x < 2**31 for x in row)
        assert row in notes
    # A complete part fills one bar. Only the last part may be truncated.
    times = (0,) + tuple(accumulate(ticks for ticks, _ in rows))
    for i, (ticks, _) in enumerate(rows):
        assert times[i] % 1920 + ticks <= 1920

    bands = ((0, 240), (240, 480), (480, 960), (960, 1921))
    pending = ()
    for query in requests:
        assert type(query) is tuple and len(query) == 4
        assert all(type(x) is int and -(2**31) <= x < 2**31 for x in query)
        left, right, low, high = query
        assert 0 <= left < right <= n and low < high
        assert times[left] % 1920 == 0
        assert right == n or times[right] % 1920 == 0
        if pending:
            assert query == pending[0]
            pending = pending[1:]
        elif (low, high) == bands[0]:
            pending = tuple((left, right, a, b) for a, b in bands[1:])
        elif (low, high) != (0, 1921):
            assert high == low + 1 and any(rows[i][0] == low for i in range(left, right))
    if q:
        assert generate(seed, n, q - 1) == (rows, requests[:-1])
    return rows


def main():
    notes = frozenset(possible_notes())
    for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700)):
        samples = tuple(check(seed, n, q, notes) for seed in (1, 2, 17, 89))
        if n > 1:
            assert len(set(samples)) == len(samples)
    for n, q in ((0, 1), (1, -1)):
        try:
            generate(1, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("All generator checks passed")


if __name__ == "__main__":
    main()
