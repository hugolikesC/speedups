"""Check the catalogue encoding, display arithmetic and batch equivalence."""

import application


def check_results(items, expected):
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for direct, batched in zip(expected, actual):
        assert type(direct) is type(batched) is str
        assert 1 <= len(direct) <= 120 and direct.isascii() and direct.isprintable()


def check_batch(items):
    check_results(items, tuple(map(application.finish, map(application.prepare, items))))


def hand():
    # 120 * 80 - 115 * 75 = 975 square millimetres.
    cases = (
        (120_080_500_017, b"1200805",
         "120 x 80 mm, wall 2.5 mm, opening 115 x 75 mm, area 975 mm2"),
        (10_012_100_042, b"0100121",
         "10 x 12 mm, wall 0.5 mm, opening 9 x 11 mm, area 21 mm2"),
        (50_050_400_001, b"0500504",
         "50 x 50 mm, wall 2.0 mm, opening 46 x 46 mm, area 384 mm2"),
        (999_999_999_999, b"9999999",
         "999 x 999 mm, wall 4.5 mm, opening 990 x 990 mm, area 17901 mm2"),
    )
    for item, code, label in cases:
        key = application.prepare(item)
        assert type(key) is bytes and key == code
        assert application.finish(key) == label
    check_results(tuple(row[0] for row in cases), tuple(row[2] for row in cases))
    check_results((120_080_599_999, 120_080_500_017) * 3, (cases[0][2],) * 6)
    check_results((), ())


def generation(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 32), (129, 17),
                 (257, 3), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len({x % 100000 for x in items}) == n

        keys = tuple(map(application.prepare, items))
        assert len(set(keys)) == k
        for i, key in enumerate(keys):
            assert type(key) is bytes and key == f"{items[i]:012d}"[:7].encode("ascii")
            assert key == reference[i % k]
            assert 0 < int(key[6:]) < min(int(key[:3]), int(key[3:6]))
        expected = tuple(map(application.finish, keys))
        check_results(items, expected)
        check_results(items[::2] + items[1::2][::-1], expected[::2] + expected[1::2][::-1])
    return pool


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand()
    a, b = generation(1), generation(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    check_batch(a[::3] + b[5::2] + a[-1::-7])
    check_batch((a[4], b[90], a[4], b[7], b[90]) * 29)
    check_batch((b[-1],) * 97)
    check_batch(application.make(1, 129, 17) + application.make(2, 129, 17)[::-1])


if __name__ == "__main__":
    main()
