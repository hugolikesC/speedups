"""Verify palette generation and conversion against a digit-pair oracle."""

import application as app


def check_batch(rows):
    expected = tuple(int(s[5:7] + s[3:5] + s[1:3], 16) for s in rows)
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple
    assert all(type(v) is int and 0 <= v <= 0xFFFFFF for v in direct)
    assert all(type(v) is int and 0 <= v <= 0xFFFFFF for v in actual)
    assert actual == direct == expected


def check_examples():
    assert app.make(1, 1, 1) == ("#0b6ca9 Sheet-1-Swatch-0001",)
    examples = (
        ("#123456 Index", 0x123456, 0x563412),
        ("#00FF80 Accent", 0x00FF80, 0x80FF00),
        ("#0000ff Blue", 255, 0xFF0000),
        ("#FF0000 Red", 0xFF0000, 255),
        ("#0fA710 Shadow", 0x0FA710, 0x10A70F),
        ("#00ff80 " + "A" * 112, 0x00FF80, 0x80FF00),
        ("#000000 Black", 0, 0),
        ("#FFFFFF White", 0xFFFFFF, 0xFFFFFF),
    )
    for row, rgb, bgr in examples:
        assert app.prepare(row) == rgb
        assert app.finish(rgb) == bgr
    rows = tuple(row for row, _, _ in examples)
    assert app.fast(rows) == tuple(bgr for _, _, bgr in examples)
    check_batch(rows)
    levels = (0, 1, 15, 16, 127, 128, 254, 255)
    check_batch(tuple(f"#{r:02x}{g:02X}{b:02x} Sample"
                      for r in levels for g in levels for b in levels))


def check_pool(seed):
    reference = tuple(int.from_bytes(bytes.fromhex(row[1:7]), "big")
                      for row in app.make(seed, 8192, 8192))
    for n, k in ((0, 0), (1, 1), (2, 2), (5, 3), (32, 1), (129, 17),
                 (257, 256), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and rows == app.make(seed, n, k)
        assert len(rows) == len(set(rows)) == n
        assert all(type(s) is str and 1 <= len(s) <= 120 and s.isascii()
                   and s.isprintable() and s[0] == "#" and s[7] == " " for s in rows)
        values = tuple(map(app.prepare, rows))
        assert all(type(v) is int and 0 <= v <= 0xFFFFFF for v in values)
        assert len(set(values)) == k
        assert values == tuple(reference[i % k] for i in range(n))
        check_batch(rows)
        check_batch(rows[1::2] + rows[::2])


def main():
    name = app.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    check_examples()
    check_pool(1)
    check_pool(2)
    a, b = app.make(1, 73, 9), app.make(2, 73, 9)
    assert a != b
    mixed = a[::2] + b[::-1] + a[1::2] + b[:3] * 12
    check_batch(mixed)
    check_batch(mixed[::-1])
    check_batch((a[0],) * 100)
    check_batch(())
    print("All palette checks passed.")


if __name__ == "__main__":
    main()
