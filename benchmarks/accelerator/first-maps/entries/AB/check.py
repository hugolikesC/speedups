"""Check tile boundaries, marker generation and ordering."""

import application as app


def check_batch(items):
    expected = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == expected
    for marker, tile, scalar in zip(items, actual, expected):
        assert type(tile) is int and type(scalar) is int
        assert 0 <= tile < 2**62
        assert tile * 65_536 <= marker < (tile + 1) * 65_536


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title

    markers = (0, 65_535, 65_536, 65_537, 131_071, 131_072, 2**32, 10**12)
    expected = (0, 0, 1, 1, 1, 2, 65_536, 15_258_789)
    assert tuple(map(app.convert, markers)) == expected
    assert app.fast(markers) == expected
    check_batch(markers)
    check_batch(())
    check_batch((65_536,) * 90)

    for n in (0, 1, 7, 64, 8192):
        left, right = app.unique(1, n), app.unique(2, n)
        if n:
            assert left != right
        for seed, items in ((1, left), (2, right)):
            assert type(items) is tuple and len(items) == n
            assert items == app.unique(seed, n)
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert len(set(items)) == n
            check_batch(items)
            check_batch(items[1::2] + items[::2])
        mixed = left[:64] + right[:64][::-1] + left[:64]
        check_batch(mixed)


if __name__ == "__main__":
    main()
