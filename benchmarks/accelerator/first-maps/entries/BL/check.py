"""Check itinerary placement, generation and batch ordering."""

import application


def check_batch(items):
    cells = application.fast(items)
    assert type(cells) is tuple and len(cells) == len(items)
    assert all(type(cell) is int for cell in cells)
    singles = tuple(map(application.convert, items))
    assert all(type(cell) is int for cell in singles)
    assert cells == singles
    for item, cell in zip(items, cells):
        assert 900_000 * cell <= item < 900_000 * (cell + 1)


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    # Just before a boundary, on it, after it and at a full day.
    offsets = (899_999, 900_000, 900_001, 0, 86_400_000, 1_209_599_999, 10**12)
    expected = (0, 1, 1, 0, 96, 1343, 1_111_111)
    assert application.fast(offsets) == expected
    assert tuple(map(application.convert, offsets)) == expected
    check_batch(offsets)
    check_batch(())

    for n in (0, 1, 7, 31, 512, 8192):
        a = application.unique(1, n)
        b = application.unique(2, n)
        if n:
            assert a != b
        for seed, items in ((1, a), (2, b)):
            assert items == application.unique(seed, n)
            assert type(items) is tuple and len(items) == n
            assert len(set(items)) == n
            assert all(type(x) is int and 0 <= x < 1_209_600_000 for x in items)
            check_batch(items)
            check_batch(items[::-1])
        check_batch(a[1::2] + a[::2])
        check_batch(b[::2] + a[::3] + b[::7])
    check_batch((a[-1],) * 8192)
    check_batch((a[0], b[0], a[0], b[-1], a[0]))


if __name__ == "__main__":
    main()
