"""Check the input family, individual stages and complete calendar labels."""

from datetime import date, datetime, timedelta

import application


def _calendar(item):
    # Use calendar weekdays and count Thursdays from January 1 independently.
    stamp = datetime.fromisoformat(item)
    assert stamp.isoformat() == item and stamp.tzinfo is None
    day = stamp.date()
    weekday = day.weekday()
    monday = day + timedelta(days=7 - weekday if weekday >= 5 else -weekday)
    thursday = monday + timedelta(days=3)
    friday = monday + timedelta(days=4)
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    return (day - date.min).days + 1, f"{year:04d}-W{week:02d} ({monday} to {friday})"


def _ascii(text):
    assert type(text) is str and 1 <= len(text) <= 120
    assert text.isascii() and text.isprintable()


def _compare(items, expected=None):
    reference = tuple(map(application.finish, map(application.prepare, items)))
    if expected is not None:
        assert reference == expected
    result = application.fast(items)
    assert type(result) is tuple and len(result) == len(items)
    assert result == reference
    for value in result:
        _ascii(value)


def _hand():
    cases = (
        ("2000-01-01T00:00:00", 730120, "2000-W01 (2000-01-03 to 2000-01-07)"),
        ("2021-01-01T23:59:59", 737791, "2020-W53 (2020-12-28 to 2021-01-01)"),
        ("2021-01-02T00:00:00", 737792, "2021-W01 (2021-01-04 to 2021-01-08)"),
        ("2024-02-29T08:12:00", 738945, "2024-W09 (2024-02-26 to 2024-03-01)"),
        ("2024-12-28T16:45:00", 739248, "2025-W01 (2024-12-30 to 2025-01-03)"),
        ("2024-12-29T23:59:59", 739249, "2025-W01 (2024-12-30 to 2025-01-03)"),
        ("2024-12-30T00:00:00", 739250, "2025-W01 (2024-12-30 to 2025-01-03)"),
    )
    for item, day, text in cases:
        assert _calendar(item) == (day, text)
        assert application.prepare(item) == day
        assert application.finish(day) == text
    _compare(tuple(row[0] for row in cases), tuple(row[2] for row in cases))
    _compare((), ())


def _generated(seed, n, k, pool):
    items = application.make(seed, n, k)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert items == application.make(seed, n, k)
    days = tuple(map(application.prepare, items))
    assert len(set(days)) == k
    expected = []
    for i, (item, day) in enumerate(zip(items, days)):
        _ascii(item)
        assert type(day) is int and 0 <= day <= 10**15
        assert day == pool[i % k]
        civil, text = _calendar(item)
        assert day == civil
        answer = application.finish(day)
        _ascii(answer)
        assert answer == text
        expected.append(text)
    _compare(items, tuple(expected))
    _compare(items[::2] + items[1::2][::-1])
    return items


def main():
    name = application.label()
    _ascii(name)
    assert len(name) <= 60 and "|" not in name
    _hand()
    sizes = ((0, 0), (1, 1), (3, 2), (32, 1), (129, 17), (366, 365),
             (8192, 1), (8192, 127), (8192, 8192))
    samples = []
    for seed in (1, 2):
        pool = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        samples.append([_generated(seed, n, k, pool) for n, k in sizes])
    for first, second in zip(*samples):
        assert not first or first != second
        mixed = first[::3] + second[::-3] + second[:5] * 3 + first[-4:] * 2
        _compare(mixed)
        _compare(mixed[::-1])
    print("PASS")


if __name__ == "__main__":
    main()
