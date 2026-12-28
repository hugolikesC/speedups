"""Check transfer arithmetic, catalog generation and complete batch replies."""

from itertools import product

import application as app


def check_batch(items):
    expected = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple
    assert len(actual) == len(items)
    for item, answer, result in zip(items, expected, actual):
        assert type(answer) is int and type(result) is int
        assert -1 <= answer <= 999
        assert answer == result, (item, answer, result)


def check_examples():
    # The first product fills a carton with two by two by three units.
    cases = (
        (300_200_100_025, 3),
        (300_200_100_024, 2),
        (300_200_100_000, 0),
        (600_400_300_007, 7),
        (200_300_400_007, 3),
        (450_300_100_008, 2),
        (450_300_100_009, 3),
        (310_210_160_004, 2),
        (601_200_100_004, -1),
        (400_400_400_001, -1),
        (301_000_120_001, -1),
        (0, 0),
    )
    for item, answer in cases:
        assert app.convert(item) == answer
        check_batch((item,))
    rows = tuple(item for item, _ in cases)
    check_batch(rows)
    check_batch(rows[::-1] * 12)
    check_batch((rows[0],) * 32)


def check_catalog(seed):
    catalog = app.unique(seed, 8192)
    for n in (0, 1, 7, 8, 9, 31, 32, 37, 256, 8191, 8192):
        items = app.unique(seed, n)
        assert type(items) is tuple and len(items) == n == len(set(items))
        assert app.unique(seed, n) == items == catalog[:n]
        for item in items:
            assert type(item) is int and 0 <= item <= 10**12
            digits = f"{item:012d}"
            assert 100 <= int(digits[:3]) <= 611
            assert 60 <= int(digits[3:6]) <= 315
            assert 50 <= int(digits[6:9]) <= 305
        if n <= 256:
            check_batch(items)
    check_batch(catalog)
    check_batch(catalog[::-1])
    check_batch(catalog[1::2] + catalog[::2])
    return catalog


def check_boundaries():
    sizes = (1, 100, 150, 200, 299, 300, 301, 399, 400, 401, 600, 601)
    rows = tuple(a * 10**9 + b * 10**6 + c * 1000 + 999
                 for a, b, c in product(sizes, repeat=3))
    check_batch(rows)


if __name__ == "__main__":
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    check_batch(())
    check_examples()
    check_boundaries()
    first = check_catalog(1)
    second = check_catalog(2)
    assert first != second
    mixed = first[:128] + second[-128:] + first[::64]
    check_batch(mixed)
    check_batch(mixed[:8] * 4 + mixed[::-1])
    check_batch(mixed[::3] + second[:5] * 70)
    check_batch(first[:16] * 2 + mixed)
    check_batch(second[5:22] * 4)
    print("Warehouse catalog and carton checks passed.")
