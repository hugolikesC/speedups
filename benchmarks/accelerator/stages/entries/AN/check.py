"""Independent checks for CSS swatches and packed linear RGB."""

from decimal import Decimal, localcontext

import application


def reference_levels():
    # Use rational coefficients and high precision for all 256 code values.
    with localcontext() as ctx:
        ctx.prec = 40
        levels = []
        for code in range(256):
            if code <= 10:
                value = Decimal(code * 257 * 25) / 323
            else:
                base = Decimal(40 * code + 561) / 10761
                value = 65535 * base ** Decimal("2.4")
            levels.append(round(value))
        return tuple(levels)


def reference(item, levels):
    rest, blue = divmod(item, 256)
    rest, green = divmod(rest, 256)
    red = rest % 256
    return (levels[red] * 65536 + levels[green]) * 65536 + levels[blue]


def compare(items, levels):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    packed = application.fast(items)
    assert type(packed) is tuple and len(packed) == len(items)
    assert packed == direct
    for item, regular, fast in zip(items, direct, packed):
        assert type(regular) is int and type(fast) is int
        assert 0 <= fast <= 10**15 and fast == reference(item, levels)


def examples(levels):
    # Code 1 lies on the linear branch and rounds to 20. White uses all bits.
    cases = (
        (0, "#000000", 0),
        (0x2AFF0001, "#ff0001", 0xFFFF00000014),
        (0xA000FF00, "#00ff00", 0x0000FFFF0000),
        (0x010A0B, "#010a0b", 0x001400C700DB),
        (0x808080, "#808080", 0x374237423742),
        (0x123FFFFFF, "#ffffff", 0xFFFFFFFFFFFF),
    )
    for item, css, packed in cases:
        assert application.prepare(item) == css
        assert application.finish(css) == packed
    compare(tuple(x for x, _, _ in cases), levels)
    # Each byte occurs in every channel. Reorder the channels independently.
    colors = tuple((i << 16) | ((255 - i) << 8) | ((29 * i) % 256)
                   for i in range(256))
    compare(colors + (10**15,), levels)
    compare((0x808080, 0, 0x1000000, 0x2808080, 0x808080) * 7, levels)


def generation(seed, levels):
    full = application.make(seed, 8192, 8192)
    palette = tuple(map(application.prepare, full))
    assert len(set(palette)) == 8192
    for n, k in ((0, 0), (1, 1), (2, 2), (32, 1), (33, 8), (129, 17),
                 (257, 256), (1025, 19), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len({x >> 24 for x in items}) == n
        swatches = tuple(map(application.prepare, items))
        assert len(set(swatches)) == k
        for i, text in enumerate(swatches):
            assert type(text) is str and len(text) == 7
            assert text.isascii() and text.isprintable()
            assert text == palette[i % k]
            assert text == "#" + (items[i] % 2**24).to_bytes(3, "big").hex()
        compare(items, levels)
        compare(items[1::2] + items[::2][::-1], levels)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    levels = reference_levels()
    examples(levels)
    for seed in (1, 2):
        generation(seed, levels)
    a = application.make(1, 129, 17)
    b = application.make(2, 129, 17)
    assert a != b
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair)
    compare(mixed + mixed[::3] + (b[1],) * 64, levels)
    compare((), levels)
    print("Palette checks passed.")


if __name__ == "__main__":
    main()
