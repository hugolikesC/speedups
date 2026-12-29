"""Independent checks of archive records, season labels and batch ordering."""

from datetime import date, timedelta

import application


def check_text(value):
    assert type(value) is str and value.isascii() and value.isprintable()
    assert 1 <= len(value) <= 120


def expected(stamp):
    show = date(int(stamp[4:]), int(stamp[2:4]), int(stamp[:2]))
    end = show.year + (show >= date(show.year, 9, 1))
    season = str(end - 1) + "/" + str(end)[-2:]
    # 1 January 2000 was a Saturday. Use elapsed days as a separate check.
    names = ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri")
    weekday = names[(show - date(2000, 1, 1)).days % 7]
    return " ".join((season, show.isoformat(), weekday))


def compare(records):
    singles = tuple(map(application.finish, map(application.prepare, records)))
    batch = application.fast(records)
    assert type(batch) is tuple and batch == singles
    for record, one, many in zip(records, singles, batch):
        check_text(one)
        check_text(many)
        assert one == expected(record[:8])
    return batch


def hand_checks():
    cases = (
        ("01092023", 1092023, "2023/24 2023-09-01 Fri"),
        ("31082023", 31082023, "2022/23 2023-08-31 Thu"),
        ("01012000", 1012000, "1999/00 2000-01-01 Sat"),
        ("29022000", 29022000, "1999/00 2000-02-29 Tue"),
        ("01022000", 1022000, "1999/00 2000-02-01 Tue"),
        ("29022024", 29022024, "2023/24 2024-02-29 Thu"),
    )
    records = tuple(f"{stamp} scan-{i:010d}" for i, (stamp, _, _) in enumerate(cases))
    assert tuple(map(application.prepare, records)) == tuple(c[1] for c in cases)
    assert compare(records) == tuple(c[2] for c in cases)
    assert compare(()) == ()
    compare(records[::-1] + records * 3)


def check_generation(seed):
    pool = application.make(seed, 8192, 8192)
    values = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (258, 257),
                 (513, 41), (8192, 1), (8192, 127), (8192, 8192)):
        records = application.make(seed, n, k)
        assert type(records) is tuple and len(records) == len(set(records)) == n
        assert records == application.make(seed, n, k)
        assert len({item[9:] for item in records}) == n
        prepared = tuple(map(application.prepare, records))
        assert len(set(prepared)) == k
        for i, (item, value) in enumerate(zip(records, prepared)):
            check_text(item)
            assert item[:8].isdigit() and item[8:14] == " scan-"
            assert item[14:].isdigit() and len(item[14:]) == 10
            assert type(value) is int and 0 <= value <= 10**15
            assert value == int(item[:8]) == values[i % k]
        compare(records)
        compare(records[1::2] + records[::2])
    return pool


def main():
    title = application.label()
    check_text(title)
    assert len(title) <= 60 and "|" not in title
    hand_checks()
    a, b = check_generation(1), check_generation(2)
    assert a != b
    mixed = a[::41] + b[::-29] + a[::41]
    compare(mixed[::-1])
    compare(mixed * 2)
    # Include years outside the generated archive, with century boundaries.
    extra = []
    for year in (1900, 2000, 2100, 2400):
        show = date(year, 1, 1)
        while show.year == year:
            stamp = f"{show.day:02d}{show.month:02d}{year}"
            extra.append(f"{stamp} scan-{len(extra):010d}")
            show += timedelta(days=1)
    labels = compare(tuple(extra))
    assert tuple(sorted(labels)) == labels
    print("Archive checks passed")


if __name__ == "__main__":
    main()
