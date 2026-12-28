"""Check export against explicit examples and an independent byte oracle."""

import application


def _reference(word):
    alpha, red, green, blue = (word % (1 << 32)).to_bytes(4, "big")
    out = []
    for channel in (red, green, blue):
        whole, remainder = divmod((255 - channel) * alpha, 255)
        out.append(255 - whole - int(2 * remainder > 255))
    return "#" + bytes(out).hex()


def _check(items):
    wanted = tuple(map(_reference, items))
    direct = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple and len(batch) == len(items)
    assert direct == wanted == batch
    for row in (direct, batch):
        assert all(type(label) is str and len(label) == 7 for label in row)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    # Black at alpha 128 leaves 127 in each channel. Red at full intensity
    # stays at 255, while green at 128 becomes 191 over white.
    hand = ((0x00123456, "#ffffff"), (0xFF12AB00, "#12ab00"),
            (0x80000000, "#7f7f7f"), (0x7F000000, "#808080"),
            (0x80FF8000, "#ffbf7f"), (0x0100FF80, "#feffff"))
    for word, text in hand:
        assert application.convert(word) == _reference(word) == text
        assert application.fast((word,)) == (text,)
    _check(())
    _check((0, 1, 0xFFFFFFFF, 10**12))
    _check(tuple(word for word, _ in hand) * 9)

    for n in (0, 1, 7, 8, 31, 257, 8192):
        a, b = (application.unique(seed, n) for seed in (1, 2))
        for seed, row in ((1, a), (2, b)):
            assert type(row) is tuple and len(row) == n == len(set(row))
            assert all(type(x) is int and 0 <= x <= 10**12 for x in row)
            assert row == application.unique(seed, n)
            _check(row)
        if n:
            assert a != b
        _check(a[1::2] + a[::2])
        _check(b[::-1])
        _check(a[:100] + b[-100:] + a[:100])

    # Both directions of a misleading duplicate sample.
    _check(tuple(range(60)) + (31, 20))
    _check((17,) * 20 + (99,) + (17,) * 9 + (101,) + (17,) * 29)

    # Exercise every channel/alpha pair in every lane, using differing
    # neighboring channels to expose contamination during packing.
    for alpha in range(256):
        row = tuple((alpha << 24) | (r << 16) | ((255 - r) << 8) | (r ^ alpha)
                    for r in range(256))
        _check(row)


if __name__ == "__main__":
    main()
