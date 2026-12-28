"""Independent schedule checks and first-batch equivalence tests."""

import application


def expected(stamp):
    # Count service days from 03:00 on the Sunday before the epoch.
    days, offset = divmod(stamp + 21 * 3600, 86400)
    day = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")[days % 7]
    hour, minute = divmod(offset // 60, 60)
    return "%s %02d:%02d" % (day, hour + 3, minute)


def compare(items):
    exact = tuple(map(expected, items))
    direct = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == direct == exact
    for row in (direct, result):
        assert all(type(value) is str and len(value) <= 128 for value in row)


def hand():
    cases = ((0, "Sun 24:00"), (60, "Sun 24:01"), (10799, "Sun 26:59"),
             (10800, "Mon 03:00"), (86399, "Mon 23:59"), (86400, "Mon 24:00"),
             (97200, "Tue 03:00"), (604800, "Sun 24:00"), (10**12, "Mon 25:46"))
    for t, answer in cases:
        assert application.convert(t) == answer
        assert application.fast((t,)) == (answer,)
    compare(())
    compare(tuple(t for t, _ in cases))
    compare((10799,) * 512)
    # All service hours, including the negative offset before Monday 03:00.
    boundaries = tuple(3600 * h + sec for h in range(168) for sec in (0, 59, 60, 3599))
    compare(boundaries[:100])
    compare(boundaries)
    compare((0,) * 24 + boundaries + (0,))


def generated():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    for n in (0, 1, 2, 23, 24, 25, 100, 167, 168, 169, 8192):
        one = application.unique(1, n)
        two = application.unique(2, n)
        if n:
            assert one != two
        for seed, items in ((1, one), (2, two)):
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(t) is int and 0 <= t <= 10**12 for t in items)
            assert application.unique(seed, n) == items
            compare(items)
        compare(one[::-1])
        compare(two[::2] + one[1::2])
    compare(one[:5] * 20 + two[:2])
    compare(two[:8] * 5 + one[:80])
    compare(two[:50] * 4 + one[:6] * 3)
    compare(one[::5] + one[::5] + two[:4])
    compare(two[:10] * 4 + one[::7])


if __name__ == "__main__":
    hand()
    generated()
