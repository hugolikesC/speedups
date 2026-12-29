"""Independent calendar arithmetic and pipeline checks."""

from datetime import date, timedelta

import application


def printable(text):
    assert type(text) is str and 1 <= len(text) <= 120
    assert text.isascii() and text.isprintable()


def daily(ticket):
    """Walk dates and identify the ISO week by its Thursday."""
    text, calendar, duration = ticket.decode("ascii").split("/")
    assert len(calendar) == 7 and set(calendar) <= {"0", "1"} and "1" in calendar
    current = date(*map(int, text.split("-")))
    assert current.isoformat() == text
    remaining = int(duration)
    assert remaining > 0
    first = None
    step = timedelta(days=1)
    while True:
        if calendar[current.weekday()] == "1":
            if first is None:
                first = current
            remaining -= 1
            if remaining == 0:
                break
        current += step
    thursday = current + timedelta(days=3 - current.weekday())
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    return f"{first.isoformat()} to {current.isoformat()} (ISO {year:04d}-W{week:02d})"


def compare(items, expected):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    fast = application.fast(items)
    assert type(fast) is tuple and fast == direct == expected
    for a, b in zip(direct, fast):
        printable(a)
        printable(b)


def hand():
    cases = (
        ("2024-02-28/1111100/3", "2024-02-28 to 2024-03-01 (ISO 2024-W09)"),
        ("2024-12-28/1111100/2", "2024-12-30 to 2024-12-31 (ISO 2025-W01)"),
        ("2020-12-31/1111100/2", "2020-12-31 to 2021-01-01 (ISO 2020-W53)"),
        ("2024-02-28/0000011/3", "2024-03-02 to 2024-03-09 (ISO 2024-W10)"),
        ("2024-02-29/1111111/1", "2024-02-29 to 2024-02-29 (ISO 2024-W09)"),
    )
    for i, (text, label) in enumerate(cases):
        order = f"WO{i:013d}|{text}"
        key = application.prepare(order)
        assert type(key) is bytes and key == text.encode("ascii")
        assert daily(key) == label
        compare((order,) * 3, (label,) * 3)
    compare((), ())


def every_calendar():
    # All nonempty weekly patterns, every release weekday, both sides
    # of the first full week and a longer order.
    records = []
    for value in range(1, 128):
        calendar = f"{value:07b}"
        count = calendar.count("1")
        for day in range(23, 30):
            for workdays in (1, count, count + 1, 20):
                ticket = f"2024-12-{day}/{calendar}/{workdays}"
                records.append(f"WO{len(records):013d}|{ticket}")
    items = tuple(records)
    compare(items, tuple(daily(x.split("|")[1].encode("ascii")) for x in items))


def generated(seed):
    sample = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, sample))
    labels = tuple(map(daily, pool))
    sizes = ((8192, 8192), (8192, 127), (8192, 1), (129, 17), (73, 12),
             (32, 1), (7, 3), (2, 2), (1, 1), (0, 0))
    for n, k in sizes:
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        keys = tuple(map(application.prepare, rows))
        assert len(set(keys)) == k
        for row, key in zip(rows, keys):
            printable(row)
            assert type(key) is bytes and 1 <= len(key) <= 120
            assert key == row.split("|")[1].encode("ascii")
        assert all(key == pool[i % k] for i, key in enumerate(keys))
        expected = tuple(labels[i % k] for i in range(n))
        compare(rows, expected)
        compare(rows[1::2] + rows[::2], expected[1::2] + expected[::2])
    return sample


def main():
    title = application.label()
    printable(title)
    assert len(title) <= 60 and "|" not in title
    hand()
    every_calendar()
    a, b = generated(1), generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    mixed = b[1:400:3] + a[:250] + b[250:0:-1] + a[10:60] + (a[0], b[0]) * 7
    compare(mixed, tuple(daily(x.split("|")[1].encode("ascii")) for x in mixed))


if __name__ == "__main__":
    main()
