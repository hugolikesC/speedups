"""Compare each label with a fixed-offset calendar calculation."""

from datetime import datetime, timedelta, timezone

import application


def _pack(day, hour, minute, elapsed, origin_minutes, destination_minutes):
    departure = (day * 24 + hour) * 60 + minute
    trip = departure * 2048 + elapsed
    trip = trip * 128 + (origin_minutes + 720) // 15
    return trip * 128 + (destination_minutes + 720) // 15


def _calendar(item):
    code, end = divmod(item, 128)
    code, start = divmod(code, 128)
    departure, duration = divmod(code, 2048)
    assert 0 <= departure < 10080 and 1 <= duration < 2048
    assert 0 <= start <= 104 and 0 <= end <= 104
    here = timezone(timedelta(minutes=15 * start - 720))
    there = timezone(timedelta(minutes=15 * end - 720))
    monday = datetime(2000, 1, 3, tzinfo=here)
    leave = monday + timedelta(minutes=departure)
    arrive = (leave + timedelta(minutes=duration)).astimezone(there)
    day = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[arrive.weekday()]
    return day + " " + arrive.time().isoformat(timespec="minutes")


def _check(items, expected=None):
    given = tuple(map(application.convert, items))
    if expected is not None:
        assert given == expected
    batch = application.fast(items)
    assert type(batch) is tuple and batch == given
    for values in (given, batch):
        assert all(type(x) is str and len(x) <= 128 for x in values)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand = (
        (989232, "Mon 01:00"),
        (_pack(0, 8, 55, 70, 0, 0), "Mon 10:05"),
        (_pack(6, 23, 45, 60, 0, 60), "Mon 01:45"),
        (_pack(0, 0, 10, 90, 345, 0), "Sun 19:55"),
        (_pack(5, 22, 30, 360, -720, 840), "Mon 06:30"),
        (_pack(1, 0, 0, 120, 840, -720), "Mon 00:00"),
        (_pack(4, 13, 5, 185, -210, 570), "Sat 05:10"),
        (_pack(6, 23, 59, 2047, -720, 840), "Wed 12:06"),
    )
    legs, labels = zip(*hand)
    assert tuple(map(_calendar, legs)) == labels
    _check(legs, labels)
    _check((), ())
    _check(legs * 40, labels * 40)
    _check((legs[0],) * 300, (labels[0],) * 300)

    large = []
    for seed in (1, 2):
        for n in (0, 1, 9, 15, 16, 69, 127, 128, 249, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert application.unique(seed, n) == items
            _check(items, tuple(map(_calendar, items)))
        large.append(items)

    a, b = large
    assert a != b
    _check(a[1::2][::-1] + a[::2])
    _check(legs + b[::17] + a[::7] + legs[::-1])
    _check((a[0],) + a[:700] + b[::70] + a[60:180])
    _check((a[0], b[0], a[0], legs[2]) * 93 + (b[-1],))
    _check(b[:150] + (a[-1],) * 90 + a[::100])
    print("Passed fixed-offset calendar, hand labels, permutations and mixed batches.")


if __name__ == "__main__":
    main()
