"""Check the synthetic schedule, workday boundaries and complete labels."""

from datetime import date, datetime, timedelta

import application


LIMIT = 10**15
EPOCH = datetime(2000, 1, 1)
OPEN = 6 * 3600 * 10**6
DAY = 24 * 3600 * 10**6
WEEKDAYS = tuple("Mon Tue Wed Thu Fri Sat Sun".split())
MONTHS = tuple("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())


def printable(text, limit):
    assert type(text) is str and 1 <= len(text) <= limit
    assert text.isascii() and text.isprintable()


def independent(item):
    instant = EPOCH + timedelta(microseconds=item)
    day = instant.date()
    if instant.hour < 6:
        day -= timedelta(days=1)
    # ISO week one contains the first Thursday of the ISO year.
    weekday = day.weekday()
    thursday = day + timedelta(days=3 - weekday)
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    title = "%s %02d %s %d (%d-W%02d)" % (
        WEEKDAYS[weekday], day.day, MONTHS[day.month - 1], day.year, year, week)
    return day.toordinal(), title


def check_batch(items, verify_dates=False):
    assert type(items) is tuple
    assert all(type(x) is int and 0 <= x <= LIMIT for x in items)
    days = tuple(map(application.prepare, items))
    assert all(type(x) is int and 0 <= x <= LIMIT for x in days)
    direct = tuple(map(application.finish, days))
    result = application.fast(items)
    assert type(result) is tuple and result == direct
    for i, text in enumerate(result):
        printable(direct[i], 120)
        printable(text, 120)
        if verify_dates:
            assert (days[i], text) == independent(items[i])
    return days


def examples():
    title = application.label()
    printable(title, 60)
    assert "|" not in title
    cases = (
        (0, 730119, "Fri 31 Dec 1999 (1999-W52)"),
        (OPEN - 1, 730119, "Fri 31 Dec 1999 (1999-W52)"),
        (OPEN, 730120, "Sat 01 Jan 2000 (1999-W52)"),
        (2 * DAY + OPEN, 730122, "Mon 03 Jan 2000 (2000-W01)"),
        (59 * DAY + OPEN, 730179, "Tue 29 Feb 2000 (2000-W09)"),
        (7671 * DAY + OPEN, 737791, "Fri 01 Jan 2021 (2020-W53)"),
        (9130 * DAY + OPEN, 739250, "Mon 30 Dec 2024 (2025-W01)"),
    )
    for item, day, text in cases:
        assert application.prepare(item) == day
        assert application.finish(day) == text
    batch = tuple(item for item, _, _ in cases)
    assert application.fast(batch) == tuple(text for _, _, text in cases)
    check_batch((), True)
    check_batch((LIMIT, *batch, OPEN, LIMIT - 1, 0), True)


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    assert pool == application.make(seed, 8192, 8192)
    assert len(pool) == len(set(pool)) == 8192
    classes = check_batch(pool)
    assert len(set(classes)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (10, 3), (129, 17),
                 (8192, 1), (8192, 127), (8192, 8191)):
        items = application.make(seed, n, k)
        assert items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        days = check_batch(items)
        assert len(set(days)) == k
        if k:
            assert days == tuple(classes[i % k] for i in range(n))
        if k == 127:
            check_batch(items[1::2] + items[::2])
    check_batch(pool[::-1])
    return pool


def boundaries():
    # Cover every reachable change of workday, including ISO year rollovers.
    openings = range(OPEN, LIMIT + 1, DAY)
    for start in range(0, len(openings), 2048):
        group = openings[start:start + 2048]
        check_batch(tuple(t for opening in group for t in (opening - 1, opening)), True)


def main():
    examples()
    a = generated(1)
    b = generated(2)
    assert a != b
    mixed = a[:230] + b[310:19:-1] + a[8:90] + (b[0],) * 7
    check_batch(mixed, True)
    check_batch(mixed[::-1], True)
    boundaries()


if __name__ == "__main__":
    main()
