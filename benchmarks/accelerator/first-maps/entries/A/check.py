"""Check box generation, shelf arithmetic and ordered batch results."""

import application as app


def check_batch(items):
    expected = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == expected
    for box, code, scalar in zip(items, actual, expected):
        assert type(code) is int and type(scalar) is int
        assert 0 <= code < 2**62
        # Shelf code identifies the unique interval containing the box.
        assert 32 * code <= box < 32 * (code + 1)


def check():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    boxes = (0, 1, 31, 32, 33, 63, 64, 900, 10**12 - 1, 10**12)
    codes = (0, 0, 0, 1, 1, 1, 2, 28, 31_249_999_999, 31_250_000_000)
    assert tuple(map(app.convert, boxes)) == codes
    assert app.fast(boxes) == codes
    check_batch(())
    check_batch(boxes)
    for box in boxes:
        check_batch((box,))
        check_batch((box,) * 2)

    runs = []
    for seed in (1, 2):
        for n in (0, 1, 2, 27, 28, 29, 32, 33, 257, 8191, 8192):
            items = app.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(item) is int and 0 <= item <= 10**12 for item in items)
            assert items == app.unique(seed, n)
            assert items == tuple(range(900 * seed, 900 * seed + n))
            check_batch(items)
        runs.append(items)
    a, b = runs
    assert a != b
    check_batch(a[::-1])
    check_batch(b[1::2] + b[::2][::-1])
    check_batch(a[::2] + b[1::2] + a[:16] * 13 + boxes)
    check_batch((10**12,) * 8192)
    # Matching endpoints alone provide no guarantee about the interior.
    check_batch((31,) * 4096 + (32,) + (31,) * 4095)
    check_batch((31, 0, 31, 1, 31))
    check_batch((32, 63, 64, 31) * 2048)
    check_batch(a)
    print("Shelf code checks passed")


if __name__ == "__main__":
    check()
