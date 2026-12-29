"""Check the serial split, catalogue coverage and complete ordered replies."""

import application as app


def compare(items):
    assert type(items) is tuple
    assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
    keys = tuple(map(app.prepare, items))
    assert all(type(v) is int and v == x % 65536 for x, v in zip(items, keys))
    expected = tuple(map(app.finish, keys))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == expected
    for text in expected + actual:
        assert type(text) is str and 1 <= len(text) <= 120
        assert text.isascii() and text.isprintable()
    return keys


def hand():
    # Serial 42 and product 4660 give 42 * 65536 + 4660 = 2757172.
    # Size steps 1 and 2, stock 0, glue 3, and count step 4.
    cases = (
        (0, 0, "25 x 15 mm white paper, permanent, 100 labels per roll"),
        (2_757_172, 4660, "30 x 25 mm white paper, high tack, 500 labels per roll"),
        (65_616, 80, "25 x 15 mm kraft paper, removable, 100 labels per roll"),
        (0xA6AA, 0xA6AA, "75 x 45 mm clear film, low tack, 1100 labels per roll"),
        (65535, 65535, "100 x 90 mm silver film, high tack, 1600 labels per roll"),
        (10**15, 32768, "65 x 15 mm white paper, permanent, 100 labels per roll"),
    )
    for item, code, name in cases:
        assert app.prepare(item) == code
        assert app.finish(code) == name
    items = tuple(item for item, _, _ in cases)
    assert app.fast(items) == tuple(name for _, _, name in cases)
    compare(items)
    assert app.make(1, 4, 2) == (0, 66533, 131072, 197605)


def check():
    text = app.label()
    assert type(text) is str and 1 <= len(text) <= 60 and "|" not in text
    assert text.isascii() and text.isprintable()
    hand()
    compare(())
    sizes = ((0, 0), (1, 1), (32, 1), (19, 7), (129, 17), (257, 256),
             (8192, 127), (8192, 8192))
    for seed in (1, 2):
        pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
        for n, k in sizes:
            raw = app.make(seed, n, k)
            assert raw == app.make(seed, n, k)
            assert len(raw) == len(set(raw)) == n
            keys = compare(raw)
            assert len(set(keys)) == k
            assert keys == tuple(pool[i % k] for i in range(n))
            compare(raw[1::2] + raw[::2])

    a = app.make(1, 53, 11)
    b = app.make(2, 53, 11)
    assert a != b
    compare(a + b[::-1] + a + (b[2],) * 4)
    # Exercise every possible catalogue number in bounded groups.
    for start in range(0, 65536, 8192):
        compare(tuple((x << 16) | x for x in range(start, start + 8192)))


if __name__ == "__main__":
    check()
