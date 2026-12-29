"""Differential checks for the media geometry pipeline."""

from fractions import Fraction

import application as app


def reference(item):
    """Read the decimal columns as text and use a single exact scale factor."""
    digits = str(item).zfill(15)[-9:]
    width = int(digits[1:5])
    height = int(digits[5:])
    if int(digits[0]) % 2:
        width, height = height, width
    scale = min(1, Fraction(320, width), Fraction(180, height))
    w = max(1, int(width * scale + Fraction(1, 2)))
    h = max(1, int(height * scale + Fraction(1, 2)))
    return f"{w}x{h}+{(320 - w) // 2}+{(180 - h) // 2}".encode("ascii")


def check_batch(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is bytes for x in actual)
    assert all(type(x) is bytes and 1 <= len(x) <= 120
               and all(32 <= c <= 126 for c in x) for x in expected)


def examples():
    # Cover rotation parity, no enlargement, half pixels and extreme aspect ratios.
    cases = (
        (7_019_201_080, b"019201080", b"320x180+0+0"),
        (7_119_201_080, b"119201080", b"101x180+109+0"),
        (8_219_201_080, b"219201080", b"320x180+0+0"),
        (9_319_201_080, b"319201080", b"101x180+109+0"),
        (1_001_920_108, b"001920108", b"192x108+64+36"),
        (32_006_400_319, b"006400319", b"320x160+0+10"),
        (32_003_210_360, b"003210360", b"161x180+79+0"),
        (32_000_019_999, b"000019999", b"1x180+159+0"),
        (32_099_990_001, b"099990001", b"320x1+0+89"),
    )
    for item, code, result in cases:
        assert app.prepare(item) == code
        assert app.finish(code) == result == reference(item)
    check_batch(tuple(case[0] for case in cases))


def boundaries():
    # Each resized edge length appears at a half-pixel tie. Exercise both
    # lookup tables with overlapping numeric keys and all four rotations.
    shapes = [(640, 2 * h - 1) for h in range(1, 181)]
    shapes += [(2 * w - 1, 360) for w in range(1, 321)]
    shapes += [(w, h) for w in (319, 320, 321) for h in (179, 180, 181)]
    records = []
    for w, h in shapes:
        for turn in range(4):
            x, y = (h, w) if turn % 2 else (w, h)
            records.append(999_999_000_000_000 + turn * 100_000_000 + x * 10_000 + y)
    items = tuple(records)
    check_batch(items)
    assert app.fast(items) == tuple(map(reference, items))


def generated(seed):
    full = app.make(seed, 8192, 8192)
    bank = tuple(map(app.prepare, full))
    for item, key in zip(full, bank):
        assert type(key) is bytes and len(key) == 9 and key.isdigit()
        assert key == str(item).zfill(15)[-9:].encode("ascii")
        assert app.finish(key) == reference(item)
    for n, k in ((0, 0), (1, 1), (32, 1), (47, 13), (129, 17), (1025, 1024),
                 (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len({x // 1_000_000_000 for x in items}) == n
        assert items == app.make(seed, n, k)
        keys = tuple(map(app.prepare, items))
        assert all(type(x) is bytes for x in keys)
        assert len(set(keys)) == k
        assert keys == tuple(bank[i % k] for i in range(n))
        check_batch(items)
        check_batch(items[1::2] + items[::2][::-1])
    return full


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    examples()
    boundaries()
    a = generated(1)
    b = generated(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    mixed = tuple(x for pair in zip(a[::2], b[::-2]) for x in pair)
    check_batch(mixed)
    check_batch(mixed[:51] * 8 + (a[0],) * 7)
    check_batch((b[0],) * 8192)
    check_batch(())
    check_batch(mixed[::-1])
    print("Contact sheet checks passed")


if __name__ == "__main__":
    main()
