"""Validate pixel addresses, sheet groups and the complete label grid."""

import application as app


def reference(address):
    # Use one-based column arithmetic independently of the two-letter shortcut.
    sheet = address // 65536
    row, col = divmod(sheet, 128)
    ordinal = col + 1
    letters = ""
    while ordinal:
        ordinal, digit = divmod(ordinal - 1, 26)
        letters = chr(65 + digit) + letters
    return letters + str(row + 1)


def check_batch(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple
    assert actual == expected == tuple(map(reference, items))
    for batch in (actual, expected):
        assert all(type(s) is str and 1 <= len(s) <= 120 and s.isascii()
                   and s.isprintable() for s in batch)


def check_generated(seed):
    pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (2, 2), (7, 3), (32, 1), (129, 17),
                 (513, 128), (8192, 1), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == app.make(seed, n, k)
        assert len(set(items)) == len({x % 65536 for x in items}) == n
        assert all(type(x) is int and 0 <= x < 2**30 for x in items)
        values = tuple(map(app.prepare, items))
        assert all(type(v) is int and 0 <= v < 16384 for v in values)
        assert len(set(values)) == k
        assert values == tuple(pool[i % k] for i in range(n))
        assert all(v == x // 65536 for x, v in zip(items, values))
        check_batch(items)
        check_batch(items[1::2][::-1] + items[::2])


def main():
    text = app.label()
    assert type(text) is str and 1 <= len(text) <= 60 and "|" not in text
    assert text.isascii() and text.isprintable()
    # Sheet 795 has zero-based column 27 and row 6. Its label is AB7.
    assert app.prepare(52111365) == 795
    assert app.finish(795) == "AB7"
    assert app.fast((0, 65535, 52111365, 2**30 - 1)) == ("A1", "A1", "AB7", "DX128")
    assert tuple(map(app.finish, (25, 26, 51, 52, 127, 128))) == (
        "Z1", "AA1", "AZ1", "BA1", "DX1", "A2"
    )
    for seed in (1, 2):
        check_generated(seed)
    a = app.make(1, 129, 17)
    b = app.make(2, 129, 17)
    assert a != b
    check_batch(a[::-1] + b + a[::3] + b[::-1])
    check_batch((a[3],) * 95 + (b[3],))
    check_batch(tuple(range(1024)) + (65536, 65535))
    check_batch((b[0],) * 129)
    check_batch(())
    # Exercise every sheet without relying on the generator's selection.
    for start in (0, 8192):
        check_batch(tuple(s * 65536 + 65535 - s for s in range(start, start + 8192)))
    print("Drawing sheet checks passed")


if __name__ == "__main__":
    main()
