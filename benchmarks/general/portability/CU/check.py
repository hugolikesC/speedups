"""Standalone differential checks for weather card previews."""

from fractions import Fraction
from itertools import product
from math import floor

from workload import cases, compute, special


MISSING = -9999


def nearest(x):
    return floor(x + Fraction(1, 2))


def reference(row):
    mode, gust, daily, us, now, low, high, mean, peak, hour, day = row
    t = (now, low, high)[mode]
    w = peak if gust else mean
    r = day if daily else hour
    if t != MISSING and us:
        fahrenheit = Fraction(t, 10) * 9 / 5 + 32
        t = nearest(fahrenheit * 10)
    if w != MISSING:
        metres_per_hour = Fraction(w, 10) * 3600
        unit_length = Fraction(1609344, 1000) if us else 1000
        w = nearest(metres_per_hour / unit_length)
    if r != MISSING and us:
        inches = Fraction(r, 10) / Fraction(254, 10)
        r = nearest(inches * 100)
    return t, w, r


def verify(job):
    assert type(job) is tuple
    rows, requests = job
    assert type(requests) is tuple and requests == ()
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 11
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        assert row[0] in (0, 1, 2) and all(x in (0, 1) for x in row[1:4])
        assert all(x == MISSING or -800 <= x <= 600 for x in row[4:7])
        assert all(x == MISSING or 0 <= x <= 1000 for x in row[7:9])
        assert all(x == MISSING or 0 <= x <= 20000 for x in row[9:])
        for a, b in ((5, 4), (4, 6), (5, 6), (7, 8), (9, 10)):
            assert MISSING in (row[a], row[b]) or row[a] <= row[b]

    expected = tuple(map(reference, rows))
    actual = special(rows, requests)
    for output in (actual, tuple(map(compute, rows)), special(rows[::-1], ())[::-1]):
        assert type(output) is tuple and output == expected
        for answer in output:
            assert type(answer) is tuple and len(answer) == 3
            assert all(type(x) is int for x in answer)
    return actual, expected


def check():
    sample = (100, -400, 300, 100, 250, 254, 508)
    assert compute((0, 0, 0, 0) + sample) == (100, 36, 254)
    assert compute((0, 0, 0, 1) + sample) == (500, 22, 100)
    assert compute((1, 1, 1, 1) + sample) == (-400, 56, 200)
    reports = (
        sample, (0,) * 7, (MISSING,) * 7,
        (-1, -800, 600, 0, 1000, 1, 20000),
        (MISSING, -401, -399, 2, MISSING, MISSING, 2),
        (4, MISSING, 9, MISSING, 11, 0, MISSING),
        (-3, -4, MISSING, 1, 3, 2, 4),
    )
    rows = tuple(control + report for control in product(range(3), range(2),
                 range(2), range(2)) for report in reports)
    saved = [verify((rows, ()))]
    first, second = cases(1), cases(2)
    for seed, data in ((1, first), (2, second)):
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        live, archive = data["ordinary"][0], data["adverse"][0]
        assert len(live) == len(archive) == 16 * 18
        assert live[:16] == archive[:16] and live != archive
        for i in range(0, len(live), 16):
            options = live[i][:4]
            assert all(row[:4] == options for row in live[i:i+16] + archive[i:i+16])
            if i:
                assert sum(x != y for x, y in zip(options, live[i-16][:4])) == 1
        for name, job in data.items():
            assert first[name] != second[name]
            saved.append(verify(job))
        assert data == cases(seed)
    assert all(answer == expected for answer, expected in saved)
    print("OK")


if __name__ == "__main__":
    check()
