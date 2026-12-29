"""Verify slot encoding, palette reuse and every compact RGBA color."""

import application


def _printable(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert value.isascii() and value.decode("ascii").isprintable()


def _compare(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for direct, quick in zip(expected, actual):
        _printable(direct)
        _printable(quick)
        assert len(quick) == 7 and quick.startswith(b"#")


def _examples():
    samples = (
        (0x46303038002A, b"F008", b"#FF7777"),
        (0x303030300000, b"0000", b"#FFFFFF"),
        (0x41424346FFFF, b"ABCF", b"#AABBCC"),
        (0x3030463100FF, b"00F1", b"#EEEEFF"),
        (0x313233340007, b"1234", b"#C0C4C9"),
        (0x303046380021, b"00F8", b"#7777FF"),
        (0x463030380000, b"F008", b"#FF7777"),
    )
    for item, token, color in samples:
        assert application.prepare(item) == token
        assert application.finish(token) == color
    items = tuple(row[0] for row in samples)
    assert application.fast(items) == tuple(row[2] for row in samples)
    _compare(items + items[::-1])


def _generated(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    sizes = ((0, 0), (1, 1), (32, 1), (64, 64), (129, 17), (257, 41),
             (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in sizes:
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len(set(items)) == n
        assert len({x & 65535 for x in items}) == n
        tokens = tuple(map(application.prepare, items))
        assert len(set(tokens)) == k
        for i, token in enumerate(tokens):
            _printable(token)
            assert token == reference[i % k] == items[i].to_bytes(6, "big")[:4]
            assert len(token) == 4 and all(c in b"0123456789ABCDEF" for c in token)
        _compare(items)
        _compare(items[1::2] + items[::2])
    return pool


def _all_colors():
    # Independent reference using eight-bit opacity and quotient/remainder
    # rounding. Build the channel answers once for the exhaustive check.
    channel = {}
    for opacity in range(16):
        a = opacity * 17
        for level in range(16):
            weight = a * (17 * level) + (255 - a) * 255
            whole, remainder = divmod(weight, 255)
            channel[level, opacity] = whole + (2 * remainder > 255)
    for start in range(0, 65536, 8192):
        items = []
        expected = []
        for rgba in range(start, start + 8192):
            token = format(rgba, "04X").encode("ascii")
            item = int.from_bytes(token + rgba.to_bytes(2, "big"), "big")
            r, g, b, a = (int(chr(c), 16) for c in token)
            rgb = bytes((channel[r, a], channel[g, a], channel[b, a]))
            color = b"#" + rgb.hex().upper().encode("ascii")
            assert application.prepare(item) == token
            assert application.finish(token) == color
            items.append(item)
            expected.append(color)
        assert application.fast(tuple(items)) == tuple(expected)


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    _examples()
    first = _generated(1)
    second = _generated(2)
    assert first != second
    _compare(first[:512] + second[800:200:-1] + first[:512] + second[:1] * 40)
    _compare(())
    _all_colors()
    print("PASS")


if __name__ == "__main__":
    main()
