"""Check page boundaries, generated requests and the single-page shortcut."""

import application


def compare(items):
    pages = application.fast(items)
    assert type(pages) is tuple and len(pages) == len(items)
    expected = tuple(map(application.convert, items))
    assert pages == expected
    assert all(type(value) is int for value in pages + expected)
    for record, page in zip(items, pages):
        assert page * 256 <= record < (page + 1) * 256


def check():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    records = (0, 1, 255, 256, 257, 511, 512, 999_999_999_999, 10**12)
    expected = (0, 0, 0, 1, 1, 1, 2, 3_906_249_999, 3_906_250_000)
    assert tuple(map(application.convert, records)) == expected
    assert application.fast(records) == expected
    compare(records)
    compare(())
    compare((256,))

    for n in (0, 1, 9, 31, 32, 257, 8192):
        first = application.unique(1, n)
        second = application.unique(2, n)
        if n:
            assert first != second
        for seed, items in ((1, first), (2, second)):
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert items == application.unique(seed, n)
            compare(items)
            compare(items[::-1])
            compare(items[1::2] + items[::2])
        compare(first[::3] + second[::-5] + first[::3])

    base = 256 * 1_234_567
    same = tuple(range(base, base + 256))[::-1]
    assert application.fast(same) == (1_234_567,) * 256
    compare(same)
    compare((base + 42,) * 256)
    # The first, middle and last IDs still agree in these two batches.
    for outlier in (base - 1, base + 256):
        compare(same[:17] + (outlier,) + same[18:])


if __name__ == "__main__":
    check()
