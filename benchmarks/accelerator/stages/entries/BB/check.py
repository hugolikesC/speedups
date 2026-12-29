"""Check work order labels against calendar arithmetic and hand examples."""

from datetime import date, timedelta

import application


def printable(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert all(32 <= c <= 126 for c in value)


def thursday_label(day):
    # The week's Thursday determines the ISO year. The first Thursday of
    # that year falls within the first seven days of January.
    current = date(*map(int, day.split(b"-")))
    thursday = current + timedelta(days=3 - current.weekday())
    jan_first = date(thursday.year, 1, 1)
    number = (thursday - jan_first).days // 7 + 1
    return f"{thursday.year:04d}-W{number:02d}".encode("ascii")


def verify(records):
    expected = tuple(map(application.finish, map(application.prepare, records)))
    actual = application.fast(records)
    assert type(actual) is tuple and len(actual) == len(records)
    assert all(type(value) is bytes for value in expected)
    assert all(type(value) is bytes for value in actual)
    assert actual == expected
    return actual


def hand():
    cases = (
        (b"2021-01-01", b"2020-W53"),
        (b"2021-01-03", b"2020-W53"),
        (b"2021-01-04", b"2021-W01"),
        (b"2024-02-29", b"2024-W09"),
        (b"2024-03-01", b"2024-W09"),
        (b"2024-03-04", b"2024-W10"),
        (b"2024-09-01", b"2024-W35"),  # Sunday on the first day
        (b"2024-09-02", b"2024-W36"),
        (b"2018-12-31", b"2019-W01"),  # Monday on the last day
        (b"0001-01-01", b"0001-W01"),
        (b"9999-12-31", b"9999-W52"),
    )
    records = tuple(day + b"T08:00|WO-%d" % i for i, (day, _) in enumerate(cases))
    for record, (day, expected) in zip(records, cases):
        assert application.prepare(record) == day
        assert application.finish(day) == thursday_label(day) == expected
    assert verify(records) == tuple(expected for _, expected in cases)
    verify(records[::-1] + records + records[:4])
    assert verify(()) == ()


def month_edges():
    # Exercise every weekday at a month edge, including century leap rules.
    rows = []
    for year in (1900, 1999, 2000, 2100):
        for month in range(1, 13):
            first = date(year, month, 1)
            for offset in range(-6, 7):
                day = first + timedelta(days=offset)
                rows.append(day.isoformat().encode("ascii") + b"T16:30|WO-%d" % len(rows))
    batch = tuple(rows[::3] + rows[2::3] + rows[1::3])
    assert verify(batch) == tuple(thursday_label(row[:10]) for row in batch)


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    days = tuple(map(application.prepare, pool))
    assert len(set(days)) == 8192
    reference = tuple(map(thursday_label, days))
    for n, k in ((0, 0), (1, 1), (32, 1), (31, 7), (129, 17), (257, 256),
                 (8192, 127), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        prepared = tuple(map(application.prepare, rows))
        assert len(set(prepared)) == k
        answer = verify(rows)
        for i, (row, day, label) in enumerate(zip(rows, prepared, answer)):
            printable(row)
            printable(day)
            printable(label)
            assert day == row.partition(b"T")[0] == days[i % k]
            assert label == reference[i % k]
        verify(rows[1::2] + rows[::2])
    return pool


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    hand()
    month_edges()
    a, b = generated(1), generated(2)
    assert set(a).isdisjoint(b)
    mixed = a[::13] + b[::-11] + a[::13] + b[:1] * 8
    assert verify(mixed[::-1])[::-1] == verify(mixed)
    print("Work calendar checks passed.")


if __name__ == "__main__":
    main()
