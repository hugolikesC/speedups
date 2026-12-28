"""Check complete batches against a timetable anchored at a known Monday."""

from bisect import bisect_right

import application


def check_batch(items):
    # Sunday 23:05 UTC is Monday 04:35 local. Boarding opens Monday 04:00.
    first_monday = 3 * 86400 + 23 * 3600 + 5 * 60
    boundaries = range(0, 7 * 86400, 15 * 60)
    expected = tuple(bisect_right(boundaries, (x - first_monday) % (7 * 86400)) - 1
                     for x in items)
    basic = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple
    for result in (basic, actual):
        assert all(type(x) is int and 0 <= x < 672 for x in result)
        assert result == expected


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    # Epoch boarding opens Thursday 04:55, the fourth period on day three.
    stamps = (0, 299, 300, 83_099, 83_100, 342_299, 342_300, 343_199,
              343_200, 1_500_000_001)
    answers = (291, 291, 292, 383, 384, 671, 0, 0, 1, 398)
    assert tuple(map(application.convert, stamps)) == answers
    assert application.fast(stamps) == answers
    check_batch(stamps + (10**12,))

    pools = []
    for seed in (1, 2):
        for n in (0, 1, 9, 64, 255, 256, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert items == application.unique(seed, n)
            check_batch(items)
        pools.append(items)
    a, b = pools
    assert a != b
    check_batch(a[::-1])
    check_batch(b[::2] + b[1::2][::-1])
    mixed = a[:13] + b[-9:]
    check_batch(mixed + mixed[::-1])
    check_batch(mixed * 200)
    check_batch((a[0],) * 8192)
    check_batch((a[0],) * 64 + b[:8000])
    check_batch(a[:256] + (b[0],) * 500 + a[:1])
    print("Checked hand answers, boundaries, both 8192-item pools and mixed batches.")


if __name__ == "__main__":
    main()
