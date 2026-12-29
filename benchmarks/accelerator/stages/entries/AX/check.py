"""Check the generated timestamps and both routes to weekly headings."""

from datetime import date, datetime, timedelta

import application


def _texts(values):
    assert type(values) is tuple
    for value in values:
        assert type(value) is str and 1 <= len(value) <= 120
        assert value.isascii() and value.isprintable()


def _reference(item):
    # ISO weeks belong to their Thursday's year. Count Thursdays from January 1.
    instant = datetime.fromisoformat(item)
    assert len(item) == 19 and instant.isoformat() == item
    day = instant.date()
    thursday = day + timedelta(days=3 - day.weekday())
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    half = timedelta(days=3)
    return "%04d-W%02d (%s to %s)" % (year, week, thursday - half, thursday + half)


def _batch(items):
    _texts(items)
    days = tuple(map(application.prepare, items))
    _texts(days)
    assert days == tuple(item.split("T")[0] for item in items)
    direct = tuple(map(application.finish, days))
    fast = application.fast(items)
    _texts(direct)
    _texts(fast)
    assert direct == fast == tuple(map(_reference, items))
    return days


def _examples():
    examples = (
        ("1900-03-01T06:30:00", "1900-W09 (1900-02-26 to 1900-03-04)"),
        ("2000-02-29T06:30:00", "2000-W09 (2000-02-28 to 2000-03-05)"),
        ("2021-01-01T10:45:00", "2020-W53 (2020-12-28 to 2021-01-03)"),
        ("2021-01-03T23:59:59", "2020-W53 (2020-12-28 to 2021-01-03)"),
        ("2021-01-04T00:00:00", "2021-W01 (2021-01-04 to 2021-01-10)"),
        ("2024-02-29T15:12:30", "2024-W09 (2024-02-26 to 2024-03-03)"),
        ("2024-12-30T09:00:00", "2025-W01 (2024-12-30 to 2025-01-05)"),
        ("2025-01-05T18:30:00", "2025-W01 (2024-12-30 to 2025-01-05)"),
    )
    stamps = tuple(item for item, _ in examples)
    answers = tuple(answer for _, answer in examples)
    assert application.prepare(stamps[0]) == "1900-03-01"
    assert application.fast(stamps) == answers
    _batch(stamps)
    _batch(stamps[::-1] + stamps + stamps[:1])


def main():
    name = application.label()
    _texts((name,))
    assert len(name) <= 60 and "|" not in name
    _examples()
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (254, 7), (512, 511),
             (8192, 1), (8192, 127), (8192, 8192))
    pools = []
    for seed in (1, 2):
        full = application.make(seed, 8192, 8192)
        pool = tuple(map(application.prepare, full))
        pools.append(full)
        for n, k in sizes:
            items = application.make(seed, n, k)
            assert items == application.make(seed, n, k)
            assert len(items) == len(set(items)) == n
            days = _batch(items)
            assert len(set(days)) == k
            assert days == tuple(pool[i % k] for i in range(n))
            if n == 129 or k in (127, 8192):
                _batch(items[1::2][::-1] + items[::2])

    left, right = pools
    assert left != right
    mixed = tuple(x for pair in zip(left[::19], right[::-19]) for x in pair)
    _batch(mixed + mixed[:37] + mixed[::-1])
    _batch((left[-1],) * 15)
    sparse = right[::-11]
    _batch(sparse)
    assert len(set(application.fast(sparse))) == len(sparse)


if __name__ == "__main__":
    main()
