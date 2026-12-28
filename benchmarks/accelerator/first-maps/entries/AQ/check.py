"""Check catalogue codes, volume boundaries and ordered results."""

import application


def _printed(item):
    digits = str(item).zfill(12)
    title = digits[:6]
    issue = 1 + int(digits[6:10])
    volume = (issue + 7) // 8
    first = issue - (issue - 1) % 8
    return ("J" + title + " V" + str(volume).zfill(4) + " issues "
            + str(first).zfill(5) + "-" + str(first + 7).zfill(5))


def _check(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(s) is str and len(s) <= 128 for s in expected)
    assert all(type(s) is str for s in actual)
    assert actual == expected == tuple(map(_printed, items))


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand = (
        (0, "J000000 V0001 issues 00001-00008"),
        (799, "J000000 V0001 issues 00001-00008"),
        (800, "J000000 V0002 issues 00009-00016"),
        (999_999, "J000000 V1250 issues 09993-10000"),
        (1_000_000, "J000001 V0001 issues 00001-00008"),
        (987_654_321_098, "J987654 V0402 issues 03209-03216"),
        (999_999_999_999, "J999999 V1250 issues 09993-10000"),
    )
    for item, expected in hand:
        assert application.convert(item) == expected
    assert application.fast(tuple(x for x, _ in hand)) == tuple(s for _, s in hand)

    large = []
    for seed in (1, 2):
        for n in (0, 1, 9, 32, 127, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == n
            assert items == application.unique(seed, n)
            assert all(type(i) is int and 0 <= i < 10**12 for i in items)
            assert len(set(items)) == n
            _check(items)
        large.append(items)
    a, b = large
    assert a != b
    _check(a[1::2] + a[::2])
    _check(b[::-1])
    _check(a[:60] + b[80:10:-1] + a[:60] + b[:1] * 100)
    _check((800, 799, 800, 1_000_799, 1_000_800, 799, 0))
    print("PASS")


if __name__ == "__main__":
    main()
