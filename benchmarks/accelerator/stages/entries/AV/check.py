"""Check ISO labels independently using the week containing each Thursday."""

from datetime import date, datetime, timedelta
from itertools import permutations

import application as app


def independent(item):
    stamp = datetime(1970, 1, 1) + timedelta(seconds=int(item))
    day = stamp.date()
    thursday = day + timedelta(days=3 - day.weekday())
    year = thursday.year
    number = 1 + (thursday - date(year, 1, 1)).days // 7
    return (day - date(1970, 1, 1)).days, "%04d-W%02d" % (year, number)


def compare(rows):
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple and len(actual) == len(rows)
    for a, b in zip(actual, direct):
        assert type(a) is type(b) is str
        assert a == b and len(a) == 8 and a.isascii() and a.isprintable()
    return actual


def manual():
    examples = (
        (b"0", 0, "1970-W01"),
        (b"345599", 3, "1970-W01"),
        (b"345600", 4, "1970-W02"),
        (b"1609459200", 18628, "2020-W53"),
        (b"1609718399", 18630, "2020-W53"),
        (b"1609718400", 18631, "2021-W01"),
        (b"1709164800", 19782, "2024-W09"),
        (b"1735516800", 20087, "2025-W01"),
    )
    for raw, day, label in examples:
        assert independent(raw) == (day, label)
        assert app.prepare(raw) == day and app.finish(day) == label
    rows = tuple(raw for raw, _, _ in examples)
    assert compare(rows) == tuple(label for _, _, label in examples)
    for order in permutations(rows[2:7]):
        compare(order)
    compare(rows[::-1] * 7)
    assert compare(()) == ()


def generated(seed):
    full = app.make(seed, 8192, 8192)
    reference = tuple(independent(row) for row in full)
    assert len({day for day, _ in reference}) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (19, 7), (129, 17), (1025, 1024),
                 (8192, 1), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == app.make(seed, n, k)
        answers = compare(rows)
        days = set()
        for i, row in enumerate(rows):
            assert type(row) is bytes and 1 <= len(row) <= 120 and row.isdigit()
            day = app.prepare(row)
            assert type(day) is int and 0 <= day <= 10**15
            assert (day, answers[i]) == reference[i % k]
            assert day == int(row) // 86400
            days.add(day)
        assert len(days) == k
    compare(full[::2] + full[1::2][::-1])
    return full


def boundaries():
    # Check the first and last second of each date near New Year across
    # one complete Gregorian cycle, including non-leap century years.
    rows = []
    for year in range(2000, 2400):
        january = (date(year, 1, 1) - date(1970, 1, 1)).days
        for shift in range(-4, 4):
            start = (january + shift) * 86400
            rows.extend((b"%d" % start, b"%d" % (start + 86399)))
    rows.append(b"253402300799")
    assert compare(tuple(rows)) == tuple(independent(row)[1] for row in rows)


def main():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    manual()
    a, b = generated(1), generated(2)
    assert a != b
    mixed = a[:222] + b[700:50:-3] + a[:9] * 31 + b[:1] * 100
    compare(mixed)
    compare(mixed[::-1])
    boundaries()
    print("ISO workweek checks passed")


if __name__ == "__main__":
    main()
