"""Deterministic checks for ticket allocation, week labels and time rollover."""

from datetime import date, timedelta

import application


def reference(item):
    # Read the printed fields rather than using arithmetic on the ticket ID.
    digits = f"{item:015d}"
    day = date(int(digits[:4]), int(digits[4:6]), int(digits[6:8]))
    weekday = day.weekday()
    name = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[weekday]
    # ISO weeks belong to the year containing their Thursday.
    thursday = day + timedelta(days=3 - weekday)
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    start = 15 * int(digits[8:10])
    finish = start + 15 * int(digits[10])
    sh, sm = divmod(start, 60)
    eh, em = divmod(finish % 1440, 60)
    text = f"{year:04d}-W{week:02d} {name} {day.isoformat()} {sh:02d}:{sm:02d}-{eh:02d}:{em:02d}"
    return text + (" (+1 day)" if finish >= 1440 else "")


def check_batch(items, expected=None):
    result = application.fast(items)
    direct = tuple(map(application.finish, map(application.prepare, items)))
    if expected is not None:
        assert direct == expected
    assert type(result) is tuple and result == direct
    for values in (direct, result):
        assert all(type(x) is str and x.isascii() and x.isprintable()
                   and 1 <= len(x) <= 120 for x in values)


def hand_checks():
    cases = (
        (202402299540017, b"20240229954", "2024-W09 Thu 2024-02-29 23:45-00:45 (+1 day)"),
        (202101010010001, b"20210101001", "2020-W53 Fri 2021-01-01 00:00-00:15"),
        (201912303840512, b"20191230384", "2020-W01 Mon 2019-12-30 09:30-10:30"),
        (202312319240008, b"20231231924", "2023-W52 Sun 2023-12-31 23:00-00:00 (+1 day)"),
        (202402299540999, b"20240229954", "2024-W09 Thu 2024-02-29 23:45-00:45 (+1 day)"),
    )
    for item, code, answer in cases:
        assert application.prepare(item) == code
        assert application.finish(code) == answer == reference(item)
    check_batch(tuple(c[0] for c in cases), tuple(c[2] for c in cases))
    check_batch((), ())

    all_windows = tuple(int(f"20240229{slot:02d}{length}0001")
                        for slot in range(96) for length in range(1, 10))
    check_batch(all_windows, tuple(map(reference, all_windows)))
    # Give each window a different date as well, crossing a non-leap century.
    distinct = []
    for i, ticket in enumerate(all_windows):
        day = date(2099, 1, 1) + timedelta(days=i)
        distinct.append(int(day.isoformat().replace("-", "") + str(ticket)[8:]))
    check_batch(tuple(reversed(distinct)), tuple(map(reference, reversed(distinct))))


def generated(seed):
    full = application.make(seed, 8192, 8192)
    canonical = tuple(map(application.prepare, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (193, 96),
                 (1025, 511), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len({x % 10_000 for x in items}) == n
        codes = tuple(map(application.prepare, items))
        assert all(type(x) is bytes and len(x) == 11 and x.isdigit() for x in codes)
        assert all(0 <= int(x[8:10]) <= 95 and 1 <= int(x[10:]) <= 9 for x in codes)
        assert len(set(codes)) == k
        assert codes == tuple(canonical[i % k] for i in range(n))
        assert codes == tuple(f"{x:015d}"[:11].encode("ascii") for x in items)
        check_batch(items, tuple(map(reference, items)))
        check_batch(items[1::2][::-1] + items[::2])
    return full


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand_checks()
    left, right = generated(1), generated(2)
    assert left != right
    mixed = left[::13] + right[::-19] + left[:11] * 3
    check_batch(mixed, tuple(map(reference, mixed)))
    check_batch((right[-1],) * 17)
    check_batch(mixed[::-1])


if __name__ == "__main__":
    main()
